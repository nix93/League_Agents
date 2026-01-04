"""
MCP Server base implementation with JSON-RPC 2.0 and League.v2 protocol support.

This module provides the base Flask server that implements the MCP
(Model Context Protocol) communication pattern using JSON-RPC 2.0
and the league.v2 protocol envelope structure.
"""

from flask import Flask, request, jsonify
from typing import Dict, Callable, Any, Optional
import json
import traceback
from .logger import StructuredLogger
from .protocol import MessageEnvelope, generate_utc_timestamp
from .auth import TokenManager, extract_agent_id_from_sender
from .errors import ProtocolErrors, create_error_message, LeagueError
from .conversation import ConversationManager


class MCPServer:
    """
    Base MCP server using Flask and JSON-RPC 2.0.
    
    This server handles the MCP protocol methods (initialize, tools/list, tools/call)
    and routes tool calls to registered handlers.
    """
    
    def __init__(
        self,
        agent_name: str,
        port: int,
        logger: StructuredLogger,
        enable_auth: bool = True,
        token_ttl_hours: int = 24,
        protocol_version: str = "league.v2"
    ):
        """
        Initialize the MCP server with dual protocol support.
        
        Args:
            agent_name: Name of the agent (used for Flask app name)
            port: Port number to listen on
            logger: StructuredLogger instance for logging
            enable_auth: Enable authentication for league.v2 protocol
            token_ttl_hours: Token time-to-live in hours
            protocol_version: League protocol version (e.g., "league.v2")
        """
        self.app = Flask(agent_name)
        self.port = port
        self.logger = logger
        self.agent_name = agent_name
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.initialized = False
        
        # League.v2 protocol settings
        self.enable_auth = enable_auth
        self.protocol_version = protocol_version
        self.token_manager = TokenManager(ttl_hours=token_ttl_hours)
        self.conversation_manager = ConversationManager()
        
        # Track which agents are exempted from authentication
        self.auth_exempt_message_types = {
            "LEAGUE_REGISTER_REQUEST",
            "REFEREE_REGISTER_REQUEST"
        }
        
        # Register MCP endpoint
        self.app.route('/mcp', methods=['POST'])(self._handle_mcp)
        
        # Disable Flask's default logging to avoid clutter
        import logging
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.WARNING)
    
    def _handle_mcp(self):
        """Handle JSON-RPC 2.0 and League.v2 protocol requests at /mcp endpoint."""
        try:
            # Try to parse JSON, catch parse errors specifically
            try:
                req = request.get_json(force=True)
            except Exception as json_error:
                # JSON parse error - return -32700
                return self._error_response(-32700, "Parse error", None)
            
            if req is None:
                return self._error_response(-32700, "Parse error", None)
            
            # Detect protocol version
            if "jsonrpc" in req:
                # Legacy JSON-RPC 2.0 protocol
                return self._handle_jsonrpc(req)
            elif "protocol" in req and req["protocol"] == "league.v2":
                # New league.v2 protocol
                return self._handle_league_v2(req)
            else:
                # Unknown protocol
                return self._error_response(
                    -32600,
                    "Invalid Request: must be JSON-RPC 2.0 or league.v2 protocol",
                    None
                )
                
        except Exception as e:
            self.logger.log("ERROR", "mcp_request_failed", error=str(e), traceback=traceback.format_exc())
            return self._error_response(-32603, f"Internal error: {str(e)}", None)
    
    def _handle_jsonrpc(self, req: Dict[str, Any]):
        """Handle JSON-RPC 2.0 requests (legacy protocol)."""
        # Validate JSON-RPC 2.0 format
        if req.get('jsonrpc') != '2.0':
            return self._error_response(-32600, "Invalid Request: jsonrpc must be '2.0'", req.get('id'))
        
        method = req.get('method')
        if not method:
            return self._error_response(-32600, "Invalid Request: missing method", req.get('id'))
        
        request_id = req.get('id')
        
        self.logger.log_request(method, req.get('params', {}), request_id)
        
        # Route to appropriate handler
        if method == 'initialize':
            response = self._handle_initialize(req)
        elif method == 'tools/list':
            response = self._handle_tools_list(req)
        elif method == 'tools/call':
            response = self._handle_tools_call(req)
        else:
            response = self._error_response(-32601, f"Method not found: {method}", request_id)
        
        return response
    
    def _handle_league_v2(self, req: Dict[str, Any]):
        """Handle league.v2 protocol requests."""
        try:
            # Parse and validate envelope
            envelope = MessageEnvelope.from_dict(req)
            
            # Log the request
            self.logger.log_request(
                envelope.message_type,
                envelope.payload,
                envelope.conversation_id
            )
            
            # Check authentication (if enabled and required for this message type)
            if self.enable_auth and envelope.message_type not in self.auth_exempt_message_types:
                if not envelope.auth_token:
                    return self._league_error_response(
                        ProtocolErrors.E011,
                        envelope.conversation_id,
                        context={"message_type": envelope.message_type}
                    )
                
                if not self.token_manager.validate_token(envelope.auth_token):
                    return self._league_error_response(
                        ProtocolErrors.E012,
                        envelope.conversation_id,
                        context={"token": envelope.auth_token[:20] + "..."}
                    )
            
            # Record message in conversation
            self.conversation_manager.record_message(envelope.conversation_id)
            
            # Route to appropriate handler based on message_type
            response = self._route_league_message(envelope)
            
            return jsonify(response)
            
        except ValueError as e:
            # Envelope validation error
            self.logger.log("ERROR", "envelope_validation_failed", error=str(e))
            return self._league_error_response(
                ProtocolErrors.E003,
                conversation_id=req.get('conversation_id'),
                context={"validation_error": str(e)}
            )
        except LeagueError as e:
            # Protocol-level error
            self.logger.log("ERROR", "league_protocol_error", error=str(e))
            return jsonify(e.to_dict())
        except Exception as e:
            # Unexpected error
            self.logger.log("ERROR", "league_request_failed", error=str(e), traceback=traceback.format_exc())
            return self._league_error_response(
                ProtocolErrors.E020,
                conversation_id=req.get('conversation_id'),
                context={"error": str(e)}
            )
    
    def _route_league_message(self, envelope: MessageEnvelope) -> Dict[str, Any]:
        """
        Route a league.v2 message to the appropriate handler.
        
        Args:
            envelope: Validated MessageEnvelope
            
        Returns:
            Response dictionary in league.v2 format
        """
        message_type = envelope.message_type
        
        # Check if there's a registered tool for this message type
        if message_type in self.tools:
            handler = self.tools[message_type]['handler']
            try:
                # Call handler with envelope
                result = handler(envelope)
                
                # If result is already a dict with protocol field, return as-is
                if isinstance(result, dict) and "protocol" in result:
                    return result
                
                # Otherwise, wrap in a response envelope
                response_envelope = MessageEnvelope.create(
                    message_type=f"{message_type}_RESPONSE",
                    sender=self.agent_name,
                    conversation_id=envelope.conversation_id,
                    payload=result if isinstance(result, dict) else {"result": result},
                    league_id=envelope.league_id,
                    round_id=envelope.round_id,
                    match_id=envelope.match_id
                )
                
                return response_envelope.to_dict()
                
            except LeagueError as e:
                # Handler raised a protocol error
                raise
            except Exception as e:
                # Handler raised an unexpected error
                self.logger.log("ERROR", "handler_error", message_type=message_type, error=str(e))
                raise LeagueError(
                    ProtocolErrors.E020,
                    context={"message_type": message_type, "error": str(e)}
                )
        else:
            # No handler registered for this message type
            raise LeagueError(
                ProtocolErrors.E019,
                context={"message_type": message_type}
            )
    
    def _handle_initialize(self, req: Dict[str, Any]):
        """Handle initialize method."""
        self.initialized = True
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {}
            },
            "serverInfo": {
                "name": self.agent_name,
                "version": "1.0.0"
            }
        }
        self.logger.log_response("initialize", result, req.get('id'))
        return self._success_response(result, req.get('id'))
    
    def _handle_tools_list(self, req: Dict[str, Any]):
        """Handle tools/list method - return available tools."""
        tools_list = []
        for name, info in self.tools.items():
            tools_list.append({
                "name": name,
                "description": info.get('description', ''),
                "inputSchema": info.get('inputSchema', {
                    "type": "object",
                    "properties": {},
                    "required": []
                })
            })
        
        result = {"tools": tools_list}
        self.logger.log_response("tools/list", result, req.get('id'))
        return self._success_response(result, req.get('id'))
    
    def _handle_tools_call(self, req: Dict[str, Any]):
        """Handle tools/call method - execute a tool."""
        params = req.get('params', {})
        tool_name = params.get('name')
        arguments = params.get('arguments', {})
        
        if not tool_name:
            return self._error_response(-32602, "Invalid params: missing tool name", req.get('id'))
        
        if tool_name not in self.tools:
            return self._error_response(-32601, f"Tool not found: {tool_name}", req.get('id'))
        
        try:
            handler = self.tools[tool_name]['handler']
            result = handler(**arguments)
            
            # Wrap result in MCP format
            # Convert result to JSON string if it's a dict/list, otherwise use str()
            if isinstance(result, (dict, list)):
                text_result = json.dumps(result)
            elif isinstance(result, str):
                text_result = result
            else:
                text_result = str(result)
            
            mcp_result = {
                "content": [
                    {
                        "type": "text",
                        "text": text_result
                    }
                ]
            }
            
            self.logger.log_response("tools/call", {"tool": tool_name, "result": result}, req.get('id'))
            return self._success_response(mcp_result, req.get('id'))
            
        except TypeError as e:
            # Invalid arguments
            self.logger.log_error_response("tools/call", str(e), -32602, req.get('id'))
            return self._error_response(-32602, f"Invalid params: {str(e)}", req.get('id'))
        except Exception as e:
            # Tool execution error
            self.logger.log_error_response("tools/call", str(e), -32603, req.get('id'))
            return self._error_response(-32603, f"Tool execution error: {str(e)}", req.get('id'))
    
    def register_tool(self, name: str, handler: Callable, description: str = "", input_schema: Optional[Dict] = None):
        """
        Register a tool handler.
        
        For JSON-RPC 2.0: handler receives **kwargs from arguments
        For league.v2: handler receives MessageEnvelope as first argument
        
        Args:
            name: Tool name (for JSON-RPC) or message type (for league.v2)
            handler: Callable that handles the tool execution
            description: Human-readable description of the tool
            input_schema: JSON Schema describing the tool's input parameters
        """
        self.tools[name] = {
            'handler': handler,
            'description': description,
            'inputSchema': input_schema or {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
        self.logger.info("tool_registered", tool_name=name)
    
    def register_message_handler(self, message_type: str, handler: Callable[[MessageEnvelope], Dict[str, Any]]):
        """
        Register a league.v2 message type handler.
        
        Args:
            message_type: League.v2 message type (e.g., "GAME_INVITATION")
            handler: Callable that accepts MessageEnvelope and returns response dict
        """
        self.register_tool(message_type, handler, description=f"Handler for {message_type}")
    
    def _league_error_response(
        self,
        error_code,
        conversation_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        custom_description: Optional[str] = None
    ):
        """
        Create a league.v2 error response.
        
        Args:
            error_code: ErrorCode object
            conversation_id: Conversation ID (if available)
            context: Additional error context
            custom_description: Custom error description
            
        Returns:
            Flask JSON response
        """
        error_msg = create_error_message(
            "LEAGUE_ERROR",
            self.agent_name,
            error_code,
            context,
            custom_description,
            conversation_id
        )
        return jsonify(error_msg)
    
    def _success_response(self, result: Any, request_id: Any):
        """Create a JSON-RPC 2.0 success response."""
        return jsonify({
            "jsonrpc": "2.0",
            "result": result,
            "id": request_id
        })
    
    def _error_response(self, code: int, message: str, request_id: Any):
        """Create a JSON-RPC 2.0 error response."""
        return jsonify({
            "jsonrpc": "2.0",
            "error": {
                "code": code,
                "message": message
            },
            "id": request_id
        })
    
    def run(self, debug: bool = False):
        """
        Start the Flask server.
        
        Args:
            debug: Enable Flask debug mode
        """
        self.logger.info("server_starting", port=self.port, agent=self.agent_name)
        self.app.run(host='localhost', port=self.port, debug=debug)


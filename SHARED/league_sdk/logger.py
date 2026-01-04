"""
Structured JSON logging for agents.

Based on PDF logging requirements, this module provides JSONL
(JSON Lines) logging for all agent activities.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


class StructuredLogger:
    """
    Structured logger writing JSONL format.
    
    Each log entry is a single JSON object on its own line,
    enabling easy parsing and analysis.
    """
    
    def __init__(self, log_file: Path, agent_id: str):
        """
        Initialize the structured logger.
        
        Args:
            log_file: Path to the log file (.jsonl extension recommended)
            agent_id: Identifier for the agent doing the logging
        """
        self.log_file = Path(log_file)
        self.agent_id = agent_id
        
        # Ensure log directory exists
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def log(self, level: str, event: str, **kwargs):
        """
        Write a JSONL log entry.
        
        Args:
            level: Log level (INFO, WARNING, ERROR, DEBUG)
            event: Event name/type
            **kwargs: Additional fields to include in the log entry
        """
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "agent_id": self.agent_id,
            "level": level.upper(),
            "event": event,
            **kwargs
        }
        
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry) + '\n')
        except Exception as e:
            # Fallback to stderr if logging fails
            import sys
            print(f"Logging error: {e}", file=sys.stderr)
    
    def info(self, event: str, **kwargs):
        """Log an INFO level event."""
        self.log("INFO", event, **kwargs)
    
    def warning(self, event: str, **kwargs):
        """Log a WARNING level event."""
        self.log("WARNING", event, **kwargs)
    
    def error(self, event: str, **kwargs):
        """Log an ERROR level event."""
        self.log("ERROR", event, **kwargs)
    
    def debug(self, event: str, **kwargs):
        """Log a DEBUG level event."""
        self.log("DEBUG", event, **kwargs)
    
    def log_request(self, method: str, params: Dict[str, Any], request_id: Any = None):
        """
        Log an incoming request.
        
        Args:
            method: Request method name
            params: Request parameters
            request_id: Request ID for tracking
        """
        self.info(
            "request_received",
            method=method,
            params=params,
            request_id=request_id
        )
    
    def log_response(self, method: str, result: Any, request_id: Any = None):
        """
        Log an outgoing response.
        
        Args:
            method: Request method name
            result: Response result
            request_id: Request ID for tracking
        """
        self.info(
            "response_sent",
            method=method,
            result=result,
            request_id=request_id
        )
    
    def log_error_response(self, method: str, error: str, error_code: int, request_id: Any = None):
        """
        Log an error response.
        
        Args:
            method: Request method name
            error: Error message
            error_code: Error code
            request_id: Request ID for tracking
        """
        self.error(
            "error_response",
            method=method,
            error=error,
            error_code=error_code,
            request_id=request_id
        )


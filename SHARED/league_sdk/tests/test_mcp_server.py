"""
Tests for mcp_server.py
"""

import pytest
import json
from flask import Flask
from league_sdk.mcp_server import MCPServer
from league_sdk.logger import StructuredLogger
import tempfile
from pathlib import Path


@pytest.fixture
def temp_log_file():
    """Create a temporary log file."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
        yield Path(f.name)


@pytest.fixture
def mcp_server(temp_log_file):
    """Create an MCP server for testing."""
    logger = StructuredLogger(temp_log_file, "test_agent")
    server = MCPServer("TestAgent", 9999, logger)
    
    # Register a test tool
    def test_tool(arg1: str, arg2: int = 0):
        return {"result": f"{arg1}_{arg2}"}
    
    server.register_tool("test_tool", test_tool, "A test tool")
    
    return server


def test_mcp_server_initialization(mcp_server):
    """Test MCP server initializes correctly."""
    assert mcp_server.agent_name == "TestAgent"
    assert mcp_server.port == 9999
    assert len(mcp_server.tools) == 1
    assert "test_tool" in mcp_server.tools


def test_register_tool(temp_log_file):
    """Test tool registration."""
    logger = StructuredLogger(temp_log_file, "test")
    server = MCPServer("Test", 9999, logger)
    
    def my_tool():
        return "test"
    
    server.register_tool("my_tool", my_tool, "Test description")
    
    assert "my_tool" in server.tools
    assert server.tools["my_tool"]["description"] == "Test description"


def test_handle_initialize(mcp_server):
    """Test initialize method handling."""
    with mcp_server.app.test_client() as client:
        response = client.post('/mcp', json={
            "jsonrpc": "2.0",
            "method": "initialize",
            "id": 1
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert data["jsonrpc"] == "2.0"
        assert "result" in data
        assert data["result"]["serverInfo"]["name"] == "TestAgent"


def test_handle_tools_list(mcp_server):
    """Test tools/list method handling."""
    with mcp_server.app.test_client() as client:
        response = client.post('/mcp', json={
            "jsonrpc": "2.0",
            "method": "tools/list",
            "id": 2
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert data["jsonrpc"] == "2.0"
        assert "result" in data
        assert len(data["result"]["tools"]) == 1
        assert data["result"]["tools"][0]["name"] == "test_tool"


def test_handle_tools_call_success(mcp_server):
    """Test successful tool call."""
    with mcp_server.app.test_client() as client:
        response = client.post('/mcp', json={
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "test_tool",
                "arguments": {
                    "arg1": "hello",
                    "arg2": 42
                }
            },
            "id": 3
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert data["jsonrpc"] == "2.0"
        assert "result" in data


def test_handle_tools_call_missing_tool(mcp_server):
    """Test tool call with non-existent tool."""
    with mcp_server.app.test_client() as client:
        response = client.post('/mcp', json={
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "nonexistent_tool",
                "arguments": {}
            },
            "id": 4
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert "error" in data
        assert data["error"]["code"] == -32601


def test_invalid_jsonrpc_version(mcp_server):
    """Test request with invalid JSON-RPC version."""
    with mcp_server.app.test_client() as client:
        response = client.post('/mcp', json={
            "jsonrpc": "1.0",
            "method": "initialize",
            "id": 5
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert "error" in data
        assert data["error"]["code"] == -32600


def test_missing_method(mcp_server):
    """Test request without method field."""
    with mcp_server.app.test_client() as client:
        response = client.post('/mcp', json={
            "jsonrpc": "2.0",
            "id": 6
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert "error" in data
        assert data["error"]["code"] == -32600


def test_unknown_method(mcp_server):
    """Test request with unknown method."""
    with mcp_server.app.test_client() as client:
        response = client.post('/mcp', json={
            "jsonrpc": "2.0",
            "method": "unknown_method",
            "id": 7
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert "error" in data
        assert data["error"]["code"] == -32601


def test_invalid_json(mcp_server):
    """Test request with invalid JSON."""
    with mcp_server.app.test_client() as client:
        response = client.post(
            '/mcp',
            data="not valid json",
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert "error" in data
        assert data["error"]["code"] == -32700


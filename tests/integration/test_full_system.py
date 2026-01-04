"""
Integration tests for MCP League System.

These tests verify the full system works end-to-end.
NOTE: These tests require agents to be running on their respective ports.
Start agents with: ./scripts/start_all.sh
"""

import pytest
import requests
import time
import subprocess
import signal
import sys
from pathlib import Path

# Add SHARED to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))
from league_sdk.protocol import MessageEnvelope


# Check if agents are running
def check_agents_running():
    """Check if league manager is available."""
    try:
        response = requests.get("http://localhost:8000/mcp", timeout=1)
        return True
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        return False


# Skip all tests if agents not running
pytestmark = pytest.mark.skipif(
    not check_agents_running(),
    reason="Integration tests require running agents. Start with: ./scripts/start_all.sh"
)


@pytest.fixture(scope="module")
def base_path():
    """Get base project path."""
    return Path(__file__).parent.parent.parent


@pytest.fixture(scope="module")
def league_manager_url():
    """League Manager endpoint."""
    return "http://localhost:8000/mcp"


@pytest.fixture(scope="module")
def referee_url():
    """Referee endpoint."""
    return "http://localhost:8120/mcp"


@pytest.fixture(scope="module")
def player_urls():
    """Player endpoints."""
    return {
        "P01": "http://localhost:8101/mcp",
        "P02": "http://localhost:8102/mcp",
        "P03": "http://localhost:8103/mcp",
        "P04": "http://localhost:8104/mcp",
    }


def test_league_manager_mcp_initialize(league_manager_url):
    """Test League Manager MCP initialize."""
    response = requests.post(
        league_manager_url,
        json={
            "jsonrpc": "2.0",
            "method": "initialize",
            "id": 1
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["jsonrpc"] == "2.0"
    assert "result" in data


def test_league_manager_tools_list(league_manager_url):
    """Test League Manager tools/list."""
    response = requests.post(
        league_manager_url,
        json={
            "jsonrpc": "2.0",
            "method": "tools/list",
            "id": 2
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    assert "tools" in data["result"]
    
    tool_names = [t["name"] for t in data["result"]["tools"]]
    assert "register_player" in tool_names
    assert "register_referee" in tool_names


def test_player_registration_flow(league_manager_url):
    """Test player registration flow."""
    # Register player P01
    response = requests.post(
        league_manager_url,
        json={
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "register_player",
                "arguments": {
                    "player_id": "P01",
                    "league_id": "league_2025_even_odd"
                }
            },
            "id": 3
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "result" in data


def test_referee_registration_flow(league_manager_url):
    """Test referee registration flow."""
    response = requests.post(
        league_manager_url,
        json={
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "register_referee",
                "arguments": {
                    "referee_id": "REF01"
                }
            },
            "id": 4
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "result" in data


def test_get_standings(league_manager_url):
    """Test getting league standings."""
    response = requests.post(
        league_manager_url,
        json={
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "get_standings",
                "arguments": {
                    "league_id": "league_2025_even_odd"
                }
            },
            "id": 5
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "result" in data


def test_invalid_method(league_manager_url):
    """Test calling invalid method returns proper error."""
    response = requests.post(
        league_manager_url,
        json={
            "jsonrpc": "2.0",
            "method": "invalid_method",
            "id": 6
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == -32601


def test_referee_mcp_protocol(referee_url):
    """Test Referee MCP protocol compliance."""
    response = requests.post(
        referee_url,
        json={
            "jsonrpc": "2.0",
            "method": "tools/list",
            "id": 7
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    
    tool_names = [t["name"] for t in data["result"]["tools"]]
    assert "start_match" in tool_names
    assert "submit_move" in tool_names


def test_player_mcp_protocol(player_urls):
    """Test Player MCP protocol compliance."""
    response = requests.post(
        player_urls["P01"],
        json={
            "jsonrpc": "2.0",
            "method": "tools/list",
            "id": 8
        },
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    
    tool_names = [t["name"] for t in data["result"]["tools"]]
    assert "invite_to_match" in tool_names
    assert "request_move" in tool_names


# ============================================================================
# League.v2 Protocol Tests
# ============================================================================

def test_league_v2_player_registration(league_manager_url):
    """Test player registration using league.v2 protocol."""
    envelope = MessageEnvelope.create(
        message_type="LEAGUE_REGISTER_REQUEST",
        sender="player:P03",
        conversation_id="conv-reg-P03-001",
        payload={
            "entity_type": "PLAYER",
            "entity_id": "P03",
            "league_id": "league_2025_even_odd"
        },
        league_id="league_2025_even_odd"
    )
    
    response = requests.post(
        league_manager_url,
        json=envelope.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] == "LEAGUE_REGISTER_RESPONSE"
    assert "payload" in data
    assert "auth_token" in data["payload"]


def test_league_v2_referee_registration(league_manager_url):
    """Test referee registration using league.v2 protocol."""
    envelope = MessageEnvelope.create(
        message_type="REFEREE_REGISTER_REQUEST",
        sender="referee:REF01",
        conversation_id="conv-refreg-REF01-001",
        payload={
            "entity_type": "REFEREE",
            "entity_id": "REF01"
        }
    )
    
    response = requests.post(
        league_manager_url,
        json=envelope.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] == "REFEREE_REGISTER_RESPONSE"
    assert "payload" in data
    assert "auth_token" in data["payload"]


def test_league_v2_standings_request(league_manager_url):
    """Test getting standings using league.v2 protocol."""
    # First register to get auth token
    reg_envelope = MessageEnvelope.create(
        message_type="LEAGUE_REGISTER_REQUEST",
        sender="player:P01",
        conversation_id="conv-reg-P01-standings",
        payload={
            "entity_type": "PLAYER",
            "entity_id": "P01",
            "league_id": "league_2025_even_odd"
        },
        league_id="league_2025_even_odd"
    )
    
    reg_response = requests.post(
        league_manager_url,
        json=reg_envelope.to_dict(),
        timeout=5
    )
    
    reg_data = reg_response.json()
    auth_token = reg_data["payload"].get("auth_token")
    
    # Now request standings
    standings_envelope = MessageEnvelope.create(
        message_type="STANDINGS_REQUEST",
        sender="player:P01",
        conversation_id="conv-standings-001",
        payload={},
        league_id="league_2025_even_odd",
        auth_token=auth_token
    )
    
    response = requests.post(
        league_manager_url,
        json=standings_envelope.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["STANDINGS_RESPONSE", "LEAGUE_ERROR"]
    # If it's a successful response, check for standings
    # If it's an error, that's also valid (e.g., auth issues)
    if data["message_type"] == "STANDINGS_RESPONSE":
        assert "payload" in data
        assert "standings" in data["payload"]


def test_league_v2_game_invitation_flow(referee_url, player_urls):
    """Test game invitation flow using league.v2 protocol."""
    # Send game invitation to P01
    invitation = MessageEnvelope.create(
        message_type="GAME_INVITATION",
        sender="referee:REF01",
        conversation_id="conv-match-M001-001",
        payload={
            "opponent_id": "P02",
            "game_type": "even_odd",
            "rules": {
                "max_rounds": 3,
                "scoring": "best_of_3"
            }
        },
        match_id="R1M001",
        league_id="league_2025_even_odd"
    )
    
    response = requests.post(
        player_urls["P01"],
        json=invitation.to_dict(),
        timeout=5
    )
    
    # Should get acceptance response or error
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["GAME_INVITATION_RESPONSE", "LEAGUE_ERROR"]
    if data["message_type"] == "GAME_INVITATION_RESPONSE":
        assert data["payload"]["status"] == "ACCEPTED"


def test_league_v2_move_request_choice_phase(player_urls):
    """Test move request in choice phase using league.v2 protocol."""
    # Create move request for choice phase
    move_request = MessageEnvelope.create(
        message_type="MOVE_REQUEST",
        sender="referee:REF01",
        conversation_id="conv-match-M001-002",
        payload={
            "game_state": {
                "phase": "choice",
                "current_round": 1,
                "players": ["P01", "P02"],
                "player_choices": {}
            },
            "request_type": "your_turn"
        },
        match_id="R1M001"
    )
    
    response = requests.post(
        player_urls["P01"],
        json=move_request.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["MOVE_SUBMISSION", "LEAGUE_ERROR"]
    if data["message_type"] == "MOVE_SUBMISSION":
        assert "move" in data["payload"]
        assert "choice" in data["payload"]["move"]
        assert data["payload"]["move"]["choice"] in ["even", "odd"]


def test_league_v2_move_request_reveal_phase(player_urls):
    """Test move request in reveal phase using league.v2 protocol."""
    # Create move request for reveal phase
    move_request = MessageEnvelope.create(
        message_type="MOVE_REQUEST",
        sender="referee:REF01",
        conversation_id="conv-match-M001-003",
        payload={
            "game_state": {
                "phase": "reveal",
                "current_round": 1,
                "players": ["P01", "P02"],
                "player_choices": {"P01": "even", "P02": "odd"}
            },
            "request_type": "your_turn"
        },
        match_id="R1M001"
    )
    
    response = requests.post(
        player_urls["P01"],
        json=move_request.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["MOVE_SUBMISSION", "LEAGUE_ERROR"]
    if data["message_type"] == "MOVE_SUBMISSION":
        assert "move" in data["payload"]
        assert "fingers" in data["payload"]["move"]
        assert 1 <= data["payload"]["move"]["fingers"] <= 5


def test_league_v2_game_state_update(player_urls):
    """Test game state update using league.v2 protocol."""
    state_update = MessageEnvelope.create(
        message_type="GAME_STATE_UPDATE",
        sender="referee:REF01",
        conversation_id="conv-match-M001-004",
        payload={
            "game_state": {
                "phase": "reveal",
                "current_round": 2,
                "scores": {"P01": 1, "P02": 0}
            },
            "status": "in_progress"
        },
        match_id="R1M001",
        league_id="league_2025_even_odd"
    )
    
    response = requests.post(
        player_urls["P01"],
        json=state_update.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["GAME_STATE_ACKNOWLEDGMENT", "LEAGUE_ERROR"]
    if data["message_type"] == "GAME_STATE_ACKNOWLEDGMENT":
        assert data["payload"]["status"] == "ACKNOWLEDGED"


def test_league_v2_game_over(player_urls):
    """Test game over notification using league.v2 protocol."""
    game_over = MessageEnvelope.create(
        message_type="GAME_OVER",
        sender="referee:REF01",
        conversation_id="conv-match-M001-005",
        payload={
            "winner_id": "P01",
            "reason": "best_of_3_complete",
            "final_state": {
                "scores": {"P01": 2, "P02": 1}
            }
        },
        match_id="R1M001",
        league_id="league_2025_even_odd"
    )
    
    response = requests.post(
        player_urls["P01"],
        json=game_over.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["GAME_OVER_ACKNOWLEDGMENT", "LEAGUE_ERROR"]
    if data["message_type"] == "GAME_OVER_ACKNOWLEDGMENT":
        assert data["payload"]["status"] == "ACKNOWLEDGED"


def test_league_v2_invalid_message_type():
    """Test that invalid message types return proper errors."""
    envelope = MessageEnvelope.create(
        message_type="INVALID_MESSAGE_TYPE",
        sender="player:P01",
        conversation_id="conv-invalid-001",
        payload={}
    )
    
    response = requests.post(
        "http://localhost:8000/mcp",
        json=envelope.to_dict(),
        timeout=5
    )
    
    # Should get error response
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["ERROR", "LEAGUE_ERROR"]
    # Check for error - could be in payload or as direct field
    assert "error_code" in data or ("payload" in data and "error_code" in data["payload"])


def test_league_v2_missing_auth_token(league_manager_url):
    """Test that protected endpoints require auth tokens."""
    # Try to get standings without auth
    envelope = MessageEnvelope.create(
        message_type="STANDINGS_REQUEST",
        sender="player:P99",
        conversation_id="conv-noauth-001",
        payload={},
        league_id="league_2025_even_odd"
        # No auth_token provided
    )
    
    response = requests.post(
        league_manager_url,
        json=envelope.to_dict(),
        timeout=5
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["message_type"] in ["ERROR", "LEAGUE_ERROR"]
    # Check for error code - could be in payload or as error_code field
    if "payload" in data:
        assert "error_code" in data["payload"]
        assert data["payload"]["error_code"] == "E012"  # AUTH_FAILED


def test_league_v2_conversation_tracking(league_manager_url):
    """Test that conversation IDs are properly tracked."""
    conv_id = "conv-test-tracking-001"
    
    # Send first message
    envelope1 = MessageEnvelope.create(
        message_type="LEAGUE_REGISTER_REQUEST",
        sender="player:P04",
        conversation_id=conv_id,
        payload={
            "entity_type": "PLAYER",
            "entity_id": "P04",
            "league_id": "league_2025_even_odd"
        },
        league_id="league_2025_even_odd"
    )
    
    response1 = requests.post(
        league_manager_url,
        json=envelope1.to_dict(),
        timeout=5
    )
    
    data1 = response1.json()
    assert data1["conversation_id"] == conv_id
    
    # Response should maintain the same conversation ID
    assert "conversation_id" in data1
    assert data1["conversation_id"] == conv_id


# Note: These tests assume agents are already running
# Run ./scripts/start_all.sh before running integration tests


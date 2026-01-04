"""
Tests for League Manager handlers.
"""

import pytest
from unittest.mock import Mock
from agents.league_manager.handlers import (
    register_player_handler,
    register_referee_handler,
    get_standings_handler,
)


@pytest.fixture
def mock_state():
    """Create mock state for testing."""
    mock_config_loader = Mock()
    mock_player_config = Mock()
    mock_player_config.display_name = "Test Player"
    mock_config_loader.get_player_config.return_value = mock_player_config
    
    mock_referee_config = Mock()
    mock_referee_config.display_name = "Test Referee"
    mock_config_loader.get_referee_config.return_value = mock_referee_config
    
    mock_standings_repo = Mock()
    mock_standings_repo.get_standings.return_value = {
        "league_id": "test_league",
        "standings": []
    }
    
    mock_logger = Mock()
    
    return {
        "registered_players": [],
        "registered_referees": [],
        "matches": [],
        "league_id": "test_league",
        "config_loader": mock_config_loader,
        "standings_repo": mock_standings_repo,
        "logger": mock_logger,
    }


def test_register_player_success(mock_state):
    """Test successful player registration."""
    result = register_player_handler(mock_state, "P01", "test_league")
    
    assert result["success"] is True
    assert "P01" in mock_state["registered_players"]
    assert result["player_id"] == "P01"


def test_register_player_not_in_config(mock_state):
    """Test registering player not in configuration."""
    mock_state["config_loader"].get_player_config.return_value = None
    
    result = register_player_handler(mock_state, "P99", "test_league")
    
    assert result["success"] is False
    assert "not found" in result["error"]


def test_register_player_already_registered(mock_state):
    """Test registering already registered player."""
    mock_state["registered_players"].append("P01")
    
    result = register_player_handler(mock_state, "P01", "test_league")
    
    assert result["success"] is True
    assert "already registered" in result["message"]


def test_register_referee_success(mock_state):
    """Test successful referee registration."""
    result = register_referee_handler(mock_state, "REF01")
    
    assert result["success"] is True
    assert "REF01" in mock_state["registered_referees"]


def test_register_referee_not_in_config(mock_state):
    """Test registering referee not in configuration."""
    mock_state["config_loader"].get_referee_config.return_value = None
    
    result = register_referee_handler(mock_state, "REF99")
    
    assert result["success"] is False
    assert "not found" in result["error"]


def test_get_standings(mock_state):
    """Test getting standings."""
    result = get_standings_handler(mock_state, "test_league")
    
    assert "league_id" in result
    assert result["league_id"] == "test_league"


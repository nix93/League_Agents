"""
Tests for config_loader.py
"""

import pytest
import json
import tempfile
from pathlib import Path
from league_sdk.config_loader import ConfigLoader
from league_sdk.config_models import SystemConfig, LeagueConfig


@pytest.fixture
def temp_config_dir():
    """Create a temporary config directory with test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_dir = Path(tmpdir)
        
        # Create system.json
        system_data = {
            "schema_version": "1.0.0",
            "system_id": "test_system",
            "protocol_version": "league.v2",
            "default_league_id": "test_league",
            "last_updated": "2025-12-30T00:00:00Z",
            "network": {
                "base_host": "localhost",
                "default_league_manager_port": 8000,
                "default_referee_port_range": [8120, 8129],
                "default_player_port_range": [8101, 8110]
            },
            "security": {
                "enable_auth_tokens": False,
                "token_length": 32,
                "token_ttl_hours": 24
            },
            "timeouts": {
                "register_referee_timeout_sec": 10,
                "register_player_timeout_sec": 10,
                "game_join_ack_timeout_sec": 5,
                "move_timeout_sec": 30,
                "generic_response_timeout_sec": 10
            },
            "retry_policy": {
                "max_retries": 3,
                "backoff_strategy": "exponential",
                "retry_delay_sec": 2.0
            }
        }
        (config_dir / "system.json").write_text(json.dumps(system_data))
        
        # Create agents config
        agents_dir = config_dir / "agents"
        agents_dir.mkdir()
        agents_data = {
            "schema_version": "1.0.0",
            "last_updated": "2025-12-30T00:00:00Z",
            "league_manager": {
                "manager_id": "LM01",
                "display_name": "Test League Manager",
                "endpoint": "http://localhost:8000/mcp",
                "version": "1.0.0",
                "managed_leagues": ["test_league"],
                "active": True
            },
            "referees": [
                {
                    "referee_id": "REF01",
                    "display_name": "Test Referee",
                    "endpoint": "http://localhost:8120/mcp",
                    "version": "1.0.0",
                    "game_types": ["even_odd"],
                    "max_concurrent_matches": 1,
                    "active": True
                }
            ],
            "players": [
                {
                    "player_id": "P01",
                    "display_name": "Test Player",
                    "version": "1.0.0",
                    "preferred_leagues": ["test_league"],
                    "game_types": ["even_odd"],
                    "default_endpoint": "http://localhost:8101/mcp",
                    "active": True
                }
            ]
        }
        (agents_dir / "agents_config.json").write_text(json.dumps(agents_data))
        
        # Create league config
        leagues_dir = config_dir / "leagues"
        leagues_dir.mkdir()
        league_data = {
            "schema_version": "1.0.0",
            "league_id": "test_league",
            "display_name": "Test League",
            "game_type": "even_odd",
            "status": "registration",
            "last_updated": "2025-12-30T00:00:00Z",
            "scoring": {
                "win_points": 3,
                "draw_points": 1,
                "loss_points": 0,
                "technical_loss_points": -1,
                "tiebreakers": []
            }
        }
        (leagues_dir / "test_league.json").write_text(json.dumps(league_data))
        
        # Create games registry
        games_dir = config_dir / "games"
        games_dir.mkdir()
        games_data = {
            "games": [
                {
                    "game_type": "even_odd",
                    "display_name": "Even or Odd",
                    "min_players": 2,
                    "max_players": 2,
                    "description": "Test game"
                }
            ]
        }
        (games_dir / "games_registry.json").write_text(json.dumps(games_data))
        
        yield config_dir


def test_load_system(temp_config_dir):
    """Test loading system configuration."""
    loader = ConfigLoader(temp_config_dir)
    config = loader.load_system()
    
    assert isinstance(config, SystemConfig)
    assert config.system_id == "test_system"
    assert config.network.base_host == "localhost"


def test_load_system_caching(temp_config_dir):
    """Test that system config is cached."""
    loader = ConfigLoader(temp_config_dir)
    config1 = loader.load_system()
    config2 = loader.load_system()
    
    assert config1 is config2  # Same object (cached)


def test_load_agents(temp_config_dir):
    """Test loading agents configuration."""
    loader = ConfigLoader(temp_config_dir)
    agents = loader.load_agents()
    
    assert len(agents.referees) == 1
    assert len(agents.players) == 1
    assert agents.referees[0].referee_id == "REF01"
    assert agents.players[0].player_id == "P01"


def test_load_league(temp_config_dir):
    """Test loading league configuration."""
    loader = ConfigLoader(temp_config_dir)
    league = loader.load_league("test_league")
    
    assert isinstance(league, LeagueConfig)
    assert league.league_id == "test_league"
    assert league.scoring.win_points == 3


def test_load_league_caching(temp_config_dir):
    """Test that league configs are cached."""
    loader = ConfigLoader(temp_config_dir)
    league1 = loader.load_league("test_league")
    league2 = loader.load_league("test_league")
    
    assert league1 is league2


def test_get_referee_config(temp_config_dir):
    """Test getting specific referee config."""
    loader = ConfigLoader(temp_config_dir)
    referee = loader.get_referee_config("REF01")
    
    assert referee is not None
    assert referee.referee_id == "REF01"


def test_get_nonexistent_referee(temp_config_dir):
    """Test getting non-existent referee returns None."""
    loader = ConfigLoader(temp_config_dir)
    referee = loader.get_referee_config("NONEXISTENT")
    
    assert referee is None


def test_get_player_config(temp_config_dir):
    """Test getting specific player config."""
    loader = ConfigLoader(temp_config_dir)
    player = loader.get_player_config("P01")
    
    assert player is not None
    assert player.player_id == "P01"


def test_clear_cache(temp_config_dir):
    """Test clearing the cache."""
    loader = ConfigLoader(temp_config_dir)
    config1 = loader.load_system()
    loader.clear_cache()
    config2 = loader.load_system()
    
    assert config1 is not config2  # Different objects after cache clear


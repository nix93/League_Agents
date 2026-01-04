"""
Tests for config_models.py
"""

import pytest
from league_sdk.config_models import (
    NetworkConfig,
    SecurityConfig,
    TimeoutsConfig,
    RetryPolicyConfig,
    SystemConfig,
    RefereeConfig,
    PlayerConfig,
    ScoringConfig,
    LeagueConfig,
)


def test_network_config_creation():
    """Test NetworkConfig dataclass creation."""
    config = NetworkConfig(
        base_host="localhost",
        default_league_manager_port=8000,
        default_referee_port_range=[8120, 8129],
        default_player_port_range=[8101, 8110]
    )
    
    assert config.base_host == "localhost"
    assert config.default_league_manager_port == 8000
    assert config.default_referee_port_range == [8120, 8129]


def test_security_config_creation():
    """Test SecurityConfig dataclass creation."""
    config = SecurityConfig(
        enable_auth_tokens=False,
        token_length=32,
        token_ttl_hours=24
    )
    
    assert config.enable_auth_tokens is False
    assert config.token_length == 32


def test_system_config_nested():
    """Test SystemConfig with nested objects."""
    network = NetworkConfig(
        base_host="localhost",
        default_league_manager_port=8000,
        default_referee_port_range=[8120, 8129],
        default_player_port_range=[8101, 8110]
    )
    security = SecurityConfig(
        enable_auth_tokens=False,
        token_length=32,
        token_ttl_hours=24
    )
    timeouts = TimeoutsConfig(
        register_referee_timeout_sec=10,
        register_player_timeout_sec=10,
        game_join_ack_timeout_sec=5,
        move_timeout_sec=30,
        generic_response_timeout_sec=10
    )
    retry_policy = RetryPolicyConfig(
        max_retries=3,
        backoff_strategy="exponential",
        retry_delay_sec=2.0
    )
    
    system = SystemConfig(
        schema_version="1.0.0",
        system_id="test_system",
        protocol_version="league.v2",
        default_league_id="test_league",
        network=network,
        security=security,
        timeouts=timeouts,
        retry_policy=retry_policy
    )
    
    assert system.system_id == "test_system"
    assert system.network.base_host == "localhost"
    assert system.security.enable_auth_tokens is False
    assert system.retry_policy.max_retries == 3


def test_referee_config_defaults():
    """Test RefereeConfig default values."""
    config = RefereeConfig(
        referee_id="REF01",
        display_name="Test Referee",
        endpoint="http://localhost:8120/mcp",
        version="1.0.0",
        game_types=["even_odd"],
        max_concurrent_matches=1
    )
    
    assert config.active is True  # Default value


def test_player_config():
    """Test PlayerConfig creation."""
    config = PlayerConfig(
        player_id="P01",
        display_name="Test Player",
        version="1.0.0",
        preferred_leagues=["league_1"],
        game_types=["even_odd"],
        default_endpoint="http://localhost:8101/mcp",
        active=False
    )
    
    assert config.player_id == "P01"
    assert config.active is False


def test_scoring_config():
    """Test ScoringConfig creation."""
    config = ScoringConfig(
        win_points=3,
        draw_points=1,
        loss_points=0,
        technical_loss_points=-1,
        tiebreakers=["head_to_head", "total_wins"]
    )
    
    assert config.win_points == 3
    assert len(config.tiebreakers) == 2


def test_league_config():
    """Test LeagueConfig creation."""
    scoring = ScoringConfig(
        win_points=3,
        draw_points=1,
        loss_points=0,
        technical_loss_points=-1,
        tiebreakers=[]
    )
    
    league = LeagueConfig(
        schema_version="1.0",
        league_id="test_league",
        display_name="Test League",
        game_type="even_odd",
        status="registration",
        scoring=scoring
    )
    
    assert league.league_id == "test_league"
    assert league.scoring.win_points == 3


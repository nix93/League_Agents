"""
Configuration data models using dataclasses.

Based on PDF Section 10.3, these models provide type-safe representations
of all configuration files in the system.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class NetworkConfig:
    """Network configuration for agent communication."""
    base_host: str
    default_league_manager_port: int
    default_referee_port_range: List[int]
    default_player_port_range: List[int]


@dataclass
class SecurityConfig:
    """Security and authentication settings."""
    enable_auth_tokens: bool
    token_length: int
    token_ttl_hours: int


@dataclass
class TimeoutsConfig:
    """Timeout settings for various operations (in seconds)."""
    register_referee_timeout_sec: int
    register_player_timeout_sec: int
    game_join_ack_timeout_sec: int
    move_timeout_sec: int
    generic_response_timeout_sec: int


@dataclass
class RetryPolicyConfig:
    """Retry policy configuration per genetic code.pdf spec."""
    max_retries: int
    backoff_strategy: str  # "exponential" or "linear"
    retry_delay_sec: float = 2.0


@dataclass
class SystemConfig:
    """Global system configuration."""
    schema_version: str
    system_id: str
    protocol_version: str
    default_league_id: str
    network: NetworkConfig
    security: SecurityConfig
    timeouts: TimeoutsConfig
    retry_policy: RetryPolicyConfig
    last_updated: Optional[str] = None


@dataclass
class RefereeConfig:
    """Configuration for a referee agent."""
    referee_id: str
    display_name: str
    endpoint: str
    version: str
    game_types: List[str]
    max_concurrent_matches: int
    active: bool = True
    protocol_version: str = "league.v2"  # League protocol version supported


@dataclass
class PlayerConfig:
    """Configuration for a player agent."""
    player_id: str
    display_name: str
    version: str
    preferred_leagues: List[str]
    game_types: List[str]
    default_endpoint: str
    active: bool = True
    protocol_version: str = "league.v2"  # League protocol version supported
    strategy: str = "random"  # Strategy to use (random, smart, aggressive, defensive)


@dataclass
class ScoringConfig:
    """Scoring rules for a league."""
    win_points: int
    draw_points: int
    loss_points: int
    technical_loss_points: int
    tiebreakers: List[str]


@dataclass
class LeagueConfig:
    """Configuration for a specific league."""
    schema_version: str
    league_id: str
    display_name: str
    game_type: str
    status: str
    scoring: ScoringConfig
    last_updated: Optional[str] = None


@dataclass
class GameConfig:
    """Configuration for a game type."""
    game_type: str
    display_name: str
    min_players: int
    max_players: int
    description: str


@dataclass
class LeagueManagerConfig:
    """Configuration for the league manager agent."""
    manager_id: str
    display_name: str
    endpoint: str
    version: str
    managed_leagues: List[str]
    active: bool = True


@dataclass
class AgentsConfig:
    """Container for all agents configurations."""
    referees: List[RefereeConfig] = field(default_factory=list)
    players: List[PlayerConfig] = field(default_factory=list)
    league_manager: Optional[LeagueManagerConfig] = None
    schema_version: Optional[str] = None
    last_updated: Optional[str] = None


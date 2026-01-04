"""
League SDK - Core library for MCP-based league management system.

This package provides:
- Configuration models and loading
- Data persistence repositories
- Structured logging
- MCP server base implementation
- Abstract game interface
"""

__version__ = "1.0.0"

from .config_models import (
    NetworkConfig,
    SecurityConfig,
    TimeoutsConfig,
    SystemConfig,
    RefereeConfig,
    PlayerConfig,
    ScoringConfig,
    LeagueConfig,
)
from .config_loader import ConfigLoader
from .repositories import StandingsRepository, MatchRepository, PlayerHistoryRepository
from .logger import StructuredLogger
from .mcp_server import MCPServer
from .game_interface import GameInterface

__all__ = [
    "NetworkConfig",
    "SecurityConfig",
    "TimeoutsConfig",
    "SystemConfig",
    "RefereeConfig",
    "PlayerConfig",
    "ScoringConfig",
    "LeagueConfig",
    "ConfigLoader",
    "StandingsRepository",
    "MatchRepository",
    "PlayerHistoryRepository",
    "StructuredLogger",
    "MCPServer",
    "GameInterface",
]


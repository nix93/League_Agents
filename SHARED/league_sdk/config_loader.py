"""
Configuration loader with lazy loading and caching.

Based on PDF Section 10.4, this module implements the repository pattern
for loading configuration files with lazy evaluation and in-memory caching.
"""

from pathlib import Path
import json
from typing import Dict, Optional, List
from .config_models import (
    SystemConfig,
    NetworkConfig,
    SecurityConfig,
    TimeoutsConfig,
    RetryPolicyConfig,
    LeagueConfig,
    ScoringConfig,
    RefereeConfig,
    PlayerConfig,
    LeagueManagerConfig,
    AgentsConfig,
    GameConfig,
)


class ConfigLoader:
    """
    Lazy configuration loader with caching.
    
    Configuration files are loaded only when requested and cached
    in memory for subsequent access.
    """
    
    def __init__(self, root: Path):
        """
        Initialize the configuration loader.
        
        Args:
            root: Root directory containing config files
        """
        self.root = Path(root)
        self._system: Optional[SystemConfig] = None
        self._agents: Optional[AgentsConfig] = None
        self._leagues: Dict[str, LeagueConfig] = {}
        self._games: Optional[List[GameConfig]] = None
    
    def load_system(self) -> SystemConfig:
        """
        Load global system configuration (cached).
        
        Returns:
            SystemConfig object
            
        Raises:
            FileNotFoundError: If system.json doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        if self._system:
            return self._system
        
        path = self.root / "system.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        
        # Parse nested configurations
        network = NetworkConfig(**data["network"])
        security = SecurityConfig(**data["security"])
        timeouts = TimeoutsConfig(**data["timeouts"])
        retry_policy = RetryPolicyConfig(**data["retry_policy"])
        
        self._system = SystemConfig(
            schema_version=data["schema_version"],
            system_id=data["system_id"],
            protocol_version=data["protocol_version"],
            default_league_id=data["default_league_id"],
            network=network,
            security=security,
            timeouts=timeouts,
            retry_policy=retry_policy,
            last_updated=data.get("last_updated"),
        )
        
        return self._system
    
    def load_agents(self) -> AgentsConfig:
        """
        Load all referees and players configurations (cached).
        
        Returns:
            AgentsConfig object containing all agents
            
        Raises:
            FileNotFoundError: If agents_config.json doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        if self._agents:
            return self._agents
        
        path = self.root / "agents" / "agents_config.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        
        # Parse league manager if present
        league_manager = None
        if "league_manager" in data:
            league_manager = LeagueManagerConfig(**data["league_manager"])
        
        referees = [RefereeConfig(**ref) for ref in data.get("referees", [])]
        players = [PlayerConfig(**player) for player in data.get("players", [])]
        
        self._agents = AgentsConfig(
            referees=referees,
            players=players,
            league_manager=league_manager,
            schema_version=data.get("schema_version"),
            last_updated=data.get("last_updated"),
        )
        
        return self._agents
    
    def load_league(self, league_id: str) -> LeagueConfig:
        """
        Load specific league configuration (cached).
        
        Args:
            league_id: Unique league identifier
            
        Returns:
            LeagueConfig object
            
        Raises:
            FileNotFoundError: If league config doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        if league_id in self._leagues:
            return self._leagues[league_id]
        
        path = self.root / "leagues" / f"{league_id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        
        scoring = ScoringConfig(**data["scoring"])
        
        league = LeagueConfig(
            schema_version=data["schema_version"],
            league_id=data["league_id"],
            display_name=data["display_name"],
            game_type=data["game_type"],
            status=data["status"],
            scoring=scoring,
            last_updated=data.get("last_updated"),
        )
        
        self._leagues[league_id] = league
        
        return league
    
    def load_games(self) -> List[GameConfig]:
        """
        Load games registry (cached).
        
        Returns:
            List of GameConfig objects
            
        Raises:
            FileNotFoundError: If games_registry.json doesn't exist
            json.JSONDecodeError: If JSON is invalid
        """
        if self._games:
            return self._games
        
        path = self.root / "games" / "games_registry.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        
        self._games = [GameConfig(**game) for game in data.get("games", [])]
        
        return self._games
    
    def get_referee_config(self, referee_id: str) -> Optional[RefereeConfig]:
        """
        Get configuration for a specific referee.
        
        Args:
            referee_id: Referee identifier
            
        Returns:
            RefereeConfig or None if not found
        """
        agents = self.load_agents()
        for referee in agents.referees:
            if referee.referee_id == referee_id:
                return referee
        return None
    
    def get_player_config(self, player_id: str) -> Optional[PlayerConfig]:
        """
        Get configuration for a specific player.
        
        Args:
            player_id: Player identifier
            
        Returns:
            PlayerConfig or None if not found
        """
        agents = self.load_agents()
        for player in agents.players:
            if player.player_id == player_id:
                return player
        return None
    
    def clear_cache(self):
        """Clear all cached configurations."""
        self._system = None
        self._agents = None
        self._leagues.clear()
        self._games = None


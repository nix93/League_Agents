"""
Data repositories for persistent storage.

Based on PDF Section 10.5, these repositories implement the repository pattern
for accessing and persisting league data, match results, and player history.
"""

from pathlib import Path
import json
from typing import Dict, Optional, List, Any
from datetime import datetime


class StandingsRepository:
    """Repository for league standings data."""
    
    def __init__(self, data_root: Path):
        """
        Initialize the standings repository.
        
        Args:
            data_root: Root directory for data storage
        """
        self.data_root = Path(data_root)
    
    def get_standings(self, league_id: str) -> Dict[str, Any]:
        """
        Read standings.json for a league.
        
        Args:
            league_id: League identifier
            
        Returns:
            Standings data dictionary
            
        Raises:
            FileNotFoundError: If standings file doesn't exist
        """
        path = self.data_root / "leagues" / league_id / "standings.json"
        if not path.exists():
            # Return empty standings if file doesn't exist yet
            return {
                "league_id": league_id,
                "last_updated": datetime.utcnow().isoformat(),
                "standings": []
            }
        return json.loads(path.read_text(encoding="utf-8"))
    
    def update_standings(self, league_id: str, standings: Dict[str, Any]):
        """
        Write updated standings.
        
        Args:
            league_id: League identifier
            standings: Complete standings data
        """
        path = self.data_root / "leagues" / league_id / "standings.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        
        standings["last_updated"] = datetime.utcnow().isoformat()
        path.write_text(json.dumps(standings, indent=2), encoding="utf-8")
    
    def add_player_to_standings(self, league_id: str, player_id: str, display_name: str):
        """
        Add a new player to the standings.
        
        Args:
            league_id: League identifier
            player_id: Player identifier
            display_name: Player display name
        """
        standings = self.get_standings(league_id)
        
        # Check if player already exists
        for entry in standings.get("standings", []):
            if entry["player_id"] == player_id:
                return
        
        # Add new player with zero stats
        if "standings" not in standings:
            standings["standings"] = []
        
        standings["standings"].append({
            "player_id": player_id,
            "display_name": display_name,
            "matches_played": 0,
            "wins": 0,
            "draws": 0,
            "losses": 0,
            "points": 0
        })
        
        self.update_standings(league_id, standings)


class RoundsRepository:
    """Repository for league rounds data."""
    
    def __init__(self, data_root: Path):
        """
        Initialize the rounds repository.
        
        Args:
            data_root: Root directory for data storage
        """
        self.data_root = Path(data_root)
    
    def get_rounds(self, league_id: str) -> Dict[str, Any]:
        """
        Read rounds.json for a league.
        
        Args:
            league_id: League identifier
            
        Returns:
            Rounds data dictionary
        """
        path = self.data_root / "leagues" / league_id / "rounds.json"
        if not path.exists():
            return {
                "league_id": league_id,
                "rounds": []
            }
        return json.loads(path.read_text(encoding="utf-8"))
    
    def update_rounds(self, league_id: str, rounds: Dict[str, Any]):
        """
        Write updated rounds data.
        
        Args:
            league_id: League identifier
            rounds: Complete rounds data
        """
        path = self.data_root / "leagues" / league_id / "rounds.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rounds, indent=2), encoding="utf-8")


class MatchRepository:
    """Repository for match data."""
    
    def __init__(self, data_root: Path):
        """
        Initialize the match repository.
        
        Args:
            data_root: Root directory for data storage
        """
        self.data_root = Path(data_root)
    
    def save_match(self, league_id: str, match_id: str, match_data: Dict[str, Any]):
        """
        Save match to data/matches/{league_id}/{match_id}.json.
        
        Args:
            league_id: League identifier
            match_id: Match identifier
            match_data: Complete match data
        """
        path = self.data_root / "matches" / league_id / f"{match_id}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        
        match_data["last_updated"] = datetime.utcnow().isoformat()
        path.write_text(json.dumps(match_data, indent=2), encoding="utf-8")
    
    def get_match(self, league_id: str, match_id: str) -> Optional[Dict[str, Any]]:
        """
        Load match data.
        
        Args:
            league_id: League identifier
            match_id: Match identifier
            
        Returns:
            Match data dictionary or None if not found
        """
        path = self.data_root / "matches" / league_id / f"{match_id}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))
    
    def list_matches(self, league_id: str) -> List[str]:
        """
        List all match IDs for a league.
        
        Args:
            league_id: League identifier
            
        Returns:
            List of match IDs
        """
        path = self.data_root / "matches" / league_id
        if not path.exists():
            return []
        return [f.stem for f in path.glob("*.json")]


class PlayerHistoryRepository:
    """Repository for player match history."""
    
    def __init__(self, data_root: Path):
        """
        Initialize the player history repository.
        
        Args:
            data_root: Root directory for data storage
        """
        self.data_root = Path(data_root)
    
    def get_history(self, player_id: str) -> Dict[str, Any]:
        """
        Get player's match history.
        
        Args:
            player_id: Player identifier
            
        Returns:
            History data dictionary
        """
        path = self.data_root / "players" / player_id / "history.json"
        if not path.exists():
            return {
                "player_id": player_id,
                "matches": []
            }
        return json.loads(path.read_text(encoding="utf-8"))
    
    def append_match(self, player_id: str, match_result: Dict[str, Any]):
        """
        Append to player's history.json.
        
        Args:
            player_id: Player identifier
            match_result: Match result data to append
        """
        history = self.get_history(player_id)
        
        if "matches" not in history:
            history["matches"] = []
        
        history["matches"].append({
            **match_result,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        path = self.data_root / "players" / player_id / "history.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(history, indent=2), encoding="utf-8")


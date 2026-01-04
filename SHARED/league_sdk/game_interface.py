"""
Abstract game interface for game-agnostic design.

This module defines the interface that all game implementations must follow,
allowing the referee agent to manage different games without code changes.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Tuple, Dict, Any


class GameInterface(ABC):
    """
    Abstract base class for game implementations.
    
    All games must implement these methods to be compatible with
    the league system. This ensures game-agnostic referee logic.
    """
    
    @abstractmethod
    def initialize_game(self, players: List[str]) -> Dict[str, Any]:
        """
        Initialize and return initial game state.
        
        Args:
            players: List of player IDs participating in the game
            
        Returns:
            Initial game state dictionary
        """
        pass
    
    @abstractmethod
    def validate_move(self, game_state: Dict[str, Any], player_id: str, move: Any) -> Tuple[bool, Optional[str]]:
        """
        Check if a move is legal in the current state.
        
        Args:
            game_state: Current game state
            player_id: Player attempting the move
            move: Move data (format depends on game)
            
        Returns:
            Tuple of (is_valid, error_message)
            If valid, error_message is None
        """
        pass
    
    @abstractmethod
    def apply_move(self, game_state: Dict[str, Any], player_id: str, move: Any) -> Dict[str, Any]:
        """
        Apply a move and return the new game state.
        
        This method should NOT validate the move - validation should be
        done separately with validate_move().
        
        Args:
            game_state: Current game state
            player_id: Player making the move
            move: Move data (format depends on game)
            
        Returns:
            New game state after applying the move
        """
        pass
    
    @abstractmethod
    def check_game_over(self, game_state: Dict[str, Any]) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Check if the game is over and determine the outcome.
        
        Args:
            game_state: Current game state
            
        Returns:
            Tuple of (is_over, winner_id, reason)
            - is_over: True if game is finished
            - winner_id: Player ID of winner, or None for draw
            - reason: Description of how game ended
        """
        pass
    
    @abstractmethod
    def get_valid_moves(self, game_state: Dict[str, Any], player_id: str) -> List[Any]:
        """
        Return list of valid moves for a player.
        
        Args:
            game_state: Current game state
            player_id: Player to get moves for
            
        Returns:
            List of valid moves (format depends on game)
        """
        pass
    
    @abstractmethod
    def get_current_player(self, game_state: Dict[str, Any]) -> Optional[str]:
        """
        Get the player whose turn it is.
        
        Args:
            game_state: Current game state
            
        Returns:
            Player ID of current player, or None if game is over
            or if multiple players move simultaneously
        """
        pass
    
    @abstractmethod
    def format_state_for_player(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """
        Format the game state for a specific player.
        
        This allows hiding information that the player shouldn't see
        (e.g., opponent's cards in a card game).
        
        Args:
            game_state: Full game state
            player_id: Player to format for
            
        Returns:
            Filtered game state appropriate for the player
        """
        pass
    
    def get_game_info(self) -> Dict[str, Any]:
        """
        Get metadata about the game.
        
        Returns:
            Dictionary with game metadata (name, rules, etc.)
        """
        return {
            "game_type": self.__class__.__name__,
            "min_players": 2,
            "max_players": 2,
        }


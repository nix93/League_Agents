"""
Even/Odd Strategy for Player Agent.

This implements a simple strategy for the Even/Odd game.
More sophisticated strategies can be implemented later.
"""

import random
import logging
from typing import Dict, Any, Optional


class EvenOddStrategy:
    """Strategy for playing Even/Odd game."""
    
    def __init__(self):
        """Initialize the strategy."""
        self.name = "RandomStrategy"
        self.logger = logging.getLogger(__name__)
    
    def choose_move(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """
        Choose a move based on the current game state.
        
        Args:
            game_state: Current game state
            player_id: This player's ID
            
        Returns:
            Move dictionary
        """
        try:
            # Validate game_state structure
            if not isinstance(game_state, dict):
                self.logger.warning("Invalid game_state type, using fallback")
                return self._fallback_move()
            
            phase = game_state.get("phase", "choice")
            
            if phase == "choice":
                return self._choose_even_odd(game_state, player_id)
            elif phase == "reveal":
                return self._choose_fingers(game_state, player_id)
            else:
                self.logger.warning(f"Unknown phase: {phase}, using fallback")
                return self._fallback_move()
                
        except Exception as e:
            self.logger.error(f"Error in choose_move: {e}, using fallback")
            return self._fallback_move()
    
    def _choose_even_odd(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """
        Choose even or odd in the choice phase.
        
        Args:
            game_state: Current game state
            player_id: This player's ID
            
        Returns:
            Choice move dictionary
        """
        try:
            # Check what opponent chose (if available)
            player_choices = game_state.get("player_choices", {})
            
            if not isinstance(player_choices, dict):
                player_choices = {}
            
            # Get opponent's choice if they've already chosen
            opponent_choice = None
            for pid, choice in player_choices.items():
                if pid != player_id:
                    opponent_choice = choice
                    break
            
            if opponent_choice == "even":
                # Opponent chose even, we must choose odd
                choice = "odd"
            elif opponent_choice == "odd":
                # Opponent chose odd, we must choose even
                choice = "even"
            else:
                # Opponent hasn't chosen yet or we're first, choose randomly
                choice = random.choice(["even", "odd"])
            
            return {"choice": choice}
            
        except Exception as e:
            self.logger.error(f"Error in _choose_even_odd: {e}")
            return {"choice": "even"}  # Safe default
    
    def _choose_fingers(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """
        Choose number of fingers in the reveal phase.
        
        Args:
            game_state: Current game state
            player_id: This player's ID
            
        Returns:
            Fingers move dictionary
        """
        try:
            # Choose number of fingers (1-5)
            fingers = random.randint(1, 5)
            
            # Slightly more intelligent: if we chose "even", prefer even fingers
            player_choices = game_state.get("player_choices", {})
            
            if not isinstance(player_choices, dict):
                return {"fingers": fingers}
            
            my_choice = player_choices.get(player_id)
            
            if my_choice == "even":
                # Slight bias toward even numbers
                if random.random() < 0.6:
                    fingers = random.choice([2, 4])
                else:
                    fingers = random.randint(1, 5)
            elif my_choice == "odd":
                # Slight bias toward odd numbers
                if random.random() < 0.6:
                    fingers = random.choice([1, 3, 5])
                else:
                    fingers = random.randint(1, 5)
            
            return {"fingers": fingers}
            
        except Exception as e:
            self.logger.error(f"Error in _choose_fingers: {e}")
            return {"fingers": 3}  # Safe default
    
    def _fallback_move(self) -> Dict[str, Any]:
        """
        Safe fallback move when state is invalid or errors occur.
        
        Returns:
            Default safe move
        """
        # Return a choice phase move as fallback (most common)
        return {"choice": "even"}


class SmartEvenOddStrategy(EvenOddStrategy):
    """
    A more intelligent strategy that analyzes opponent patterns.
    
    This is a placeholder for future AI/LLM integration.
    """
    
    def __init__(self):
        """Initialize smart strategy."""
        super().__init__()
        self.name = "SmartStrategy"
        self.opponent_history = []
    
    def choose_move(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """
        Choose move based on opponent history and game theory.
        
        Future enhancement: Use LLM to analyze patterns and make decisions.
        
        Args:
            game_state: Current game state
            player_id: This player's ID
            
        Returns:
            Move dictionary
        """
        try:
            # Record game state for pattern analysis
            self.opponent_history.append(game_state)
            
            # For now, use parent's random strategy
            # TODO: Implement pattern analysis
            # TODO: Add LLM integration for strategic decision making
            return super().choose_move(game_state, player_id)
            
        except Exception as e:
            self.logger.error(f"Error in SmartStrategy: {e}")
            return self._fallback_move()


class AggressiveEvenOddStrategy(EvenOddStrategy):
    """
    Aggressive strategy - always chooses 'odd' (psychologically aggressive).
    """
    
    def __init__(self):
        """Initialize aggressive strategy."""
        super().__init__()
        self.name = "AggressiveStrategy"
    
    def _choose_even_odd(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """Always choose odd aggressively."""
        return {"choice": "odd"}


class DefensiveEvenOddStrategy(EvenOddStrategy):
    """
    Defensive strategy - always chooses 'even' (playing it safe).
    """
    
    def __init__(self):
        """Initialize defensive strategy."""
        super().__init__()
        self.name = "DefensiveStrategy"
    
    def _choose_even_odd(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """Always choose even defensively."""
        return {"choice": "even"}


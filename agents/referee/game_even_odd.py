"""
Even/Odd Game Implementation.

Game Rules (per League and game rules.pdf Section 3.1.1):
1. Two players participate in a match
2. Each player chooses "even" (זוגי) or "odd" (אי-זוגי)
3. Choices are made simultaneously (players don't know opponent's choice)
4. Referee draws a random number between 1-10
5. If number is EVEN → player who chose "even" wins
6. If number is ODD → player who chose "odd" wins
7. If both chose the same and both wrong → DRAW
8. Single round per match (NOT best of 3!)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "SHARED"))

from league_sdk.game_interface import GameInterface
from typing import List, Optional, Tuple, Dict, Any
import random


class EvenOddGame(GameInterface):
    """Even/Odd game implementation following specification."""
    
    def initialize_game(self, players: List[str]) -> Dict[str, Any]:
        """
        Initialize Even/Odd game state.
        
        Args:
            players: List of exactly 2 player IDs
            
        Returns:
            Initial game state
        """
        if len(players) != 2:
            raise ValueError("Even/Odd requires exactly 2 players")
        
        return {
            "players": players,
            "phase": "collecting_choices",  # collecting_choices -> drawing_number -> finished
            "player_choices": {},  # even/odd choices
            "drawn_number": None,
            "winner": None,
            "result": None,  # "win" or "draw"
        }
    
    def validate_move(self, game_state: Dict[str, Any], player_id: str, move: Any) -> Tuple[bool, Optional[str]]:
        """
        Validate a move in Even/Odd.
        
        Move format: {"choice": "even" or "odd"}
        
        Args:
            game_state: Current game state
            player_id: Player making the move
            move: Move data
            
        Returns:
            (is_valid, error_message)
        """
        if player_id not in game_state["players"]:
            return False, f"Player {player_id} not in this game"
        
        phase = game_state["phase"]
        
        if phase != "collecting_choices":
            return False, f"Game is not accepting choices (current phase: {phase})"
        
        # Validate even/odd choice
        if not isinstance(move, dict) or "choice" not in move:
            return False, "Move must include 'choice' field"
        
        choice = move["choice"]
        if choice not in ["even", "odd"]:
            return False, "Choice must be 'even' or 'odd'"
        
        # Player can choose any parity (spec allows both to choose same)
        return True, None
    
    def apply_move(self, game_state: Dict[str, Any], player_id: str, move: Any) -> Dict[str, Any]:
        """
        Apply a move to the game state.
        
        Args:
            game_state: Current game state
            player_id: Player making the move
            move: Validated move data
            
        Returns:
            Updated game state
        """
        phase = game_state["phase"]
        
        if phase == "collecting_choices":
            # Record even/odd choice
            game_state["player_choices"][player_id] = move["choice"]
            
            # If both players have chosen, move to drawing number phase
            if len(game_state["player_choices"]) == 2:
                self._draw_number_and_determine_winner(game_state)
        
        return game_state
    
    def _draw_number_and_determine_winner(self, game_state: Dict[str, Any]):
        """
        Draw random number (1-10) and determine winner.
        Per specification Section 3.2.4 and 3.2.5.
        """
        players = game_state["players"]
        choices = game_state["player_choices"]
        
        # Draw random number between 1 and 10 (inclusive)
        drawn_number = random.randint(1, 10)
        game_state["drawn_number"] = drawn_number
        
        # Determine if number is even or odd
        is_even = (drawn_number % 2 == 0)
        number_parity = "even" if is_even else "odd"
        
        # Determine winner based on choices
        winners = []
        for player_id in players:
            player_choice = choices[player_id]
            if player_choice == number_parity:
                winners.append(player_id)
        
        # Set result
        if len(winners) == 1:
            # One player wins
            game_state["winner"] = winners[0]
            game_state["result"] = "win"
        elif len(winners) == 2:
            # Both guessed correctly (impossible if they chose different)
            # or both guessed wrong (possible if they chose same)
            game_state["winner"] = None
            game_state["result"] = "draw"
        elif len(winners) == 0:
            # Both chose same parity and both wrong → DRAW
            game_state["winner"] = None
            game_state["result"] = "draw"
        
        # Move to finished phase
        game_state["phase"] = "finished"
    
    def check_game_over(self, game_state: Dict[str, Any]) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Check if the game is over.
        
        Args:
            game_state: Current game state
            
        Returns:
            (is_over, winner_id, reason)
        """
        if game_state["phase"] == "finished":
            winner = game_state.get("winner")
            result = game_state.get("result")
            drawn_number = game_state.get("drawn_number")
            
            if result == "win" and winner:
                return True, winner, f"Won (number was {drawn_number})"
            elif result == "draw":
                return True, None, f"Draw (number was {drawn_number})"
            else:
                return True, None, "Game finished"
        
        return False, None, None
    
    def get_valid_moves(self, game_state: Dict[str, Any], player_id: str) -> List[Any]:
        """
        Get valid moves for a player.
        
        Args:
            game_state: Current game state
            player_id: Player to get moves for
            
        Returns:
            List of valid moves
        """
        phase = game_state["phase"]
        
        if phase == "collecting_choices":
            # Players can choose either even or odd
            return [{"choice": "even"}, {"choice": "odd"}]
        
        return []
    
    def get_current_player(self, game_state: Dict[str, Any]) -> Optional[str]:
        """
        Get current player (or None for simultaneous moves).
        
        Args:
            game_state: Current game state
            
        Returns:
            None (moves are simultaneous in Even/Odd)
        """
        # Even/Odd has simultaneous moves
        return None
    
    def format_state_for_player(self, game_state: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """
        Format game state for a specific player.
        
        In Even/Odd, hide opponent's choice during collection phase.
        After number is drawn, show everything.
        
        Args:
            game_state: Full game state
            player_id: Player to format for
            
        Returns:
            Filtered game state
        """
        # Create a copy
        filtered_state = dict(game_state)
        
        # Hide opponent's choice during collection phase
        if game_state["phase"] == "collecting_choices":
            filtered_state["player_choices"] = {
                player_id: game_state["player_choices"].get(player_id)
            }
        
        # After number is drawn, show everything
        return filtered_state
    
    def get_game_info(self) -> Dict[str, Any]:
        """Get game metadata."""
        return {
            "game_type": "even_odd",
            "display_name": "Even or Odd",
            "min_players": 2,
            "max_players": 2,
            "description": "Players choose even/odd. Referee draws number 1-10. Winner matches parity. Single round."
        }


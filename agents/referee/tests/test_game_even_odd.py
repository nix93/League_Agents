"""
Tests for Even/Odd game implementation.
Following specification from League and game rules.pdf Section 3.
"""

import pytest
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "SHARED"))

from agents.referee.game_even_odd import EvenOddGame


def test_game_initialization():
    """Test game initialization."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    assert state["players"] == ["P01", "P02"]
    assert state["phase"] == "collecting_choices"
    assert state["player_choices"] == {}
    assert state["drawn_number"] is None
    assert state["winner"] is None


def test_game_requires_two_players():
    """Test that game requires exactly 2 players."""
    game = EvenOddGame()
    
    with pytest.raises(ValueError):
        game.initialize_game(["P01"])
    
    with pytest.raises(ValueError):
        game.initialize_game(["P01", "P02", "P03"])


def test_validate_choice_move():
    """Test validation of choice phase moves."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # Valid choices
    is_valid, error = game.validate_move(state, "P01", {"choice": "even"})
    assert is_valid is True
    assert error is None
    
    is_valid, error = game.validate_move(state, "P02", {"choice": "odd"})
    assert is_valid is True
    assert error is None
    
    # Invalid choice
    is_valid, error = game.validate_move(state, "P01", {"choice": "invalid"})
    assert is_valid is False
    
    # Missing choice field
    is_valid, error = game.validate_move(state, "P01", {})
    assert is_valid is False


def test_apply_choice_move():
    """Test applying a choice move."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # P01 chooses even
    new_state = game.apply_move(state, "P01", {"choice": "even"})
    assert new_state["player_choices"]["P01"] == "even"
    assert new_state["phase"] == "collecting_choices"  # Still collecting
    
    # P02 chooses odd - game should complete
    new_state = game.apply_move(new_state, "P02", {"choice": "odd"})
    assert new_state["player_choices"]["P02"] == "odd"
    assert new_state["phase"] == "finished"  # Game complete
    assert new_state["drawn_number"] is not None


def test_number_drawing():
    """Test that referee draws number between 1-10."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # Apply both choices
    state = game.apply_move(state, "P01", {"choice": "even"})
    state = game.apply_move(state, "P02", {"choice": "odd"})
    
    # Number should be drawn
    assert state["drawn_number"] is not None
    assert isinstance(state["drawn_number"], int)
    assert 1 <= state["drawn_number"] <= 10
    assert state["phase"] == "finished"


def test_win_scenario():
    """Test winning scenario."""
    game = EvenOddGame()
    
    # Test multiple times to ensure logic works with random numbers
    for _ in range(10):
        state = game.initialize_game(["P01", "P02"])
        state = game.apply_move(state, "P01", {"choice": "even"})
        state = game.apply_move(state, "P02", {"choice": "odd"})
        
        # Verify winner determination
        drawn_number = state["drawn_number"]
        is_even = (drawn_number % 2 == 0)
        
        if is_even:
            assert state["winner"] == "P01"
            assert state["result"] == "win"
        else:
            assert state["winner"] == "P02"
            assert state["result"] == "win"


def test_draw_scenario():
    """Test draw scenario when both choose same."""
    game = EvenOddGame()
    
    # Test with both choosing even
    state = game.initialize_game(["P01", "P02"])
    state = game.apply_move(state, "P01", {"choice": "even"})
    state = game.apply_move(state, "P02", {"choice": "even"})
    
    # Result should be draw (either both right or both wrong)
    assert state["result"] == "draw"
    assert state["winner"] is None


def test_check_game_over_not_over():
    """Test game over check when game is still running."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    is_over, winner, reason = game.check_game_over(state)
    assert is_over is False
    assert winner is None


def test_check_game_over_with_winner():
    """Test game over check with a winner."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # Complete the game
    state = game.apply_move(state, "P01", {"choice": "even"})
    state = game.apply_move(state, "P02", {"choice": "odd"})
    
    is_over, winner, reason = game.check_game_over(state)
    assert is_over is True
    assert winner is not None or state["result"] == "draw"
    assert "number" in reason.lower()


def test_check_game_over_draw():
    """Test game over check with a draw."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # Both choose same
    state = game.apply_move(state, "P01", {"choice": "even"})
    state = game.apply_move(state, "P02", {"choice": "even"})
    
    is_over, winner, reason = game.check_game_over(state)
    assert is_over is True
    assert winner is None
    assert state["result"] == "draw"


def test_get_valid_moves():
    """Test getting valid moves."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # During collecting phase, both even and odd are valid
    moves = game.get_valid_moves(state, "P01")
    assert len(moves) == 2
    assert {"choice": "even"} in moves
    assert {"choice": "odd"} in moves
    
    # After game finished, no valid moves
    state["phase"] = "finished"
    moves = game.get_valid_moves(state, "P01")
    assert len(moves) == 0


def test_get_current_player():
    """Test getting current player (should be None for simultaneous)."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    current = game.get_current_player(state)
    assert current is None  # Simultaneous moves


def test_format_state_for_player():
    """Test filtering game state for a player."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # P01 makes choice
    state = game.apply_move(state, "P01", {"choice": "even"})
    
    # P01 should see their choice
    filtered = game.format_state_for_player(state, "P01")
    assert "P01" in filtered["player_choices"]
    
    # P02 shouldn't see P01's choice during collection
    filtered = game.format_state_for_player(state, "P02")
    assert "P01" not in filtered["player_choices"]


def test_full_game_simulation():
    """Test a complete game simulation (single round)."""
    game = EvenOddGame()
    state = game.initialize_game(["P01", "P02"])
    
    # Both players make choices
    state = game.apply_move(state, "P01", {"choice": "even"})
    state = game.apply_move(state, "P02", {"choice": "odd"})
    
    # Game should be finished
    assert state["phase"] == "finished"
    assert state["drawn_number"] is not None
    assert 1 <= state["drawn_number"] <= 10
    
    # Winner determined
    is_even = (state["drawn_number"] % 2 == 0)
    if is_even:
        assert state["winner"] == "P01"
    else:
        assert state["winner"] == "P02"
    
    # Game is over
    is_over, winner, reason = game.check_game_over(state)
    assert is_over is True


def test_game_info():
    """Test game metadata."""
    game = EvenOddGame()
    info = game.get_game_info()
    
    assert info["game_type"] == "even_odd"
    assert info["min_players"] == 2
    assert info["max_players"] == 2
    assert "single round" in info["description"].lower() or "1-10" in info["description"]

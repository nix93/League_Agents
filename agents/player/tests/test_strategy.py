"""
Tests for player strategy.
"""

import pytest
from agents.player.strategy_even_odd import EvenOddStrategy


def test_strategy_choice_phase():
    """Test strategy in choice phase."""
    strategy = EvenOddStrategy()
    game_state = {
        "phase": "choice",
        "player_choices": {},
        "players": ["P01", "P02"]
    }
    
    move = strategy.choose_move(game_state, "P01")
    
    assert "choice" in move
    assert move["choice"] in ["even", "odd"]


def test_strategy_choice_after_opponent():
    """Test strategy chooses opposite of opponent."""
    strategy = EvenOddStrategy()
    game_state = {
        "phase": "choice",
        "player_choices": {"P02": "even"},
        "players": ["P01", "P02"]
    }
    
    move = strategy.choose_move(game_state, "P01")
    
    assert move["choice"] == "odd"


def test_strategy_reveal_phase():
    """Test strategy in reveal phase."""
    strategy = EvenOddStrategy()
    game_state = {
        "phase": "reveal",
        "player_choices": {"P01": "even", "P02": "odd"},
        "players": ["P01", "P02"]
    }
    
    move = strategy.choose_move(game_state, "P01")
    
    assert "fingers" in move
    assert 1 <= move["fingers"] <= 5


def test_strategy_fingers_range():
    """Test that fingers are always in valid range."""
    strategy = EvenOddStrategy()
    game_state = {
        "phase": "reveal",
        "player_choices": {"P01": "even"},
        "players": ["P01", "P02"]
    }
    
    # Test multiple times due to randomness
    for _ in range(10):
        move = strategy.choose_move(game_state, "P01")
        assert 1 <= move["fingers"] <= 5


"""
Tests for round-robin scheduler.
"""

import pytest
from agents.league_manager.scheduler import generate_round_robin_schedule, get_next_match


def test_generate_schedule_basic():
    """Test basic schedule generation."""
    players = ["P01", "P02", "P03"]
    matches = generate_round_robin_schedule(players, "REF01")
    
    # With 3 players, should have 3 matches (each pair once)
    assert len(matches) == 3
    
    # Check all pairs are present
    pairs = {(m["player1_id"], m["player2_id"]) for m in matches}
    assert ("P01", "P02") in pairs
    assert ("P01", "P03") in pairs
    assert ("P02", "P03") in pairs


def test_generate_schedule_two_players():
    """Test schedule with two players."""
    players = ["P01", "P02"]
    matches = generate_round_robin_schedule(players, "REF01")
    
    assert len(matches) == 1
    assert matches[0]["player1_id"] == "P01"
    assert matches[0]["player2_id"] == "P02"


def test_generate_schedule_four_players():
    """Test schedule with four players."""
    players = ["P01", "P02", "P03", "P04"]
    matches = generate_round_robin_schedule(players, "REF01")
    
    # n*(n-1)/2 = 4*3/2 = 6 matches
    assert len(matches) == 6


def test_match_ids_unique():
    """Test that all match IDs are unique."""
    players = ["P01", "P02", "P03", "P04"]
    matches = generate_round_robin_schedule(players, "REF01")
    
    match_ids = [m["match_id"] for m in matches]
    assert len(match_ids) == len(set(match_ids))


def test_get_next_match():
    """Test getting next scheduled match."""
    matches = [
        {"match_id": "M001", "status": "completed"},
        {"match_id": "M002", "status": "scheduled"},
        {"match_id": "M003", "status": "scheduled"},
    ]
    
    next_match = get_next_match(matches)
    assert next_match["match_id"] == "M002"


def test_get_next_match_all_complete():
    """Test getting next match when all complete."""
    matches = [
        {"match_id": "M001", "status": "completed"},
        {"match_id": "M002", "status": "completed"},
    ]
    
    next_match = get_next_match(matches)
    assert next_match is None


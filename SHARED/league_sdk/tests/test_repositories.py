"""
Tests for repositories.py
"""

import pytest
import json
import tempfile
from pathlib import Path
from league_sdk.repositories import (
    StandingsRepository,
    RoundsRepository,
    MatchRepository,
    PlayerHistoryRepository
)


@pytest.fixture
def temp_data_dir():
    """Create a temporary data directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


def test_standings_get_empty(temp_data_dir):
    """Test getting standings when file doesn't exist."""
    repo = StandingsRepository(temp_data_dir)
    standings = repo.get_standings("test_league")
    
    assert standings["league_id"] == "test_league"
    assert standings["standings"] == []


def test_standings_update(temp_data_dir):
    """Test updating standings."""
    repo = StandingsRepository(temp_data_dir)
    standings_data = {
        "league_id": "test_league",
        "standings": [
            {
                "player_id": "P01",
                "display_name": "Player 1",
                "points": 3
            }
        ]
    }
    
    repo.update_standings("test_league", standings_data)
    
    # Verify file was created
    file_path = temp_data_dir / "leagues" / "test_league" / "standings.json"
    assert file_path.exists()
    
    # Verify content
    loaded = json.loads(file_path.read_text())
    assert loaded["league_id"] == "test_league"
    assert "last_updated" in loaded


def test_standings_add_player(temp_data_dir):
    """Test adding a player to standings."""
    repo = StandingsRepository(temp_data_dir)
    repo.add_player_to_standings("test_league", "P01", "Player One")
    
    standings = repo.get_standings("test_league")
    assert len(standings["standings"]) == 1
    assert standings["standings"][0]["player_id"] == "P01"
    assert standings["standings"][0]["points"] == 0


def test_standings_add_duplicate_player(temp_data_dir):
    """Test adding duplicate player doesn't create duplicate entries."""
    repo = StandingsRepository(temp_data_dir)
    repo.add_player_to_standings("test_league", "P01", "Player One")
    repo.add_player_to_standings("test_league", "P01", "Player One")
    
    standings = repo.get_standings("test_league")
    assert len(standings["standings"]) == 1


def test_match_save_and_get(temp_data_dir):
    """Test saving and retrieving match data."""
    repo = MatchRepository(temp_data_dir)
    match_data = {
        "match_id": "M001",
        "player1_id": "P01",
        "player2_id": "P02",
        "winner_id": "P01"
    }
    
    repo.save_match("test_league", "M001", match_data)
    
    # Retrieve it
    loaded = repo.get_match("test_league", "M001")
    assert loaded["match_id"] == "M001"
    assert loaded["winner_id"] == "P01"
    assert "last_updated" in loaded


def test_match_get_nonexistent(temp_data_dir):
    """Test getting non-existent match returns None."""
    repo = MatchRepository(temp_data_dir)
    result = repo.get_match("test_league", "NONEXISTENT")
    
    assert result is None


def test_match_list_matches(temp_data_dir):
    """Test listing all matches for a league."""
    repo = MatchRepository(temp_data_dir)
    
    repo.save_match("test_league", "M001", {"match_id": "M001"})
    repo.save_match("test_league", "M002", {"match_id": "M002"})
    
    matches = repo.list_matches("test_league")
    assert len(matches) == 2
    assert "M001" in matches
    assert "M002" in matches


def test_player_history_get_empty(temp_data_dir):
    """Test getting empty player history."""
    repo = PlayerHistoryRepository(temp_data_dir)
    history = repo.get_history("P01")
    
    assert history["player_id"] == "P01"
    assert history["matches"] == []


def test_player_history_append(temp_data_dir):
    """Test appending to player history."""
    repo = PlayerHistoryRepository(temp_data_dir)
    
    match_result = {
        "match_id": "M001",
        "opponent_id": "P02",
        "result": "win"
    }
    
    repo.append_match("P01", match_result)
    
    history = repo.get_history("P01")
    assert len(history["matches"]) == 1
    assert history["matches"][0]["match_id"] == "M001"
    assert "timestamp" in history["matches"][0]


def test_player_history_multiple_appends(temp_data_dir):
    """Test multiple appends to player history."""
    repo = PlayerHistoryRepository(temp_data_dir)
    
    repo.append_match("P01", {"match_id": "M001"})
    repo.append_match("P01", {"match_id": "M002"})
    
    history = repo.get_history("P01")
    assert len(history["matches"]) == 2


def test_rounds_get_empty(temp_data_dir):
    """Test getting empty rounds data."""
    repo = RoundsRepository(temp_data_dir)
    rounds = repo.get_rounds("test_league")
    
    assert rounds["league_id"] == "test_league"
    assert rounds["rounds"] == []


def test_rounds_update(temp_data_dir):
    """Test updating rounds data."""
    repo = RoundsRepository(temp_data_dir)
    rounds_data = {
        "league_id": "test_league",
        "rounds": [
            {"round_id": 1, "matches": ["M001", "M002"]}
        ]
    }
    
    repo.update_rounds("test_league", rounds_data)
    
    loaded = repo.get_rounds("test_league")
    assert len(loaded["rounds"]) == 1
    assert loaded["rounds"][0]["round_id"] == 1


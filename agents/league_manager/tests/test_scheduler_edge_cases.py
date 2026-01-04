"""
Additional scheduler tests for edge cases.
"""

import pytest
from agents.league_manager.scheduler import generate_round_robin_schedule, get_next_match


class TestSchedulerEdgeCases:
    """Test scheduler edge cases and boundary conditions."""
    
    def test_generate_schedule_empty_players(self):
        """Test schedule generation with empty player list."""
        players = []
        schedule = generate_round_robin_schedule(players, "REF01")
        
        assert len(schedule) == 0
    
    def test_generate_schedule_one_player(self):
        """Test schedule generation with only one player."""
        players = ["P01"]
        schedule = generate_round_robin_schedule(players, "REF01")
        
        # Cannot create matches with only one player
        assert len(schedule) == 0
    
    def test_generate_schedule_five_players(self):
        """Test schedule generation with odd number of players."""
        players = ["P01", "P02", "P03", "P04", "P05"]
        schedule = generate_round_robin_schedule(players, "REF01")
        
        # Should create 10 matches (5 choose 2 = 10)
        assert len(schedule) == 10
        
        # Verify each player plays 4 matches
        player_matches = {p: 0 for p in players}
        for match in schedule:
            player_matches[match["player1_id"]] += 1
            player_matches[match["player2_id"]] += 1
        
        for count in player_matches.values():
            assert count == 4
    
    def test_generate_schedule_match_ids_unique(self):
        """Test that all match IDs are unique."""
        players = ["P01", "P02", "P03"]
        schedule = generate_round_robin_schedule(players, "REF01")
        
        match_ids = [match["match_id"] for match in schedule]
        assert len(match_ids) == len(set(match_ids))  # No duplicates
    
    def test_get_next_match_empty_list(self):
        """Test get_next_match with empty match list."""
        matches = []
        result = get_next_match(matches)
        
        assert result is None
    
    def test_get_next_match_all_completed(self):
        """Test get_next_match when all matches completed."""
        matches = [
            {"match_id": "M1", "status": "completed"},
            {"match_id": "M2", "status": "completed"},
            {"match_id": "M3", "status": "completed"}
        ]
        result = get_next_match(matches)
        
        assert result is None
    
    def test_get_next_match_returns_first_pending(self):
        """Test get_next_match returns first pending match."""
        matches = [
            {"match_id": "M1", "status": "completed"},
            {"match_id": "M2", "status": "scheduled"},
            {"match_id": "M3", "status": "scheduled"}
        ]
        result = get_next_match(matches)
        
        assert result["match_id"] == "M2"
    
    def test_generate_schedule_match_structure(self):
        """Test that generated matches have correct structure."""
        players = ["P01", "P02"]
        schedule = generate_round_robin_schedule(players, "REF01")
        
        assert len(schedule) == 1
        match = schedule[0]
        
        # Verify required fields
        assert "match_id" in match
        assert "player1_id" in match
        assert "player2_id" in match
        assert "status" in match
        assert "referee_id" in match
        
        assert match["player1_id"] == "P01"
        assert match["player2_id"] == "P02"
        assert match["status"] == "scheduled"  # Default status
        assert match["referee_id"] == "REF01"
    
    def test_generate_schedule_with_custom_game_type(self):
        """Test schedule generation with custom game type."""
        players = ["P01", "P02"]
        schedule = generate_round_robin_schedule(players, "REF01", game_type="custom_game")
        
        assert len(schedule) == 1
        assert schedule[0]["game_type"] == "custom_game"
    
    def test_generate_schedule_default_game_type(self):
        """Test schedule generation uses default game type."""
        players = ["P01", "P02"]
        schedule = generate_round_robin_schedule(players, "REF01")
        
        assert len(schedule) == 1
        assert schedule[0]["game_type"] == "even_odd"


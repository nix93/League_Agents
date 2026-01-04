"""
Unit tests for player message handlers from messages.pdf

Tests for:
- ROUND_ANNOUNCEMENT
- ROUND_COMPLETED
- LEAGUE_COMPLETED
- LEAGUE_STANDINGS_UPDATE
- CHOOSE_PARITY_CALL
- GAME_JOIN_ACK
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "SHARED"))

import unittest
from unittest.mock import Mock
from league_sdk.protocol import MessageEnvelope
from league_sdk.logger import StructuredLogger

# Import handlers
sys.path.insert(0, str(Path(__file__).parent.parent))
from handlers import (
    handle_round_announcement,
    handle_round_completed,
    handle_league_completed,
    handle_standings_update,
    handle_choose_parity_call,
    handle_game_join_ack,
)


class TestPlayerRoundAnnouncement(unittest.TestCase):
    """Test player handling of ROUND_ANNOUNCEMENT."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "player_id": "P01",
            "logger": self.logger,
        }
    
    def test_handle_round_announcement(self):
        """Test receiving ROUND_ANNOUNCEMENT broadcast."""
        envelope = MessageEnvelope.create(
            message_type="ROUND_ANNOUNCEMENT",
            sender="league_manager",
            conversation_id="conv-round-1-001",
            payload={
                "matches": [
                    {
                        "match_id": "R1M1",
                        "game_type": "even_odd",
                        "player_A_id": "P01",
                        "player_B_id": "P02",
                        "referee_endpoint": "http://localhost:8120/mcp"
                    }
                ]
            },
            league_id="league_2025_even_odd",
            round_id=1
        )
        
        response = handle_round_announcement(envelope, self.state)
        
        # Verify no response required (broadcast)
        self.assertEqual(response, {})
        
        # Verify round info was stored
        self.assertIn("rounds", self.state)
        self.assertIn(1, self.state["rounds"])
        self.assertEqual(len(self.state["rounds"][1]["matches"]), 1)


class TestPlayerRoundCompleted(unittest.TestCase):
    """Test player handling of ROUND_COMPLETED."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "player_id": "P01",
            "logger": self.logger,
        }
    
    def test_handle_round_completed(self):
        """Test receiving ROUND_COMPLETED broadcast."""
        envelope = MessageEnvelope.create(
            message_type="ROUND_COMPLETED",
            sender="league_manager",
            conversation_id="conv-round-1-002",
            payload={
                "results": [
                    {"match_id": "R1M1", "winner_id": "P01"},
                    {"match_id": "R1M2", "winner_id": "P02"},
                ],
                "round_id": 1
            },
            league_id="league_2025_even_odd",
            round_id=1
        )
        
        response = handle_round_completed(envelope, self.state)
        
        # Verify no response required (broadcast)
        self.assertEqual(response, {})
        
        # Verify round results were stored
        self.assertIn("round_results", self.state)
        self.assertIn(1, self.state["round_results"])
        self.assertEqual(len(self.state["round_results"][1]), 2)


class TestPlayerLeagueCompleted(unittest.TestCase):
    """Test player handling of LEAGUE_COMPLETED."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "player_id": "P01",
            "logger": self.logger,
        }
    
    def test_handle_league_completed(self):
        """Test receiving LEAGUE_COMPLETED broadcast."""
        envelope = MessageEnvelope.create(
            message_type="LEAGUE_COMPLETED",
            sender="league_manager",
            conversation_id="conv-league-complete-001",
            payload={
                "final_standings": {
                    "standings": [
                        {"player_id": "P01", "points": 10, "wins": 3},
                        {"player_id": "P02", "points": 5, "wins": 1},
                    ]
                },
                "status": "COMPLETED"
            },
            league_id="league_2025_even_odd"
        )
        
        response = handle_league_completed(envelope, self.state)
        
        # Verify no response required (broadcast)
        self.assertEqual(response, {})
        
        # Verify final standings were stored
        self.assertIn("final_standings", self.state)
        self.assertEqual(len(self.state["final_standings"]["standings"]), 2)
        self.assertEqual(self.state["league_status"], "COMPLETED")


class TestPlayerStandingsUpdate(unittest.TestCase):
    """Test player handling of LEAGUE_STANDINGS_UPDATE."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "player_id": "P01",
            "logger": self.logger,
        }
    
    def test_handle_standings_update(self):
        """Test receiving LEAGUE_STANDINGS_UPDATE broadcast."""
        envelope = MessageEnvelope.create(
            message_type="LEAGUE_STANDINGS_UPDATE",
            sender="league_manager",
            conversation_id="conv-standings-001",
            payload={
                "standings": [
                    {"player_id": "P01", "points": 5, "wins": 1},
                    {"player_id": "P02", "points": 3, "wins": 1},
                ]
            },
            league_id="league_2025_even_odd"
        )
        
        response = handle_standings_update(envelope, self.state)
        
        # Verify no response required (broadcast)
        self.assertEqual(response, {})
        
        # Verify standings were stored
        self.assertIn("current_standings", self.state)
        self.assertEqual(len(self.state["current_standings"]["standings"]), 2)


class TestPlayerChooseParityCall(unittest.TestCase):
    """Test player handling of CHOOSE_PARITY_CALL."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "player_id": "P01",
            "logger": self.logger,
            "auth_token": "test_token",
        }
    
    def test_handle_choose_parity_call(self):
        """Test receiving CHOOSE_PARITY_CALL from referee."""
        envelope = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_CALL",
            sender="referee:REF01",
            conversation_id="conv-match-001",
            payload={
                "action": "choose_parity",
                "available_choices": ["even", "odd"]
            },
            match_id="R1M1",
            league_id="league_2025_even_odd"
        )
        
        response = handle_choose_parity_call(envelope, self.state)
        
        # Verify response structure
        self.assertEqual(response['message_type'], 'CHOOSE_PARITY_RESPONSE')
        self.assertEqual(response['sender'], 'player:P01')
        self.assertEqual(response['match_id'], 'R1M1')
        
        # Verify parity choice is valid
        parity_choice = response['payload']['parity_choice']
        self.assertIn(parity_choice, ['even', 'odd'])
        
        # Verify lowercase as per protocol
        self.assertEqual(parity_choice.lower(), parity_choice)


class TestPlayerGameJoinAck(unittest.TestCase):
    """Test player handling of GAME_JOIN_ACK."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "player_id": "P01",
            "logger": self.logger,
            "active_matches": {
                "R1M1": {
                    "match_id": "R1M1",
                    "status": "invited"
                }
            },
        }
    
    def test_handle_game_join_ack(self):
        """Test receiving GAME_JOIN_ACK from referee."""
        envelope = MessageEnvelope.create(
            message_type="GAME_JOIN_ACK",
            sender="referee:REF01",
            conversation_id="conv-match-001",
            payload={
                "status": "ACKNOWLEDGED",
                "match_id": "R1M1"
            },
            match_id="R1M1",
            league_id="league_2025_even_odd"
        )
        
        response = handle_game_join_ack(envelope, self.state)
        
        # Verify no response required (ACK)
        self.assertEqual(response, {})
        
        # Verify match status was updated
        self.assertTrue(self.state["active_matches"]["R1M1"]["join_confirmed"])


class TestMessageFormatCompliance(unittest.TestCase):
    """Test message format compliance with messages.pdf specifications."""
    
    def test_round_announcement_format(self):
        """Verify ROUND_ANNOUNCEMENT follows spec from section 4.3.1."""
        envelope = MessageEnvelope.create(
            message_type="ROUND_ANNOUNCEMENT",
            sender="league_manager",
            conversation_id="conv-round-1-001",
            payload={
                "matches": [
                    {
                        "match_id": "R1M1",
                        "game_type": "even_odd",
                        "player_A_id": "P01",
                        "player_B_id": "P02",
                        "referee_endpoint": "http://localhost:8120/mcp"
                    }
                ]
            },
            league_id="league_2025_even_odd",
            round_id=1
        )
        
        data = envelope.to_dict()
        
        # Verify envelope fields
        self.assertEqual(data['protocol'], 'league.v2')
        self.assertEqual(data['message_type'], 'ROUND_ANNOUNCEMENT')
        self.assertEqual(data['sender'], 'league_manager')
        self.assertEqual(data['league_id'], 'league_2025_even_odd')
        self.assertEqual(data['round_id'], 1)
        
        # Verify timestamp format (ISO 8601 with Z)
        self.assertTrue(data['timestamp'].endswith('Z'))
        self.assertIn('T', data['timestamp'])
    
    def test_choose_parity_response_format(self):
        """Verify CHOOSE_PARITY_RESPONSE follows spec from section 4.5.2."""
        envelope = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_RESPONSE",
            sender="player:P01",
            conversation_id="conv-match-001",
            payload={
                "parity_choice": "even"  # Must be lowercase
            },
            match_id="R1M1"
        )
        
        data = envelope.to_dict()
        
        # Verify required fields as per section 4.12.1
        self.assertIn('message_type', data)
        self.assertIn('match_id', data)
        
        # Verify parity_choice is lowercase as per section 4.12.2
        parity = data['payload']['parity_choice']
        self.assertIn(parity, ['even', 'odd'])
        self.assertEqual(parity, parity.lower())


if __name__ == '__main__':
    unittest.main()


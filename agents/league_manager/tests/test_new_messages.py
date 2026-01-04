"""
Unit tests for new message types from messages.pdf

Tests for:
- ROUND_ANNOUNCEMENT
- ROUND_COMPLETED
- LEAGUE_COMPLETED
- LEAGUE_STANDINGS_UPDATE
- LEAGUE_QUERY / LEAGUE_QUERY_RESPONSE
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "SHARED"))

import unittest
from unittest.mock import Mock, MagicMock, patch
from league_sdk.protocol import MessageEnvelope
from league_sdk.logger import StructuredLogger
from league_sdk.config_loader import ConfigLoader
from league_sdk.repositories import StandingsRepository
from league_sdk.conversation import ConversationManager

# Import handlers
sys.path.insert(0, str(Path(__file__).parent.parent))
from handlers import (
    broadcast_round_announcement,
    broadcast_round_completed,
    broadcast_league_completed,
    broadcast_standings_update,
    handle_league_query,
)


class TestRoundAnnouncement(unittest.TestCase):
    """Test ROUND_ANNOUNCEMENT message broadcasting."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        self.config_loader = Mock(spec=ConfigLoader)
        
        # Mock player config
        player_config = Mock()
        player_config.default_endpoint = "http://localhost:8101/mcp"
        self.config_loader.get_player_config.return_value = player_config
        
        # Mock referee config
        referee_config = Mock()
        referee_config.default_endpoint = "http://localhost:8120/mcp"
        self.config_loader.get_referee_config.return_value = referee_config
        
        self.conversation_manager = ConversationManager()
        
        self.state = {
            "registered_players": ["P01", "P02"],
            "league_id": "league_2025_even_odd",
            "config_loader": self.config_loader,
            "logger": self.logger,
            "conversation_manager": self.conversation_manager,
        }
    
    @patch('requests.post')
    def test_broadcast_round_announcement(self, mock_post):
        """Test broadcasting round announcement to all players."""
        mock_post.return_value.status_code = 200
        
        matches = [
            {
                "match_id": "R1M1",
                "game_type": "even_odd",
                "player1_id": "P01",
                "player2_id": "P02",
                "referee_id": "REF01",
            }
        ]
        
        broadcast_round_announcement(self.state, round_id=1, matches=matches)
        
        # Verify requests were made
        self.assertEqual(mock_post.call_count, 2)  # Two players
        
        # Verify message structure
        call_args = mock_post.call_args_list[0]
        sent_data = call_args[1]['json']
        
        self.assertEqual(sent_data['message_type'], 'ROUND_ANNOUNCEMENT')
        self.assertEqual(sent_data['sender'], 'league_manager')
        self.assertEqual(sent_data['round_id'], 1)
        self.assertIn('matches', sent_data['payload'])
        self.assertEqual(len(sent_data['payload']['matches']), 1)
        
        # Verify match payload structure
        match_payload = sent_data['payload']['matches'][0]
        self.assertEqual(match_payload['match_id'], 'R1M1')
        self.assertEqual(match_payload['player_A_id'], 'P01')
        self.assertEqual(match_payload['player_B_id'], 'P02')
        self.assertIn('referee_endpoint', match_payload)


class TestRoundCompleted(unittest.TestCase):
    """Test ROUND_COMPLETED message broadcasting."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        self.config_loader = Mock(spec=ConfigLoader)
        
        player_config = Mock()
        player_config.default_endpoint = "http://localhost:8101/mcp"
        self.config_loader.get_player_config.return_value = player_config
        
        self.conversation_manager = ConversationManager()
        
        self.state = {
            "registered_players": ["P01", "P02"],
            "league_id": "league_2025_even_odd",
            "config_loader": self.config_loader,
            "logger": self.logger,
            "conversation_manager": self.conversation_manager,
        }
    
    @patch('requests.post')
    def test_broadcast_round_completed(self, mock_post):
        """Test broadcasting round completion to all players."""
        mock_post.return_value.status_code = 200
        
        results = [
            {"match_id": "R1M1", "winner_id": "P01"},
            {"match_id": "R1M2", "winner_id": "P02"},
        ]
        
        broadcast_round_completed(self.state, round_id=1, results=results)
        
        # Verify requests were made
        self.assertEqual(mock_post.call_count, 2)  # Two players
        
        # Verify message structure
        call_args = mock_post.call_args_list[0]
        sent_data = call_args[1]['json']
        
        self.assertEqual(sent_data['message_type'], 'ROUND_COMPLETED')
        self.assertEqual(sent_data['sender'], 'league_manager')
        self.assertEqual(sent_data['round_id'], 1)
        self.assertIn('results', sent_data['payload'])
        self.assertEqual(len(sent_data['payload']['results']), 2)


class TestLeagueCompleted(unittest.TestCase):
    """Test LEAGUE_COMPLETED message broadcasting."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        self.config_loader = Mock(spec=ConfigLoader)
        
        player_config = Mock()
        player_config.default_endpoint = "http://localhost:8101/mcp"
        self.config_loader.get_player_config.return_value = player_config
        
        referee_config = Mock()
        referee_config.default_endpoint = "http://localhost:8120/mcp"
        self.config_loader.get_referee_config.return_value = referee_config
        
        self.conversation_manager = ConversationManager()
        
        self.state = {
            "registered_players": ["P01", "P02"],
            "registered_referees": ["REF01"],
            "league_id": "league_2025_even_odd",
            "config_loader": self.config_loader,
            "logger": self.logger,
            "conversation_manager": self.conversation_manager,
        }
    
    @patch('requests.post')
    def test_broadcast_league_completed(self, mock_post):
        """Test broadcasting league completion to all agents."""
        mock_post.return_value.status_code = 200
        
        final_standings = {
            "standings": [
                {"player_id": "P01", "points": 10, "wins": 3},
                {"player_id": "P02", "points": 5, "wins": 1},
            ]
        }
        
        broadcast_league_completed(self.state, final_standings=final_standings)
        
        # Verify requests were made (2 players + 1 referee)
        self.assertEqual(mock_post.call_count, 3)
        
        # Verify message structure
        call_args = mock_post.call_args_list[0]
        sent_data = call_args[1]['json']
        
        self.assertEqual(sent_data['message_type'], 'LEAGUE_COMPLETED')
        self.assertEqual(sent_data['sender'], 'league_manager')
        self.assertIn('final_standings', sent_data['payload'])
        self.assertEqual(sent_data['payload']['status'], 'COMPLETED')


class TestStandingsUpdate(unittest.TestCase):
    """Test LEAGUE_STANDINGS_UPDATE message broadcasting."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        self.config_loader = Mock(spec=ConfigLoader)
        self.standings_repo = Mock(spec=StandingsRepository)
        
        player_config = Mock()
        player_config.default_endpoint = "http://localhost:8101/mcp"
        self.config_loader.get_player_config.return_value = player_config
        
        self.standings_repo.get_standings.return_value = {
            "standings": [
                {"player_id": "P01", "points": 5}
            ]
        }
        
        self.conversation_manager = ConversationManager()
        
        self.state = {
            "registered_players": ["P01"],
            "league_id": "league_2025_even_odd",
            "config_loader": self.config_loader,
            "standings_repo": self.standings_repo,
            "logger": self.logger,
            "conversation_manager": self.conversation_manager,
        }
    
    @patch('requests.post')
    def test_broadcast_standings_update(self, mock_post):
        """Test broadcasting standings update to all players."""
        mock_post.return_value.status_code = 200
        
        broadcast_standings_update(self.state, league_id="league_2025_even_odd")
        
        # Verify standings were fetched
        self.standings_repo.get_standings.assert_called_once()
        
        # Verify request was made
        self.assertEqual(mock_post.call_count, 1)
        
        # Verify message structure
        call_args = mock_post.call_args
        sent_data = call_args[1]['json']
        
        self.assertEqual(sent_data['message_type'], 'LEAGUE_STANDINGS_UPDATE')
        self.assertEqual(sent_data['sender'], 'league_manager')
        self.assertIn('standings', sent_data['payload'])


class TestLeagueQuery(unittest.TestCase):
    """Test LEAGUE_QUERY and LEAGUE_QUERY_RESPONSE messages."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        self.standings_repo = Mock(spec=StandingsRepository)
        
        self.standings_repo.get_standings.return_value = {
            "standings": [
                {"player_id": "P01", "points": 10}
            ]
        }
        
        self.state = {
            "league_id": "league_2025_even_odd",
            "standings_repo": self.standings_repo,
            "logger": self.logger,
        }
    
    def test_handle_league_query_standings(self):
        """Test handling LEAGUE_QUERY for standings."""
        envelope = MessageEnvelope.create(
            message_type="LEAGUE_QUERY",
            sender="player:P01",
            conversation_id="conv-query-001",
            payload={"query_type": "standings"},
            league_id="league_2025_even_odd"
        )
        
        response = handle_league_query(envelope, self.state)
        
        # Verify response structure
        self.assertEqual(response['message_type'], 'LEAGUE_QUERY_RESPONSE')
        self.assertEqual(response['sender'], 'league_manager')
        self.assertIn('query_type', response['payload'])
        self.assertEqual(response['payload']['query_type'], 'standings')
        self.assertIn('result', response['payload'])


if __name__ == '__main__':
    unittest.main()


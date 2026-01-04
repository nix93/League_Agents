"""
Unit tests for referee message types from messages.pdf

Tests for:
- CHOOSE_PARITY_CALL
- CHOOSE_PARITY_RESPONSE
- GAME_JOIN_ACK
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "SHARED"))

import unittest
from unittest.mock import Mock, MagicMock, patch
from league_sdk.protocol import MessageEnvelope
from league_sdk.logger import StructuredLogger
from league_sdk.errors import LeagueError, ProtocolErrors

# Import handlers
sys.path.insert(0, str(Path(__file__).parent.parent))
from handlers import (
    send_choose_parity_call,
    handle_choose_parity_response,
    handle_game_join_ack,
    send_game_join_ack,
)


class TestChooseParityCall(unittest.TestCase):
    """Test CHOOSE_PARITY_CALL message."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "referee_id": "REF01",
            "logger": self.logger,
        }
    
    @patch('requests.post')
    def test_send_choose_parity_call_success(self, mock_post):
        """Test sending CHOOSE_PARITY_CALL to player."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "payload": {"parity_choice": "even"}
        }
        mock_post.return_value = mock_response
        
        result = send_choose_parity_call(
            state=self.state,
            player_endpoint="http://localhost:8101/mcp",
            player_id="P01",
            match_id="R1M1",
            conversation_id="conv-001",
            league_id="league_2025_even_odd"
        )
        
        self.assertEqual(result, "even")
        
        # Verify message structure
        call_args = mock_post.call_args
        sent_data = call_args[1]['json']  # Keyword argument json=...
        
        self.assertEqual(sent_data['message_type'], 'CHOOSE_PARITY_CALL')
        self.assertEqual(sent_data['sender'], 'referee:REF01')
        self.assertEqual(sent_data['match_id'], 'R1M1')
        self.assertIn('available_choices', sent_data['payload'])
        self.assertEqual(sent_data['payload']['available_choices'], ['even', 'odd'])
    
    @patch('requests.post')
    def test_send_choose_parity_call_failure(self, mock_post):
        """Test handling failure when sending CHOOSE_PARITY_CALL."""
        mock_post.side_effect = Exception("Connection failed")
        
        result = send_choose_parity_call(
            state=self.state,
            player_endpoint="http://localhost:8101/mcp",
            player_id="P01",
            match_id="R1M1",
            conversation_id="conv-001"
        )
        
        self.assertIsNone(result)
        self.logger.error.assert_called()


class TestChooseParityResponse(unittest.TestCase):
    """Test CHOOSE_PARITY_RESPONSE message handling."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "referee_id": "REF01",
            "logger": self.logger,
            "parity_choices": {},
        }
    
    def test_handle_choose_parity_response_even(self):
        """Test handling CHOOSE_PARITY_RESPONSE with 'even' choice."""
        envelope = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_RESPONSE",
            sender="player:P01",
            conversation_id="conv-001",
            payload={"parity_choice": "even"},
            match_id="R1M1",
            league_id="league_2025_even_odd"
        )
        
        response = handle_choose_parity_response(envelope, self.state)
        
        # Verify response structure
        self.assertEqual(response['message_type'], 'CHOOSE_PARITY_ACKNOWLEDGMENT')
        self.assertEqual(response['sender'], 'referee:REF01')
        self.assertEqual(response['payload']['status'], 'ACKNOWLEDGED')
        self.assertEqual(response['payload']['parity_choice'], 'even')
        
        # Verify parity choice was stored
        self.assertIn('R1M1', self.state['parity_choices'])
        self.assertEqual(self.state['parity_choices']['R1M1']['P01'], 'even')
    
    def test_handle_choose_parity_response_odd(self):
        """Test handling CHOOSE_PARITY_RESPONSE with 'odd' choice."""
        envelope = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_RESPONSE",
            sender="player:P02",
            conversation_id="conv-001",
            payload={"parity_choice": "odd"},
            match_id="R1M1"
        )
        
        response = handle_choose_parity_response(envelope, self.state)
        
        self.assertEqual(response['payload']['parity_choice'], 'odd')
        self.assertEqual(self.state['parity_choices']['R1M1']['P02'], 'odd')
    
    def test_handle_choose_parity_response_invalid_choice(self):
        """Test handling CHOOSE_PARITY_RESPONSE with invalid choice."""
        envelope = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_RESPONSE",
            sender="player:P01",
            conversation_id="conv-001",
            payload={"parity_choice": "invalid"},
            match_id="R1M1"
        )
        
        with self.assertRaises(LeagueError) as context:
            handle_choose_parity_response(envelope, self.state)
        
        # Verify error code
        self.assertEqual(context.exception.error_code.code, "E004")
    
    def test_handle_choose_parity_response_missing_field(self):
        """Test handling CHOOSE_PARITY_RESPONSE with missing parity_choice."""
        envelope = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_RESPONSE",
            sender="player:P01",
            conversation_id="conv-001",
            payload={},
            match_id="R1M1"
        )
        
        with self.assertRaises(LeagueError) as context:
            handle_choose_parity_response(envelope, self.state)
        
        # Verify error code
        self.assertEqual(context.exception.error_code.code, "E003")


class TestGameJoinAck(unittest.TestCase):
    """Test GAME_JOIN_ACK message."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "referee_id": "REF01",
            "logger": self.logger,
            "join_acks": {},
        }
    
    def test_handle_game_join_ack(self):
        """Test handling GAME_JOIN_ACK from player."""
        envelope = MessageEnvelope.create(
            message_type="GAME_JOIN_ACK",
            sender="player:P01",
            conversation_id="conv-001",
            payload={},
            match_id="R1M1"
        )
        
        response = handle_game_join_ack(envelope, self.state)
        
        # Verify empty response (ACK doesn't need response)
        self.assertEqual(response, {})
        
        # Verify join ack was tracked
        self.assertIn('R1M1', self.state['join_acks'])
        self.assertEqual(len(self.state['join_acks']['R1M1']), 1)
        self.assertEqual(self.state['join_acks']['R1M1'][0]['player_id'], 'P01')
    
    @patch('requests.post')
    def test_send_game_join_ack_success(self, mock_post):
        """Test sending GAME_JOIN_ACK to player."""
        mock_post.return_value.status_code = 200
        
        result = send_game_join_ack(
            state=self.state,
            player_endpoint="http://localhost:8101/mcp",
            player_id="P01",
            match_id="R1M1",
            conversation_id="conv-001",
            league_id="league_2025_even_odd"
        )
        
        self.assertTrue(result)
        
        # Verify message structure
        call_args = mock_post.call_args
        sent_data = call_args[1]['json']  # Keyword argument json=...
        
        self.assertEqual(sent_data['message_type'], 'GAME_JOIN_ACK')
        self.assertEqual(sent_data['sender'], 'referee:REF01')
        self.assertEqual(sent_data['match_id'], 'R1M1')
        self.assertEqual(sent_data['payload']['status'], 'ACKNOWLEDGED')
    
    @patch('requests.post')
    def test_send_game_join_ack_failure(self, mock_post):
        """Test handling failure when sending GAME_JOIN_ACK."""
        mock_post.side_effect = Exception("Connection failed")
        
        result = send_game_join_ack(
            state=self.state,
            player_endpoint="http://localhost:8101/mcp",
            player_id="P01",
            match_id="R1M1",
            conversation_id="conv-001"
        )
        
        self.assertFalse(result)
        self.logger.warning.assert_called()


class TestParityChoiceValidation(unittest.TestCase):
    """Test parity choice validation as per messages.pdf section 4.12.2."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.logger = Mock(spec=StructuredLogger)
        
        self.state = {
            "referee_id": "REF01",
            "logger": self.logger,
            "parity_choices": {},
        }
    
    def test_parity_choice_lowercase_only(self):
        """Test that only lowercase 'even' and 'odd' are accepted."""
        # Valid: lowercase
        envelope_even = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_RESPONSE",
            sender="player:P01",
            conversation_id="conv-001",
            payload={"parity_choice": "even"},
            match_id="R1M1"
        )
        
        response = handle_choose_parity_response(envelope_even, self.state)
        self.assertEqual(response['payload']['parity_choice'], 'even')
        
        # Invalid: uppercase (should fail)
        envelope_invalid = MessageEnvelope.create(
            message_type="CHOOSE_PARITY_RESPONSE",
            sender="player:P02",
            conversation_id="conv-002",
            payload={"parity_choice": "EVEN"},
            match_id="R1M2"
        )
        
        with self.assertRaises(LeagueError):
            handle_choose_parity_response(envelope_invalid, self.state)


if __name__ == '__main__':
    unittest.main()


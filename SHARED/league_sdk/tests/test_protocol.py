"""
Tests for league.v2 protocol envelope structure and validation.
"""

import pytest
from datetime import datetime
from SHARED.league_sdk.protocol import (
    MessageEnvelope,
    generate_utc_timestamp,
    validate_timestamp_is_utc
)


class TestMessageEnvelope:
    """Test MessageEnvelope creation and validation."""
    
    def test_create_valid_envelope(self):
        """Test creating a valid message envelope."""
        envelope = MessageEnvelope.create(
            message_type="GAME_INVITATION",
            sender="referee:REF01",
            conversation_id="conv-match-r1m1-001",
            payload={"opponent_id": "P02", "game_type": "even_odd"},
            league_id="league_2025_even_odd",
            match_id="R1M1"
        )
        
        assert envelope.protocol == "league.v2"
        assert envelope.message_type == "GAME_INVITATION"
        assert envelope.sender == "referee:REF01"
        assert envelope.conversation_id == "conv-match-r1m1-001"
        assert envelope.league_id == "league_2025_even_odd"
        assert envelope.match_id == "R1M1"
        assert envelope.payload["opponent_id"] == "P02"
    
    def test_envelope_validation_protocol(self):
        """Test protocol version validation."""
        with pytest.raises(ValueError, match="Invalid protocol version"):
            MessageEnvelope(
                protocol="league.v1",  # Invalid
                message_type="TEST",
                sender="player:P01",
                timestamp=generate_utc_timestamp(),
                conversation_id="conv-test-001"
            )
    
    def test_envelope_validation_sender_format(self):
        """Test sender format validation."""
        # Valid formats
        valid_senders = [
            "league_manager",
            "player:P01",
            "referee:REF01"
        ]
        
        for sender in valid_senders:
            envelope = MessageEnvelope.create(
                message_type="TEST",
                sender=sender,
                conversation_id="conv-test-001"
            )
            assert envelope.sender == sender
        
        # Invalid formats
        invalid_senders = [
            "invalid",
            "player-P01",
            "referee::",
            "unknown:X01"
        ]
        
        for sender in invalid_senders:
            with pytest.raises(ValueError, match="Invalid sender format"):
                MessageEnvelope(
                    protocol="league.v2",
                    message_type="TEST",
                    sender=sender,
                    timestamp=generate_utc_timestamp(),
                    conversation_id="conv-test-001"
                )
    
    def test_envelope_validation_utc_timestamp(self):
        """Test UTC timestamp validation."""
        # Valid UTC timestamps
        valid_timestamps = [
            "2025-01-15T10:30:00Z",
            "2025-01-15T10:30:00.123Z",
            "2025-01-15T10:30:00+00:00"
        ]
        
        for timestamp in valid_timestamps:
            envelope = MessageEnvelope(
                protocol="league.v2",
                message_type="TEST",
                sender="player:P01",
                timestamp=timestamp,
                conversation_id="conv-test-001"
            )
            assert envelope.timestamp == timestamp
        
        # Invalid timestamps (non-UTC)
        invalid_timestamps = [
            "2025-01-15T10:30:00",  # No timezone
            "2025-01-15T10:30:00+02:00",  # Non-UTC timezone
            "2025-01-15 10:30:00Z",  # Wrong format
        ]
        
        for timestamp in invalid_timestamps:
            with pytest.raises(ValueError, match="Invalid timestamp"):
                MessageEnvelope(
                    protocol="league.v2",
                    message_type="TEST",
                    sender="player:P01",
                    timestamp=timestamp,
                    conversation_id="conv-test-001"
                )
    
    def test_envelope_to_dict(self):
        """Test converting envelope to dictionary."""
        envelope = MessageEnvelope.create(
            message_type="GAME_INVITATION",
            sender="referee:REF01",
            conversation_id="conv-match-r1m1-001",
            payload={"test": "data"},
            auth_token="tok_ref_abc123",
            league_id="league_2025_even_odd",
            match_id="R1M1"
        )
        
        data = envelope.to_dict()
        
        assert data["protocol"] == "league.v2"
        assert data["message_type"] == "GAME_INVITATION"
        assert data["sender"] == "referee:REF01"
        assert data["conversation_id"] == "conv-match-r1m1-001"
        assert data["auth_token"] == "tok_ref_abc123"
        assert data["league_id"] == "league_2025_even_odd"
        assert data["match_id"] == "R1M1"
        assert data["payload"]["test"] == "data"
    
    def test_envelope_from_dict(self):
        """Test creating envelope from dictionary."""
        data = {
            "protocol": "league.v2",
            "message_type": "GAME_INVITATION",
            "sender": "referee:REF01",
            "timestamp": "2025-01-15T10:30:00Z",
            "conversation_id": "conv-match-r1m1-001",
            "auth_token": "tok_ref_abc123",
            "league_id": "league_2025_even_odd",
            "match_id": "R1M1",
            "payload": {"test": "data"}
        }
        
        envelope = MessageEnvelope.from_dict(data)
        
        assert envelope.protocol == "league.v2"
        assert envelope.message_type == "GAME_INVITATION"
        assert envelope.sender == "referee:REF01"
        assert envelope.conversation_id == "conv-match-r1m1-001"
        assert envelope.auth_token == "tok_ref_abc123"
        assert envelope.payload["test"] == "data"
    
    def test_envelope_from_dict_missing_fields(self):
        """Test creating envelope from incomplete dictionary."""
        data = {
            "protocol": "league.v2",
            "message_type": "TEST"
            # Missing required fields
        }
        
        with pytest.raises(ValueError, match="Missing required fields"):
            MessageEnvelope.from_dict(data)


class TestTimestampUtilities:
    """Test timestamp utility functions."""
    
    def test_generate_utc_timestamp(self):
        """Test UTC timestamp generation."""
        timestamp = generate_utc_timestamp()
        
        assert timestamp.endswith("Z")
        assert "T" in timestamp
        assert validate_timestamp_is_utc(timestamp)
    
    def test_validate_timestamp_is_utc(self):
        """Test timestamp UTC validation."""
        # Valid UTC
        assert validate_timestamp_is_utc("2025-01-15T10:30:00Z")
        assert validate_timestamp_is_utc("2025-01-15T10:30:00.123Z")
        assert validate_timestamp_is_utc("2025-01-15T10:30:00+00:00")
        
        # Invalid (non-UTC or malformed)
        assert not validate_timestamp_is_utc("2025-01-15T10:30:00")
        assert not validate_timestamp_is_utc("2025-01-15T10:30:00+02:00")
        assert not validate_timestamp_is_utc("invalid")


class TestEnvelopeRoundTrip:
    """Test serialization/deserialization round trips."""
    
    def test_round_trip_simple(self):
        """Test simple envelope round trip."""
        original = MessageEnvelope.create(
            message_type="TEST",
            sender="player:P01",
            conversation_id="conv-test-001",
            payload={"key": "value"}
        )
        
        # Convert to dict and back
        data = original.to_dict()
        restored = MessageEnvelope.from_dict(data)
        
        assert restored.protocol == original.protocol
        assert restored.message_type == original.message_type
        assert restored.sender == original.sender
        assert restored.conversation_id == original.conversation_id
        assert restored.payload == original.payload
    
    def test_round_trip_full(self):
        """Test full envelope round trip with all optional fields."""
        original = MessageEnvelope.create(
            message_type="GAME_INVITATION",
            sender="referee:REF01",
            conversation_id="conv-match-r1m1-001",
            payload={"opponent_id": "P02"},
            auth_token="tok_ref_abc123",
            league_id="league_2025_even_odd",
            round_id=1,
            match_id="R1M1"
        )
        
        # Convert to dict and back
        data = original.to_dict()
        restored = MessageEnvelope.from_dict(data)
        
        assert restored.auth_token == original.auth_token
        assert restored.league_id == original.league_id
        assert restored.round_id == original.round_id
        assert restored.match_id == original.match_id


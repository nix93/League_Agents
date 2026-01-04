"""
Additional coverage tests - Quick wins for error handling and edge cases.
Tests only features that actually exist in the codebase.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "SHARED"))

from league_sdk.errors import ProtocolErrors, LeagueError
from league_sdk.protocol import MessageEnvelope, validate_timestamp_is_utc


class TestProtocolEdgeCases:
    """Test protocol edge cases and validation."""
    
    def test_get_error_with_none(self):
        """Test get_error with None input."""
        result = ProtocolErrors.get_error(None)
        assert result is None
    
    def test_get_error_with_empty_string(self):
        """Test get_error with empty string."""
        result = ProtocolErrors.get_error("")
        assert result is None
    
    def test_get_error_with_invalid_code(self):
        """Test get_error with non-existent code."""
        result = ProtocolErrors.get_error("E999")
        assert result is None
    
    def test_is_retryable_with_invalid_code(self):
        """Test is_retryable with non-existent code."""
        result = ProtocolErrors.is_retryable("E999")
        assert result is False
    
    def test_is_retryable_with_none(self):
        """Test is_retryable with None."""
        result = ProtocolErrors.is_retryable(None)
        assert result is False


class TestTimestampValidation:
    """Test timestamp validation edge cases."""
    
    def test_validate_timestamp_with_valid_utc(self):
        """Test validating a valid UTC timestamp."""
        valid_timestamp = "2025-12-31T12:00:00Z"
        result = validate_timestamp_is_utc(valid_timestamp)
        assert result is True
    
    def test_validate_timestamp_with_invalid_format(self):
        """Test validating invalid timestamp format."""
        invalid_timestamp = "2025/12/31 12:00:00"
        result = validate_timestamp_is_utc(invalid_timestamp)
        assert result is False
    
    def test_validate_timestamp_without_z(self):
        """Test validating timestamp without Z suffix."""
        no_z_timestamp = "2025-12-31T12:00:00"
        result = validate_timestamp_is_utc(no_z_timestamp)
        assert result is False
    
    def test_validate_timestamp_with_empty_string(self):
        """Test validating empty timestamp."""
        result = validate_timestamp_is_utc("")
        assert result is False


class TestLeagueErrorException:
    """Test LeagueError exception behavior."""
    
    def test_league_error_creation(self):
        """Test creating LeagueError."""
        error = LeagueError(ProtocolErrors.E001)
        
        assert error.error_code == ProtocolErrors.E001
        assert error.error_code.code == "E001"
    
    def test_league_error_with_context(self):
        """Test creating LeagueError with context."""
        context = {"timeout": 30, "endpoint": "/api/test"}
        error = LeagueError(ProtocolErrors.E001, context=context)
        
        assert error.context == context
    
    def test_league_error_str_representation(self):
        """Test string representation of LeagueError."""
        error = LeagueError(ProtocolErrors.E003)
        error_str = str(error)
        
        assert "E003" in error_str
        assert "MISSING_REQUIRED_FIELD" in error_str
    
    def test_league_error_without_context(self):
        """Test LeagueError without context defaults to empty dict."""
        error = LeagueError(ProtocolErrors.E001)
        
        assert error.context == {}


class TestAllErrorCodesCoverage:
    """Test coverage for all error codes."""
    
    def test_all_error_codes_accessible(self):
        """Test that all error codes can be retrieved."""
        error_codes = [
            "E001", "E003", "E004", "E005", "E006", "E007", "E008",
            "E009", "E010", "E011", "E012", "E013", "E014", "E015",
            "E016", "E017", "E018", "E019", "E020", "E021"
        ]
        
        for code in error_codes:
            error = ProtocolErrors.get_error(code)
            assert error is not None
            assert error.code == code
    
    def test_retryable_errors_consistency(self):
        """Test that retryable flags are consistent."""
        # Timeout and connection errors should be retryable
        assert ProtocolErrors.E001.retryable is True  # Timeout
        assert ProtocolErrors.E009.retryable is True  # Connection
        
        # Validation errors should not be retryable
        assert ProtocolErrors.E003.retryable is False  # Missing field
        assert ProtocolErrors.E004.retryable is False  # Invalid parity
        assert ProtocolErrors.E011.retryable is False  # Missing token


class TestEnvelopeValidation:
    """Test envelope validation."""
    
    def test_create_envelope_validates_required_fields(self):
        """Test that create validates required fields."""
        envelope = MessageEnvelope.create(
            message_type="TEST",
            sender="player:P01",
            conversation_id="conv-001",
            payload={"data": "value"}
        )
        
        assert envelope.protocol == "league.v2"
        assert envelope.message_type == "TEST"
        assert envelope.sender == "player:P01"
        assert "Z" in envelope.timestamp  # UTC format
    
    def test_from_dict_with_missing_protocol(self):
        """Test from_dict raises error without protocol."""
        with pytest.raises(Exception):
            MessageEnvelope.from_dict({
                "message_type": "TEST",
                "sender": "test",
                "timestamp": "2025-12-31T12:00:00Z",
                "conversation_id": "conv",
                "payload": {}
            })
    
    def test_from_dict_with_missing_message_type(self):
        """Test from_dict raises error without message_type."""
        with pytest.raises(Exception):
            MessageEnvelope.from_dict({
                "protocol": "league.v2",
                "sender": "test",
                "timestamp": "2025-12-31T12:00:00Z",
                "conversation_id": "conv",
                "payload": {}
            })


class TestErrorCodeAttributes:
    """Test error code attributes and structure."""
    
    def test_error_code_has_all_attributes(self):
        """Test that error codes have all required attributes."""
        error = ProtocolErrors.E001
        
        assert hasattr(error, 'code')
        assert hasattr(error, 'name')
        assert hasattr(error, 'description')
        assert hasattr(error, 'retryable')
        
        assert isinstance(error.code, str)
        assert isinstance(error.name, str)
        assert isinstance(error.description, str)
        assert isinstance(error.retryable, bool)
    
    def test_all_errors_have_non_empty_descriptions(self):
        """Test that all errors have descriptions."""
        error_codes = ["E001", "E003", "E004", "E005", "E009", "E011"]
        
        for code in error_codes:
            error = ProtocolErrors.get_error(code)
            assert len(error.description) > 0
            assert len(error.name) > 0

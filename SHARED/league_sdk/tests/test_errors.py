"""
Tests for league.v2 error handling system.
"""

import pytest
from SHARED.league_sdk.errors import (
    ProtocolErrors,
    ErrorCode,
    LeagueError,
    create_error_message,
    create_league_error,
    create_game_error
)


class TestErrorCodes:
    """Test error code definitions."""
    
    def test_error_code_structure(self):
        """Test error code structure."""
        error = ProtocolErrors.E001
        
        assert isinstance(error, ErrorCode)
        assert error.code == "E001"
        assert error.name == "TIMEOUT_ERROR"
        assert len(error.description) > 0
        assert isinstance(error.retryable, bool)
    
    def test_timeout_error_retryable(self):
        """Test that timeout errors are retryable."""
        assert ProtocolErrors.E001.retryable is True
        assert ProtocolErrors.E009.retryable is True
    
    def test_validation_errors_not_retryable(self):
        """Test that validation errors are not retryable."""
        assert ProtocolErrors.E003.retryable is False
        assert ProtocolErrors.E004.retryable is False
        assert ProtocolErrors.E011.retryable is False
    
    def test_get_error_by_code(self):
        """Test retrieving error by code."""
        error = ProtocolErrors.get_error("E001")
        
        assert error is not None
        assert error.code == "E001"
        assert error.name == "TIMEOUT_ERROR"
    
    def test_get_invalid_error_code(self):
        """Test retrieving non-existent error code."""
        error = ProtocolErrors.get_error("E999")
        assert error is None
    
    def test_is_retryable(self):
        """Test checking if error is retryable."""
        assert ProtocolErrors.is_retryable("E001") is True
        assert ProtocolErrors.is_retryable("E009") is True
        assert ProtocolErrors.is_retryable("E003") is False
        assert ProtocolErrors.is_retryable("E999") is False


class TestLeagueError:
    """Test LeagueError exception."""
    
    def test_create_league_error(self):
        """Test creating a LeagueError."""
        error = LeagueError(
            ProtocolErrors.E005,
            context={"player_id": "P99"}
        )
        
        assert "E005" in str(error)
        assert "PLAYER_NOT_REGISTERED" in str(error)
    
    def test_league_error_to_dict(self):
        """Test converting LeagueError to dictionary."""
        error = LeagueError(
            ProtocolErrors.E005,
            context={"player_id": "P99"}
        )
        
        data = error.to_dict()
        
        assert data["error_code"] == "E005"
        assert data["error_name"] == "PLAYER_NOT_REGISTERED"
        assert data["context"]["player_id"] == "P99"
        assert data["retryable"] is False
    
    def test_league_error_custom_description(self):
        """Test LeagueError with custom description."""
        error = LeagueError(
            ProtocolErrors.E005,
            context={"player_id": "P99"},
            custom_description="Player P99 does not exist in the system"
        )
        
        data = error.to_dict()
        assert data["error_description"] == "Player P99 does not exist in the system"


class TestErrorMessages:
    """Test error message creation."""
    
    def test_create_error_message(self):
        """Test creating an error message."""
        error_msg = create_error_message(
            "LEAGUE_ERROR",
            "league_manager",
            ProtocolErrors.E005,
            context={"player_id": "P99"},
            conversation_id="conv-reg-p99-001"
        )
        
        assert error_msg["protocol"] == "league.v2"
        assert error_msg["message_type"] == "LEAGUE_ERROR"
        assert error_msg["sender"] == "league_manager"
        assert error_msg["error_code"] == "E005"
        assert error_msg["error_name"] == "PLAYER_NOT_REGISTERED"
        assert error_msg["context"]["player_id"] == "P99"
        assert error_msg["conversation_id"] == "conv-reg-p99-001"
        assert error_msg["retryable"] is False
        assert "timestamp" in error_msg
    
    def test_create_league_error_message(self):
        """Test creating a league error message."""
        error_msg = create_league_error(
            "league_manager",
            ProtocolErrors.E005,
            context={"player_id": "P99"},
            conversation_id="conv-reg-p99-001"
        )
        
        assert error_msg["message_type"] == "LEAGUE_ERROR"
        assert error_msg["error_code"] == "E005"
    
    def test_create_game_error_message(self):
        """Test creating a game error message."""
        error_msg = create_game_error(
            "referee:REF01",
            ProtocolErrors.E008,
            match_id="R1M1",
            player_id="P01",
            game_state="waiting_for_move",
            context={"move": "invalid"},
            conversation_id="conv-match-r1m1-005"
        )
        
        assert error_msg["message_type"] == "GAME_ERROR"
        assert error_msg["error_code"] == "E008"
        assert error_msg["match_id"] == "R1M1"
        assert error_msg["context"]["player_id"] == "P01"
        assert error_msg["context"]["game_state"] == "waiting_for_move"
    
    def test_retryable_error_includes_retry_info(self):
        """Test that retryable errors include retry information."""
        error_msg = create_error_message(
            "LEAGUE_ERROR",
            "league_manager",
            ProtocolErrors.E001,  # Retryable
            retry_count=2,
            max_retries=3
        )
        
        assert error_msg["retryable"] is True
        assert error_msg["retry_count"] == 2
        assert error_msg["max_retries"] == 3


class TestAllErrorCodes:
    """Test that all documented error codes exist."""
    
    def test_all_error_codes_defined(self):
        """Test that all expected error codes are defined."""
        expected_codes = [
            "E001",  # Timeout
            "E003",  # Missing field
            "E004",  # Invalid parity
            "E005",  # Player not registered
            "E006",  # Referee not registered
            "E007",  # Match not found
            "E008",  # Invalid move
            "E009",  # Connection error
            "E010",  # Game already over
            "E011",  # Auth token missing
            "E012",  # Auth token invalid
            "E013",  # Invalid sender
            "E014",  # Unauthorized
            "E015",  # League not started
            "E016",  # Duplicate registration
            "E017",  # Invalid game type
            "E018",  # Protocol version mismatch
            "E019",  # Invalid message type
            "E020",  # Payload error
            "E021",  # Invalid timestamp
        ]
        
        for code in expected_codes:
            error = ProtocolErrors.get_error(code)
            assert error is not None, f"Error code {code} not defined"
            assert error.code == code
            assert len(error.name) > 0
            assert len(error.description) > 0


class TestErrorCodeRetryability:
    """Test error code retryability classifications."""
    
    def test_retryable_errors(self):
        """Test that network/transient errors are retryable."""
        retryable_codes = ["E001", "E009"]
        
        for code in retryable_codes:
            assert ProtocolErrors.is_retryable(code), f"{code} should be retryable"
    
    def test_non_retryable_errors(self):
        """Test that validation/logic errors are not retryable."""
        non_retryable_codes = [
            "E003", "E004", "E005", "E006", "E007", "E008",
            "E011", "E012", "E013", "E014", "E018", "E021"
        ]
        
        for code in non_retryable_codes:
            assert not ProtocolErrors.is_retryable(code), f"{code} should not be retryable"


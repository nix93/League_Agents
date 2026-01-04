"""
Error Code System for League.v2 Protocol.

This module defines all error codes, error messages, and error handling
utilities for the league system.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class ErrorCode:
    """Error code structure."""
    code: str
    name: str
    description: str
    retryable: bool = False


# Protocol Error Codes
class ProtocolErrors:
    """Standard protocol error codes."""
    
    # Timeout errors
    E001 = ErrorCode(
        "E001",
        "TIMEOUT_ERROR",
        "Response not received within timeout period",
        retryable=True
    )
    
    # Field errors
    E003 = ErrorCode(
        "E003",
        "MISSING_REQUIRED_FIELD",
        "Required field missing from message",
        retryable=False
    )
    
    # Game errors
    E004 = ErrorCode(
        "E004",
        "INVALID_PARITY_CHOICE",
        "Invalid even/odd choice provided",
        retryable=False
    )
    
    # Registration errors
    E005 = ErrorCode(
        "E005",
        "PLAYER_NOT_REGISTERED",
        "Player ID not found in registry",
        retryable=False
    )
    
    # Connection errors
    E009 = ErrorCode(
        "E009",
        "CONNECTION_ERROR",
        "Failed to establish connection with agent",
        retryable=True
    )
    
    # Authentication errors
    E011 = ErrorCode(
        "E011",
        "AUTH_TOKEN_MISSING",
        "Authentication token required but not provided",
        retryable=False
    )
    
    E012 = ErrorCode(
        "E012",
        "AUTH_TOKEN_INVALID",
        "Authentication token is invalid or expired",
        retryable=False
    )
    
    # Protocol version errors
    E018 = ErrorCode(
        "E018",
        "PROTOCOL_VERSION_MISMATCH",
        "Protocol version incompatible with server",
        retryable=False
    )
    
    # Timestamp errors
    E021 = ErrorCode(
        "E021",
        "INVALID_TIMESTAMP",
        "Timestamp not in required UTC format",
        retryable=False
    )
    
    # Additional common errors
    E006 = ErrorCode(
        "E006",
        "REFEREE_NOT_REGISTERED",
        "Referee ID not found in registry",
        retryable=False
    )
    
    E007 = ErrorCode(
        "E007",
        "MATCH_NOT_FOUND",
        "Match ID not found",
        retryable=False
    )
    
    E008 = ErrorCode(
        "E008",
        "INVALID_MOVE",
        "Move is invalid in current game state",
        retryable=False
    )
    
    E010 = ErrorCode(
        "E010",
        "GAME_ALREADY_OVER",
        "Game has already ended",
        retryable=False
    )
    
    E013 = ErrorCode(
        "E013",
        "INVALID_SENDER",
        "Sender format is invalid",
        retryable=False
    )
    
    E014 = ErrorCode(
        "E014",
        "UNAUTHORIZED",
        "Agent not authorized for this operation",
        retryable=False
    )
    
    E015 = ErrorCode(
        "E015",
        "LEAGUE_NOT_STARTED",
        "League has not been started yet",
        retryable=False
    )
    
    E016 = ErrorCode(
        "E016",
        "DUPLICATE_REGISTRATION",
        "Agent already registered",
        retryable=False
    )
    
    E017 = ErrorCode(
        "E017",
        "INVALID_GAME_TYPE",
        "Game type not supported",
        retryable=False
    )
    
    E019 = ErrorCode(
        "E019",
        "INVALID_MESSAGE_TYPE",
        "Message type not recognized",
        retryable=False
    )
    
    E020 = ErrorCode(
        "E020",
        "PAYLOAD_ERROR",
        "Payload format or content is invalid",
        retryable=False
    )
    
    @classmethod
    def get_error(cls, code: str) -> Optional[ErrorCode]:
        """
        Get error by code.
        
        Args:
            code: Error code string (e.g., 'E001')
            
        Returns:
            ErrorCode object or None if not found
        """
        for attr_name in dir(cls):
            if attr_name.startswith('E'):
                attr = getattr(cls, attr_name)
                if isinstance(attr, ErrorCode) and attr.code == code:
                    return attr
        return None
    
    @classmethod
    def is_retryable(cls, code: str) -> bool:
        """
        Check if an error code is retryable.
        
        Args:
            code: Error code string
            
        Returns:
            True if retryable, False otherwise
        """
        error = cls.get_error(code)
        return error.retryable if error else False


class LeagueError(Exception):
    """
    Base exception for league protocol errors.
    
    Includes error code, name, description, and context.
    """
    
    def __init__(
        self,
        error_code: ErrorCode,
        context: Optional[Dict[str, Any]] = None,
        custom_description: Optional[str] = None
    ):
        """
        Initialize league error.
        
        Args:
            error_code: ErrorCode object
            context: Additional context about the error
            custom_description: Custom error description (overrides default)
        """
        self.error_code = error_code
        self.context = context or {}
        self.description = custom_description or error_code.description
        
        super().__init__(f"{error_code.code}: {error_code.name} - {self.description}")
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert error to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the error
        """
        return {
            "error_code": self.error_code.code,
            "error_name": self.error_code.name,
            "error_description": self.description,
            "context": self.context,
            "retryable": self.error_code.retryable
        }


def create_error_message(
    message_type: str,
    sender: str,
    error_code: ErrorCode,
    context: Optional[Dict[str, Any]] = None,
    custom_description: Optional[str] = None,
    conversation_id: Optional[str] = None,
    retry_count: int = 0,
    max_retries: int = 3
) -> Dict[str, Any]:
    """
    Create a league.v2 protocol error message.
    
    Args:
        message_type: Error message type ('LEAGUE_ERROR' or 'GAME_ERROR')
        sender: Sender identifier
        error_code: ErrorCode object
        context: Additional error context
        custom_description: Custom error description
        conversation_id: Conversation ID (if applicable)
        retry_count: Current retry attempt number
        max_retries: Maximum retry attempts allowed
        
    Returns:
        Complete error message dictionary
    """
    from .protocol import generate_utc_timestamp
    
    error_msg = {
        "protocol": "league.v2",
        "message_type": message_type,
        "sender": sender,
        "timestamp": generate_utc_timestamp(),
        "error_code": error_code.code,
        "error_name": error_code.name,
        "error_description": custom_description or error_code.description,
        "context": context or {},
        "retryable": error_code.retryable
    }
    
    if conversation_id:
        error_msg["conversation_id"] = conversation_id
    
    if error_code.retryable:
        error_msg["retry_count"] = retry_count
        error_msg["max_retries"] = max_retries
    
    return error_msg


def create_league_error(
    sender: str,
    error_code: ErrorCode,
    context: Optional[Dict[str, Any]] = None,
    custom_description: Optional[str] = None,
    conversation_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create a LEAGUE_ERROR message.
    
    Args:
        sender: Sender identifier (typically 'league_manager')
        error_code: ErrorCode object
        context: Additional error context
        custom_description: Custom error description
        conversation_id: Conversation ID
        
    Returns:
        League error message dictionary
    """
    return create_error_message(
        "LEAGUE_ERROR",
        sender,
        error_code,
        context,
        custom_description,
        conversation_id
    )


def create_game_error(
    sender: str,
    error_code: ErrorCode,
    match_id: str,
    player_id: Optional[str] = None,
    game_state: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
    custom_description: Optional[str] = None,
    conversation_id: Optional[str] = None,
    retry_count: int = 0,
    max_retries: int = 3
) -> Dict[str, Any]:
    """
    Create a GAME_ERROR message.
    
    Args:
        sender: Sender identifier (typically referee)
        error_code: ErrorCode object
        match_id: Match identifier
        player_id: Player ID if error is player-specific
        game_state: Current game state description
        context: Additional error context
        custom_description: Custom error description
        conversation_id: Conversation ID
        retry_count: Current retry attempt
        max_retries: Maximum retries allowed
        
    Returns:
        Game error message dictionary
    """
    error_context = context or {}
    if player_id:
        error_context["player_id"] = player_id
    if game_state:
        error_context["game_state"] = game_state
    
    error_msg = create_error_message(
        "GAME_ERROR",
        sender,
        error_code,
        error_context,
        custom_description,
        conversation_id,
        retry_count,
        max_retries
    )
    
    error_msg["match_id"] = match_id
    
    return error_msg



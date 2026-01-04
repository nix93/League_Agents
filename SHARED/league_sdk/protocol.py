"""
League.v2 Protocol - Message Envelope Structure.

This module implements the league.v2 protocol envelope with mandatory fields,
validation, and UTC timestamp handling as specified in the protocol documentation.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime
import re


@dataclass
class MessageEnvelope:
    """
    League.v2 protocol message envelope.
    
    All messages in the league.v2 protocol must use this envelope structure
    with mandatory fields for consistency and traceability.
    """
    
    # Mandatory fields
    protocol: str
    message_type: str
    sender: str
    timestamp: str
    conversation_id: str
    
    # Optional fields (context-dependent)
    auth_token: Optional[str] = None
    league_id: Optional[str] = None
    round_id: Optional[int] = None
    match_id: Optional[str] = None
    
    # Message payload
    payload: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate envelope after initialization."""
        self.validate()
    
    def validate(self):
        """
        Validate the envelope structure according to league.v2 protocol.
        
        Raises:
            ValueError: If any validation fails
        """
        # Validate protocol version
        if self.protocol != "league.v2":
            raise ValueError(f"Invalid protocol version: {self.protocol}. Must be 'league.v2'")
        
        # Validate message_type
        if not self.message_type:
            raise ValueError("message_type is required")
        
        # Validate sender format
        if not self._validate_sender_format(self.sender):
            raise ValueError(
                f"Invalid sender format: {self.sender}. "
                "Must be 'league_manager' or 'type:id' (e.g., 'player:P01', 'referee:REF01')"
            )
        
        # Validate timestamp (must be UTC)
        if not self._validate_utc_timestamp(self.timestamp):
            raise ValueError(
                f"Invalid timestamp: {self.timestamp}. "
                "Must be ISO 8601 format with UTC timezone (ending in 'Z' or '+00:00')"
            )
        
        # Validate conversation_id
        if not self.conversation_id:
            raise ValueError("conversation_id is required")
    
    @staticmethod
    def _validate_sender_format(sender: str) -> bool:
        """
        Validate sender format.
        
        Valid formats:
        - 'league_manager'
        - 'player:P01'
        - 'referee:REF01'
        
        Args:
            sender: Sender string to validate
            
        Returns:
            True if valid, False otherwise
        """
        if sender == "league_manager":
            return True
        
        # Pattern: type:id
        pattern = r'^(player|referee):[A-Z0-9]+$'
        return bool(re.match(pattern, sender))
    
    @staticmethod
    def _validate_utc_timestamp(timestamp: str) -> bool:
        """
        Validate that timestamp is in UTC format.
        
        Valid formats:
        - 2025-01-15T10:30:00Z
        - 2025-01-15T10:30:00.123Z
        - 2025-01-15T10:30:00+00:00
        
        Invalid formats:
        - 2025-01-15T10:30:00+02:00 (non-UTC timezone)
        - 2025-01-15T10:30:00 (no timezone)
        - 2025-01-15 10:30:00Z (wrong format - space instead of T)
        
        Args:
            timestamp: Timestamp string to validate
            
        Returns:
            True if valid UTC timestamp, False otherwise
        """
        # Must contain 'T' separator
        if 'T' not in timestamp:
            return False
        
        # Check for Z suffix (UTC)
        if timestamp.endswith('Z'):
            # Try to parse to ensure valid format
            try:
                datetime.fromisoformat(timestamp[:-1])
                return True
            except ValueError:
                return False
        
        # Check for +00:00 suffix (UTC)
        if timestamp.endswith('+00:00'):
            try:
                datetime.fromisoformat(timestamp)
                return True
            except ValueError:
                return False
        
        # Any other format is invalid
        return False
    
    @classmethod
    def create(
        cls,
        message_type: str,
        sender: str,
        conversation_id: str,
        payload: Optional[Dict[str, Any]] = None,
        auth_token: Optional[str] = None,
        league_id: Optional[str] = None,
        round_id: Optional[int] = None,
        match_id: Optional[str] = None,
    ) -> 'MessageEnvelope':
        """
        Create a new message envelope with automatic timestamp generation.
        
        Args:
            message_type: Type of message (e.g., 'GAME_INVITATION')
            sender: Sender identifier
            conversation_id: Unique conversation identifier
            payload: Message payload data
            auth_token: Authentication token (optional)
            league_id: League identifier (optional)
            round_id: Round identifier (optional)
            match_id: Match identifier (optional)
            
        Returns:
            Validated MessageEnvelope instance
        """
        timestamp = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
        
        return cls(
            protocol="league.v2",
            message_type=message_type,
            sender=sender,
            timestamp=timestamp,
            conversation_id=conversation_id,
            auth_token=auth_token,
            league_id=league_id,
            round_id=round_id,
            match_id=match_id,
            payload=payload or {}
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert envelope to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the envelope
        """
        result = {
            "protocol": self.protocol,
            "message_type": self.message_type,
            "sender": self.sender,
            "timestamp": self.timestamp,
            "conversation_id": self.conversation_id,
        }
        
        # Add optional fields if present
        if self.auth_token is not None:
            result["auth_token"] = self.auth_token
        if self.league_id is not None:
            result["league_id"] = self.league_id
        if self.round_id is not None:
            result["round_id"] = self.round_id
        if self.match_id is not None:
            result["match_id"] = self.match_id
        
        # Add payload
        if self.payload:
            result["payload"] = self.payload
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MessageEnvelope':
        """
        Create envelope from dictionary.
        
        Args:
            data: Dictionary containing envelope fields
            
        Returns:
            MessageEnvelope instance
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ['protocol', 'message_type', 'sender', 'timestamp', 'conversation_id']
        missing = [f for f in required_fields if f not in data]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")
        
        return cls(
            protocol=data['protocol'],
            message_type=data['message_type'],
            sender=data['sender'],
            timestamp=data['timestamp'],
            conversation_id=data['conversation_id'],
            auth_token=data.get('auth_token'),
            league_id=data.get('league_id'),
            round_id=data.get('round_id'),
            match_id=data.get('match_id'),
            payload=data.get('payload', {})
        )


def generate_utc_timestamp() -> str:
    """
    Generate current UTC timestamp in league.v2 format.
    
    Returns:
        ISO 8601 timestamp with Z suffix (e.g., '2025-01-15T10:30:00.123Z')
    """
    return datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


def validate_timestamp_is_utc(timestamp: str) -> bool:
    """
    Validate that a timestamp is in UTC format.
    
    Args:
        timestamp: Timestamp string to validate
        
    Returns:
        True if valid UTC timestamp, False otherwise
    """
    return MessageEnvelope._validate_utc_timestamp(timestamp)


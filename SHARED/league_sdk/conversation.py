"""
Conversation ID Tracking for League.v2 Protocol.

This module manages conversation IDs to track related messages
and maintain conversation context throughout agent interactions.
"""

import secrets
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class ConversationType(Enum):
    """Types of conversations in the league system."""
    REGISTRATION = "reg"
    MATCH = "match"
    ROUND = "round"
    GENERAL = "gen"


@dataclass
class ConversationContext:
    """
    Context information for a conversation.
    
    Tracks metadata and message history for a conversation thread.
    """
    conversation_id: str
    conversation_type: ConversationType
    created_at: datetime
    participants: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    message_count: int = 0
    last_activity: Optional[datetime] = None
    
    def add_message(self):
        """Record that a message was added to this conversation."""
        self.message_count += 1
        self.last_activity = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "conversation_id": self.conversation_id,
            "conversation_type": self.conversation_type.value,
            "created_at": self.created_at.isoformat(),
            "participants": self.participants,
            "metadata": self.metadata,
            "message_count": self.message_count,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None
        }


class ConversationManager:
    """
    Manages conversation IDs and conversation context.
    
    Generates unique conversation IDs following the league protocol format
    and tracks conversation history.
    """
    
    def __init__(self):
        """Initialize conversation manager."""
        self._conversations: Dict[str, ConversationContext] = {}
        self._sequence_counters: Dict[str, int] = {}
    
    def generate_conversation_id(
        self,
        conversation_type: ConversationType,
        prefix: Optional[str] = None,
        use_sequence: bool = True
    ) -> str:
        """
        Generate a unique conversation ID.
        
        Format options:
        - With sequence: conv-{type}-{prefix}-{seq}
        - With random: conv-{type}-{prefix}-{random}
        - Simple: conv-{type}-{random}
        
        Args:
            conversation_type: Type of conversation
            prefix: Optional prefix (e.g., 'r1m1' for round 1 match 1, 'p01' for player 01)
            use_sequence: If True, use sequential numbering; if False, use random suffix
            
        Returns:
            Unique conversation ID string
            
        Examples:
            - conv-match-r1m1-001 (Round 1, Match 1, sequence 1)
            - conv-reg-p01-001 (Registration for player P01)
            - conv-round-r2-003 (Round 2 conversation, sequence 3)
            - conv-gen-a3b4c5 (General conversation with random ID)
        """
        type_str = conversation_type.value
        
        if prefix:
            key = f"{type_str}-{prefix}"
        else:
            key = type_str
        
        if use_sequence:
            # Increment sequence counter
            self._sequence_counters[key] = self._sequence_counters.get(key, 0) + 1
            sequence = self._sequence_counters[key]
            suffix = f"{sequence:03d}"
        else:
            # Generate random suffix
            suffix = secrets.token_hex(3)
        
        if prefix:
            conv_id = f"conv-{type_str}-{prefix}-{suffix}"
        else:
            conv_id = f"conv-{type_str}-{suffix}"
        
        return conv_id
    
    def generate_registration_id(self, agent_id: str) -> str:
        """
        Generate conversation ID for agent registration.
        
        Args:
            agent_id: Agent identifier (e.g., 'p01', 'ref01')
            
        Returns:
            Conversation ID (e.g., 'conv-reg-p01-001')
        """
        return self.generate_conversation_id(
            ConversationType.REGISTRATION,
            prefix=agent_id.lower(),
            use_sequence=True
        )
    
    def generate_match_id(self, round_id: int, match_num: int, sequence: Optional[int] = None) -> str:
        """
        Generate conversation ID for a match.
        
        Args:
            round_id: Round number
            match_num: Match number within the round
            sequence: Optional specific sequence number
            
        Returns:
            Conversation ID (e.g., 'conv-match-r1m1-001')
        """
        prefix = f"r{round_id}m{match_num}"
        
        if sequence is not None:
            # Use specific sequence number
            return f"conv-match-{prefix}-{sequence:03d}"
        
        return self.generate_conversation_id(
            ConversationType.MATCH,
            prefix=prefix,
            use_sequence=True
        )
    
    def generate_round_id(self, round_id: int) -> str:
        """
        Generate conversation ID for round-level communication.
        
        Args:
            round_id: Round number
            
        Returns:
            Conversation ID (e.g., 'conv-round-r2-001')
        """
        prefix = f"r{round_id}"
        return self.generate_conversation_id(
            ConversationType.ROUND,
            prefix=prefix,
            use_sequence=True
        )
    
    def generate_general_id(self) -> str:
        """
        Generate conversation ID for general communication.
        
        Returns:
            Conversation ID (e.g., 'conv-gen-a3b4c5')
        """
        return self.generate_conversation_id(
            ConversationType.GENERAL,
            use_sequence=False
        )
    
    def create_conversation(
        self,
        conversation_id: str,
        conversation_type: ConversationType,
        participants: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ConversationContext:
        """
        Create a new conversation context.
        
        Args:
            conversation_id: Unique conversation identifier
            conversation_type: Type of conversation
            participants: List of participant identifiers
            metadata: Additional conversation metadata
            
        Returns:
            Created ConversationContext
        """
        context = ConversationContext(
            conversation_id=conversation_id,
            conversation_type=conversation_type,
            created_at=datetime.utcnow(),
            participants=participants or [],
            metadata=metadata or {}
        )
        
        self._conversations[conversation_id] = context
        return context
    
    def get_conversation(self, conversation_id: str) -> Optional[ConversationContext]:
        """
        Get conversation context by ID.
        
        Args:
            conversation_id: Conversation identifier
            
        Returns:
            ConversationContext if found, None otherwise
        """
        return self._conversations.get(conversation_id)
    
    def update_conversation(
        self,
        conversation_id: str,
        participants: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update conversation context.
        
        Args:
            conversation_id: Conversation identifier
            participants: New list of participants (replaces existing)
            metadata: Metadata to merge with existing
            
        Returns:
            True if conversation was updated, False if not found
        """
        context = self._conversations.get(conversation_id)
        if not context:
            return False
        
        if participants is not None:
            context.participants = participants
        
        if metadata is not None:
            context.metadata.update(metadata)
        
        context.last_activity = datetime.utcnow()
        return True
    
    def add_participant(self, conversation_id: str, participant: str) -> bool:
        """
        Add a participant to a conversation.
        
        Args:
            conversation_id: Conversation identifier
            participant: Participant identifier to add
            
        Returns:
            True if participant was added, False if conversation not found
        """
        context = self._conversations.get(conversation_id)
        if not context:
            return False
        
        if participant not in context.participants:
            context.participants.append(participant)
            context.last_activity = datetime.utcnow()
        
        return True
    
    def record_message(self, conversation_id: str) -> bool:
        """
        Record that a message was sent in a conversation.
        
        Args:
            conversation_id: Conversation identifier
            
        Returns:
            True if recorded, False if conversation not found
        """
        context = self._conversations.get(conversation_id)
        if not context:
            return False
        
        context.add_message()
        return True
    
    def get_active_conversations(
        self,
        conversation_type: Optional[ConversationType] = None,
        participant: Optional[str] = None
    ) -> List[ConversationContext]:
        """
        Get list of active conversations.
        
        Args:
            conversation_type: Filter by conversation type (optional)
            participant: Filter by participant (optional)
            
        Returns:
            List of matching ConversationContext objects
        """
        conversations = list(self._conversations.values())
        
        if conversation_type:
            conversations = [
                c for c in conversations
                if c.conversation_type == conversation_type
            ]
        
        if participant:
            conversations = [
                c for c in conversations
                if participant in c.participants
            ]
        
        return conversations
    
    def clear_old_conversations(self, days: int = 7) -> int:
        """
        Remove conversations older than specified days.
        
        Args:
            days: Number of days (conversations older than this are removed)
            
        Returns:
            Number of conversations removed
        """
        cutoff = datetime.utcnow() - timedelta(days=days)
        to_remove = []
        
        for conv_id, context in self._conversations.items():
            last_activity = context.last_activity or context.created_at
            if last_activity < cutoff:
                to_remove.append(conv_id)
        
        for conv_id in to_remove:
            del self._conversations[conv_id]
        
        return len(to_remove)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about conversations.
        
        Returns:
            Dictionary with conversation statistics
        """
        total = len(self._conversations)
        by_type = {}
        
        for context in self._conversations.values():
            type_name = context.conversation_type.value
            by_type[type_name] = by_type.get(type_name, 0) + 1
        
        total_messages = sum(c.message_count for c in self._conversations.values())
        
        return {
            "total_conversations": total,
            "by_type": by_type,
            "total_messages": total_messages
        }


# Global conversation manager instance
_global_conversation_manager: Optional[ConversationManager] = None


def get_conversation_manager() -> ConversationManager:
    """
    Get or create the global conversation manager instance.
    
    Returns:
        ConversationManager instance
    """
    global _global_conversation_manager
    if _global_conversation_manager is None:
        _global_conversation_manager = ConversationManager()
    return _global_conversation_manager


def generate_conversation_id(
    conversation_type: ConversationType,
    prefix: Optional[str] = None,
    use_sequence: bool = True
) -> str:
    """
    Convenience function to generate a conversation ID using global manager.
    
    Args:
        conversation_type: Type of conversation
        prefix: Optional prefix
        use_sequence: Whether to use sequential numbering
        
    Returns:
        Unique conversation ID
    """
    manager = get_conversation_manager()
    return manager.generate_conversation_id(conversation_type, prefix, use_sequence)


def parse_conversation_id(conversation_id: str) -> Dict[str, str]:
    """
    Parse a conversation ID to extract its components.
    
    Args:
        conversation_id: Conversation ID to parse (e.g., 'conv-match-r1m1-001')
        
    Returns:
        Dictionary with parsed components
        
    Example:
        >>> parse_conversation_id('conv-match-r1m1-001')
        {'prefix': 'conv', 'type': 'match', 'context': 'r1m1', 'sequence': '001'}
    """
    parts = conversation_id.split('-')
    
    result = {
        'prefix': parts[0] if len(parts) > 0 else '',
        'type': parts[1] if len(parts) > 1 else '',
        'context': '',
        'sequence': ''
    }
    
    if len(parts) == 3:
        # Format: conv-type-seq
        result['sequence'] = parts[2]
    elif len(parts) == 4:
        # Format: conv-type-context-seq
        result['context'] = parts[2]
        result['sequence'] = parts[3]
    
    return result


# Import timedelta here to avoid issues at the top
from datetime import timedelta


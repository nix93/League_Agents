"""
Tests for conversation ID tracking and management.
"""

import pytest
from datetime import datetime, timedelta
from SHARED.league_sdk.conversation import (
    ConversationManager,
    ConversationType,
    ConversationContext,
    generate_conversation_id,
    parse_conversation_id
)


class TestConversationManager:
    """Test ConversationManager functionality."""
    
    def test_generate_registration_id(self):
        """Test generating registration conversation ID."""
        manager = ConversationManager()
        
        conv_id = manager.generate_registration_id("p01")
        
        assert conv_id.startswith("conv-reg-p01-")
        assert len(conv_id) > 15
    
    def test_generate_match_id(self):
        """Test generating match conversation ID."""
        manager = ConversationManager()
        
        conv_id = manager.generate_match_id(round_id=1, match_num=1)
        
        assert conv_id.startswith("conv-match-r1m1-")
        assert "001" in conv_id
    
    def test_generate_match_id_with_sequence(self):
        """Test generating match ID with specific sequence."""
        manager = ConversationManager()
        
        conv_id = manager.generate_match_id(round_id=2, match_num=3, sequence=5)
        
        assert conv_id == "conv-match-r2m3-005"
    
    def test_generate_round_id(self):
        """Test generating round conversation ID."""
        manager = ConversationManager()
        
        conv_id = manager.generate_round_id(round_id=2)
        
        assert conv_id.startswith("conv-round-r2-")
    
    def test_generate_general_id(self):
        """Test generating general conversation ID."""
        manager = ConversationManager()
        
        conv_id = manager.generate_general_id()
        
        assert conv_id.startswith("conv-gen-")
        assert len(conv_id) > 10
    
    def test_sequential_numbering(self):
        """Test sequential numbering in conversation IDs."""
        manager = ConversationManager()
        
        id1 = manager.generate_match_id(1, 1)
        id2 = manager.generate_match_id(1, 1)
        id3 = manager.generate_match_id(1, 1)
        
        assert "001" in id1
        assert "002" in id2
        assert "003" in id3
    
    def test_create_conversation(self):
        """Test creating a conversation context."""
        manager = ConversationManager()
        
        context = manager.create_conversation(
            "conv-match-r1m1-001",
            ConversationType.MATCH,
            participants=["player:P01", "player:P02", "referee:REF01"],
            metadata={"game_type": "even_odd"}
        )
        
        assert context.conversation_id == "conv-match-r1m1-001"
        assert context.conversation_type == ConversationType.MATCH
        assert len(context.participants) == 3
        assert context.metadata["game_type"] == "even_odd"
        assert context.message_count == 0
    
    def test_get_conversation(self):
        """Test retrieving conversation context."""
        manager = ConversationManager()
        
        manager.create_conversation(
            "conv-test-001",
            ConversationType.GENERAL
        )
        
        context = manager.get_conversation("conv-test-001")
        
        assert context is not None
        assert context.conversation_id == "conv-test-001"
    
    def test_get_nonexistent_conversation(self):
        """Test retrieving non-existent conversation."""
        manager = ConversationManager()
        
        context = manager.get_conversation("conv-nonexistent-001")
        
        assert context is None
    
    def test_update_conversation(self):
        """Test updating conversation context."""
        manager = ConversationManager()
        
        manager.create_conversation(
            "conv-test-001",
            ConversationType.GENERAL,
            participants=["player:P01"]
        )
        
        success = manager.update_conversation(
            "conv-test-001",
            participants=["player:P01", "player:P02"],
            metadata={"status": "active"}
        )
        
        assert success is True
        
        context = manager.get_conversation("conv-test-001")
        assert len(context.participants) == 2
        assert context.metadata["status"] == "active"
    
    def test_add_participant(self):
        """Test adding participant to conversation."""
        manager = ConversationManager()
        
        manager.create_conversation(
            "conv-test-001",
            ConversationType.GENERAL,
            participants=["player:P01"]
        )
        
        success = manager.add_participant("conv-test-001", "player:P02")
        
        assert success is True
        
        context = manager.get_conversation("conv-test-001")
        assert "player:P02" in context.participants
    
    def test_add_duplicate_participant(self):
        """Test adding duplicate participant doesn't duplicate."""
        manager = ConversationManager()
        
        manager.create_conversation(
            "conv-test-001",
            ConversationType.GENERAL,
            participants=["player:P01"]
        )
        
        manager.add_participant("conv-test-001", "player:P01")
        
        context = manager.get_conversation("conv-test-001")
        assert context.participants.count("player:P01") == 1
    
    def test_record_message(self):
        """Test recording messages in conversation."""
        manager = ConversationManager()
        
        manager.create_conversation(
            "conv-test-001",
            ConversationType.GENERAL
        )
        
        assert manager.record_message("conv-test-001") is True
        assert manager.record_message("conv-test-001") is True
        
        context = manager.get_conversation("conv-test-001")
        assert context.message_count == 2
        assert context.last_activity is not None
    
    def test_get_active_conversations_all(self):
        """Test getting all active conversations."""
        manager = ConversationManager()
        
        manager.create_conversation("conv-match-r1m1-001", ConversationType.MATCH)
        manager.create_conversation("conv-reg-p01-001", ConversationType.REGISTRATION)
        manager.create_conversation("conv-gen-001", ConversationType.GENERAL)
        
        conversations = manager.get_active_conversations()
        
        assert len(conversations) == 3
    
    def test_get_active_conversations_by_type(self):
        """Test getting conversations by type."""
        manager = ConversationManager()
        
        manager.create_conversation("conv-match-r1m1-001", ConversationType.MATCH)
        manager.create_conversation("conv-match-r1m2-001", ConversationType.MATCH)
        manager.create_conversation("conv-reg-p01-001", ConversationType.REGISTRATION)
        
        conversations = manager.get_active_conversations(
            conversation_type=ConversationType.MATCH
        )
        
        assert len(conversations) == 2
        assert all(c.conversation_type == ConversationType.MATCH for c in conversations)
    
    def test_get_active_conversations_by_participant(self):
        """Test getting conversations by participant."""
        manager = ConversationManager()
        
        manager.create_conversation(
            "conv-match-r1m1-001",
            ConversationType.MATCH,
            participants=["player:P01", "player:P02"]
        )
        manager.create_conversation(
            "conv-match-r1m2-001",
            ConversationType.MATCH,
            participants=["player:P01", "player:P03"]
        )
        manager.create_conversation(
            "conv-match-r1m3-001",
            ConversationType.MATCH,
            participants=["player:P02", "player:P03"]
        )
        
        conversations = manager.get_active_conversations(participant="player:P01")
        
        assert len(conversations) == 2
    
    def test_get_statistics(self):
        """Test getting conversation statistics."""
        manager = ConversationManager()
        
        manager.create_conversation("conv-match-r1m1-001", ConversationType.MATCH)
        manager.create_conversation("conv-match-r1m2-001", ConversationType.MATCH)
        manager.create_conversation("conv-reg-p01-001", ConversationType.REGISTRATION)
        
        manager.record_message("conv-match-r1m1-001")
        manager.record_message("conv-match-r1m1-001")
        manager.record_message("conv-reg-p01-001")
        
        stats = manager.get_statistics()
        
        assert stats["total_conversations"] == 3
        assert stats["by_type"]["match"] == 2
        assert stats["by_type"]["reg"] == 1
        assert stats["total_messages"] == 3


class TestConversationContext:
    """Test ConversationContext dataclass."""
    
    def test_add_message(self):
        """Test adding message updates count and activity."""
        context = ConversationContext(
            conversation_id="conv-test-001",
            conversation_type=ConversationType.GENERAL,
            created_at=datetime.utcnow()
        )
        
        assert context.message_count == 0
        assert context.last_activity is None
        
        context.add_message()
        
        assert context.message_count == 1
        assert context.last_activity is not None
    
    def test_to_dict(self):
        """Test converting context to dictionary."""
        context = ConversationContext(
            conversation_id="conv-test-001",
            conversation_type=ConversationType.MATCH,
            created_at=datetime.utcnow(),
            participants=["player:P01", "player:P02"],
            metadata={"game_type": "even_odd"}
        )
        
        data = context.to_dict()
        
        assert data["conversation_id"] == "conv-test-001"
        assert data["conversation_type"] == "match"
        assert len(data["participants"]) == 2
        assert data["metadata"]["game_type"] == "even_odd"


class TestParseConversationId:
    """Test conversation ID parsing."""
    
    def test_parse_simple_format(self):
        """Test parsing simple format (conv-type-seq)."""
        result = parse_conversation_id("conv-gen-001")
        
        assert result["prefix"] == "conv"
        assert result["type"] == "gen"
        assert result["sequence"] == "001"
        assert result["context"] == ""
    
    def test_parse_full_format(self):
        """Test parsing full format (conv-type-context-seq)."""
        result = parse_conversation_id("conv-match-r1m1-005")
        
        assert result["prefix"] == "conv"
        assert result["type"] == "match"
        assert result["context"] == "r1m1"
        assert result["sequence"] == "005"
    
    def test_parse_registration_format(self):
        """Test parsing registration format."""
        result = parse_conversation_id("conv-reg-p01-002")
        
        assert result["prefix"] == "conv"
        assert result["type"] == "reg"
        assert result["context"] == "p01"
        assert result["sequence"] == "002"


class TestConversationIdUniqueness:
    """Test conversation ID uniqueness."""
    
    def test_sequential_ids_are_unique(self):
        """Test that sequential IDs are unique."""
        manager = ConversationManager()
        
        ids = [manager.generate_match_id(1, 1) for _ in range(10)]
        
        assert len(set(ids)) == 10
    
    def test_random_ids_are_unique(self):
        """Test that random IDs are unique."""
        manager = ConversationManager()
        
        ids = [manager.generate_general_id() for _ in range(100)]
        
        assert len(set(ids)) == 100


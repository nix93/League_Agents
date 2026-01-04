"""
Tests for league.v2 authentication system.
"""

import pytest
from datetime import datetime, timedelta
from league_sdk.auth import (
    TokenManager,
    AuthToken,
    generate_token,
    validate_token,
    extract_agent_id_from_sender,
    extract_agent_type_from_sender
)


class TestTokenManager:
    """Test TokenManager functionality."""
    
    def test_generate_token(self):
        """Test token generation."""
        manager = TokenManager(ttl_hours=24)
        token = manager.generate_token("player", "P01")
        
        assert token.startswith("tok_player_")
        assert len(token) > 20
    
    def test_token_format(self):
        """Test token follows correct format."""
        manager = TokenManager()
        
        player_token = manager.generate_token("player", "P01")
        assert player_token.startswith("tok_player_")
        
        referee_token = manager.generate_token("referee", "REF01")
        assert referee_token.startswith("tok_referee_")
    
    def test_validate_token_valid(self):
        """Test validating a valid token."""
        manager = TokenManager(ttl_hours=24)
        token = manager.generate_token("player", "P01")
        
        assert manager.validate_token(token) is True
    
    def test_validate_token_invalid(self):
        """Test validating an invalid token."""
        manager = TokenManager()
        
        assert manager.validate_token("invalid_token") is False
        assert manager.validate_token("tok_player_nonexistent") is False
    
    def test_token_expiration(self):
        """Test token expiration."""
        manager = TokenManager(ttl_hours=0)  # Expire immediately
        token = manager.generate_token("player", "P01")
        
        # Token should be expired
        auth_token = manager.get_token_info(token)
        assert auth_token is not None
        
        # Manually expire it by setting past expiration
        auth_token.expires_at = datetime.utcnow() - timedelta(hours=1)
        
        assert manager.validate_token(token) is False
    
    def test_get_token_info(self):
        """Test retrieving token information."""
        manager = TokenManager()
        token = manager.generate_token("player", "P01")
        
        info = manager.get_token_info(token)
        
        assert info is not None
        assert info.agent_type == "player"
        assert info.agent_id == "P01"
        assert info.token == token
    
    def test_get_agent_token(self):
        """Test retrieving token by agent ID."""
        manager = TokenManager()
        token = manager.generate_token("player", "P01")
        
        retrieved = manager.get_agent_token("P01")
        assert retrieved == token
    
    def test_revoke_token(self):
        """Test token revocation."""
        manager = TokenManager()
        token = manager.generate_token("player", "P01")
        
        assert manager.validate_token(token) is True
        
        revoked = manager.revoke_token(token)
        assert revoked is True
        assert manager.validate_token(token) is False
    
    def test_revoke_agent_tokens(self):
        """Test revoking all tokens for an agent."""
        manager = TokenManager()
        token = manager.generate_token("player", "P01")
        
        assert manager.validate_token(token) is True
        
        revoked = manager.revoke_agent_tokens("P01")
        assert revoked is True
        assert manager.validate_token(token) is False
    
    def test_get_agent_id_from_token(self):
        """Test extracting agent ID from token."""
        manager = TokenManager()
        token = manager.generate_token("player", "P01")
        
        agent_id = manager.get_agent_id_from_token(token)
        assert agent_id == "P01"
    
    def test_get_agent_type_from_token(self):
        """Test extracting agent type from token."""
        manager = TokenManager()
        token = manager.generate_token("referee", "REF01")
        
        agent_type = manager.get_agent_type_from_token(token)
        assert agent_type == "referee"
    
    def test_cleanup_expired_tokens(self):
        """Test cleaning up expired tokens."""
        manager = TokenManager(ttl_hours=0)
        
        # Generate some tokens
        token1 = manager.generate_token("player", "P01")
        token2 = manager.generate_token("player", "P02")
        
        # Expire them manually
        for token in [token1, token2]:
            info = manager.get_token_info(token)
            info.expires_at = datetime.utcnow() - timedelta(hours=1)
        
        # Cleanup
        removed = manager.cleanup_expired_tokens()
        assert removed == 2
        assert manager.validate_token(token1) is False
        assert manager.validate_token(token2) is False


class TestAuthToken:
    """Test AuthToken dataclass."""
    
    def test_is_expired(self):
        """Test checking if token is expired."""
        token = AuthToken(
            token="tok_player_abc123",
            agent_type="player",
            agent_id="P01",
            issued_at=datetime.utcnow() - timedelta(hours=25),
            expires_at=datetime.utcnow() - timedelta(hours=1)
        )
        
        assert token.is_expired() is True
    
    def test_is_valid(self):
        """Test checking if token is valid."""
        token = AuthToken(
            token="tok_player_abc123",
            agent_type="player",
            agent_id="P01",
            issued_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        
        assert token.is_valid() is True


class TestSenderParsing:
    """Test sender string parsing utilities."""
    
    def test_extract_agent_id_from_sender(self):
        """Test extracting agent ID from sender string."""
        assert extract_agent_id_from_sender("player:P01") == "P01"
        assert extract_agent_id_from_sender("referee:REF01") == "REF01"
        assert extract_agent_id_from_sender("league_manager") == "league_manager"
        assert extract_agent_id_from_sender("invalid") is None
    
    def test_extract_agent_type_from_sender(self):
        """Test extracting agent type from sender string."""
        assert extract_agent_type_from_sender("player:P01") == "player"
        assert extract_agent_type_from_sender("referee:REF01") == "referee"
        assert extract_agent_type_from_sender("league_manager") == "league_manager"
        assert extract_agent_type_from_sender("invalid") is None


class TestTokenUniqueness:
    """Test that generated tokens are unique."""
    
    def test_token_uniqueness(self):
        """Test that multiple tokens for same agent are different."""
        manager = TokenManager()
        
        # Generate multiple tokens for same agent
        tokens = [manager.generate_token("player", "P01") for _ in range(10)]
        
        # All tokens should be unique
        assert len(set(tokens)) == 10
    
    def test_token_uniqueness_different_agents(self):
        """Test that tokens for different agents are different."""
        manager = TokenManager()
        
        token1 = manager.generate_token("player", "P01")
        token2 = manager.generate_token("player", "P02")
        token3 = manager.generate_token("referee", "REF01")
        
        assert token1 != token2
        assert token1 != token3
        assert token2 != token3


class TestTokenOverwrite:
    """Test token overwriting behavior."""
    
    def test_new_token_overwrites_old(self):
        """Test that generating new token overwrites the old one."""
        manager = TokenManager()
        
        token1 = manager.generate_token("player", "P01")
        token2 = manager.generate_token("player", "P01")
        
        # Second token should be different
        assert token1 != token2
        
        # Old token should still be valid (not automatically revoked)
        assert manager.validate_token(token1) is True
        
        # But agent lookup should return new token
        assert manager.get_agent_token("P01") == token2


"""
Authentication System for League.v2 Protocol.

This module implements token generation, validation, and management
for secure agent authentication in the league system.
"""

import secrets
import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional, Dict
from pathlib import Path


@dataclass
class AuthToken:
    """Authentication token structure."""
    token: str
    agent_type: str
    agent_id: str
    issued_at: datetime
    expires_at: datetime
    
    def is_expired(self) -> bool:
        """Check if token has expired."""
        return datetime.utcnow() > self.expires_at
    
    def is_valid(self) -> bool:
        """Check if token is still valid."""
        return not self.is_expired()


class TokenManager:
    """
    Manages authentication tokens for league agents.
    
    Tokens follow the format: tok_{agent_type}_{random_hash}
    """
    
    def __init__(self, ttl_hours: int = 24):
        """
        Initialize token manager.
        
        Args:
            ttl_hours: Time-to-live for tokens in hours
        """
        self.ttl_hours = ttl_hours
        self._tokens: Dict[str, AuthToken] = {}  # token -> AuthToken
        self._agent_tokens: Dict[str, str] = {}  # agent_id -> token
    
    def generate_token(self, agent_type: str, agent_id: str) -> str:
        """
        Generate a new authentication token for an agent.
        
        Args:
            agent_type: Type of agent ('player', 'referee', 'league_manager')
            agent_id: Unique identifier for the agent
            
        Returns:
            Generated token string (format: tok_{type}_{hash})
        """
        # Generate random hash
        random_bytes = secrets.token_bytes(32)
        hash_str = hashlib.sha256(random_bytes).hexdigest()[:32]
        
        # Format: tok_{agent_type}_{hash}
        token = f"tok_{agent_type}_{hash_str}"
        
        # Calculate expiration
        issued_at = datetime.utcnow()
        expires_at = issued_at + timedelta(hours=self.ttl_hours)
        
        # Store token
        auth_token = AuthToken(
            token=token,
            agent_type=agent_type,
            agent_id=agent_id,
            issued_at=issued_at,
            expires_at=expires_at
        )
        
        self._tokens[token] = auth_token
        self._agent_tokens[agent_id] = token
        
        return token
    
    def validate_token(self, token: str) -> bool:
        """
        Validate that a token exists and is not expired.
        
        Args:
            token: Token string to validate
            
        Returns:
            True if token is valid, False otherwise
        """
        if token not in self._tokens:
            return False
        
        auth_token = self._tokens[token]
        return auth_token.is_valid()
    
    def get_token_info(self, token: str) -> Optional[AuthToken]:
        """
        Get information about a token.
        
        Args:
            token: Token string
            
        Returns:
            AuthToken object if token exists, None otherwise
        """
        return self._tokens.get(token)
    
    def get_agent_token(self, agent_id: str) -> Optional[str]:
        """
        Get the current token for an agent.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            Token string if agent has a token, None otherwise
        """
        return self._agent_tokens.get(agent_id)
    
    def revoke_token(self, token: str) -> bool:
        """
        Revoke a token.
        
        Args:
            token: Token to revoke
            
        Returns:
            True if token was revoked, False if token didn't exist
        """
        if token not in self._tokens:
            return False
        
        auth_token = self._tokens[token]
        agent_id = auth_token.agent_id
        
        del self._tokens[token]
        if agent_id in self._agent_tokens:
            del self._agent_tokens[agent_id]
        
        return True
    
    def revoke_agent_tokens(self, agent_id: str) -> bool:
        """
        Revoke all tokens for an agent.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            True if any tokens were revoked, False otherwise
        """
        if agent_id not in self._agent_tokens:
            return False
        
        token = self._agent_tokens[agent_id]
        return self.revoke_token(token)
    
    def cleanup_expired_tokens(self) -> int:
        """
        Remove all expired tokens from storage.
        
        Returns:
            Number of tokens removed
        """
        expired_tokens = [
            token for token, auth_token in self._tokens.items()
            if auth_token.is_expired()
        ]
        
        for token in expired_tokens:
            self.revoke_token(token)
        
        return len(expired_tokens)
    
    def get_agent_id_from_token(self, token: str) -> Optional[str]:
        """
        Extract agent ID from a valid token.
        
        Args:
            token: Token string
            
        Returns:
            Agent ID if token is valid, None otherwise
        """
        if not self.validate_token(token):
            return None
        
        auth_token = self._tokens[token]
        return auth_token.agent_id
    
    def get_agent_type_from_token(self, token: str) -> Optional[str]:
        """
        Extract agent type from a valid token.
        
        Args:
            token: Token string
            
        Returns:
            Agent type if token is valid, None otherwise
        """
        if not self.validate_token(token):
            return None
        
        auth_token = self._tokens[token]
        return auth_token.agent_type


# Global token manager instance (can be initialized by each agent)
_global_token_manager: Optional[TokenManager] = None


def get_token_manager(ttl_hours: int = 24) -> TokenManager:
    """
    Get or create the global token manager instance.
    
    Args:
        ttl_hours: Time-to-live for tokens in hours
        
    Returns:
        TokenManager instance
    """
    global _global_token_manager
    if _global_token_manager is None:
        _global_token_manager = TokenManager(ttl_hours=ttl_hours)
    return _global_token_manager


def generate_token(agent_type: str, agent_id: str) -> str:
    """
    Convenience function to generate a token using global manager.
    
    Args:
        agent_type: Type of agent
        agent_id: Agent identifier
        
    Returns:
        Generated token string
    """
    manager = get_token_manager()
    return manager.generate_token(agent_type, agent_id)


def validate_token(token: str) -> bool:
    """
    Convenience function to validate a token using global manager.
    
    Args:
        token: Token to validate
        
    Returns:
        True if valid, False otherwise
    """
    manager = get_token_manager()
    return manager.validate_token(token)


def extract_agent_id_from_sender(sender: str) -> Optional[str]:
    """
    Extract agent ID from sender string.
    
    Args:
        sender: Sender string (e.g., 'player:P01', 'referee:REF01', 'league_manager')
        
    Returns:
        Agent ID or None if format is invalid
    """
    if sender == "league_manager":
        return "league_manager"
    
    if ':' in sender:
        parts = sender.split(':', 1)
        if len(parts) == 2:
            return parts[1]
    
    return None


def extract_agent_type_from_sender(sender: str) -> Optional[str]:
    """
    Extract agent type from sender string.
    
    Args:
        sender: Sender string (e.g., 'player:P01', 'referee:REF01', 'league_manager')
        
    Returns:
        Agent type or None if format is invalid
    """
    if sender == "league_manager":
        return "league_manager"
    
    if ':' in sender:
        parts = sender.split(':', 1)
        if len(parts) == 2:
            return parts[0]
    
    return None



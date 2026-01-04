"""
Tests for retry policy and retry logic.
"""

import pytest
import time
from SHARED.league_sdk.retry import (
    RetryPolicy,
    RetryableError,
    with_retry,
    retry_operation,
    RetryManager,
    DEFAULT_NETWORK_POLICY,
    DEFAULT_GAME_POLICY
)


class TestRetryPolicy:
    """Test RetryPolicy configuration."""
    
    def test_default_policy(self):
        """Test default retry policy."""
        policy = RetryPolicy()
        
        assert policy.max_retries == 3
        assert policy.retry_delay_sec == 2.0
        assert policy.backoff_multiplier == 1.5
        assert "E001" in policy.retryable_error_codes
        assert "E009" in policy.retryable_error_codes
    
    def test_custom_policy(self):
        """Test custom retry policy."""
        policy = RetryPolicy(
            max_retries=5,
            retry_delay_sec=1.0,
            backoff_multiplier=2.0,
            retryable_error_codes=["E001"]
        )
        
        assert policy.max_retries == 5
        assert policy.retry_delay_sec == 1.0
        assert policy.backoff_multiplier == 2.0
        assert policy.retryable_error_codes == ["E001"]
    
    def test_is_error_retryable(self):
        """Test checking if error is retryable."""
        policy = RetryPolicy()
        
        assert policy.is_error_retryable("E001") is True
        assert policy.is_error_retryable("E009") is True
        assert policy.is_error_retryable("E003") is False
    
    def test_get_delay(self):
        """Test calculating retry delay."""
        policy = RetryPolicy(retry_delay_sec=2.0, backoff_multiplier=2.0)
        
        assert policy.get_delay(0) == 2.0  # First retry
        assert policy.get_delay(1) == 4.0  # Second retry
        assert policy.get_delay(2) == 8.0  # Third retry


class TestRetryableError:
    """Test RetryableError exception."""
    
    def test_create_retryable_error(self):
        """Test creating a retryable error."""
        error = RetryableError("Connection failed", "E009")
        
        assert str(error) == "Connection failed"
        assert error.error_code == "E009"


class TestWithRetryDecorator:
    """Test with_retry decorator."""
    
    def test_retry_succeeds_first_attempt(self):
        """Test function succeeds on first attempt."""
        call_count = [0]
        
        @with_retry(policy=RetryPolicy(max_retries=3))
        def succeeding_function():
            call_count[0] += 1
            return "success"
        
        result = succeeding_function()
        
        assert result == "success"
        assert call_count[0] == 1
    
    def test_retry_succeeds_after_failures(self):
        """Test function succeeds after retries."""
        call_count = [0]
        
        @with_retry(policy=RetryPolicy(max_retries=3, retry_delay_sec=0.1))
        def eventually_succeeding_function():
            call_count[0] += 1
            if call_count[0] < 3:
                raise RetryableError("Temporary failure", "E001")
            return "success"
        
        result = eventually_succeeding_function()
        
        assert result == "success"
        assert call_count[0] == 3
    
    def test_retry_exhausts_attempts(self):
        """Test function fails after max retries."""
        call_count = [0]
        
        @with_retry(policy=RetryPolicy(max_retries=2, retry_delay_sec=0.1))
        def always_failing_function():
            call_count[0] += 1
            raise RetryableError("Permanent failure", "E001")
        
        with pytest.raises(RetryableError):
            always_failing_function()
        
        assert call_count[0] == 3  # Initial + 2 retries
    
    def test_non_retryable_error_no_retry(self):
        """Test non-retryable error doesn't trigger retries."""
        call_count = [0]
        
        @with_retry(policy=RetryPolicy(max_retries=3, retry_delay_sec=0.1))
        def function_with_validation_error():
            call_count[0] += 1
            raise RetryableError("Validation error", "E003")  # Non-retryable
        
        with pytest.raises(RetryableError):
            function_with_validation_error()
        
        assert call_count[0] == 1  # No retries
    
    def test_regular_exception_no_retry(self):
        """Test regular exceptions don't trigger retries."""
        call_count = [0]
        
        @with_retry(policy=RetryPolicy(max_retries=3))
        def function_with_regular_error():
            call_count[0] += 1
            raise ValueError("Regular error")
        
        with pytest.raises(ValueError):
            function_with_regular_error()
        
        assert call_count[0] == 1  # No retries
    
    def test_retry_callback(self):
        """Test retry callback is called."""
        callback_calls = []
        
        @with_retry(
            policy=RetryPolicy(max_retries=2, retry_delay_sec=0.1),
            on_retry=lambda attempt, error: callback_calls.append(attempt)
        )
        def function_that_retries():
            if len(callback_calls) < 2:
                raise RetryableError("Failure", "E001")
            return "success"
        
        result = function_that_retries()
        
        assert result == "success"
        assert callback_calls == [0, 1]


class TestRetryOperation:
    """Test retry_operation function."""
    
    def test_retry_operation_success(self):
        """Test successful retry operation."""
        def succeeding_func():
            return "success"
        
        result = retry_operation(succeeding_func)
        
        assert result.success is True
        assert result.result == "success"
        assert result.attempts == 1
        assert result.error is None
    
    def test_retry_operation_with_retries(self):
        """Test retry operation with retries."""
        call_count = [0]
        
        def eventually_succeeding_func():
            call_count[0] += 1
            if call_count[0] < 3:
                raise RetryableError("Temporary failure", "E001")
            return "success"
        
        result = retry_operation(
            eventually_succeeding_func,
            policy=RetryPolicy(max_retries=3, retry_delay_sec=0.1)
        )
        
        assert result.success is True
        assert result.result == "success"
        assert result.attempts == 3
    
    def test_retry_operation_failure(self):
        """Test failed retry operation."""
        def always_failing_func():
            raise RetryableError("Permanent failure", "E001")
        
        result = retry_operation(
            always_failing_func,
            policy=RetryPolicy(max_retries=2, retry_delay_sec=0.1)
        )
        
        assert result.success is False
        assert result.error is not None
        assert result.attempts == 3
        assert result.error_code == "E001"


class TestRetryManager:
    """Test RetryManager class."""
    
    def test_retry_count_tracking(self):
        """Test tracking retry counts."""
        manager = RetryManager()
        
        assert manager.get_retry_count("op1") == 0
        
        manager.increment_retry_count("op1")
        assert manager.get_retry_count("op1") == 1
        
        manager.increment_retry_count("op1")
        assert manager.get_retry_count("op1") == 2
    
    def test_reset_retry_count(self):
        """Test resetting retry count."""
        manager = RetryManager()
        
        manager.increment_retry_count("op1")
        manager.increment_retry_count("op1")
        assert manager.get_retry_count("op1") == 2
        
        manager.reset_retry_count("op1")
        assert manager.get_retry_count("op1") == 0
    
    def test_should_retry(self):
        """Test determining if operation should retry."""
        manager = RetryManager(default_policy=RetryPolicy(max_retries=3))
        
        # First attempt should retry
        assert manager.should_retry("op1", "E001") is True
        
        # After incrementing, still should retry
        manager.increment_retry_count("op1")
        assert manager.should_retry("op1", "E001") is True
        
        # After max retries, should not retry
        manager.increment_retry_count("op1")
        manager.increment_retry_count("op1")
        assert manager.should_retry("op1", "E001") is False
    
    def test_should_not_retry_non_retryable(self):
        """Test that non-retryable errors always return False."""
        manager = RetryManager()
        
        assert manager.should_retry("op1", "E003") is False
    
    def test_execute_with_retry(self):
        """Test executing operation with retry tracking."""
        manager = RetryManager(default_policy=RetryPolicy(max_retries=3, retry_delay_sec=0.1))
        call_count = [0]
        
        def eventually_succeeding_func():
            call_count[0] += 1
            if call_count[0] < 3:
                raise RetryableError("Temporary failure", "E001")
            return "success"
        
        result = manager.execute_with_retry("op1", eventually_succeeding_func)
        
        assert result.success is True
        assert result.result == "success"
        assert manager.get_retry_count("op1") == 0  # Reset after success


class TestDefaultPolicies:
    """Test predefined default policies."""
    
    def test_default_network_policy(self):
        """Test default network retry policy."""
        assert DEFAULT_NETWORK_POLICY.max_retries == 3
        assert "E001" in DEFAULT_NETWORK_POLICY.retryable_error_codes
        assert "E009" in DEFAULT_NETWORK_POLICY.retryable_error_codes
    
    def test_default_game_policy(self):
        """Test default game retry policy."""
        assert DEFAULT_GAME_POLICY.max_retries == 2
        assert "E001" in DEFAULT_GAME_POLICY.retryable_error_codes


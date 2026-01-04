"""
Retry Policy for League.v2 Protocol.

This module implements retry logic for handling transient failures
in agent communication according to the league protocol specifications.
"""

import time
import logging
from dataclasses import dataclass, field
from typing import Callable, Any, Optional, List, TypeVar, Dict
from functools import wraps

from .errors import ProtocolErrors, ErrorCode

logger = logging.getLogger(__name__)

T = TypeVar('T')


@dataclass
class RetryPolicy:
    """
    Configuration for retry behavior.
    
    Defines how many times to retry, delays between retries,
    and which errors are retryable.
    """
    max_retries: int = 3
    retry_delay_sec: float = 2.0
    backoff_multiplier: float = 1.5  # Exponential backoff
    retryable_error_codes: List[str] = field(default_factory=lambda: ["E001", "E009"])
    
    def is_error_retryable(self, error_code: str) -> bool:
        """
        Check if an error code is retryable.
        
        Args:
            error_code: Error code string (e.g., 'E001')
            
        Returns:
            True if the error is retryable, False otherwise
        """
        return error_code in self.retryable_error_codes
    
    def get_delay(self, attempt: int) -> float:
        """
        Calculate delay before next retry attempt.
        
        Args:
            attempt: Current attempt number (0-indexed)
            
        Returns:
            Delay in seconds
        """
        return self.retry_delay_sec * (self.backoff_multiplier ** attempt)


@dataclass
class RetryResult:
    """Result of a retry operation."""
    success: bool
    result: Any = None
    error: Optional[Exception] = None
    attempts: int = 0
    error_code: Optional[str] = None


class RetryableError(Exception):
    """
    Exception that can be retried.
    
    Wraps an error with its error code to enable retry logic.
    """
    
    def __init__(self, message: str, error_code: str):
        """
        Initialize retryable error.
        
        Args:
            message: Error message
            error_code: Protocol error code
        """
        super().__init__(message)
        self.error_code = error_code


def with_retry(
    policy: Optional[RetryPolicy] = None,
    on_retry: Optional[Callable[[int, Exception], None]] = None
) -> Callable:
    """
    Decorator to add retry logic to a function.
    
    Args:
        policy: RetryPolicy to use (defaults to standard policy)
        on_retry: Optional callback called before each retry attempt
        
    Returns:
        Decorated function with retry logic
        
    Example:
        @with_retry(policy=RetryPolicy(max_retries=5))
        def send_message(url, data):
            response = requests.post(url, json=data)
            if response.status_code == 408:  # Timeout
                raise RetryableError("Timeout", "E001")
            return response.json()
    """
    if policy is None:
        policy = RetryPolicy()
    
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_error = None
            
            for attempt in range(policy.max_retries + 1):
                try:
                    result = func(*args, **kwargs)
                    if attempt > 0:
                        logger.info(f"Retry succeeded on attempt {attempt + 1}")
                    return result
                
                except RetryableError as e:
                    last_error = e
                    
                    if attempt < policy.max_retries:
                        if policy.is_error_retryable(e.error_code):
                            delay = policy.get_delay(attempt)
                            logger.warning(
                                f"Retryable error {e.error_code}: {e}. "
                                f"Retrying in {delay:.1f}s (attempt {attempt + 1}/{policy.max_retries})"
                            )
                            
                            if on_retry:
                                on_retry(attempt, e)
                            
                            time.sleep(delay)
                            continue
                    
                    # Not retryable or max retries reached
                    logger.error(f"Error {e.error_code} after {attempt + 1} attempts: {e}")
                    raise
                
                except Exception as e:
                    # Non-retryable exception
                    logger.error(f"Non-retryable error: {e}")
                    raise
            
            # Should never reach here, but just in case
            if last_error:
                raise last_error
            raise RuntimeError("Retry logic failed unexpectedly")
        
        return wrapper
    return decorator


def retry_operation(
    func: Callable[..., T],
    *args,
    policy: Optional[RetryPolicy] = None,
    on_retry: Optional[Callable[[int, Exception], None]] = None,
    **kwargs
) -> RetryResult:
    """
    Execute a function with retry logic and return detailed result.
    
    Args:
        func: Function to execute
        *args: Positional arguments for func
        policy: RetryPolicy to use
        on_retry: Optional callback before each retry
        **kwargs: Keyword arguments for func
        
    Returns:
        RetryResult with operation outcome
        
    Example:
        result = retry_operation(
            send_message,
            url="http://example.com",
            data={"key": "value"},
            policy=RetryPolicy(max_retries=3)
        )
        if result.success:
            print(f"Succeeded after {result.attempts} attempts")
        else:
            print(f"Failed after {result.attempts} attempts: {result.error}")
    """
    if policy is None:
        policy = RetryPolicy()
    
    last_error = None
    error_code = None
    
    for attempt in range(policy.max_retries + 1):
        try:
            result = func(*args, **kwargs)
            return RetryResult(
                success=True,
                result=result,
                attempts=attempt + 1
            )
        
        except RetryableError as e:
            last_error = e
            error_code = e.error_code
            
            if attempt < policy.max_retries and policy.is_error_retryable(e.error_code):
                delay = policy.get_delay(attempt)
                logger.warning(
                    f"Retryable error {e.error_code}: {e}. "
                    f"Retrying in {delay:.1f}s (attempt {attempt + 1}/{policy.max_retries})"
                )
                
                if on_retry:
                    on_retry(attempt, e)
                
                time.sleep(delay)
                continue
            
            # Not retryable or max retries reached
            logger.error(f"Error {e.error_code} after {attempt + 1} attempts: {e}")
            break
        
        except Exception as e:
            # Non-retryable exception
            last_error = e
            logger.error(f"Non-retryable error: {e}")
            break
    
    return RetryResult(
        success=False,
        error=last_error,
        attempts=attempt + 1,
        error_code=error_code
    )


class RetryManager:
    """
    Manager for retry operations with state tracking.
    
    Useful for tracking retry attempts across multiple operations
    and coordinating retry policies.
    """
    
    def __init__(self, default_policy: Optional[RetryPolicy] = None):
        """
        Initialize retry manager.
        
        Args:
            default_policy: Default retry policy to use
        """
        self.default_policy = default_policy or RetryPolicy()
        self._retry_counts: Dict[str, int] = {}
    
    def reset_retry_count(self, operation_id: str):
        """
        Reset retry count for an operation.
        
        Args:
            operation_id: Unique identifier for the operation
        """
        if operation_id in self._retry_counts:
            del self._retry_counts[operation_id]
    
    def get_retry_count(self, operation_id: str) -> int:
        """
        Get current retry count for an operation.
        
        Args:
            operation_id: Unique identifier for the operation
            
        Returns:
            Number of retry attempts
        """
        return self._retry_counts.get(operation_id, 0)
    
    def increment_retry_count(self, operation_id: str) -> int:
        """
        Increment and return retry count for an operation.
        
        Args:
            operation_id: Unique identifier for the operation
            
        Returns:
            New retry count
        """
        count = self._retry_counts.get(operation_id, 0) + 1
        self._retry_counts[operation_id] = count
        return count
    
    def should_retry(
        self,
        operation_id: str,
        error_code: str,
        policy: Optional[RetryPolicy] = None
    ) -> bool:
        """
        Determine if an operation should be retried.
        
        Args:
            operation_id: Unique identifier for the operation
            error_code: Error code from the failed operation
            policy: Policy to use (defaults to manager's default)
            
        Returns:
            True if should retry, False otherwise
        """
        policy = policy or self.default_policy
        current_count = self.get_retry_count(operation_id)
        
        return (
            current_count < policy.max_retries and
            policy.is_error_retryable(error_code)
        )
    
    def execute_with_retry(
        self,
        operation_id: str,
        func: Callable[..., T],
        *args,
        policy: Optional[RetryPolicy] = None,
        **kwargs
    ) -> RetryResult:
        """
        Execute a function with retry tracking.
        
        Args:
            operation_id: Unique identifier for the operation
            func: Function to execute
            *args: Positional arguments for func
            policy: Policy to use (defaults to manager's default)
            **kwargs: Keyword arguments for func
            
        Returns:
            RetryResult with operation outcome
        """
        policy = policy or self.default_policy
        
        def on_retry(attempt: int, error: Exception):
            self.increment_retry_count(operation_id)
        
        result = retry_operation(
            func,
            *args,
            policy=policy,
            on_retry=on_retry,
            **kwargs
        )
        
        if result.success:
            self.reset_retry_count(operation_id)
        
        return result


# Default retry policies for different scenarios
DEFAULT_NETWORK_POLICY = RetryPolicy(
    max_retries=3,
    retry_delay_sec=2.0,
    backoff_multiplier=1.5,
    retryable_error_codes=["E001", "E009"]  # Timeout and connection errors
)

DEFAULT_GAME_POLICY = RetryPolicy(
    max_retries=2,
    retry_delay_sec=1.0,
    backoff_multiplier=2.0,
    retryable_error_codes=["E001"]  # Only timeout for game operations
)

AGGRESSIVE_RETRY_POLICY = RetryPolicy(
    max_retries=5,
    retry_delay_sec=1.0,
    backoff_multiplier=1.5,
    retryable_error_codes=["E001", "E009"]
)


def create_retry_policy_from_config(config: Dict[str, Any]) -> RetryPolicy:
    """
    Create a retry policy from configuration dictionary.
    
    Args:
        config: Configuration dictionary with retry settings
        
    Returns:
        Configured RetryPolicy
        
    Example:
        config = {
            "max_retries": 5,
            "retry_delay_sec": 3.0,
            "backoff_multiplier": 2.0,
            "retryable_error_codes": ["E001", "E009"]
        }
        policy = create_retry_policy_from_config(config)
    """
    return RetryPolicy(
        max_retries=config.get("max_retries", 3),
        retry_delay_sec=config.get("retry_delay_sec", 2.0),
        backoff_multiplier=config.get("backoff_multiplier", 1.5),
        retryable_error_codes=config.get("retryable_error_codes", ["E001", "E009"])
    )


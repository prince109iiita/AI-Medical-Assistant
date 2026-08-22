"""
Circuit Breaker & Retry Logic

Wraps OpenAI API calls with:
- Exponential backoff retries (tenacity) for transient failures
- Circuit breaker (pybreaker) to prevent resource exhaustion during outages
- Graceful degradation with safe fallback messages
"""

import logging
import time
from typing import Generator

import openai
import pybreaker
from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Fallback response when the circuit is open or all retries exhausted
# ---------------------------------------------------------------------------
FALLBACK_RESPONSE = {
    "type": "fallback",
    "message": (
        "I'm temporarily unable to process your request due to a service "
        "interruption. Please try again in a moment.\n\n"
        "If you're experiencing a medical emergency, please call **911** "
        "or your local emergency services immediately."
    ),
    "disclaimer": (
        "This is an automated fallback response. The AI service is temporarily "
        "unavailable. Your conversation history has been saved."
    ),
}

# ---------------------------------------------------------------------------
# Circuit Breaker Configuration
# ---------------------------------------------------------------------------
# Opens after 3 consecutive failures, half-open test after 30 seconds
openai_breaker = pybreaker.CircuitBreaker(
    fail_max=3,
    reset_timeout=30,
    name="openai_circuit_breaker",
    listeners=[],
)


class CircuitBreakerOpenError(Exception):
    """Raised when the circuit breaker is open and requests are blocked."""
    pass


# ---------------------------------------------------------------------------
# Retry-wrapped OpenAI call
# ---------------------------------------------------------------------------
@retry(
    wait=wait_random_exponential(min=1, max=8),
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type(
        (openai.RateLimitError, openai.APIConnectionError, openai.InternalServerError)
    ),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def _call_openai_with_retry(client, **kwargs):
    """
    Call the OpenAI API with retry logic.

    Only retries on transient errors (rate limit, connection, server errors).
    Never retries on permanent errors (auth, bad request, not found).
    """
    return client.chat.completions.create(**kwargs)


# ---------------------------------------------------------------------------
# Public API: Circuit breaker wrapping the retry-enabled function
# ---------------------------------------------------------------------------
def call_openai_safe(client, **kwargs) -> object:
    """
    Call OpenAI with circuit breaker protection wrapping retry logic.

    Args:
        client: OpenAI client instance.
        **kwargs: Arguments passed to chat.completions.create().

    Returns:
        OpenAI response object (streaming or non-streaming).

    Raises:
        CircuitBreakerOpenError: If the circuit is open.
    """
    try:
        if openai_breaker.current_state == "open":
            logger.error("Circuit breaker is OPEN — blocking OpenAI request")
            raise CircuitBreakerOpenError("OpenAI circuit breaker is open")

        @openai_breaker
        def _protected_call():
            return _call_openai_with_retry(client, **kwargs)

        return _protected_call()

    except pybreaker.CircuitBreakerError:
        logger.error("Circuit breaker tripped — returning fallback")
        raise CircuitBreakerOpenError("OpenAI service unavailable")
    except (openai.AuthenticationError, openai.BadRequestError) as e:
        # Permanent errors — don't retry, don't trip the circuit breaker
        logger.error(f"Permanent OpenAI error (not retrying): {e}")
        raise


def get_fallback_response() -> dict:
    """Return the safe fallback response for UI display."""
    return FALLBACK_RESPONSE.copy()


def get_circuit_state() -> dict:
    """Return the current circuit breaker state for monitoring."""
    return {
        "state": openai_breaker.current_state,
        "fail_counter": openai_breaker.fail_counter,
        "fail_max": openai_breaker.fail_max,
        "reset_timeout": openai_breaker.reset_timeout,
    }

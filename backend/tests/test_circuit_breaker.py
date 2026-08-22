"""
Tests for the circuit breaker pattern.
"""

import pytest
from unittest.mock import MagicMock, patch
from app.ai.circuit_breaker import (
    openai_breaker,
    get_fallback_response,
    get_circuit_state,
    CircuitBreakerOpenError,
)


class TestCircuitBreaker:
    """Test circuit breaker functionality."""

    def setup_method(self):
        """Reset circuit breaker state before each test."""
        # Reset the breaker by accessing internal state
        openai_breaker._fail_counter = 0
        openai_breaker._state = "closed"

    def test_fallback_response_structure(self):
        fallback = get_fallback_response()
        assert "type" in fallback
        assert fallback["type"] == "fallback"
        assert "message" in fallback
        assert "911" in fallback["message"]  # Should mention emergency services
        assert "disclaimer" in fallback

    def test_circuit_state_report(self):
        state = get_circuit_state()
        assert "state" in state
        assert "fail_counter" in state
        assert "fail_max" in state
        assert "reset_timeout" in state
        assert state["fail_max"] == 3
        assert state["reset_timeout"] == 30

    def test_fallback_is_copy(self):
        """Ensure get_fallback_response returns a copy, not the original."""
        fallback1 = get_fallback_response()
        fallback2 = get_fallback_response()
        fallback1["message"] = "modified"
        assert fallback2["message"] != "modified"

"""
OpenAI Streaming Client

Wrapper around the OpenAI API for streaming chat completions.
Handles client initialization, streaming generation, and token counting.
"""

import os
import time
import logging
from typing import Generator

from openai import OpenAI

from app.ai.circuit_breaker import call_openai_safe, CircuitBreakerOpenError, get_fallback_response

logger = logging.getLogger(__name__)

# Lazy-initialized client (created on first use)
_client: OpenAI | None = None


def _get_client() -> OpenAI:
    """Get or create the OpenAI client singleton."""
    global _client
    if _client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set")
        _client = OpenAI(
            api_key=api_key,
            timeout=60.0,
            max_retries=0,  # We handle retries ourselves via tenacity
        )
    return _client


class StreamingResult:
    """Container for streaming response metadata."""

    def __init__(self):
        self.full_text = ""
        self.token_count = 0
        self.ttft_ms: float | None = None  # Time to First Token
        self.total_ms: float | None = None
        self.model: str = ""
        self.error: str | None = None
        self.is_fallback: bool = False


def stream_completion(
    messages: list[dict],
    model: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> Generator[tuple[str, StreamingResult], None, None]:
    """
    Stream a chat completion from OpenAI, yielding tokens one at a time.

    Uses circuit breaker protection. On failure, yields a fallback message.

    Args:
        messages: List of message dicts (role + content).
        model: OpenAI model name (defaults to env var).
        max_tokens: Max response tokens (defaults to env var).
        temperature: Sampling temperature (defaults to env var).

    Yields:
        Tuple of (token_text, StreamingResult). The StreamingResult is
        updated progressively — check it after the generator exhausts
        for final metrics.
    """
    result = StreamingResult()
    model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    max_tokens = max_tokens or int(os.getenv("OPENAI_MAX_TOKENS", 1024))
    temperature = temperature if temperature is not None else float(os.getenv("OPENAI_TEMPERATURE", 0))

    result.model = model
    start_time = time.perf_counter()

    try:
        client = _get_client()

        stream = call_openai_safe(
            client,
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=True,
        )

        first_token = True
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                token = chunk.choices[0].delta.content

                if first_token:
                    result.ttft_ms = (time.perf_counter() - start_time) * 1000
                    first_token = False
                    logger.info(f"TTFT: {result.ttft_ms:.1f}ms (model={model})")

                result.full_text += token
                result.token_count += 1
                yield token, result

        result.total_ms = (time.perf_counter() - start_time) * 1000
        logger.info(
            f"Stream complete: {result.token_count} tokens in "
            f"{result.total_ms:.0f}ms (model={model})"
        )

    except CircuitBreakerOpenError:
        result.is_fallback = True
        result.error = "Circuit breaker open"
        fallback = get_fallback_response()
        result.full_text = fallback["message"]
        yield fallback["message"], result

    except Exception as e:
        result.is_fallback = True
        result.error = str(e)
        result.total_ms = (time.perf_counter() - start_time) * 1000
        logger.error(f"OpenAI streaming failed after {result.total_ms:.0f}ms: {e}")

        fallback = get_fallback_response()
        result.full_text = fallback["message"]
        yield fallback["message"], result

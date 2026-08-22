"""
Prompt Pipeline Orchestrator

Coordinates the full processing chain:
  Sanitize → Triage → Guardrail → Generate → Evaluate

Each step is individually logged for debugging and evaluation.
"""

import time
import logging
from typing import Generator
from dataclasses import dataclass, field

from app.ai.sanitizer import sanitize_input, strip_delimiters
from app.ai.triage import triage_input
from app.ai.guardrails import build_conversation_context, append_disclaimer
from app.ai.openai_client import stream_completion, StreamingResult
from app.ai.circuit_breaker import get_fallback_response

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Final result from the prompt pipeline."""
    response_text: str = ""
    is_emergency: bool = False
    emergency_response: dict | None = None
    is_fallback: bool = False
    latency_ms: float = 0.0
    ttft_ms: float | None = None
    token_count: int = 0
    model: str = ""
    sanitization_violations: list[str] = field(default_factory=list)
    triage_category: str | None = None
    error: str | None = None


def run_pipeline_streaming(
    raw_input: str,
    session_id: str,
) -> Generator[tuple[str, PipelineResult], None, None]:
    """
    Execute the full prompt pipeline with streaming output.

    Steps:
    1. Sanitize input (injection defense, length limiting)
    2. Triage check (emergency symptom detection)
    3. Build conversation context with guardrails
    4. Stream OpenAI response
    5. Append disclaimer

    Args:
        raw_input: The raw user input (from transcript or text).
        session_id: UUID of the current chat session.

    Yields:
        Tuple of (token_text, PipelineResult). PipelineResult is updated
        progressively and contains final metrics after exhaustion.
    """
    pipeline_result = PipelineResult()
    start_time = time.perf_counter()

    # -----------------------------------------------------------------------
    # Step 1: Sanitize Input
    # -----------------------------------------------------------------------
    logger.info("Pipeline Step 1: Sanitizing input")
    sanitization = sanitize_input(raw_input)
    pipeline_result.sanitization_violations = sanitization.violations

    if not sanitization.sanitized_text:
        pipeline_result.error = "Empty input after sanitization"
        pipeline_result.response_text = "I didn't catch that. Could you please try again?"
        pipeline_result.latency_ms = (time.perf_counter() - start_time) * 1000
        yield pipeline_result.response_text, pipeline_result
        return

    if sanitization.violations:
        logger.warning(f"Sanitization violations: {sanitization.violations}")

    # -----------------------------------------------------------------------
    # Step 2: Emergency Triage
    # -----------------------------------------------------------------------
    logger.info("Pipeline Step 2: Running emergency triage")
    triage = triage_input(raw_input)  # Triage on raw input (before delimiter wrapping)

    if triage.is_emergency:
        logger.critical(f"EMERGENCY DETECTED: {triage.category}")
        pipeline_result.is_emergency = True
        pipeline_result.emergency_response = triage.response
        pipeline_result.triage_category = triage.category
        pipeline_result.response_text = triage.response["message"]
        pipeline_result.latency_ms = (time.perf_counter() - start_time) * 1000
        yield triage.response["message"], pipeline_result
        return

    # -----------------------------------------------------------------------
    # Step 3: Build Context with Guardrails
    # -----------------------------------------------------------------------
    logger.info("Pipeline Step 3: Building conversation context")
    messages = build_conversation_context(
        session_id=session_id,
        sanitized_input=sanitization.sanitized_text,
        limit=3,
    )

    # -----------------------------------------------------------------------
    # Step 4: Stream OpenAI Response
    # -----------------------------------------------------------------------
    logger.info("Pipeline Step 4: Streaming OpenAI response")
    full_response = ""

    for token, stream_result in stream_completion(messages):
        full_response += token if token != full_response else ""
        pipeline_result.ttft_ms = stream_result.ttft_ms
        pipeline_result.token_count = stream_result.token_count
        pipeline_result.model = stream_result.model
        pipeline_result.is_fallback = stream_result.is_fallback

        if stream_result.is_fallback:
            pipeline_result.response_text = stream_result.full_text
            pipeline_result.error = stream_result.error
            pipeline_result.latency_ms = (time.perf_counter() - start_time) * 1000
            yield stream_result.full_text, pipeline_result
            return

        yield token, pipeline_result

    # -----------------------------------------------------------------------
    # Step 5: Append Disclaimer
    # -----------------------------------------------------------------------
    disclaimer = append_disclaimer("")
    full_response = stream_result.full_text + disclaimer
    pipeline_result.response_text = full_response
    pipeline_result.latency_ms = (time.perf_counter() - start_time) * 1000

    # Yield the disclaimer as a final token
    yield disclaimer, pipeline_result

    logger.info(
        f"Pipeline complete: {pipeline_result.token_count} tokens, "
        f"TTFT={pipeline_result.ttft_ms:.0f}ms, "
        f"total={pipeline_result.latency_ms:.0f}ms"
    )


def run_pipeline_sync(raw_input: str, session_id: str) -> PipelineResult:
    """
    Non-streaming version of the pipeline. Collects all tokens and returns
    the final result. Useful for testing and evaluation.
    """
    result = None
    for _, result in run_pipeline_streaming(raw_input, session_id):
        pass
    return result

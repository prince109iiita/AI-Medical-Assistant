"""
SSE Streaming Endpoint

Streams AI responses token-by-token via Server-Sent Events.
Measures TTFT and logs quality metrics per request.
"""

import json
import uuid
import logging
from datetime import datetime, timezone

from flask import Blueprint, request, Response, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.session import ChatSession
from app.models.message import ChatMessage
from app.ai.pipeline import run_pipeline_streaming
from app.evaluation import evaluate_response

logger = logging.getLogger(__name__)

stream_bp = Blueprint("stream", __name__, url_prefix="/api/chat")


@stream_bp.route("/stream", methods=["POST"])
@jwt_required()
def stream_response():
    """
    Stream an AI response via Server-Sent Events.

    Expects JSON: { "session_id": str, "content": str }

    SSE Event Types:
        - token:    Individual response token { "type": "token", "content": "..." }
        - metadata: Timing info { "type": "metadata", "ttft_ms": 350 }
        - done:     Stream complete { "type": "done", "message_id": "uuid" }
        - emergency: Emergency triage { "type": "emergency", ... }
        - error:    Error occurred { "type": "error", "message": "..." }
    """
    user_id = get_jwt_identity()
    data = request.get_json()

    if not data:
        return jsonify({"error": "No data provided"}), 400

    session_id = data.get("session_id")
    content = data.get("content", "").strip()

    if not session_id or not content:
        return jsonify({"error": "session_id and content are required"}), 400

    # Validate session ownership
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        return jsonify({"error": "Invalid session ID"}), 400

    session = ChatSession.query.get(session_uuid)
    if not session or str(session.user_id) != user_id:
        return jsonify({"error": "Session not found"}), 404

    # Save user message
    user_message = ChatMessage(
        session_id=session.id,
        role="user",
        content=content,
    )
    db.session.add(user_message)

    # Update session title from first message
    message_count = ChatMessage.query.filter_by(session_id=session.id).count()
    if message_count == 0:
        session.title = content[:100] + ("..." if len(content) > 100 else "")

    session.updated_at = datetime.now(timezone.utc)
    db.session.commit()

    def generate():
        """Generator that yields SSE events from the prompt pipeline."""
        assistant_message_id = uuid.uuid4()
        pipeline_result = None
        first_token_sent = False

        try:
            for token, result in run_pipeline_streaming(content, str(session.id)):
                pipeline_result = result

                # Emergency short-circuit
                if result.is_emergency:
                    yield _sse_event({
                        "type": "emergency",
                        "category": result.triage_category,
                        "message": result.response_text,
                        "response": result.emergency_response,
                    })

                    # Save emergency message
                    _save_assistant_message(
                        message_id=assistant_message_id,
                        session=session,
                        content=result.response_text,
                        result=result,
                    )
                    yield _sse_event({
                        "type": "done",
                        "message_id": str(assistant_message_id),
                        "is_emergency": True,
                    })
                    return

                # Stream token
                yield _sse_event({
                    "type": "token",
                    "content": token,
                })

                # Send metadata after first token
                if not first_token_sent and result.ttft_ms:
                    first_token_sent = True
                    yield _sse_event({
                        "type": "metadata",
                        "ttft_ms": round(result.ttft_ms, 1),
                        "model": result.model,
                    })

            # Stream complete — save message and evaluate quality
            if pipeline_result:
                _save_assistant_message(
                    message_id=assistant_message_id,
                    session=session,
                    content=pipeline_result.response_text,
                    result=pipeline_result,
                )

                yield _sse_event({
                    "type": "done",
                    "message_id": str(assistant_message_id),
                    "is_emergency": False,
                    "token_count": pipeline_result.token_count,
                    "latency_ms": round(pipeline_result.latency_ms, 0),
                })

        except GeneratorExit:
            # Client disconnected mid-stream — still save what we have
            logger.warning(f"Client disconnected during stream (session={session_id})")
            if pipeline_result and pipeline_result.response_text:
                _save_assistant_message(
                    message_id=assistant_message_id,
                    session=session,
                    content=pipeline_result.response_text,
                    result=pipeline_result,
                    is_partial=True,
                )

        except Exception as e:
            logger.error(f"Stream error: {e}", exc_info=True)
            yield _sse_event({
                "type": "error",
                "message": "An error occurred while generating the response.",
            })

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
            "Connection": "keep-alive",
        },
    )


def _sse_event(data: dict) -> str:
    """Format a dictionary as an SSE event string."""
    return f"data: {json.dumps(data)}\n\n"


def _save_assistant_message(
    message_id: uuid.UUID,
    session: ChatSession,
    content: str,
    result,
    is_partial: bool = False,
) -> None:
    """Save the assistant's response to the database with quality metrics."""
    try:
        # Run quality evaluation
        quality_report = evaluate_response(
            response_text=content,
            user_input="",  # Original input not available here
            token_count=result.token_count,
            ttft_ms=result.ttft_ms,
            total_latency_ms=result.latency_ms,
            is_emergency=result.is_emergency,
        )

        message = ChatMessage(
            id=message_id,
            session_id=session.id,
            role="assistant",
            content=content,
            token_count=result.token_count,
            latency_ms=result.ttft_ms,
            is_emergency=result.is_emergency,
            is_partial=is_partial,
            message_metadata=quality_report.to_dict(),
        )
        db.session.add(message)
        session.updated_at = datetime.now(timezone.utc)
        db.session.commit()

        if quality_report.violation_count > 0:
            logger.warning(
                f"Quality violations in message {message_id}: "
                f"{quality_report.violation_count} violations, "
                f"score={quality_report.quality_score:.2f}"
            )

    except Exception as e:
        logger.error(f"Failed to save assistant message: {e}", exc_info=True)
        db.session.rollback()

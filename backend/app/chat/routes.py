"""
Chat REST Routes

CRUD operations for chat sessions and messages.
All routes are protected by JWT and ownership validation.
"""

import uuid
import logging
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.session import ChatSession
from app.models.message import ChatMessage
from app.auth.decorators import owner_required

logger = logging.getLogger(__name__)

chat_bp = Blueprint("chat", __name__, url_prefix="/api")


# ---------------------------------------------------------------------------
# Session Endpoints
# ---------------------------------------------------------------------------

@chat_bp.route("/sessions", methods=["GET"])
@jwt_required()
def list_sessions():
    """
    List the current user's chat sessions.

    Query params:
        page (int): Page number (default: 1)
        per_page (int): Items per page (default: 20, max: 50)
    """
    user_id = get_jwt_identity()
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 50)

    pagination = (
        ChatSession.query
        .filter_by(user_id=user_id, is_active=True)
        .order_by(ChatSession.updated_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    return jsonify({
        "sessions": [s.to_dict() for s in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
    }), 200


@chat_bp.route("/sessions", methods=["POST"])
@jwt_required()
def create_session():
    """
    Create a new chat session.

    Optional JSON body: { "title": str }
    """
    user_id = get_jwt_identity()
    data = request.get_json(silent=True) or {}

    session = ChatSession(
        user_id=user_id,
        title=data.get("title", "New Conversation"),
    )

    db.session.add(session)
    db.session.commit()

    logger.info(f"New session created: {session.id} (user={user_id})")

    return jsonify({"session": session.to_dict()}), 201


@chat_bp.route("/sessions/<session_id>", methods=["GET"])
@jwt_required()
@owner_required
def get_session(session_id, session=None):
    """Get a specific session with its messages."""
    return jsonify({"session": session.to_dict(include_messages=True)}), 200


@chat_bp.route("/sessions/<session_id>", methods=["DELETE"])
@jwt_required()
@owner_required
def delete_session(session_id, session=None):
    """Soft-delete a chat session."""
    session.is_active = False
    session.updated_at = datetime.now(timezone.utc)
    db.session.commit()

    logger.info(f"Session soft-deleted: {session_id}")
    return jsonify({"message": "Session deleted"}), 200


# ---------------------------------------------------------------------------
# Message Endpoints
# ---------------------------------------------------------------------------

@chat_bp.route("/sessions/<session_id>/messages", methods=["GET"])
@jwt_required()
@owner_required
def list_messages(session_id, session=None):
    """
    Get paginated messages for a session.

    Query params:
        page (int): Page number (default: 1)
        per_page (int): Items per page (default: 50, max: 100)
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 50, type=int), 100)

    pagination = (
        ChatMessage.query
        .filter_by(session_id=session.id)
        .order_by(ChatMessage.created_at.asc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    return jsonify({
        "messages": [m.to_dict() for m in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
    }), 200


@chat_bp.route("/sessions/<session_id>/messages", methods=["POST"])
@jwt_required()
@owner_required
def send_message(session_id, session=None):
    """
    Send a text message in a session (non-streaming, for simple text input).

    Expects JSON: { "content": str }
    For streaming responses, use the /api/chat/stream endpoint.
    """
    data = request.get_json()
    if not data or not data.get("content"):
        return jsonify({"error": "Message content is required"}), 400

    content = data["content"].strip()
    if not content:
        return jsonify({"error": "Message content cannot be empty"}), 400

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

    return jsonify({"message": user_message.to_dict()}), 201

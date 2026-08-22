"""
Authentication Decorators

Custom decorators for WebSocket JWT validation and resource ownership checks.
Prevents IDOR attacks by verifying the requesting user owns the target resource.
"""

import uuid
import logging
from functools import wraps

from flask import jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.models.session import ChatSession

logger = logging.getLogger(__name__)


def jwt_required_ws(f):
    """
    Validate JWT for WebSocket connections.

    WebSockets can't set custom headers, so the JWT is passed
    as a query parameter during the handshake.
    """

    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            # Try cookie-based auth first (from HTTP upgrade request)
            verify_jwt_in_request(optional=True)
            user_id = get_jwt_identity()

            if not user_id:
                # Fall back to query parameter token
                token = request.args.get("token")
                if not token:
                    logger.warning("WebSocket connection rejected: no JWT provided")
                    return False
                # Manual token verification would go here
                # For now, we rely on cookie-based auth
                return False

            return f(*args, **kwargs)
        except Exception as e:
            logger.error(f"WebSocket JWT validation failed: {e}")
            return False

    return decorated


def owner_required(f):
    """
    Verify the authenticated user owns the requested session.

    Extracts session_id from the route parameters and checks ownership.
    Returns 403 if the user doesn't own the resource (IDOR prevention).
    """

    @wraps(f)
    def decorated(*args, **kwargs):
        user_id = get_jwt_identity()
        session_id = kwargs.get("session_id")

        if not session_id:
            return jsonify({"error": "Session ID required"}), 400

        try:
            session_uuid = uuid.UUID(session_id)
        except ValueError:
            return jsonify({"error": "Invalid session ID format"}), 400

        session = ChatSession.query.get(session_uuid)

        if not session:
            # Return 404 instead of 403 to avoid information leakage
            return jsonify({"error": "Session not found"}), 404

        if str(session.user_id) != user_id:
            logger.warning(
                f"IDOR attempt: user {user_id} tried to access session {session_id}"
            )
            # Return 404 to avoid confirming the resource exists
            return jsonify({"error": "Session not found"}), 404

        # Attach session to kwargs so the route doesn't need to query again
        kwargs["session"] = session
        return f(*args, **kwargs)

    return decorated

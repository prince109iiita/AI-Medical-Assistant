"""
WebSocket Event Handlers

Manages real-time audio streaming via Flask-SocketIO.
Handles connection lifecycle, audio chunk forwarding to AssemblyAI,
and graceful disconnection with partial transcript commit.
"""

import logging
from flask import request
from flask_jwt_extended import decode_token
from flask_socketio import emit, disconnect

from app.extensions import socketio, db
from app.models.message import ChatMessage

logger = logging.getLogger(__name__)

# Active connections: sid → { user_id, session_id, assemblyai_ws, partial_transcript }
active_connections: dict[str, dict] = {}


@socketio.on("connect")
def handle_connect(auth=None):
    """
    Handle WebSocket connection.

    The client must provide a JWT token for authentication.
    Token is passed via auth dict or query parameter.
    """
    sid = request.sid
    token = None

    # Try to get token from auth dict (Socket.IO v4+)
    if auth and isinstance(auth, dict):
        token = auth.get("token")

    # Fallback to query parameter
    if not token:
        token = request.args.get("token")

    if not token:
        logger.warning(f"WebSocket connection rejected (no token): sid={sid}")
        disconnect()
        return False

    try:
        decoded = decode_token(token)
        user_id = decoded.get("sub")
        if not user_id:
            raise ValueError("No user ID in token")

        active_connections[sid] = {
            "user_id": user_id,
            "session_id": None,
            "partial_transcript": "",
            "is_recording": False,
        }

        logger.info(f"WebSocket connected: sid={sid}, user={user_id}")
        emit("connected", {"status": "ok", "sid": sid})

    except Exception as e:
        logger.error(f"WebSocket auth failed: {e}")
        disconnect()
        return False


@socketio.on("disconnect")
def handle_disconnect():
    """
    Handle WebSocket disconnection.

    Commits any partial transcript to the database and cleans up resources.
    """
    sid = request.sid
    conn = active_connections.pop(sid, None)

    if conn:
        # Commit partial transcript if recording was in progress
        if conn.get("partial_transcript") and conn.get("session_id"):
            _commit_partial_transcript(conn)

        logger.info(f"WebSocket disconnected: sid={sid}, user={conn.get('user_id')}")
    else:
        logger.info(f"WebSocket disconnected (unknown): sid={sid}")


@socketio.on("start_recording")
def handle_start_recording(data):
    """
    Client signals recording has started.

    Expects: { "session_id": str }
    """
    sid = request.sid
    conn = active_connections.get(sid)

    if not conn:
        emit("error", {"message": "Not authenticated"})
        return

    session_id = data.get("session_id")
    if not session_id:
        emit("error", {"message": "session_id is required"})
        return

    conn["session_id"] = session_id
    conn["is_recording"] = True
    conn["partial_transcript"] = ""

    logger.info(f"Recording started: sid={sid}, session={session_id}")
    emit("recording_started", {"status": "ok"})


@socketio.on("audio_chunk")
def handle_audio_chunk(data):
    """
    Receive an audio chunk from the client.

    In production, this would forward the chunk to AssemblyAI's
    streaming WebSocket. For now, we buffer the audio data.

    Expects: binary audio data (bytes)
    """
    sid = request.sid
    conn = active_connections.get(sid)

    if not conn or not conn.get("is_recording"):
        return

    # In production: forward to AssemblyAI streaming client
    # For now, acknowledge receipt
    # The AssemblyAI integration will be added in Phase 5


@socketio.on("transcript_update")
def handle_transcript_update(data):
    """
    Receive a transcript update (from AssemblyAI callback or client).

    Expects: { "text": str, "is_final": bool }
    """
    sid = request.sid
    conn = active_connections.get(sid)

    if not conn:
        return

    text = data.get("text", "")
    is_final = data.get("is_final", False)

    if is_final:
        conn["partial_transcript"] = text
        logger.info(f"Final transcript received: sid={sid}, length={len(text)}")
    else:
        conn["partial_transcript"] = text
        # Emit partial transcript back to the client for live preview
        emit("transcript_partial", {"text": text})


@socketio.on("stop_recording")
def handle_stop_recording(data=None):
    """
    Client signals recording has stopped.

    Finalizes the transcript and emits it back to the client.
    """
    sid = request.sid
    conn = active_connections.get(sid)

    if not conn:
        emit("error", {"message": "Not authenticated"})
        return

    conn["is_recording"] = False
    transcript = conn.get("partial_transcript", "")

    logger.info(f"Recording stopped: sid={sid}, transcript_length={len(transcript)}")

    emit("recording_stopped", {
        "status": "ok",
        "transcript": transcript,
    })


def _commit_partial_transcript(conn: dict) -> None:
    """
    Save a partial transcript to the database when a client disconnects
    mid-recording. Prevents data loss.
    """
    try:
        message = ChatMessage(
            session_id=conn["session_id"],
            role="user",
            content=conn["partial_transcript"],
            audio_transcript=conn["partial_transcript"],
            is_partial=True,
        )
        db.session.add(message)
        db.session.commit()
        logger.info(
            f"Partial transcript committed: session={conn['session_id']}, "
            f"length={len(conn['partial_transcript'])}"
        )
    except Exception as e:
        logger.error(f"Failed to commit partial transcript: {e}")
        db.session.rollback()

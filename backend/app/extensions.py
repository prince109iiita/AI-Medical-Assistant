"""
AI-MedAssist Shared Extension Instances

Initialized once here, bound to app in the factory function.
Imported by other modules to avoid circular imports.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from flask_cors import CORS

# Database ORM
db = SQLAlchemy()

# JWT authentication
jwt = JWTManager()

# WebSocket support (eventlet for async)
socketio = SocketIO(
    cors_allowed_origins="*",
    async_mode="eventlet",
    ping_interval=5,
    ping_timeout=10,
    logger=False,
    engineio_logger=False,
)

# Cross-Origin Resource Sharing
cors = CORS()

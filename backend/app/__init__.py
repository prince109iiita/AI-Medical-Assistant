"""
AI-MedAssist Flask Application Factory

Creates and configures the Flask application instance.
Registers blueprints, initializes extensions, and sets up error handlers.
"""

import os
import logging
from flask import Flask, jsonify
from dotenv import load_dotenv

from app.config import get_config
from app.extensions import db, jwt, socketio, cors


def create_app(config_override=None):
    """
    Application factory pattern.

    Args:
        config_override: Optional config class to override environment detection.

    Returns:
        Configured Flask application instance.
    """
    # Load .env file
    load_dotenv()

    app = Flask(__name__)

    # Apply configuration
    if config_override:
        app.config.from_object(config_override)
    else:
        app.config.from_object(get_config())

    # Initialize extensions
    _init_extensions(app)

    # Register blueprints
    _register_blueprints(app)

    # Register error handlers
    _register_error_handlers(app)

    # Configure logging
    _configure_logging(app)

    # Register JWT callbacks
    _register_jwt_callbacks(app)

    return app


def _init_extensions(app):
    """Bind all extension instances to the Flask app."""
    db.init_app(app)
    jwt.init_app(app)
    socketio.init_app(app)
    cors.init_app(
        app,
        origins=app.config.get("CORS_ORIGINS", ["http://localhost:3000"]),
        supports_credentials=True,
    )

    # Create tables if they don't exist (dev convenience)
    with app.app_context():
        # Import models so SQLAlchemy registers them
        from app.models import user, session, message  # noqa: F401

        db.create_all()


def _register_blueprints(app):
    """Register all route blueprints."""
    from app.auth.routes import auth_bp
    from app.chat.routes import chat_bp
    from app.chat.stream import stream_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(stream_bp)

    # Register WebSocket event handlers
    from app.chat import websocket  # noqa: F401


def _register_error_handlers(app):
    """Global JSON error handlers for common HTTP errors."""

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": "Bad request", "message": str(error)}), 400

    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({"error": "Unauthorized", "message": "Authentication required"}), 401

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({"error": "Forbidden", "message": "Access denied"}), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found", "message": "Resource not found"}), 404

    @app.errorhandler(429)
    def rate_limited(error):
        return jsonify({"error": "Rate limited", "message": "Too many requests"}), 429

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "Internal server error", "message": "An unexpected error occurred"}), 500


def _configure_logging(app):
    """Set up structured logging."""
    log_level = logging.DEBUG if app.debug else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Suppress noisy libraries
    logging.getLogger("engineio").setLevel(logging.WARNING)
    logging.getLogger("socketio").setLevel(logging.WARNING)


def _register_jwt_callbacks(app):
    """Register JWT error callbacks for consistent JSON responses."""

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token expired", "message": "Please log in again"}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({"error": "Invalid token", "message": "Token verification failed"}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({"error": "Missing token", "message": "Authentication required"}), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token revoked", "message": "Token has been revoked"}), 401

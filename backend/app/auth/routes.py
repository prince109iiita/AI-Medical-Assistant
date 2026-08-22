"""
Authentication Routes

Handles user registration, login, token refresh, logout, and profile retrieval.
Uses JWT stored in httpOnly cookies for stateless, secure authentication.
"""

import logging
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
    get_jwt,
)

from app.extensions import db
from app.models.user import User

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

# In-memory token blocklist (use Redis in production)
BLOCKLIST = set()


@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Register a new user account.

    Expects JSON: { "email": str, "password": str, "display_name": str }
    Returns: User profile + sets JWT cookies.
    """
    data = request.get_json()

    if not data:
        return jsonify({"error": "No data provided"}), 400

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    display_name = data.get("display_name", "").strip()

    # Validation
    errors = []
    if not email or "@" not in email:
        errors.append("Valid email is required")
    if not password or len(password) < 8:
        errors.append("Password must be at least 8 characters")
    if not display_name or len(display_name) < 2:
        errors.append("Display name must be at least 2 characters")

    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    # Check for existing user
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    # Create user
    user = User(email=email, display_name=display_name)
    user.set_password(password)

    db.session.add(user)
    db.session.commit()

    logger.info(f"New user registered: {email}")

    # Issue tokens
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    response = jsonify({"message": "Registration successful", "user": user.to_dict()})
    set_access_cookies(response, access_token)
    set_refresh_cookies(response, refresh_token)

    return response, 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Authenticate user and issue JWT tokens.

    Expects JSON: { "email": str, "password": str }
    Returns: User profile + sets JWT cookies.
    """
    data = request.get_json()

    if not data:
        return jsonify({"error": "No data provided"}), 400

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    # Find user and verify password
    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        # Intentionally vague error to prevent user enumeration
        return jsonify({"error": "Invalid email or password"}), 401

    if not user.is_active:
        return jsonify({"error": "Account has been deactivated"}), 403

    logger.info(f"User logged in: {email}")

    # Issue tokens
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))

    response = jsonify({"message": "Login successful", "user": user.to_dict()})
    set_access_cookies(response, access_token)
    set_refresh_cookies(response, refresh_token)

    return response, 200


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """
    Refresh the access token using a valid refresh token.

    The refresh token itself is not rotated (implement rotation for production).
    """
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    if not user or not user.is_active:
        return jsonify({"error": "User not found or inactive"}), 401

    new_access_token = create_access_token(identity=user_id)
    response = jsonify({"message": "Token refreshed", "user": user.to_dict()})
    set_access_cookies(response, new_access_token)

    return response, 200


@auth_bp.route("/logout", methods=["POST"])
@jwt_required(optional=True)
def logout():
    """
    Logout by clearing JWT cookies and blocklisting the current token.
    """
    token = get_jwt()
    if token:
        jti = token.get("jti")
        if jti:
            BLOCKLIST.add(jti)
            logger.info(f"Token revoked: {jti[:8]}...")

    response = jsonify({"message": "Logout successful"})
    unset_jwt_cookies(response)

    return response, 200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_current_user():
    """
    Return the currently authenticated user's profile.
    """
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({"user": user.to_dict()}), 200


def is_token_revoked(jwt_payload: dict) -> bool:
    """Check if a token's JTI is in the blocklist."""
    jti = jwt_payload.get("jti")
    return jti in BLOCKLIST

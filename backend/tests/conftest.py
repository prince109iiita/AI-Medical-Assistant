"""
Test Configuration

Shared fixtures for backend unit tests.
"""

import pytest
from app import create_app
from app.config import TestingConfig
from app.extensions import db as _db


@pytest.fixture(scope="session")
def app():
    """Create a Flask application configured for testing."""
    app = create_app(config_override=TestingConfig)
    return app


@pytest.fixture(scope="function")
def db(app):
    """Provide a clean database for each test."""
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture(scope="function")
def client(app, db):
    """Provide a Flask test client."""
    return app.test_client()


@pytest.fixture(scope="function")
def auth_headers(client):
    """Register a test user and return auth headers."""
    # Register user
    client.post("/api/auth/register", json={
        "email": "test@example.com",
        "password": "testpassword123",
        "display_name": "Test User",
    })

    # Login to get cookies
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "testpassword123",
    })

    # Return the cookies from the login response
    return response

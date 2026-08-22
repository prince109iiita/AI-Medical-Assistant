"""
Tests for the authentication system.
"""

import pytest


class TestAuthRegistration:
    """Test user registration."""

    def test_register_success(self, client):
        response = client.post("/api/auth/register", json={
            "email": "newuser@example.com",
            "password": "securepassword123",
            "display_name": "New User",
        })
        assert response.status_code == 201
        data = response.get_json()
        assert data["user"]["email"] == "newuser@example.com"
        assert data["user"]["display_name"] == "New User"
        assert "password" not in str(data)

    def test_register_duplicate_email(self, client):
        # Register first user
        client.post("/api/auth/register", json={
            "email": "dupe@example.com",
            "password": "password123",
            "display_name": "User One",
        })
        # Try duplicate
        response = client.post("/api/auth/register", json={
            "email": "dupe@example.com",
            "password": "password456",
            "display_name": "User Two",
        })
        assert response.status_code == 409

    def test_register_invalid_email(self, client):
        response = client.post("/api/auth/register", json={
            "email": "notanemail",
            "password": "password123",
            "display_name": "Test User",
        })
        assert response.status_code == 400

    def test_register_short_password(self, client):
        response = client.post("/api/auth/register", json={
            "email": "user@example.com",
            "password": "short",
            "display_name": "Test User",
        })
        assert response.status_code == 400

    def test_register_missing_fields(self, client):
        response = client.post("/api/auth/register", json={})
        assert response.status_code == 400


class TestAuthLogin:
    """Test user login."""

    def test_login_success(self, client):
        # Register
        client.post("/api/auth/register", json={
            "email": "login@example.com",
            "password": "password123",
            "display_name": "Login User",
        })
        # Login
        response = client.post("/api/auth/login", json={
            "email": "login@example.com",
            "password": "password123",
        })
        assert response.status_code == 200
        data = response.get_json()
        assert data["user"]["email"] == "login@example.com"

    def test_login_wrong_password(self, client):
        client.post("/api/auth/register", json={
            "email": "wrong@example.com",
            "password": "password123",
            "display_name": "Wrong User",
        })
        response = client.post("/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    def test_login_nonexistent_user(self, client):
        response = client.post("/api/auth/login", json={
            "email": "nobody@example.com",
            "password": "password123",
        })
        assert response.status_code == 401


class TestAuthProtection:
    """Test route protection."""

    def test_me_without_auth(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code == 401

    def test_logout(self, client):
        # Register and login
        client.post("/api/auth/register", json={
            "email": "logout@example.com",
            "password": "password123",
            "display_name": "Logout User",
        })
        client.post("/api/auth/login", json={
            "email": "logout@example.com",
            "password": "password123",
        })
        # Logout
        response = client.post("/api/auth/logout")
        assert response.status_code == 200

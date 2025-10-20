"""Tests for authentication endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.models import User


def test_register_user(test_client: TestClient):
    """Test user registration."""
    response = test_client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "username": "newuser",
            "full_name": "New User",
            "password": "newpassword123",
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["username"] == "newuser"
    assert "hashed_password" not in data


def test_register_duplicate_email(test_client: TestClient, test_user: User):
    """Test registration with duplicate email."""
    response = test_client.post(
        "/api/v1/auth/register",
        json={
            "email": test_user.email,
            "username": "differentuser",
            "password": "password123",
        }
    )
    
    assert response.status_code == 400
    assert "Email already registered" in response.json()["detail"]


def test_register_duplicate_username(test_client: TestClient, test_user: User):
    """Test registration with duplicate username."""
    response = test_client.post(
        "/api/v1/auth/register",
        json={
            "email": "different@example.com",
            "username": test_user.username,
            "password": "password123",
        }
    )
    
    assert response.status_code == 400
    assert "Username already taken" in response.json()["detail"]


def test_login_success(test_client: TestClient, test_user: User):
    """Test successful login."""
    response = test_client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.username,
            "password": "testpassword123",
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(test_client: TestClient, test_user: User):
    """Test login with wrong password."""
    response = test_client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.username,
            "password": "wrongpassword",
        }
    )
    
    assert response.status_code == 401
    assert "Incorrect username or password" in response.json()["detail"]


def test_login_nonexistent_user(test_client: TestClient):
    """Test login with nonexistent user."""
    response = test_client.post(
        "/api/v1/auth/login",
        data={
            "username": "nonexistent",
            "password": "password123",
        }
    )
    
    assert response.status_code == 401


def test_get_current_user(test_client: TestClient, auth_headers: dict, test_user: User):
    """Test getting current user info."""
    response = test_client.get(
        "/api/v1/auth/me",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user.email
    assert data["username"] == test_user.username


def test_get_current_user_unauthorized(test_client: TestClient):
    """Test getting current user without authentication."""
    response = test_client.get("/api/v1/auth/me")
    
    assert response.status_code == 401

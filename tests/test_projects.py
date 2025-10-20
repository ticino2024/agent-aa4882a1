"""Tests for project endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.models import Project, User


def test_create_project(test_client: TestClient, auth_headers: dict):
    """Test creating a project."""
    response = test_client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={
            "name": "New Project",
            "description": "A brand new project",
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Project"
    assert data["description"] == "A brand new project"
    assert "id" in data


def test_list_projects(test_client: TestClient, auth_headers: dict, test_project: Project):
    """Test listing projects."""
    response = test_client.get(
        "/api/v1/projects",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert any(p["id"] == test_project.id for p in data)


def test_get_project(test_client: TestClient, auth_headers: dict, test_project: Project):
    """Test getting a specific project."""
    response = test_client.get(
        f"/api/v1/projects/{test_project.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_project.id
    assert data["name"] == test_project.name


def test_get_nonexistent_project(test_client: TestClient, auth_headers: dict):
    """Test getting a nonexistent project."""
    response = test_client.get(
        "/api/v1/projects/99999",
        headers=auth_headers
    )
    
    assert response.status_code == 404


def test_update_project(test_client: TestClient, auth_headers: dict, test_project: Project):
    """Test updating a project."""
    response = test_client.put(
        f"/api/v1/projects/{test_project.id}",
        headers=auth_headers,
        json={
            "name": "Updated Project Name",
            "description": "Updated description",
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Project Name"
    assert data["description"] == "Updated description"


def test_delete_project(test_client: TestClient, auth_headers: dict, test_project: Project):
    """Test deleting a project."""
    response = test_client.delete(
        f"/api/v1/projects/{test_project.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 204
    
    # Verify project is deleted
    response = test_client.get(
        f"/api/v1/projects/{test_project.id}",
        headers=auth_headers
    )
    assert response.status_code == 404


def test_unauthorized_access(test_client: TestClient, test_project: Project):
    """Test accessing projects without authentication."""
    response = test_client.get(f"/api/v1/projects/{test_project.id}")
    assert response.status_code == 401

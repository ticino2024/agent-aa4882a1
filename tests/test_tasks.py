"""Tests for task endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.models import Project, Task, TaskStatus, TaskPriority


def test_create_task(test_client: TestClient, auth_headers: dict, test_project: Project):
    """Test creating a task."""
    response = test_client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "New Task",
            "description": "Task description",
            "project_id": test_project.id,
            "status": "todo",
            "priority": "high",
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "New Task"
    assert data["status"] == "todo"
    assert data["priority"] == "high"
    assert data["project_id"] == test_project.id


def test_list_tasks(test_client: TestClient, auth_headers: dict, test_task: Task):
    """Test listing tasks."""
    response = test_client.get(
        "/api/v1/tasks",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_list_tasks_by_project(
    test_client: TestClient,
    auth_headers: dict,
    test_task: Task,
    test_project: Project
):
    """Test listing tasks filtered by project."""
    response = test_client.get(
        f"/api/v1/tasks?project_id={test_project.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert all(task["project_id"] == test_project.id for task in data)


def test_get_task(test_client: TestClient, auth_headers: dict, test_task: Task):
    """Test getting a specific task."""
    response = test_client.get(
        f"/api/v1/tasks/{test_task.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_task.id
    assert data["title"] == test_task.title


def test_update_task(test_client: TestClient, auth_headers: dict, test_task: Task):
    """Test updating a task."""
    response = test_client.put(
        f"/api/v1/tasks/{test_task.id}",
        headers=auth_headers,
        json={
            "title": "Updated Task",
            "status": "in_progress",
            "priority": "urgent",
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Task"
    assert data["status"] == "in_progress"
    assert data["priority"] == "urgent"


def test_delete_task(test_client: TestClient, auth_headers: dict, test_task: Task):
    """Test deleting a task."""
    response = test_client.delete(
        f"/api/v1/tasks/{test_task.id}",
        headers=auth_headers
    )
    
    assert response.status_code == 204


def test_get_kanban_board(
    test_client: TestClient,
    auth_headers: dict,
    test_project: Project,
    test_task: Task
):
    """Test getting kanban board view."""
    response = test_client.get(
        f"/api/v1/tasks/projects/{test_project.id}/kanban",
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["project_id"] == test_project.id
    assert "columns" in data
    assert len(data["columns"]) == 5  # All TaskStatus values

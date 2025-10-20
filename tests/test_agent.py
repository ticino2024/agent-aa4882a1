"""Tests for AI agent endpoints."""

import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.models import User


def test_agent_health_check(test_client: TestClient):
    """Test agent health check endpoint."""
    response = test_client.get("/api/v1/agent/health")
    
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "llm_provider" in data
    assert "model" in data


@pytest.mark.asyncio
async def test_chat_with_agent_mock(test_client: TestClient, auth_headers: dict):
    """Test chat with agent using mock."""
    with patch("app.agent.agent.TaskMasterAgent") as mock_agent_class:
        # Setup mock
        mock_agent = AsyncMock()
        mock_agent.chat.return_value = "Test response from agent"
        mock_agent.get_session_id.return_value = "test-session-123"
        mock_agent.memory_manager.memory.chat_memory.messages = []
        mock_agent_class.return_value = mock_agent
        
        response = test_client.post(
            "/api/v1/agent/chat",
            headers=auth_headers,
            json={
                "message": "Hello, agent!",
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "session_id" in data


def test_chat_unauthorized(test_client: TestClient):
    """Test chat without authentication."""
    response = test_client.post(
        "/api/v1/agent/chat",
        json={
            "message": "Hello",
        }
    )
    
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_clear_conversation(test_client: TestClient, auth_headers: dict):
    """Test clearing conversation history."""
    with patch("app.agent.agent.TaskMasterAgent") as mock_agent_class:
        mock_agent = AsyncMock()
        mock_agent_class.return_value = mock_agent
        
        response = test_client.delete(
            "/api/v1/agent/chat/test-session-123",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

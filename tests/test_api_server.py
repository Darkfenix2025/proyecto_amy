"""
Unit tests for the FastAPI server endpoints.
"""

import json
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from amnesia_cero.api.server import app
from amnesia_cero.api.models import (
    ChatMessageRequest,
    SessionCreateRequest,
    UserProfileUpdateRequest,
)


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_orchestrator():
    """Create a mock orchestrator for testing."""
    orchestrator = MagicMock()
    orchestrator.process_message = AsyncMock()
    orchestrator.get_session_info = AsyncMock()
    orchestrator.get_user_profile = AsyncMock()
    orchestrator.update_user_profile = AsyncMock()
    orchestrator.health_check = AsyncMock()
    orchestrator.get_system_stats = MagicMock()
    orchestrator.start = AsyncMock()
    orchestrator.shutdown = AsyncMock()
    
    # Mock memory systems
    orchestrator.raw_memory = MagicMock()
    orchestrator.structured_memory = MagicMock()
    
    return orchestrator


class TestChatEndpoints:
    """Test chat-related endpoints."""
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_send_message_success(self, mock_orch, client):
        """Test successful message sending."""
        # Setup mock response
        mock_orch.process_message = AsyncMock(return_value={
            "success": True,
            "assistant_response": "Hello! How can I help you?",
            "session_id": "test-session-123",
            "conversation_id": "conv-123",
            "processing_time": 1.5,
            "timestamp": "2024-01-01T12:00:00Z",
            "context_used": ["memory_vector"],
            "llm_used": "ollama"
        })
        
        # Make request
        response = client.post(
            "/chat/message",
            json={
                "message": "Hello, how are you?",
                "session_id": "test-session-123",
                "user_id": "user-123"
            }
        )
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["assistant_response"] == "Hello! How can I help you?"
        assert data["session_id"] == "test-session-123"
        assert data["processing_time"] == 1.5
        
        # Verify orchestrator was called correctly
        mock_orch.process_message.assert_called_once_with(
            user_message="Hello, how are you?",
            session_id="test-session-123",
            user_id="user-123"
        )
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_send_message_failure(self, mock_orch, client):
        """Test message sending failure."""
        # Setup mock to raise exception
        mock_orch.process_message = AsyncMock(side_effect=Exception("Processing failed"))
        
        # Make request
        response = client.post(
            "/chat/message",
            json={
                "message": "Hello, how are you?",
                "session_id": "test-session-123"
            }
        )
        
        # Verify error response
        assert response.status_code == 500
        data = response.json()
        assert "Failed to process message" in data["detail"]
    
    def test_send_message_validation_error(self, client):
        """Test message validation errors."""
        # Test empty message
        response = client.post(
            "/chat/message",
            json={
                "message": "",
                "session_id": "test-session-123"
            }
        )
        assert response.status_code == 422
        
        # Test missing message
        response = client.post(
            "/chat/message",
            json={
                "session_id": "test-session-123"
            }
        )
        assert response.status_code == 422
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_get_conversation_history_success(self, mock_orch, client):
        """Test successful conversation history retrieval."""
        # Setup mock responses
        mock_orch.raw_memory.get_conversation_logs.return_value = [
            {
                "id": "conv-1",
                "user_message": "Hello",
                "assistant_response": "Hi there!",
                "timestamp": "2024-01-01T12:00:00Z"
            },
            {
                "id": "conv-2",
                "user_message": "How are you?",
                "assistant_response": "I'm doing well, thank you!",
                "timestamp": "2024-01-01T12:01:00Z"
            }
        ]
        mock_orch.raw_memory.get_conversation_count.return_value = 2
        
        # Make request
        response = client.get("/chat/history/test-session-123?page=1&page_size=10")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test-session-123"
        assert len(data["conversations"]) == 2
        assert data["total_count"] == 2
        assert data["page"] == 1
        assert data["page_size"] == 10
        assert data["has_more"] is False
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_get_conversation_history_pagination(self, mock_orch, client):
        """Test conversation history pagination."""
        # Setup mock for pagination
        mock_orch.raw_memory.get_conversation_logs.return_value = [
            {"id": f"conv-{i}", "user_message": f"Message {i}", "assistant_response": f"Response {i}"}
            for i in range(5)
        ]
        mock_orch.raw_memory.get_conversation_count.return_value = 25
        
        # Make request for page 2
        response = client.get("/chat/history/test-session-123?page=2&page_size=5")
        
        # Verify pagination
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 2
        assert data["page_size"] == 5
        assert data["total_count"] == 25
        assert data["has_more"] is True
        
        # Verify correct offset was used
        mock_orch.raw_memory.get_conversation_logs.assert_called_once_with(
            session_id="test-session-123",
            limit=5,
            offset=5
        )


class TestSessionEndpoints:
    """Test session-related endpoints."""
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_create_new_session_success(self, mock_orch, client):
        """Test successful session creation."""
        # Make request
        response = client.post(
            "/chat/session/new",
            json={
                "user_id": "user-123",
                "initial_context": {"theme": "dark"}
            }
        )
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "session_id" in data
        assert data["session_id"] != ""
        assert "timestamp" in data
        
        # Verify session was created in structured memory
        mock_orch.structured_memory.create_session.assert_called_once()
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_create_new_session_failure(self, mock_orch, client):
        """Test session creation failure."""
        # Setup mock to raise exception
        mock_orch.structured_memory.create_session.side_effect = Exception("Creation failed")
        
        # Make request
        response = client.post(
            "/chat/session/new",
            json={"user_id": "user-123"}
        )
        
        # Verify error response
        assert response.status_code == 200  # Still returns 200 but with error in body
        data = response.json()
        assert data["success"] is False
        assert "error" in data
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_get_session_info_success(self, mock_orch, client):
        """Test successful session info retrieval."""
        # Setup mock response
        mock_orch.get_session_info = AsyncMock(return_value={
            "active": True,
            "conversation_count": 5,
            "last_activity": "2024-01-01T12:00:00Z",
            "summary": {"key_topics": ["greeting", "help"]}
        })
        
        # Make request
        response = client.get("/chat/session/test-session-123")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test-session-123"
        assert data["active"] is True
        assert data["conversation_count"] == 5
        assert data["last_activity"] == "2024-01-01T12:00:00Z"
        assert data["summary"]["key_topics"] == ["greeting", "help"]
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_get_session_info_not_found(self, mock_orch, client):
        """Test session info for non-existent session."""
        # Setup mock to return error
        mock_orch.get_session_info = AsyncMock(return_value={
            "active": False,
            "conversation_count": 0,
            "error": "Session not found"
        })
        
        # Make request
        response = client.get("/chat/session/nonexistent-session")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["active"] is False
        assert data["error"] == "Session not found"


class TestUserProfileEndpoints:
    """Test user profile-related endpoints."""
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_get_user_profile_success(self, mock_orch, client):
        """Test successful user profile retrieval."""
        # Setup mock response
        mock_orch.get_user_profile = AsyncMock(return_value={
            "exists": True,
            "profile": {
                "name": "John Doe",
                "communication_style": "friendly",
                "topics_of_interest": ["programming", "music"],
                "preferences": {"theme": "dark"}
            }
        })
        
        # Make request
        response = client.get("/user/profile/user-123")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "user-123"
        assert data["exists"] is True
        assert data["profile"]["name"] == "John Doe"
        assert data["profile"]["communication_style"] == "friendly"
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_get_user_profile_not_found(self, mock_orch, client):
        """Test user profile retrieval for non-existent user."""
        # Setup mock response
        mock_orch.get_user_profile = AsyncMock(return_value={
            "exists": False,
            "profile": None
        })
        
        # Make request
        response = client.get("/user/profile/nonexistent-user")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["exists"] is False
        assert data["profile"] is None
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_update_user_profile_success(self, mock_orch, client):
        """Test successful user profile update."""
        # Setup mock response
        mock_orch.update_user_profile = AsyncMock(return_value={
            "success": True,
            "updates_applied": ["name", "communication_style"],
            "timestamp": "2024-01-01T12:00:00Z"
        })
        
        # Make request
        response = client.put(
            "/user/profile/user-123",
            json={
                "name": "Jane Doe",
                "communication_style": "professional",
                "topics_of_interest": ["data_science", "ai"]
            }
        )
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["user_id"] == "user-123"
        assert "name" in data["updates_applied"]
        assert "communication_style" in data["updates_applied"]
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_update_user_profile_empty_request(self, mock_orch, client):
        """Test user profile update with empty request."""
        # Make request with no updates
        response = client.put(
            "/user/profile/user-123",
            json={}
        )
        
        # Verify error response
        assert response.status_code == 400
        data = response.json()
        assert "No valid profile updates provided" in data["detail"]
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_update_user_profile_failure(self, mock_orch, client):
        """Test user profile update failure."""
        # Setup mock to return failure
        mock_orch.update_user_profile = AsyncMock(return_value={
            "success": False,
            "error": "Update failed"
        })
        
        # Make request
        response = client.put(
            "/user/profile/user-123",
            json={"name": "Jane Doe"}
        )
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Update failed"


class TestSystemEndpoints:
    """Test system-related endpoints."""
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_health_check_healthy(self, mock_orch, client):
        """Test health check when system is healthy."""
        # Setup mock response
        mock_orch.health_check = AsyncMock(return_value={
            "status": "healthy",
            "timestamp": "2024-01-01T12:00:00Z",
            "components": {
                "vector_memory": {"status": "healthy"},
                "structured_memory": {"status": "healthy"},
                "llm_manager": {"status": "healthy"}
            },
            "uptime_seconds": 3600.0
        })
        
        # Make request
        response = client.get("/system/health")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["uptime_seconds"] == 3600.0
        assert len(data["components"]) == 3
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_health_check_degraded(self, mock_orch, client):
        """Test health check when system is degraded."""
        # Setup mock response
        mock_orch.health_check = AsyncMock(return_value={
            "status": "degraded",
            "timestamp": "2024-01-01T12:00:00Z",
            "components": {
                "vector_memory": {"status": "healthy"},
                "structured_memory": {"status": "unhealthy", "error": "Connection failed"},
                "llm_manager": {"status": "healthy"}
            }
        })
        
        # Make request
        response = client.get("/system/health")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["components"]["structured_memory"]["status"] == "unhealthy"
    
    def test_health_check_no_orchestrator(self, client):
        """Test health check when orchestrator is not initialized."""
        # Make request (orchestrator is None by default in tests)
        response = client.get("/system/health")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["components"]["orchestrator"]["status"] == "not_initialized"
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_get_system_stats_success(self, mock_orch, client):
        """Test successful system stats retrieval."""
        # Setup mock response
        mock_orch.get_system_stats.return_value = {
            "uptime_seconds": 3600.0,
            "conversations_processed": 150,
            "average_response_time": 2.5,
            "errors_count": 3,
            "background_tasks_completed": 25,
            "memory_stats": {
                "vector_memory": {"collections": 2},
                "structured_memory": {"sessions": 10}
            },
            "llm_stats": {"ollama": {"requests": 100}},
            "active_background_tasks": 2
        }
        
        # Make request
        response = client.get("/system/stats")
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert data["uptime_seconds"] == 3600.0
        assert data["conversations_processed"] == 150
        assert data["average_response_time"] == 2.5
        assert data["errors_count"] == 3
        assert data["background_tasks_completed"] == 25
        assert data["active_background_tasks"] == 2
    
    def test_get_system_stats_no_orchestrator(self, client):
        """Test system stats when orchestrator is not initialized."""
        # Make request
        response = client.get("/system/stats")
        
        # Verify error response
        assert response.status_code == 503
        data = response.json()
        assert "Orchestrator not initialized" in data["detail"]


class TestErrorHandling:
    """Test error handling and edge cases."""
    
    def test_orchestrator_not_initialized(self, client):
        """Test endpoints when orchestrator is not initialized."""
        # Test chat message
        response = client.post(
            "/chat/message",
            json={"message": "Hello"}
        )
        assert response.status_code == 503
        
        # Test session creation
        response = client.post(
            "/chat/session/new",
            json={"user_id": "user-123"}
        )
        assert response.status_code == 503
        
        # Test user profile
        response = client.get("/user/profile/user-123")
        assert response.status_code == 503
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_general_exception_handling(self, mock_orch, client):
        """Test general exception handling."""
        # Setup mock to raise unexpected exception
        mock_orch.process_message = AsyncMock(side_effect=RuntimeError("Unexpected error"))
        
        # Make request
        response = client.post(
            "/chat/message",
            json={"message": "Hello"}
        )
        
        # Verify error response
        assert response.status_code == 500
        data = response.json()
        assert "Failed to process message" in data["detail"]
    
    def test_request_validation(self, client):
        """Test request validation for various endpoints."""
        # Test invalid message length
        response = client.post(
            "/chat/message",
            json={"message": "x" * 10001}  # Too long
        )
        assert response.status_code == 422
        
        # Test invalid profile update
        response = client.put(
            "/user/profile/user-123",
            json={"name": "x" * 101}  # Too long
        )
        assert response.status_code == 422
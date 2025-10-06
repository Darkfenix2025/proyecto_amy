"""
End-to-end integration tests for complete conversation workflows.
Tests the full pipeline from user input to response generation.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch
from pathlib import Path

from amnesia_cero.orchestrator.orchestrator import Orchestrator
from amnesia_cero.api.server import create_app
from amnesia_cero.models.conversation import Conversation
from amnesia_cero.models.user_profile import UserProfile


class TestEndToEndConversationFlow:
    """Test complete conversation workflows from start to finish."""
    
    @pytest.fixture
    def orchestrator(self, test_settings):
        """Create orchestrator with test settings."""
        return Orchestrator(test_settings)
    
    @pytest.fixture
    def app(self, test_settings):
        """Create FastAPI app for testing."""
        return create_app(test_settings)
    
    @pytest.mark.asyncio
    async def test_complete_conversation_workflow(self, orchestrator, sample_conversation_data):
        """Test complete conversation from user input to memory storage."""
        # Mock LLM responses
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            mock_llm.return_value = "This is a test response from the LLM."
            
            # Start new session
            session_id = await orchestrator.start_new_session()
            assert session_id is not None
            
            # Send first message
            user_message = "Hello, I'm interested in learning about AI."
            response = await orchestrator.process_message(user_message, session_id)
            
            # Verify response structure
            assert response is not None
            assert "response" in response
            assert "session_id" in response
            assert response["session_id"] == session_id
            
            # Send follow-up message to test context retention
            follow_up = "Can you tell me more about machine learning?"
            response2 = await orchestrator.process_message(follow_up, session_id)
            
            # Verify context is maintained
            assert response2 is not None
            assert response2["session_id"] == session_id
            
            # Verify memory was updated
            memory_manager = orchestrator.memory_manager
            conversations = await memory_manager.raw.get_session_conversations(session_id)
            assert len(conversations) == 2
    
    @pytest.mark.asyncio
    async def test_multi_session_memory_persistence(self, orchestrator):
        """Test that memory persists across multiple sessions."""
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            mock_llm.return_value = "Test response"
            
            # First session
            session1_id = await orchestrator.start_new_session()
            await orchestrator.process_message("My name is John and I love programming.", session1_id)
            await orchestrator.end_session(session1_id)
            
            # Second session - should remember user info
            session2_id = await orchestrator.start_new_session()
            response = await orchestrator.process_message("What do you know about me?", session2_id)
            
            # Verify context injection worked
            assert response is not None
            # The LLM should have received context about the user
            mock_llm.assert_called()
            call_args = mock_llm.call_args[0]
            prompt = call_args[0]
            assert "John" in prompt or "programming" in prompt
    
    @pytest.mark.asyncio
    async def test_error_recovery_in_conversation_flow(self, orchestrator):
        """Test that conversation flow handles errors gracefully."""
        # Simulate LLM failure
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            mock_llm.side_effect = Exception("LLM connection failed")
            
            session_id = await orchestrator.start_new_session()
            
            # Should handle error gracefully
            response = await orchestrator.process_message("Hello", session_id)
            
            # Should return error response but not crash
            assert response is not None
            assert "error" in response or "sorry" in response.get("response", "").lower()
    
    @pytest.mark.asyncio
    async def test_concurrent_sessions(self, orchestrator):
        """Test handling multiple concurrent sessions."""
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            mock_llm.return_value = "Concurrent response"
            
            # Create multiple sessions
            sessions = []
            for i in range(3):
                session_id = await orchestrator.start_new_session()
                sessions.append(session_id)
            
            # Send messages concurrently
            tasks = []
            for i, session_id in enumerate(sessions):
                task = orchestrator.process_message(f"Message from session {i}", session_id)
                tasks.append(task)
            
            # Wait for all responses
            responses = await asyncio.gather(*tasks)
            
            # Verify all sessions got responses
            assert len(responses) == 3
            for response in responses:
                assert response is not None
                assert "response" in response


class TestAPIIntegration:
    """Test API endpoints integration."""
    
    @pytest.fixture
    def client(self, app):
        """Create test client."""
        from fastapi.testclient import TestClient
        return TestClient(app)
    
    def test_chat_endpoint_integration(self, client):
        """Test complete chat endpoint workflow."""
        # Start new session
        response = client.post("/chat/session/new")
        assert response.status_code == 200
        session_data = response.json()
        session_id = session_data["session_id"]
        
        # Send message
        with patch('amnesia_cero.orchestrator.orchestrator.Orchestrator.process_message') as mock_process:
            mock_process.return_value = {
                "response": "Test API response",
                "session_id": session_id
            }
            
            chat_response = client.post("/chat/message", json={
                "message": "Hello API",
                "session_id": session_id
            })
            
            assert chat_response.status_code == 200
            chat_data = chat_response.json()
            assert "response" in chat_data
            assert chat_data["session_id"] == session_id
    
    def test_health_check_integration(self, client):
        """Test health check endpoint."""
        response = client.get("/system/health")
        assert response.status_code == 200
        health_data = response.json()
        assert "status" in health_data
        assert "components" in health_data


class TestMemoryIntegration:
    """Test memory system integration across all levels."""
    
    @pytest.mark.asyncio
    async def test_three_level_memory_integration(self, orchestrator):
        """Test that all three memory levels work together."""
        memory_manager = orchestrator.memory_manager
        
        # Store data in all levels
        conversation_data = {
            "id": "test_conv",
            "user_message": "Test message",
            "assistant_response": "Test response",
            "session_id": "test_session"
        }
        
        # Level 3: Raw storage
        await memory_manager.raw.store_conversation(conversation_data)
        
        # Level 2: Structured storage
        await memory_manager.structured.update_session_summary("test_session", {
            "summary": "Test conversation about testing",
            "key_topics": ["testing", "integration"]
        })
        
        # Level 1: Vector storage
        await memory_manager.vector.store_conversation_embedding(
            "Test message about integration testing",
            {"session_id": "test_session", "topic": "testing"}
        )
        
        # Test retrieval coordination
        context = await orchestrator.context_injector.build_augmented_prompt(
            "Tell me about our previous testing discussion"
        )
        
        # Should include data from all levels
        assert "test" in context.lower()
        assert len(context) > 0
    
    @pytest.mark.asyncio
    async def test_memory_compression_workflow(self, orchestrator):
        """Test memory compression from JSON to vectors."""
        memory_manager = orchestrator.memory_manager
        
        # Fill structured memory with data
        for i in range(10):
            await memory_manager.structured.update_session_summary(f"session_{i}", {
                "summary": f"Session {i} summary with lots of detailed information",
                "key_topics": [f"topic_{i}", "general_topic"]
            })
        
        # Trigger compression
        await memory_manager.structured.compress_old_data_to_vectors()
        
        # Verify data was moved to vector storage
        results = await memory_manager.vector.retrieve_relevant_conversations("general_topic")
        assert len(results) > 0
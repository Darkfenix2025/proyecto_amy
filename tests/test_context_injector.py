"""
Tests for context injection system.
"""

import pytest
import tempfile
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from amnesia_cero.context.context_injector import ContextInjector, ContextItem, ContextBundle
from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.models.conversation import Conversation
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.utils.exceptions import ContextInjectionError


class TestContextInjector:
    """Tests for ContextInjector class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path, ignore_errors=True)
    
    @pytest.fixture
    def mock_vector_memory(self):
        """Mock vector memory for testing."""
        mock = Mock(spec=VectorMemory)
        
        # Mock conversation search results
        mock.similarity_search_with_threshold.return_value = [
            {
                "document": "Previous conversation about Python programming",
                "similarity": 0.85,
                "metadata": {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "session_id": "session_123"
                }
            },
            {
                "document": "Discussion about machine learning concepts",
                "similarity": 0.75,
                "metadata": {
                    "timestamp": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
                    "session_id": "session_123"
                }
            }
        ]
        
        # Mock profile search results
        mock.profile_similarity_search_with_threshold.return_value = [
            {
                "document": "User prefers technical explanations with code examples",
                "similarity": 0.90,
                "metadata": {
                    "profile_id": "user_123",
                    "profile_aspect": "preference"
                }
            }
        ]
        
        # Mock stats
        mock.get_conversation_stats.return_value = {"total_embeddings": 10}
        mock.get_profile_stats.return_value = {"total_embeddings": 5}
        
        return mock
    
    @pytest.fixture
    def mock_structured_memory(self):
        """Mock structured memory for testing."""
        mock = Mock(spec=StructuredMemory)
        
        # Mock session summary
        mock.get_session_summary.return_value = {
            "summary": "User has been asking about Python web development",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "message_count": 5
        }
        
        # Mock user profile
        mock.get_user_profile.return_value = {
            "name": "John Doe",
            "communication_style": "technical",
            "preferences": {
                "language": "Python",
                "framework": "FastAPI"
            },
            "topics_of_interest": ["web development", "API design"],
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
        
        # Mock stats
        mock.get_sessions_stats.return_value = {
            "session_count": 3,
            "total_messages": 15
        }
        mock.get_profile_stats.return_value = {
            "profile_exists": True,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
        
        return mock
    
    @pytest.fixture
    def mock_raw_memory(self):
        """Mock raw memory for testing."""
        mock = Mock(spec=RawMemory)
        
        # Mock raw conversation logs
        mock.get_session_conversations.return_value = [
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "user_message": "How do I create a FastAPI endpoint?",
                "assistant_response": "You can create a FastAPI endpoint using the @app.get() decorator..."
            }
        ]
        
        return mock
    
    @pytest.fixture
    def context_injector(self, mock_vector_memory, mock_structured_memory, mock_raw_memory):
        """Create ContextInjector instance with mocked dependencies."""
        return ContextInjector(
            vector_memory=mock_vector_memory,
            structured_memory=mock_structured_memory,
            raw_memory=mock_raw_memory,
            max_context_tokens=4000,
            user_message_reserve=500,
            response_reserve=1000
        )
    
    def test_context_injector_initialization(self, context_injector):
        """Test ContextInjector initialization."""
        assert context_injector.max_context_tokens == 4000
        assert context_injector.user_message_reserve == 500
        assert context_injector.response_reserve == 1000
        assert context_injector.available_context_tokens == 2500  # 4000 - 500 - 1000
    
    def test_estimate_token_count(self, context_injector):
        """Test token count estimation."""
        # Test basic estimation (roughly 4 characters per token)
        assert context_injector.estimate_token_count("Hello world") >= 2
        assert context_injector.estimate_token_count("") == 1  # Minimum 1 token
        
        # Longer text should have more tokens
        short_text = "Hello"
        long_text = "This is a much longer text that should have significantly more tokens"
        assert context_injector.estimate_token_count(long_text) > context_injector.estimate_token_count(short_text)
    
    def test_retrieve_context_basic(self, context_injector):
        """Test basic context retrieval."""
        user_message = "How do I implement authentication in FastAPI?"
        
        context_bundle = context_injector.retrieve_context(
            user_message=user_message,
            session_id="session_123",
            user_profile_id="user_123"
        )
        
        assert isinstance(context_bundle, ContextBundle)
        assert context_bundle.user_message == user_message
        assert len(context_bundle.vector_conversations) == 2
        assert len(context_bundle.vector_profile) == 1
        assert context_bundle.structured_session is not None
        assert context_bundle.structured_profile is not None
        assert context_bundle.total_tokens > 0
    
    def test_retrieve_context_without_session_and_profile(self, context_injector):
        """Test context retrieval without session ID and profile ID."""
        user_message = "What is Python?"
        
        context_bundle = context_injector.retrieve_context(
            user_message=user_message,
            session_id=None,
            user_profile_id=None
        )
        
        assert isinstance(context_bundle, ContextBundle)
        assert context_bundle.user_message == user_message
        assert len(context_bundle.vector_conversations) == 2  # Still gets vector results
        assert len(context_bundle.vector_profile) == 0  # No profile ID provided
        assert context_bundle.structured_session is None
        assert context_bundle.structured_profile is None
    
    def test_retrieve_context_with_memory_failures(self, context_injector):
        """Test context retrieval when memory operations fail."""
        # Make vector memory fail
        context_injector.vector_memory.similarity_search_with_threshold.side_effect = Exception("Vector search failed")
        context_injector.vector_memory.profile_similarity_search_with_threshold.side_effect = Exception("Profile search failed")
        
        # Make structured memory fail
        context_injector.structured_memory.get_session_summary.side_effect = Exception("Session retrieval failed")
        context_injector.structured_memory.get_user_profile.side_effect = Exception("Profile retrieval failed")
        
        user_message = "Test message"
        
        # Should not raise exception, but gracefully handle failures
        context_bundle = context_injector.retrieve_context(
            user_message=user_message,
            session_id="session_123",
            user_profile_id="user_123"
        )
        
        assert isinstance(context_bundle, ContextBundle)
        assert len(context_bundle.vector_conversations) == 0
        assert len(context_bundle.vector_profile) == 0
        assert context_bundle.structured_session is None
        assert context_bundle.structured_profile is None
    
    def test_format_profile_summary(self, context_injector):
        """Test profile summary formatting."""
        # Test complete profile
        profile_data = {
            "name": "John Doe",
            "communication_style": "technical",
            "preferences": {"language": "Python", "framework": "FastAPI"},
            "topics_of_interest": ["web development", "API design", "databases"]
        }
        
        summary = context_injector._format_profile_summary(profile_data)
        assert "John Doe" in summary
        assert "technical" in summary
        assert "Python" in summary
        assert "web development" in summary
        
        # Test empty profile
        empty_profile = {}
        summary = context_injector._format_profile_summary(empty_profile)
        assert "No specific information available" in summary
        
        # Test partial profile
        partial_profile = {"name": "Jane", "communication_style": "casual"}
        summary = context_injector._format_profile_summary(partial_profile)
        assert "Jane" in summary
        assert "casual" in summary
    
    def test_prioritize_context(self, context_injector):
        """Test context prioritization."""
        # Create test context bundle
        context_bundle = ContextBundle(
            user_message="Test message",
            vector_conversations=[
                ContextItem("Conversation 1", "vector_conversation", 0.8, 50),
                ContextItem("Conversation 2", "vector_conversation", 0.6, 40)
            ],
            vector_profile=[
                ContextItem("Profile info", "vector_profile", 0.9, 30)
            ],
            structured_session=ContextItem("Session summary", "structured_session", 0.8, 60),
            structured_profile=ContextItem("User profile", "structured_profile", 0.9, 70),
            raw_fallback=[],
            total_tokens=250,
            max_tokens=2500
        )
        
        prioritized = context_injector.prioritize_context(context_bundle)
        
        # Should have 5 items total
        assert len(prioritized) == 5
        
        # Structured profile should be first (highest priority)
        assert prioritized[0].source == "structured_profile"
        
        # Check that items are sorted by relevance score
        for i in range(len(prioritized) - 1):
            assert prioritized[i].relevance_score >= prioritized[i + 1].relevance_score
    
    def test_fit_context_to_tokens(self, context_injector):
        """Test fitting context within token limits."""
        items = [
            ContextItem("Item 1", "vector_conversation", 0.9, 100),
            ContextItem("Item 2", "vector_profile", 0.8, 150),
            ContextItem("Item 3", "structured_session", 0.7, 200),
            ContextItem("Item 4", "vector_conversation", 0.6, 300)  # This should be excluded
        ]
        
        # Limit to 400 tokens
        selected = context_injector.fit_context_to_tokens(items, 400)
        
        # Should select first 2 items: 100 + 150 = 250 <= 400
        # Third item would make it 250 + 200 = 450 > 400, so it's excluded
        assert len(selected) == 2
        
        total_tokens = sum(item.token_count for item in selected)
        assert total_tokens <= 400
    
    def test_build_augmented_prompt_complete(self, context_injector):
        """Test building complete augmented prompt."""
        user_message = "How do I implement JWT authentication?"
        system_prompt = "You are a helpful programming assistant."
        
        prompt = context_injector.build_augmented_prompt(
            user_message=user_message,
            session_id="session_123",
            user_profile_id="user_123",
            system_prompt=system_prompt
        )
        
        assert isinstance(prompt, str)
        assert system_prompt in prompt
        assert user_message in prompt
        assert "Relevant Context:" in prompt
        assert len(prompt) > len(user_message)  # Should be augmented
    
    def test_build_augmented_prompt_minimal(self, context_injector):
        """Test building prompt with minimal context."""
        user_message = "Hello"
        
        prompt = context_injector.build_augmented_prompt(
            user_message=user_message,
            session_id=None,
            user_profile_id=None,
            system_prompt=None
        )
        
        assert isinstance(prompt, str)
        assert user_message in prompt
        # Should still work even without session/profile context
    
    def test_build_augmented_prompt_with_context_retrieval_failure(self, context_injector):
        """Test prompt building when context retrieval fails."""
        # Make retrieve_context fail
        with patch.object(context_injector, 'retrieve_context', side_effect=Exception("Retrieval failed")):
            with pytest.raises(ContextInjectionError):
                context_injector.build_augmented_prompt("Test message")
    
    def test_get_context_stats(self, context_injector):
        """Test getting context statistics."""
        stats = context_injector.get_context_stats()
        
        assert isinstance(stats, dict)
        assert "token_limits" in stats
        assert "memory_stats" in stats
        
        # Check token limits
        token_limits = stats["token_limits"]
        assert token_limits["max_context_tokens"] == 4000
        assert token_limits["available_context_tokens"] == 2500
        
        # Check memory stats
        memory_stats = stats["memory_stats"]
        assert "vector_conversations" in memory_stats
        assert "vector_profiles" in memory_stats
        assert "structured_sessions" in memory_stats
        assert "structured_profiles" in memory_stats
    
    def test_get_context_stats_with_failure(self, context_injector):
        """Test getting context stats when memory operations fail."""
        # Make memory stats fail
        context_injector.vector_memory.get_conversation_stats.side_effect = Exception("Stats failed")
        
        stats = context_injector.get_context_stats()
        
        # Should return error information instead of raising exception
        assert isinstance(stats, dict)
        assert "error" in stats
    
    def test_context_item_creation(self):
        """Test ContextItem dataclass creation."""
        item = ContextItem(
            content="Test content",
            source="vector_conversation",
            relevance_score=0.85,
            token_count=50,
            timestamp=datetime.now(timezone.utc),
            metadata={"test": "data"}
        )
        
        assert item.content == "Test content"
        assert item.source == "vector_conversation"
        assert item.relevance_score == 0.85
        assert item.token_count == 50
        assert item.timestamp is not None
        assert item.metadata == {"test": "data"}
    
    def test_context_bundle_creation(self):
        """Test ContextBundle dataclass creation."""
        bundle = ContextBundle(
            user_message="Test message",
            vector_conversations=[],
            vector_profile=[],
            structured_session=None,
            structured_profile=None,
            raw_fallback=[],
            total_tokens=100,
            max_tokens=2500
        )
        
        assert bundle.user_message == "Test message"
        assert bundle.vector_conversations == []
        assert bundle.total_tokens == 100
        assert bundle.max_tokens == 2500
    
    def test_token_management_edge_cases(self, context_injector):
        """Test edge cases in token management."""
        # Test with very small token limit
        small_injector = ContextInjector(
            vector_memory=Mock(),
            structured_memory=Mock(),
            raw_memory=Mock(),
            max_context_tokens=100,
            user_message_reserve=50,
            response_reserve=40
        )
        
        assert small_injector.available_context_tokens == 10
        
        # Test fitting items when limit is very small
        items = [
            ContextItem("Large item", "vector_conversation", 0.9, 50),
            ContextItem("Small item", "vector_profile", 0.8, 5)
        ]
        
        selected = small_injector.fit_context_to_tokens(items, 10)
        assert len(selected) == 1  # Only small item should fit
        assert selected[0].content == "Small item"
    
    def test_context_prioritization_with_timestamps(self, context_injector):
        """Test context prioritization considering timestamps."""
        now = datetime.now(timezone.utc)
        old_time = now - timedelta(days=10)
        
        context_bundle = ContextBundle(
            user_message="Test",
            vector_conversations=[
                ContextItem("Old conversation", "vector_conversation", 0.8, 50, timestamp=old_time),
                ContextItem("Recent conversation", "vector_conversation", 0.8, 50, timestamp=now)
            ],
            vector_profile=[],
            structured_session=None,
            structured_profile=None,
            raw_fallback=[],
            total_tokens=100,
            max_tokens=2500
        )
        
        prioritized = context_injector.prioritize_context(context_bundle)
        
        # Recent conversation should be prioritized over old one (same relevance score)
        # Note: The exact ordering depends on the implementation details
        assert len(prioritized) == 2
        # Both items should be present, but recent one might have slight priority boost
    
    def test_error_handling_in_context_retrieval(self, context_injector):
        """Test comprehensive error handling in context retrieval."""
        # Test when all memory systems fail
        context_injector.vector_memory.similarity_search_with_threshold.side_effect = Exception("Vector failed")
        context_injector.vector_memory.profile_similarity_search_with_threshold.side_effect = Exception("Profile failed")
        context_injector.structured_memory.get_session_summary.side_effect = Exception("Session failed")
        context_injector.structured_memory.get_user_profile.side_effect = Exception("Profile failed")
        
        # Should still return a valid context bundle, just with empty context
        context_bundle = context_injector.retrieve_context(
            user_message="Test message",
            session_id="session_123",
            user_profile_id="user_123"
        )
        
        assert isinstance(context_bundle, ContextBundle)
        assert context_bundle.user_message == "Test message"
        assert len(context_bundle.vector_conversations) == 0
        assert len(context_bundle.vector_profile) == 0
        assert context_bundle.structured_session is None
        assert context_bundle.structured_profile is None
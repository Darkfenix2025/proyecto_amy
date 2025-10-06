"""
Tests for conversation and session data models.
"""

import json
import pytest
from datetime import datetime, timedelta, timezone
from pydantic import ValidationError

from amnesia_cero.models.conversation import Conversation, ConversationEmbedding, Session


class TestConversation:
    """Tests for Conversation model."""
    
    def test_conversation_creation(self):
        """Test basic conversation creation."""
        conv = Conversation(
            user_message="Hello, how are you?",
            assistant_response="I'm doing well, thank you!",
            llm_used="ollama",
            session_id="session_123"
        )
        
        assert conv.user_message == "Hello, how are you?"
        assert conv.assistant_response == "I'm doing well, thank you!"
        assert conv.llm_used == "ollama"
        assert conv.session_id == "session_123"
        assert isinstance(conv.id, str)
        assert isinstance(conv.timestamp, datetime)
        assert conv.context_used == []
    
    def test_conversation_with_context(self):
        """Test conversation with context."""
        conv = Conversation(
            user_message="What did we discuss before?",
            assistant_response="We talked about AI and programming.",
            context_used=["previous_ai_discussion", "programming_context"],
            llm_used="gemini",
            session_id="session_456"
        )
        
        assert conv.context_used == ["previous_ai_discussion", "programming_context"]
    
    def test_conversation_validation_empty_message(self):
        """Test validation fails for empty messages."""
        with pytest.raises(ValidationError):
            Conversation(
                user_message="",
                assistant_response="Response",
                llm_used="ollama",
                session_id="session_123"
            )
        
        with pytest.raises(ValidationError):
            Conversation(
                user_message="Message",
                assistant_response="   ",
                llm_used="ollama",
                session_id="session_123"
            )
    
    def test_conversation_validation_invalid_llm(self):
        """Test validation fails for invalid LLM."""
        with pytest.raises(ValidationError):
            Conversation(
                user_message="Hello",
                assistant_response="Hi",
                llm_used="invalid_llm",
                session_id="session_123"
            )
    
    def test_conversation_validation_message_length(self):
        """Test validation for message length limits."""
        # Test user message too long
        with pytest.raises(ValidationError):
            Conversation(
                user_message="x" * 10001,
                assistant_response="Response",
                llm_used="ollama",
                session_id="session_123"
            )
        
        # Test assistant response too long
        with pytest.raises(ValidationError):
            Conversation(
                user_message="Message",
                assistant_response="x" * 50001,
                llm_used="ollama",
                session_id="session_123"
            )
    
    def test_conversation_serialization(self):
        """Test conversation serialization to dict and JSON."""
        conv = Conversation(
            user_message="Test message",
            assistant_response="Test response",
            llm_used="ollama",
            session_id="session_123"
        )
        
        # Test to_dict
        conv_dict = conv.to_dict()
        assert conv_dict['user_message'] == "Test message"
        assert conv_dict['assistant_response'] == "Test response"
        assert conv_dict['llm_used'] == "ollama"
        assert conv_dict['session_id'] == "session_123"
        assert isinstance(conv_dict['timestamp'], str)
        
        # Test from_dict
        conv_restored = Conversation.from_dict(conv_dict)
        assert conv_restored.user_message == conv.user_message
        assert conv_restored.assistant_response == conv.assistant_response
        assert conv_restored.id == conv.id
        
        # Test JSON serialization
        json_str = conv.to_json()
        conv_from_json = Conversation.from_json(json_str)
        assert conv_from_json.user_message == conv.user_message
        assert conv_from_json.assistant_response == conv.assistant_response


class TestConversationEmbedding:
    """Tests for ConversationEmbedding model."""
    
    def test_embedding_creation(self):
        """Test basic embedding creation."""
        embedding = ConversationEmbedding(
            conversation_id="conv_123",
            text="Hello, how are you?",
            embedding=[0.1, 0.2, 0.3, 0.4, 0.5]
        )
        
        assert embedding.conversation_id == "conv_123"
        assert embedding.text == "Hello, how are you?"
        assert embedding.embedding == [0.1, 0.2, 0.3, 0.4, 0.5]
        assert isinstance(embedding.id, str)
        assert isinstance(embedding.timestamp, datetime)
        assert embedding.metadata == {}
    
    def test_embedding_with_metadata(self):
        """Test embedding with metadata."""
        metadata = {"source": "user_message", "importance": "high"}
        embedding = ConversationEmbedding(
            conversation_id="conv_123",
            text="Important message",
            embedding=[0.1, 0.2, 0.3],
            metadata=metadata
        )
        
        assert embedding.metadata == metadata
    
    def test_embedding_validation_empty_text(self):
        """Test validation fails for empty text."""
        with pytest.raises(ValidationError):
            ConversationEmbedding(
                conversation_id="conv_123",
                text="",
                embedding=[0.1, 0.2, 0.3]
            )
        
        with pytest.raises(ValidationError):
            ConversationEmbedding(
                conversation_id="conv_123",
                text="   ",
                embedding=[0.1, 0.2, 0.3]
            )
    
    def test_embedding_validation_empty_embedding(self):
        """Test validation fails for empty embedding."""
        with pytest.raises(ValidationError):
            ConversationEmbedding(
                conversation_id="conv_123",
                text="Test text",
                embedding=[]
            )
    
    def test_embedding_validation_invalid_embedding(self):
        """Test validation fails for invalid embedding values."""
        with pytest.raises(ValidationError):
            ConversationEmbedding(
                conversation_id="conv_123",
                text="Test text",
                embedding=[0.1, "invalid", 0.3]
            )
    
    def test_embedding_serialization(self):
        """Test embedding serialization."""
        embedding = ConversationEmbedding(
            conversation_id="conv_123",
            text="Test text",
            embedding=[0.1, 0.2, 0.3]
        )
        
        # Test to_dict
        emb_dict = embedding.to_dict()
        assert emb_dict['conversation_id'] == "conv_123"
        assert emb_dict['text'] == "Test text"
        assert emb_dict['embedding'] == [0.1, 0.2, 0.3]
        assert isinstance(emb_dict['timestamp'], str)
        
        # Test from_dict
        emb_restored = ConversationEmbedding.from_dict(emb_dict)
        assert emb_restored.conversation_id == embedding.conversation_id
        assert emb_restored.text == embedding.text
        assert emb_restored.embedding == embedding.embedding


class TestSession:
    """Tests for Session model."""
    
    def test_session_creation(self):
        """Test basic session creation."""
        session = Session()
        
        assert isinstance(session.id, str)
        assert isinstance(session.start_time, datetime)
        assert session.end_time is None
        assert session.conversation_count == 0
        assert session.summary == ""
        assert session.key_topics == []
        assert session.profile_updates == []
        assert session.is_active is True
    
    def test_session_with_data(self):
        """Test session creation with initial data."""
        start_time = datetime.now(timezone.utc)
        session = Session(
            start_time=start_time,
            summary="Test session",
            key_topics=["AI", "programming"],
            profile_updates=["User likes technical topics"]
        )
        
        assert session.start_time == start_time
        assert session.summary == "Test session"
        assert session.key_topics == ["AI", "programming"]
        assert session.profile_updates == ["User likes technical topics"]
    
    def test_session_end_time_validation(self):
        """Test end_time validation."""
        start_time = datetime.now(timezone.utc)
        
        # Valid end_time
        session = Session(
            start_time=start_time,
            end_time=start_time + timedelta(minutes=30)
        )
        assert session.end_time is not None
        
        # Invalid end_time (before start_time)
        with pytest.raises(ValidationError):
            Session(
                start_time=start_time,
                end_time=start_time - timedelta(minutes=30)
            )
    
    def test_session_properties(self):
        """Test session properties."""
        start_time = datetime.now(timezone.utc)
        end_time = start_time + timedelta(minutes=45)
        
        # Active session
        active_session = Session(start_time=start_time)
        assert active_session.is_active is True
        assert active_session.duration_minutes is None
        
        # Ended session
        ended_session = Session(start_time=start_time, end_time=end_time)
        assert ended_session.is_active is False
        assert ended_session.duration_minutes == 45.0
    
    def test_session_methods(self):
        """Test session methods."""
        session = Session()
        
        # Test end_session
        assert session.is_active is True
        session.end_session()
        assert session.is_active is False
        assert session.end_time is not None
        
        # Test add_conversation
        assert session.conversation_count == 0
        session.add_conversation()
        assert session.conversation_count == 1
        session.add_conversation()
        assert session.conversation_count == 2
        
        # Test add_topic
        session.add_topic("AI")
        session.add_topic("Programming")
        session.add_topic("AI")  # Duplicate should be ignored
        assert session.key_topics == ["AI", "Programming"]
        
        # Test add_profile_update
        session.add_profile_update("User prefers detailed explanations")
        session.add_profile_update("User is interested in Python")
        assert len(session.profile_updates) == 2
        assert "User prefers detailed explanations" in session.profile_updates
    
    def test_session_serialization(self):
        """Test session serialization."""
        start_time = datetime.now(timezone.utc)
        session = Session(
            start_time=start_time,
            summary="Test session",
            key_topics=["AI"],
            profile_updates=["Update 1"]
        )
        
        # Test to_dict
        session_dict = session.to_dict()
        assert session_dict['summary'] == "Test session"
        assert session_dict['key_topics'] == ["AI"]
        assert session_dict['profile_updates'] == ["Update 1"]
        assert isinstance(session_dict['start_time'], str)
        
        # Test from_dict
        session_restored = Session.from_dict(session_dict)
        assert session_restored.summary == session.summary
        assert session_restored.key_topics == session.key_topics
        assert session_restored.profile_updates == session.profile_updates
        
        # Test JSON serialization
        json_str = session.to_json()
        session_from_json = Session.from_json(json_str)
        assert session_from_json.summary == session.summary
        assert session_from_json.key_topics == session.key_topics
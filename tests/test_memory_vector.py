"""
Tests for vector memory storage implementation.
"""

import pytest
import tempfile
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import chromadb

from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.models.conversation import Conversation
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.utils.exceptions import VectorMemoryError


class TestVectorMemory:
    """Tests for VectorMemory class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path)
    
    @pytest.fixture
    def mock_ollama_client(self):
        """Mock Ollama client for testing."""
        mock_client = Mock()
        
        # Mock list method for connection test
        mock_client.list.return_value = {"models": []}
        
        # Mock embeddings method
        mock_client.embeddings.return_value = {
            "embedding": [0.1, 0.2, 0.3, 0.4, 0.5] * 100  # 500-dimensional mock embedding
        }
        
        return mock_client
    
    @pytest.fixture
    def vector_memory(self, temp_dir, mock_ollama_client):
        """Create VectorMemory instance with mocked dependencies."""
        with patch('amnesia_cero.memory.vector_memory.ollama.Client', return_value=mock_ollama_client):
            # Patch ChromaDB to use in-memory client for tests
            with patch('amnesia_cero.memory.vector_memory.chromadb.PersistentClient') as mock_chroma:
                # Use fresh in-memory client for each test to avoid data sharing
                # Create a new client instance each time
                def create_fresh_client(*args, **kwargs):
                    return chromadb.Client()
                mock_chroma.side_effect = create_fresh_client
                return VectorMemory(data_dir=temp_dir)
    
    @pytest.fixture
    def sample_conversation(self):
        """Create a sample conversation for testing."""
        return Conversation(
            user_message="What is machine learning?",
            assistant_response="Machine learning is a subset of artificial intelligence that enables computers to learn and make decisions from data without being explicitly programmed.",
            llm_used="ollama",
            session_id="session_123",
            context_used=["ai_context", "ml_basics"]
        )
    
    @pytest.fixture
    def sample_conversation_2(self):
        """Create another sample conversation for testing."""
        return Conversation(
            user_message="How does neural network training work?",
            assistant_response="Neural network training involves adjusting weights and biases through backpropagation to minimize the loss function.",
            llm_used="ollama",
            session_id="session_123"
        )
    
    @pytest.fixture
    def sample_user_profile(self):
        """Create a sample user profile for testing."""
        profile = UserProfile(
            name="John Doe",
            communication_style="technical",
            interaction_count=15
        )
        profile.add_preference("language", "Python")
        profile.add_preference("framework", "FastAPI")
        profile.add_topic_of_interest("machine learning")
        profile.add_topic_of_interest("web development")
        profile.add_conversation_pattern("asks detailed technical questions")
        profile.add_conversation_pattern("prefers code examples")
        return profile
    
    @pytest.fixture
    def sample_user_profile_2(self):
        """Create another sample user profile for testing."""
        profile = UserProfile(
            name="Jane Smith",
            communication_style="casual",
            interaction_count=8
        )
        profile.add_preference("topic", "data science")
        profile.add_preference("level", "beginner")
        profile.add_topic_of_interest("statistics")
        profile.add_topic_of_interest("visualization")
        profile.add_conversation_pattern("asks for simple explanations")
        return profile
    
    def test_vector_memory_initialization(self, temp_dir, mock_ollama_client):
        """Test VectorMemory initialization."""
        with patch('amnesia_cero.memory.vector_memory.ollama.Client', return_value=mock_ollama_client):
            with patch('amnesia_cero.memory.vector_memory.chromadb.PersistentClient') as mock_chroma:
                mock_chroma.side_effect = lambda *args, **kwargs: chromadb.Client()
                vector_memory = VectorMemory(data_dir=temp_dir)
                
                assert vector_memory.data_dir == temp_dir
                assert vector_memory.chroma_dir == temp_dir / "chroma"
                assert vector_memory.chroma_dir.exists()
                assert vector_memory.chroma_client is not None
                assert vector_memory.conversation_collection is not None
                assert vector_memory.profile_collection is not None
                assert vector_memory.ollama_client is not None
    
    def test_generate_embedding(self, vector_memory):
        """Test embedding generation."""
        text = "This is a test sentence for embedding."
        embedding = vector_memory._generate_embedding(text)

        assert isinstance(embedding, list)
        assert len(embedding) > 0  # Real embedding dimension (768 for SentenceTransformer)
        assert all(isinstance(x, (int, float)) for x in embedding)
    
    def test_generate_embedding_empty_text(self, vector_memory):
        """Test embedding generation with empty text."""
        with pytest.raises(VectorMemoryError):
            vector_memory._generate_embedding("")
        
        with pytest.raises(VectorMemoryError):
            vector_memory._generate_embedding("   ")
    
    def test_store_conversation_embedding(self, vector_memory, sample_conversation):
        """Test storing a conversation embedding."""
        embedding_id = vector_memory.store_conversation_embedding(sample_conversation)
        
        assert isinstance(embedding_id, str)
        assert len(embedding_id) > 0
        
        # Verify the embedding was stored
        stored_conversation = vector_memory.get_conversation_by_id(sample_conversation.id)
        assert stored_conversation is not None
        assert stored_conversation["metadata"]["conversation_id"] == sample_conversation.id
        assert stored_conversation["metadata"]["session_id"] == sample_conversation.session_id
        assert stored_conversation["metadata"]["llm_used"] == sample_conversation.llm_used
        assert stored_conversation["metadata"]["has_context"] is True
    
    def test_store_conversation_embedding_with_text_override(self, vector_memory, sample_conversation):
        """Test storing conversation embedding with custom text."""
        custom_text = "This is custom text for embedding"
        embedding_id = vector_memory.store_conversation_embedding(
            sample_conversation, 
            text_override=custom_text
        )
        
        assert isinstance(embedding_id, str)
        
        # Verify the custom text was used
        stored_conversation = vector_memory.get_conversation_by_id(sample_conversation.id)
        assert stored_conversation is not None
        assert stored_conversation["document"] == custom_text
    
    def test_retrieve_relevant_conversations(self, vector_memory, sample_conversation, sample_conversation_2):
        """Test retrieving relevant conversations."""
        # Store multiple conversations
        vector_memory.store_conversation_embedding(sample_conversation)
        vector_memory.store_conversation_embedding(sample_conversation_2)
        
        # Search for relevant conversations
        query = "machine learning algorithms"
        results = vector_memory.retrieve_relevant_conversations(query, top_k=2)
        
        assert len(results) <= 2
        assert all("document" in result for result in results)
        assert all("distance" in result for result in results)
        assert all("similarity" in result for result in results)
        assert all("metadata" in result for result in results)
        
        # Check similarity scores are between 0 and 1
        for result in results:
            assert 0 <= result["similarity"] <= 1
            assert result["distance"] >= 0
    
    def test_retrieve_relevant_conversations_with_session_filter(self, vector_memory, sample_conversation):
        """Test retrieving conversations with session filter."""
        # Store conversation
        vector_memory.store_conversation_embedding(sample_conversation)
        
        # Create conversation from different session
        other_session_conv = Conversation(
            user_message="Different session question",
            assistant_response="Different session answer",
            llm_used="ollama",
            session_id="other_session"
        )
        vector_memory.store_conversation_embedding(other_session_conv)
        
        # Search with session filter
        results = vector_memory.retrieve_relevant_conversations(
            query="machine learning",
            top_k=5,
            session_filter="session_123"
        )
        
        # Should only return conversations from the specified session
        assert len(results) >= 1
        for result in results:
            assert result["metadata"]["session_id"] == "session_123"
    
    def test_get_conversation_by_id(self, vector_memory, sample_conversation):
        """Test getting conversation by ID."""
        # Store conversation
        vector_memory.store_conversation_embedding(sample_conversation)
        
        # Retrieve by ID
        stored_conversation = vector_memory.get_conversation_by_id(sample_conversation.id)
        
        assert stored_conversation is not None
        assert stored_conversation["metadata"]["conversation_id"] == sample_conversation.id
        assert "User:" in stored_conversation["document"]
        assert "Assistant:" in stored_conversation["document"]
    
    def test_get_nonexistent_conversation_by_id(self, vector_memory):
        """Test getting non-existent conversation by ID."""
        result = vector_memory.get_conversation_by_id("nonexistent_id")
        assert result is None
    
    def test_delete_conversation_embedding(self, vector_memory, sample_conversation):
        """Test deleting conversation embedding."""
        # Store conversation
        vector_memory.store_conversation_embedding(sample_conversation)
        
        # Verify it exists
        stored_conversation = vector_memory.get_conversation_by_id(sample_conversation.id)
        assert stored_conversation is not None
        
        # Delete it
        result = vector_memory.delete_conversation_embedding(sample_conversation.id)
        assert result is True
        
        # Verify it's gone
        stored_conversation = vector_memory.get_conversation_by_id(sample_conversation.id)
        assert stored_conversation is None
        
        # Try to delete again
        result = vector_memory.delete_conversation_embedding(sample_conversation.id)
        assert result is False
    
    def test_get_conversation_stats(self, vector_memory, sample_conversation, sample_conversation_2):
        """Test getting conversation statistics."""
        # Get initial stats (may not be empty due to other tests)
        initial_stats = vector_memory.get_conversation_stats()
        initial_count = initial_stats["total_embeddings"]
        initial_sessions = initial_stats["unique_sessions"]
        
        # Store conversations
        vector_memory.store_conversation_embedding(sample_conversation)
        vector_memory.store_conversation_embedding(sample_conversation_2)
        
        # Get stats after adding conversations
        stats = vector_memory.get_conversation_stats()
        
        # Verify the increase in counts
        assert stats["total_embeddings"] == initial_count + 2
        assert stats["unique_sessions"] >= 1  # At least our session
        assert "ollama" in stats["llm_distribution"]
        assert stats["llm_distribution"]["ollama"] >= 2  # At least our 2 conversations
        assert stats["has_context_count"] >= 1  # At least sample_conversation has context
        assert 0 <= stats["context_percentage"] <= 100
    
    def test_cleanup_old_embeddings(self, vector_memory):
        """Test cleaning up old embeddings."""
        # Create old conversation
        old_conversation = Conversation(
            user_message="Old question",
            assistant_response="Old answer",
            llm_used="ollama",
            session_id="old_session"
        )
        # Set old timestamp
        old_time = datetime.now(timezone.utc) - timedelta(days=100)
        old_conversation.timestamp = old_time
        
        # Create recent conversation
        recent_conversation = Conversation(
            user_message="Recent question",
            assistant_response="Recent answer",
            llm_used="ollama",
            session_id="recent_session"
        )
        
        # Store both
        vector_memory.store_conversation_embedding(old_conversation)
        vector_memory.store_conversation_embedding(recent_conversation)
        
        # Cleanup embeddings older than 30 days
        deleted_count = vector_memory.cleanup_old_embeddings(days_to_keep=30)
        
        assert deleted_count == 1  # Only old conversation should be deleted
        
        # Verify old conversation is gone, recent one remains
        old_result = vector_memory.get_conversation_by_id(old_conversation.id)
        recent_result = vector_memory.get_conversation_by_id(recent_conversation.id)
        
        assert old_result is None
        assert recent_result is not None
    
    def test_similarity_search_with_threshold(self, vector_memory, sample_conversation, sample_conversation_2):
        """Test similarity search with threshold."""
        # Store conversations
        vector_memory.store_conversation_embedding(sample_conversation)
        vector_memory.store_conversation_embedding(sample_conversation_2)
        
        # Search with high threshold (should return fewer results)
        high_threshold_results = vector_memory.similarity_search_with_threshold(
            query="machine learning",
            similarity_threshold=0.9,
            max_results=5
        )
        
        # Search with low threshold (should return more results)
        low_threshold_results = vector_memory.similarity_search_with_threshold(
            query="machine learning",
            similarity_threshold=0.1,
            max_results=5
        )
        
        # Low threshold should return same or more results
        assert len(low_threshold_results) >= len(high_threshold_results)
        
        # All results should meet the threshold
        for result in high_threshold_results:
            assert result["similarity"] >= 0.9
        
        for result in low_threshold_results:
            assert result["similarity"] >= 0.1
    
    def test_ollama_connection_failure(self, temp_dir):
        """Test handling of Ollama connection failure."""
        mock_client = Mock()
        mock_client.list.side_effect = Exception("Connection failed")
        
        with patch('amnesia_cero.memory.vector_memory.ollama.Client', return_value=mock_client):
            with patch('amnesia_cero.memory.vector_memory.chromadb.PersistentClient') as mock_chroma:
                mock_chroma.side_effect = lambda *args, **kwargs: chromadb.Client()
                with pytest.raises(VectorMemoryError):
                    VectorMemory(data_dir=temp_dir)
    
    def test_embedding_generation_failure(self, vector_memory):
        """Test handling of embedding generation failure."""
        # Mock embedding failure
        vector_memory.ollama_client.embeddings.side_effect = Exception("Embedding failed")
        
        with pytest.raises(VectorMemoryError):
            vector_memory._generate_embedding("test text")
    
    def test_invalid_embedding_response(self, vector_memory):
        """Test handling of invalid embedding response."""
        # Mock invalid response
        vector_memory.ollama_client.embeddings.return_value = {"embedding": None}
        
        with pytest.raises(VectorMemoryError):
            vector_memory._generate_embedding("test text")
        
        # Mock empty embedding
        vector_memory.ollama_client.embeddings.return_value = {"embedding": []}
        
        with pytest.raises(VectorMemoryError):
            vector_memory._generate_embedding("test text")
    
    def test_chromadb_persistence(self, temp_dir, mock_ollama_client):
        """Test that ChromaDB data persists between instances."""
        # For this test, we'll use a shared in-memory client to simulate persistence
        shared_client = chromadb.Client()
        
        # Create first instance and store data
        with patch('amnesia_cero.memory.vector_memory.ollama.Client', return_value=mock_ollama_client):
            with patch('amnesia_cero.memory.vector_memory.chromadb.PersistentClient', return_value=shared_client):
                vector_memory1 = VectorMemory(data_dir=temp_dir)
                
                conversation = Conversation(
                    user_message="Persistent test",
                    assistant_response="This should persist",
                    llm_used="ollama",
                    session_id="persist_session"
                )
                
                vector_memory1.store_conversation_embedding(conversation)
                
                # Verify data exists
                result1 = vector_memory1.get_conversation_by_id(conversation.id)
                assert result1 is not None
        
        # Create second instance (should load existing data)
        with patch('amnesia_cero.memory.vector_memory.ollama.Client', return_value=mock_ollama_client):
            with patch('amnesia_cero.memory.vector_memory.chromadb.PersistentClient', return_value=shared_client):
                vector_memory2 = VectorMemory(data_dir=temp_dir)
                
                # Verify data still exists
                result2 = vector_memory2.get_conversation_by_id(conversation.id)
                assert result2 is not None
                assert result2["metadata"]["conversation_id"] == conversation.id
    
    # Profile Vector Storage Tests
    
    def test_store_profile_embedding(self, vector_memory, sample_user_profile):
        """Test storing a profile embedding."""
        embedding_id = vector_memory.store_profile_embedding(
            sample_user_profile, 
            "preference"
        )
        
        assert isinstance(embedding_id, str)
        assert len(embedding_id) > 0
        
        # Verify the embedding was stored
        stored_embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(stored_embeddings) == 1
        assert stored_embeddings[0]["metadata"]["profile_id"] == sample_user_profile.id
        assert stored_embeddings[0]["metadata"]["profile_aspect"] == "preference"
        assert stored_embeddings[0]["metadata"]["profile_name"] == sample_user_profile.name
        assert stored_embeddings[0]["metadata"]["communication_style"] == sample_user_profile.communication_style
    
    def test_store_profile_embedding_different_aspects(self, vector_memory, sample_user_profile):
        """Test storing profile embeddings for different aspects."""
        aspects = ["preference", "interest", "pattern", "communication_style", "general"]
        
        embedding_ids = []
        for aspect in aspects:
            embedding_id = vector_memory.store_profile_embedding(sample_user_profile, aspect)
            embedding_ids.append(embedding_id)
        
        # Verify all embeddings were stored
        stored_embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(stored_embeddings) == len(aspects)
        
        # Verify each aspect is represented
        stored_aspects = [emb["metadata"]["profile_aspect"] for emb in stored_embeddings]
        for aspect in aspects:
            assert aspect in stored_aspects
    
    def test_store_profile_embedding_with_text_override(self, vector_memory, sample_user_profile):
        """Test storing profile embedding with custom text."""
        custom_text = "This user prefers detailed technical explanations with code examples"
        embedding_id = vector_memory.store_profile_embedding(
            sample_user_profile,
            "preference",
            text_override=custom_text
        )
        
        assert isinstance(embedding_id, str)
        
        # Verify the custom text was used
        stored_embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(stored_embeddings) == 1
        assert stored_embeddings[0]["document"] == custom_text
    
    def test_store_profile_embedding_invalid_aspect(self, vector_memory, sample_user_profile):
        """Test storing profile embedding with invalid aspect."""
        with pytest.raises(VectorMemoryError):
            vector_memory.store_profile_embedding(sample_user_profile, "invalid_aspect")
    
    def test_generate_profile_text(self, vector_memory, sample_user_profile):
        """Test profile text generation for different aspects."""
        # Test preference aspect
        pref_text = vector_memory._generate_profile_text(sample_user_profile, "preference")
        assert "User preferences:" in pref_text
        assert "language: Python" in pref_text
        assert "framework: FastAPI" in pref_text
        
        # Test interest aspect
        interest_text = vector_memory._generate_profile_text(sample_user_profile, "interest")
        assert "User is interested in:" in interest_text
        assert "machine learning" in interest_text
        assert "web development" in interest_text
        
        # Test pattern aspect
        pattern_text = vector_memory._generate_profile_text(sample_user_profile, "pattern")
        assert "User conversation patterns:" in pattern_text
        assert "asks detailed technical questions" in pattern_text
        
        # Test communication style aspect
        style_text = vector_memory._generate_profile_text(sample_user_profile, "communication_style")
        assert "technical communication style" in style_text
        
        # Test general aspect
        general_text = vector_memory._generate_profile_text(sample_user_profile, "general")
        assert "User profile summary:" in general_text
        assert "John Doe" in general_text
        assert "technical" in general_text
    
    def test_generate_profile_text_empty_profile(self, vector_memory):
        """Test profile text generation for empty profile."""
        empty_profile = UserProfile()
        
        # Test with empty preferences
        pref_text = vector_memory._generate_profile_text(empty_profile, "preference")
        assert "no specific preferences recorded" in pref_text
        
        # Test with empty interests
        interest_text = vector_memory._generate_profile_text(empty_profile, "interest")
        assert "no specific topics of interest recorded" in interest_text
        
        # Test with empty patterns
        pattern_text = vector_memory._generate_profile_text(empty_profile, "pattern")
        assert "no specific conversation patterns recorded" in pattern_text
    
    def test_retrieve_relevant_profile_info(self, vector_memory, sample_user_profile, sample_user_profile_2):
        """Test retrieving relevant profile information."""
        # Store profile embeddings
        vector_memory.store_profile_embedding(sample_user_profile, "preference")
        vector_memory.store_profile_embedding(sample_user_profile, "interest")
        vector_memory.store_profile_embedding(sample_user_profile_2, "preference")
        
        # Search for relevant profile info
        query = "Python programming and machine learning"
        results = vector_memory.retrieve_relevant_profile_info(query, top_k=3)
        
        assert len(results) <= 3
        assert all("document" in result for result in results)
        assert all("distance" in result for result in results)
        assert all("similarity" in result for result in results)
        assert all("metadata" in result for result in results)
        
        # Check similarity scores are between 0 and 1
        for result in results:
            assert 0 <= result["similarity"] <= 1
            assert result["distance"] >= 0
    
    def test_retrieve_relevant_profile_info_with_filters(self, vector_memory, sample_user_profile, sample_user_profile_2):
        """Test retrieving profile info with filters."""
        # Store profile embeddings
        vector_memory.store_profile_embedding(sample_user_profile, "preference")
        vector_memory.store_profile_embedding(sample_user_profile, "interest")
        vector_memory.store_profile_embedding(sample_user_profile_2, "preference")
        
        # Search with profile ID filter
        results = vector_memory.retrieve_relevant_profile_info(
            query="programming",
            top_k=5,
            profile_id_filter=sample_user_profile.id
        )
        
        # Should only return results for the specified profile
        for result in results:
            assert result["metadata"]["profile_id"] == sample_user_profile.id
        
        # Search with aspect filter
        results = vector_memory.retrieve_relevant_profile_info(
            query="programming",
            top_k=5,
            aspect_filter="preference"
        )
        
        # Should only return preference embeddings
        for result in results:
            assert result["metadata"]["profile_aspect"] == "preference"
    
    def test_get_profile_embeddings_by_id(self, vector_memory, sample_user_profile):
        """Test getting profile embeddings by ID."""
        # Store multiple embeddings for the same profile
        aspects = ["preference", "interest", "pattern"]
        for aspect in aspects:
            vector_memory.store_profile_embedding(sample_user_profile, aspect)
        
        # Retrieve all embeddings for the profile
        embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        
        assert len(embeddings) == len(aspects)
        for embedding in embeddings:
            assert embedding["metadata"]["profile_id"] == sample_user_profile.id
            assert embedding["metadata"]["profile_aspect"] in aspects
    
    def test_get_nonexistent_profile_embeddings_by_id(self, vector_memory):
        """Test getting embeddings for non-existent profile."""
        result = vector_memory.get_profile_embeddings_by_id("nonexistent_profile_id")
        assert result == []
    
    def test_delete_profile_embeddings(self, vector_memory, sample_user_profile):
        """Test deleting profile embeddings."""
        # Store multiple embeddings
        aspects = ["preference", "interest", "pattern"]
        for aspect in aspects:
            vector_memory.store_profile_embedding(sample_user_profile, aspect)
        
        # Verify embeddings exist
        embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(embeddings) == len(aspects)
        
        # Delete all embeddings for the profile
        deleted_count = vector_memory.delete_profile_embeddings(sample_user_profile.id)
        assert deleted_count == len(aspects)
        
        # Verify embeddings are gone
        embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(embeddings) == 0
    
    def test_delete_profile_embeddings_with_aspect_filter(self, vector_memory, sample_user_profile):
        """Test deleting profile embeddings with aspect filter."""
        # Store multiple embeddings
        aspects = ["preference", "interest", "pattern"]
        for aspect in aspects:
            vector_memory.store_profile_embedding(sample_user_profile, aspect)
        
        # Delete only preference embeddings
        deleted_count = vector_memory.delete_profile_embeddings(
            sample_user_profile.id, 
            aspect_filter="preference"
        )
        assert deleted_count == 1
        
        # Verify only preference embedding is gone
        embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(embeddings) == 2
        remaining_aspects = [emb["metadata"]["profile_aspect"] for emb in embeddings]
        assert "preference" not in remaining_aspects
        assert "interest" in remaining_aspects
        assert "pattern" in remaining_aspects
    
    def test_update_profile_embedding(self, vector_memory, sample_user_profile):
        """Test updating profile embedding."""
        # Store initial embedding
        initial_id = vector_memory.store_profile_embedding(sample_user_profile, "preference")
        
        # Verify initial embedding exists
        embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(embeddings) == 1
        
        # Update the profile
        sample_user_profile.add_preference("new_pref", "new_value")
        
        # Update the embedding
        new_id = vector_memory.update_profile_embedding(sample_user_profile, "preference")
        
        # Verify new embedding exists and old one is gone
        embeddings = vector_memory.get_profile_embeddings_by_id(sample_user_profile.id)
        assert len(embeddings) == 1
        assert embeddings[0]["id"] == new_id
        assert embeddings[0]["id"] != initial_id
        
        # Verify the new content includes the updated preference
        assert "new_pref: new_value" in embeddings[0]["document"]
    
    def test_get_profile_stats(self, vector_memory, sample_user_profile, sample_user_profile_2):
        """Test getting profile statistics."""
        # Get initial stats (may not be empty due to other tests)
        initial_stats = vector_memory.get_profile_stats()
        initial_count = initial_stats["total_embeddings"]
        initial_profiles = initial_stats["unique_profiles"]
        
        # Store profile embeddings
        vector_memory.store_profile_embedding(sample_user_profile, "preference")
        vector_memory.store_profile_embedding(sample_user_profile, "interest")
        vector_memory.store_profile_embedding(sample_user_profile_2, "preference")
        
        # Get stats after adding embeddings
        stats = vector_memory.get_profile_stats()
        
        # Verify the increase in counts
        assert stats["total_embeddings"] == initial_count + 3
        assert stats["unique_profiles"] >= 2  # At least our 2 profiles
        assert stats["aspect_distribution"]["preference"] >= 2  # At least our 2 preference embeddings
        assert stats["aspect_distribution"]["interest"] >= 1   # At least our 1 interest embedding
        assert "technical" in stats["communication_style_distribution"]
        assert "casual" in stats["communication_style_distribution"]
        assert stats["average_interaction_count"] > 0
    
    def test_profile_similarity_search_with_threshold(self, vector_memory, sample_user_profile, sample_user_profile_2):
        """Test profile similarity search with threshold."""
        # Store profile embeddings
        vector_memory.store_profile_embedding(sample_user_profile, "preference")
        vector_memory.store_profile_embedding(sample_user_profile, "interest")
        vector_memory.store_profile_embedding(sample_user_profile_2, "preference")
        
        # Search with high threshold (should return fewer results)
        high_threshold_results = vector_memory.profile_similarity_search_with_threshold(
            query="Python programming",
            similarity_threshold=0.9,
            max_results=5
        )
        
        # Search with low threshold (should return more results)
        low_threshold_results = vector_memory.profile_similarity_search_with_threshold(
            query="Python programming",
            similarity_threshold=0.1,
            max_results=5
        )
        
        # Low threshold should return same or more results
        assert len(low_threshold_results) >= len(high_threshold_results)
        
        # All results should meet the threshold
        for result in high_threshold_results:
            assert result["similarity"] >= 0.9
        
        for result in low_threshold_results:
            assert result["similarity"] >= 0.1
    
    def test_profile_similarity_search_with_aspect_filter(self, vector_memory, sample_user_profile):
        """Test profile similarity search with aspect filter."""
        # Store different aspects
        aspects = ["preference", "interest", "pattern"]
        for aspect in aspects:
            vector_memory.store_profile_embedding(sample_user_profile, aspect)
        
        # Search with aspect filter
        results = vector_memory.profile_similarity_search_with_threshold(
            query="programming",
            similarity_threshold=0.1,
            max_results=5,
            aspect_filter="preference"
        )
        
        # Should only return preference embeddings
        for result in results:
            assert result["metadata"]["profile_aspect"] == "preference"
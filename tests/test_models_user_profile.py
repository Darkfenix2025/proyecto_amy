"""
Tests for user profile data models.
"""

import json
import pytest
from datetime import datetime, timezone, timedelta
from pydantic import ValidationError

from amnesia_cero.models.user_profile import UserProfile, ProfileEmbedding, ProfileUpdate


class TestUserProfile:
    """Tests for UserProfile model."""
    
    def test_profile_creation_default(self):
        """Test basic profile creation with defaults."""
        profile = UserProfile()
        
        assert isinstance(profile.id, str)
        assert profile.name is None
        assert profile.preferences == {}
        assert profile.conversation_patterns == []
        assert profile.topics_of_interest == []
        assert profile.communication_style == "neutral"
        assert isinstance(profile.last_updated, datetime)
        assert profile.interaction_count == 0
    
    def test_profile_creation_with_data(self):
        """Test profile creation with initial data."""
        profile = UserProfile(
            name="Test User",
            preferences={"language": "Spanish", "detail_level": "high"},
            conversation_patterns=["asks_technical_questions"],
            topics_of_interest=["AI", "programming"],
            communication_style="technical"
        )
        
        assert profile.name == "Test User"
        assert profile.preferences["language"] == "Spanish"
        assert profile.preferences["detail_level"] == "high"
        assert "asks_technical_questions" in profile.conversation_patterns
        assert "AI" in profile.topics_of_interest
        assert "programming" in profile.topics_of_interest
        assert profile.communication_style == "technical"
    
    def test_profile_validation_communication_style(self):
        """Test validation of communication style."""
        # Valid style
        profile = UserProfile(communication_style="formal")
        assert profile.communication_style == "formal"
        
        # Invalid style
        with pytest.raises(ValidationError):
            UserProfile(communication_style="invalid_style")
    
    def test_profile_validation_name(self):
        """Test name validation and cleaning."""
        # Valid name
        profile = UserProfile(name="John Doe")
        assert profile.name == "John Doe"
        
        # Empty name should become None
        profile = UserProfile(name="   ")
        assert profile.name is None
        
        # Whitespace should be stripped
        profile = UserProfile(name="  Alice  ")
        assert profile.name == "Alice"
    
    def test_add_preference(self):
        """Test adding preferences."""
        profile = UserProfile()
        original_time = profile.last_updated
        
        profile.add_preference("language", "English")
        profile.add_preference("theme", "dark")
        
        assert profile.preferences["language"] == "English"
        assert profile.preferences["theme"] == "dark"
        assert profile.last_updated > original_time
    
    def test_remove_preference(self):
        """Test removing preferences."""
        profile = UserProfile(preferences={"lang": "en", "theme": "dark"})
        
        # Remove existing preference
        result = profile.remove_preference("lang")
        assert result is True
        assert "lang" not in profile.preferences
        assert "theme" in profile.preferences
        
        # Try to remove non-existing preference
        result = profile.remove_preference("nonexistent")
        assert result is False
    
    def test_add_conversation_pattern(self):
        """Test adding conversation patterns."""
        profile = UserProfile()
        
        profile.add_conversation_pattern("asks_detailed_questions")
        profile.add_conversation_pattern("prefers_examples")
        profile.add_conversation_pattern("asks_detailed_questions")  # Duplicate
        
        assert len(profile.conversation_patterns) == 2
        assert "asks_detailed_questions" in profile.conversation_patterns
        assert "prefers_examples" in profile.conversation_patterns
    
    def test_add_topic_of_interest(self):
        """Test adding topics of interest."""
        profile = UserProfile()
        
        profile.add_topic_of_interest("Machine Learning")
        profile.add_topic_of_interest("Python")
        profile.add_topic_of_interest("Machine Learning")  # Duplicate
        
        assert len(profile.topics_of_interest) == 2
        assert "Machine Learning" in profile.topics_of_interest
        assert "Python" in profile.topics_of_interest
    
    def test_update_communication_style(self):
        """Test updating communication style."""
        profile = UserProfile()
        original_time = profile.last_updated
        
        profile.update_communication_style("formal")
        
        assert profile.communication_style == "formal"
        assert profile.last_updated > original_time
        
        # Test invalid style
        with pytest.raises(ValueError):
            profile.update_communication_style("invalid")
    
    def test_increment_interaction_count(self):
        """Test incrementing interaction count."""
        profile = UserProfile()
        original_count = profile.interaction_count
        original_time = profile.last_updated
        
        profile.increment_interaction_count()
        
        assert profile.interaction_count == original_count + 1
        assert profile.last_updated > original_time
    
    def test_merge_profile_updates(self):
        """Test merging profile updates."""
        profile = UserProfile()
        
        updates = {
            'name': 'Updated Name',
            'preferences': {'new_pref': 'value', 'another': 'test'},
            'conversation_patterns': ['new_pattern', 'another_pattern'],
            'topics_of_interest': ['New Topic', 'Another Topic'],
            'communication_style': 'formal'
        }
        
        profile.merge_profile_updates(updates)
        
        assert profile.name == 'Updated Name'
        assert profile.preferences['new_pref'] == 'value'
        assert profile.preferences['another'] == 'test'
        assert 'new_pattern' in profile.conversation_patterns
        assert 'another_pattern' in profile.conversation_patterns
        assert 'New Topic' in profile.topics_of_interest
        assert 'Another Topic' in profile.topics_of_interest
        assert profile.communication_style == 'formal'
    
    def test_get_summary(self):
        """Test getting profile summary."""
        profile = UserProfile(
            name="Test User",
            communication_style="technical",
            preferences={"lang": "en", "detail": "high", "format": "json"},
            topics_of_interest=["AI", "ML", "Python", "Data", "Science", "Extra"],
            interaction_count=42
        )
        
        summary = profile.get_summary()
        
        assert summary['name'] == "Test User"
        assert summary['communication_style'] == "technical"
        assert len(summary['top_topics']) <= 5
        assert len(summary['key_preferences']) <= 5
        assert summary['interaction_count'] == 42
        assert 'last_updated' in summary
    
    def test_profile_serialization(self):
        """Test profile serialization."""
        profile = UserProfile(
            name="Test User",
            preferences={"lang": "en"},
            topics_of_interest=["AI"]
        )
        
        # Test to_dict
        profile_dict = profile.to_dict()
        assert profile_dict['name'] == "Test User"
        assert profile_dict['preferences']['lang'] == "en"
        assert "AI" in profile_dict['topics_of_interest']
        assert isinstance(profile_dict['last_updated'], str)
        
        # Test from_dict
        profile_restored = UserProfile.from_dict(profile_dict)
        assert profile_restored.name == profile.name
        assert profile_restored.preferences == profile.preferences
        assert profile_restored.topics_of_interest == profile.topics_of_interest
        
        # Test JSON serialization
        json_str = profile.to_json()
        profile_from_json = UserProfile.from_json(json_str)
        assert profile_from_json.name == profile.name
        assert profile_from_json.preferences == profile.preferences


class TestProfileEmbedding:
    """Tests for ProfileEmbedding model."""
    
    def test_embedding_creation(self):
        """Test basic embedding creation."""
        embedding = ProfileEmbedding(
            profile_id="profile_123",
            profile_aspect="preference",
            text="User prefers detailed technical explanations",
            embedding=[0.1, 0.2, 0.3, 0.4, 0.5]
        )
        
        assert embedding.profile_id == "profile_123"
        assert embedding.profile_aspect == "preference"
        assert embedding.text == "User prefers detailed technical explanations"
        assert embedding.embedding == [0.1, 0.2, 0.3, 0.4, 0.5]
        assert embedding.relevance_score == 1.0
        assert isinstance(embedding.id, str)
        assert isinstance(embedding.timestamp, datetime)
    
    def test_embedding_validation_profile_aspect(self):
        """Test validation of profile aspect."""
        # Valid aspect
        embedding = ProfileEmbedding(
            profile_id="profile_123",
            profile_aspect="interest",
            text="User is interested in AI",
            embedding=[0.1, 0.2, 0.3]
        )
        assert embedding.profile_aspect == "interest"
        
        # Invalid aspect
        with pytest.raises(ValidationError):
            ProfileEmbedding(
                profile_id="profile_123",
                profile_aspect="invalid_aspect",
                text="Some text",
                embedding=[0.1, 0.2, 0.3]
            )
    
    def test_embedding_validation_text(self):
        """Test text validation."""
        # Valid text
        embedding = ProfileEmbedding(
            profile_id="profile_123",
            profile_aspect="preference",
            text="Valid text",
            embedding=[0.1, 0.2, 0.3]
        )
        assert embedding.text == "Valid text"
        
        # Empty text
        with pytest.raises(ValidationError):
            ProfileEmbedding(
                profile_id="profile_123",
                profile_aspect="preference",
                text="",
                embedding=[0.1, 0.2, 0.3]
            )
        
        # Whitespace only
        with pytest.raises(ValidationError):
            ProfileEmbedding(
                profile_id="profile_123",
                profile_aspect="preference",
                text="   ",
                embedding=[0.1, 0.2, 0.3]
            )
    
    def test_embedding_validation_embedding(self):
        """Test embedding validation."""
        # Valid embedding
        embedding = ProfileEmbedding(
            profile_id="profile_123",
            profile_aspect="preference",
            text="Test text",
            embedding=[0.1, 0.2, 0.3]
        )
        assert embedding.embedding == [0.1, 0.2, 0.3]
        
        # Empty embedding
        with pytest.raises(ValidationError):
            ProfileEmbedding(
                profile_id="profile_123",
                profile_aspect="preference",
                text="Test text",
                embedding=[]
            )
        
        # Invalid embedding values
        with pytest.raises(ValidationError):
            ProfileEmbedding(
                profile_id="profile_123",
                profile_aspect="preference",
                text="Test text",
                embedding=[0.1, "invalid", 0.3]
            )
    
    def test_update_relevance_score(self):
        """Test updating relevance score."""
        embedding = ProfileEmbedding(
            profile_id="profile_123",
            profile_aspect="preference",
            text="Test text",
            embedding=[0.1, 0.2, 0.3]
        )
        
        original_time = embedding.timestamp
        
        # Valid score
        embedding.update_relevance_score(0.8)
        assert embedding.relevance_score == 0.8
        assert embedding.timestamp > original_time
        
        # Invalid score
        with pytest.raises(ValueError):
            embedding.update_relevance_score(1.5)
        
        with pytest.raises(ValueError):
            embedding.update_relevance_score(-0.1)
    
    def test_embedding_serialization(self):
        """Test embedding serialization."""
        embedding = ProfileEmbedding(
            profile_id="profile_123",
            profile_aspect="preference",
            text="Test text",
            embedding=[0.1, 0.2, 0.3],
            relevance_score=0.9
        )
        
        # Test to_dict
        emb_dict = embedding.to_dict()
        assert emb_dict['profile_id'] == "profile_123"
        assert emb_dict['profile_aspect'] == "preference"
        assert emb_dict['text'] == "Test text"
        assert emb_dict['embedding'] == [0.1, 0.2, 0.3]
        assert emb_dict['relevance_score'] == 0.9
        assert isinstance(emb_dict['timestamp'], str)
        
        # Test from_dict
        emb_restored = ProfileEmbedding.from_dict(emb_dict)
        assert emb_restored.profile_id == embedding.profile_id
        assert emb_restored.profile_aspect == embedding.profile_aspect
        assert emb_restored.text == embedding.text
        assert emb_restored.embedding == embedding.embedding
        assert emb_restored.relevance_score == embedding.relevance_score


class TestProfileUpdate:
    """Tests for ProfileUpdate model."""
    
    def test_update_creation(self):
        """Test basic update creation."""
        update = ProfileUpdate(
            profile_id="profile_123",
            update_type="add",
            field_name="preferences.language",
            new_value="Spanish",
            source="conversation_analysis"
        )
        
        assert update.profile_id == "profile_123"
        assert update.update_type == "add"
        assert update.field_name == "preferences.language"
        assert update.old_value is None
        assert update.new_value == "Spanish"
        assert update.source == "conversation_analysis"
        assert update.confidence == 1.0
        assert isinstance(update.id, str)
        assert isinstance(update.timestamp, datetime)
    
    def test_update_with_old_value(self):
        """Test update creation with old value."""
        update = ProfileUpdate(
            profile_id="profile_123",
            update_type="update",
            field_name="communication_style",
            old_value="neutral",
            new_value="formal",
            source="pattern_detection",
            confidence=0.8
        )
        
        assert update.old_value == "neutral"
        assert update.new_value == "formal"
        assert update.confidence == 0.8
    
    def test_update_validation_update_type(self):
        """Test validation of update type."""
        # Valid type
        update = ProfileUpdate(
            profile_id="profile_123",
            update_type="merge",
            field_name="topics",
            new_value=["AI"],
            source="test"
        )
        assert update.update_type == "merge"
        
        # Invalid type
        with pytest.raises(ValidationError):
            ProfileUpdate(
                profile_id="profile_123",
                update_type="invalid_type",
                field_name="topics",
                new_value=["AI"],
                source="test"
            )
    
    def test_update_validation_source(self):
        """Test source validation."""
        # Valid source
        update = ProfileUpdate(
            profile_id="profile_123",
            update_type="add",
            field_name="test",
            new_value="value",
            source="valid_source"
        )
        assert update.source == "valid_source"
        
        # Empty source
        with pytest.raises(ValidationError):
            ProfileUpdate(
                profile_id="profile_123",
                update_type="add",
                field_name="test",
                new_value="value",
                source=""
            )
        
        # Whitespace only source
        with pytest.raises(ValidationError):
            ProfileUpdate(
                profile_id="profile_123",
                update_type="add",
                field_name="test",
                new_value="value",
                source="   "
            )
    
    def test_update_serialization(self):
        """Test update serialization."""
        update = ProfileUpdate(
            profile_id="profile_123",
            update_type="update",
            field_name="name",
            old_value="Old Name",
            new_value="New Name",
            source="user_input",
            confidence=0.95
        )
        
        # Test to_dict
        update_dict = update.to_dict()
        assert update_dict['profile_id'] == "profile_123"
        assert update_dict['update_type'] == "update"
        assert update_dict['field_name'] == "name"
        assert update_dict['old_value'] == "Old Name"
        assert update_dict['new_value'] == "New Name"
        assert update_dict['source'] == "user_input"
        assert update_dict['confidence'] == 0.95
        assert isinstance(update_dict['timestamp'], str)
        
        # Test from_dict
        update_restored = ProfileUpdate.from_dict(update_dict)
        assert update_restored.profile_id == update.profile_id
        assert update_restored.update_type == update.update_type
        assert update_restored.field_name == update.field_name
        assert update_restored.old_value == update.old_value
        assert update_restored.new_value == update.new_value
        assert update_restored.source == update.source
        assert update_restored.confidence == update.confidence
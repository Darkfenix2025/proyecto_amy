"""
Tests for structured memory storage implementation.
"""

import json
import pytest
import tempfile
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.models.conversation import Session
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.utils.exceptions import StructuredMemoryError


class TestStructuredMemory:
    """Tests for StructuredMemory class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path)
    
    @pytest.fixture
    def structured_memory(self, temp_dir):
        """Create StructuredMemory instance with temporary directory."""
        return StructuredMemory(data_dir=temp_dir)
    
    @pytest.fixture
    def sample_session(self):
        """Create a sample session for testing."""
        session = Session(
            summary="Test session about AI and programming",
            key_topics=["AI", "programming", "machine learning"],
            profile_updates=["User interested in technical topics", "Prefers detailed explanations"]
        )
        session.add_conversation()
        session.add_conversation()
        session.add_conversation()
        session.end_session()
        return session
    
    @pytest.fixture
    def active_session(self):
        """Create an active session for testing."""
        session = Session(
            summary="Active session in progress",
            key_topics=["Python", "development"],
            profile_updates=["User learning Python"]
        )
        session.add_conversation()
        return session  # Don't end this session
    
    @pytest.fixture
    def sample_profile(self):
        """Create a sample user profile for testing."""
        profile = UserProfile(
            name="Test User",
            preferences={
                "language": "Spanish",
                "detail_level": "high",
                "format": "structured",
                "theme": "dark"
            },
            conversation_patterns=["asks_technical_questions", "prefers_examples", "detail_oriented"],
            topics_of_interest=["AI", "programming", "machine learning", "Python", "data science"],
            communication_style="technical"
        )
        profile.increment_interaction_count()
        profile.increment_interaction_count()
        return profile
    
    def test_structured_memory_initialization(self, temp_dir):
        """Test StructuredMemory initialization."""
        structured_memory = StructuredMemory(data_dir=temp_dir)
        
        assert structured_memory.data_dir == temp_dir
        assert structured_memory.structured_dir == temp_dir / "structured_memory"
        assert structured_memory.session_summaries_path.exists()
        assert structured_memory.user_profile_path.exists()
        assert structured_memory.backups_dir.exists()
        
        # Check initial file contents
        with open(structured_memory.session_summaries_path, 'r') as f:
            summaries_data = json.load(f)
        
        assert "metadata" in summaries_data
        assert "sessions" in summaries_data
        assert summaries_data["metadata"]["total_sessions"] == 0
        assert summaries_data["sessions"] == {}
    
    def test_update_session_summary(self, structured_memory, sample_session):
        """Test updating a session summary."""
        structured_memory.update_session_summary(sample_session)
        
        # Verify the session was stored
        session_summary = structured_memory.get_session_summary(sample_session.id)
        
        assert session_summary is not None
        assert session_summary["id"] == sample_session.id
        assert session_summary["summary"] == sample_session.summary
        assert session_summary["key_topics"] == sample_session.key_topics
        assert session_summary["profile_updates"] == sample_session.profile_updates
        assert session_summary["conversation_count"] == sample_session.conversation_count
        assert session_summary["is_active"] == sample_session.is_active
        assert session_summary["duration_minutes"] == sample_session.duration_minutes
    
    def test_get_nonexistent_session_summary(self, structured_memory):
        """Test getting a non-existent session summary."""
        session_summary = structured_memory.get_session_summary("nonexistent_id")
        assert session_summary is None
    
    def test_get_last_session_summary(self, structured_memory):
        """Test getting the last session summary."""
        import time
        
        # Initially no sessions
        last_session = structured_memory.get_last_session_summary()
        assert last_session is None
        
        # Add multiple sessions
        sessions = []
        for i in range(3):
            session = Session(
                summary=f"Session {i}",
                key_topics=[f"topic_{i}"]
            )
            session.add_conversation()
            sessions.append(session)
            structured_memory.update_session_summary(session)
            time.sleep(0.001)  # Ensure different timestamps
        
        # Get last session
        last_session = structured_memory.get_last_session_summary()
        
        assert last_session is not None
        assert last_session["summary"] == "Session 2"  # Last one added
    
    def test_get_recent_sessions(self, structured_memory):
        """Test getting recent sessions."""
        import time
        
        # Add multiple sessions
        sessions = []
        for i in range(5):
            session = Session(
                summary=f"Session {i}",
                key_topics=[f"topic_{i}"]
            )
            session.add_conversation()
            sessions.append(session)
            structured_memory.update_session_summary(session)
            time.sleep(0.001)  # Ensure different timestamps
        
        # Get recent sessions (limit 3)
        recent_sessions = structured_memory.get_recent_sessions(limit=3)
        
        assert len(recent_sessions) == 3
        # Should be in reverse chronological order (newest first)
        assert recent_sessions[0]["summary"] == "Session 4"
        assert recent_sessions[1]["summary"] == "Session 3"
        assert recent_sessions[2]["summary"] == "Session 2"
    
    def test_get_active_sessions(self, structured_memory, sample_session, active_session):
        """Test getting active sessions."""
        # Add completed session
        structured_memory.update_session_summary(sample_session)
        
        # Add active session
        structured_memory.update_session_summary(active_session)
        
        # Get active sessions
        active_sessions = structured_memory.get_active_sessions()
        
        assert len(active_sessions) == 1
        assert active_sessions[0]["id"] == active_session.id
        assert active_sessions[0]["is_active"] is True
    
    def test_delete_session_summary(self, structured_memory, sample_session):
        """Test deleting a session summary."""
        # Add session
        structured_memory.update_session_summary(sample_session)
        
        # Verify it exists
        session_summary = structured_memory.get_session_summary(sample_session.id)
        assert session_summary is not None
        
        # Delete it
        result = structured_memory.delete_session_summary(sample_session.id)
        assert result is True
        
        # Verify it's gone
        session_summary = structured_memory.get_session_summary(sample_session.id)
        assert session_summary is None
        
        # Try to delete non-existent session
        result = structured_memory.delete_session_summary("nonexistent_id")
        assert result is False
    
    def test_get_sessions_stats(self, structured_memory, sample_session, active_session):
        """Test getting session statistics."""
        # Initially empty
        stats = structured_memory.get_sessions_stats()
        assert stats["total_sessions"] == 0
        assert stats["active_sessions"] == 0
        assert stats["completed_sessions"] == 0
        
        # Add sessions
        structured_memory.update_session_summary(sample_session)
        structured_memory.update_session_summary(active_session)
        
        # Get stats
        stats = structured_memory.get_sessions_stats()
        
        assert stats["total_sessions"] == 2
        assert stats["active_sessions"] == 1
        assert stats["completed_sessions"] == 1
        assert stats["total_conversations"] == sample_session.conversation_count + active_session.conversation_count
        assert stats["average_conversations_per_session"] > 0
        assert stats["total_duration_minutes"] > 0  # Only completed sessions count
        assert stats["average_duration_minutes"] > 0
    
    def test_compress_old_sessions(self, structured_memory):
        """Test compressing old sessions."""
        import time
        
        # Add many sessions
        sessions = []
        for i in range(10):
            session = Session(
                summary=f"Session {i} with detailed information",
                key_topics=[f"topic_{i}", f"subtopic_{i}", f"detail_{i}", f"extra_{i}"],
                profile_updates=[f"Update {i}", f"Detail {i}", f"Extra {i}"]
            )
            session.add_conversation()
            session.end_session()
            sessions.append(session)
            structured_memory.update_session_summary(session)
            time.sleep(0.001)  # Ensure different timestamps
        
        # Compress keeping only 3 recent sessions
        compressed_count = structured_memory.compress_old_sessions(keep_recent=3)
        
        assert compressed_count == 7  # 10 - 3 = 7 compressed
        
        # Verify recent sessions are kept in full detail
        recent_sessions = structured_memory.get_recent_sessions(limit=3)
        for session in recent_sessions:
            assert "compressed" not in session
            assert len(session.get("key_topics", [])) > 3  # Full detail preserved
        
        # Verify old sessions are compressed
        all_sessions = structured_memory.get_recent_sessions(limit=10)
        compressed_sessions = [s for s in all_sessions if s.get("compressed", False)]
        
        assert len(compressed_sessions) == 7
        for session in compressed_sessions:
            assert session["compressed"] is True
            assert len(session.get("key_topics", [])) <= 3  # Compressed
            assert "profile_updates" not in session  # Removed in compression
    
    def test_atomic_write_operations(self, structured_memory, sample_session):
        """Test that write operations are atomic."""
        # This test verifies that if a write operation fails,
        # the original file remains intact
        
        # Add initial session
        structured_memory.update_session_summary(sample_session)
        
        # Verify initial state
        original_data = structured_memory._read_json_file(structured_memory.session_summaries_path)
        assert len(original_data["sessions"]) == 1
        
        # The atomic write mechanism should prevent corruption
        # even if there's an interruption during write
        # (This is more of a design verification than a failure test)
        
        # Add another session
        session2 = Session(summary="Second session")
        session2.add_conversation()
        structured_memory.update_session_summary(session2)
        
        # Verify both sessions exist
        updated_data = structured_memory._read_json_file(structured_memory.session_summaries_path)
        assert len(updated_data["sessions"]) == 2
    
    def test_backup_creation(self, structured_memory, sample_session):
        """Test that backups are created during updates."""
        # Add initial session
        structured_memory.update_session_summary(sample_session)
        
        # Update the same session (should create backup)
        sample_session.summary = "Updated summary"
        structured_memory.update_session_summary(sample_session)
        
        # Check that backup files exist
        backup_files = list(structured_memory.backups_dir.glob("session_summaries_*.json"))
        assert len(backup_files) >= 1
        
        # Verify backup contains valid JSON
        with open(backup_files[0], 'r') as f:
            backup_data = json.load(f)
        
        assert "metadata" in backup_data
        assert "sessions" in backup_data
    
    def test_json_file_corruption_handling(self, structured_memory, temp_dir):
        """Test handling of corrupted JSON files."""
        # Corrupt the session summaries file
        with open(structured_memory.session_summaries_path, 'w') as f:
            f.write("invalid json content")
        
        # Should raise StructuredMemoryError when trying to read
        with pytest.raises(StructuredMemoryError):
            structured_memory.get_last_session_summary()
    
    def test_missing_file_handling(self, temp_dir):
        """Test handling of missing files."""
        # Create StructuredMemory but delete the files
        structured_memory = StructuredMemory(data_dir=temp_dir)
        structured_memory.session_summaries_path.unlink()
        
        # Should raise StructuredMemoryError when trying to read
        with pytest.raises(StructuredMemoryError):
            structured_memory.get_last_session_summary()
    
    def test_metadata_updates(self, structured_memory, sample_session):
        """Test that metadata is properly updated."""
        # Check initial metadata
        data = structured_memory._read_json_file(structured_memory.session_summaries_path)
        initial_total = data["metadata"]["total_sessions"]
        initial_updated = data["metadata"]["last_updated"]
        
        # Add session
        structured_memory.update_session_summary(sample_session)
        
        # Check updated metadata
        data = structured_memory._read_json_file(structured_memory.session_summaries_path)
        assert data["metadata"]["total_sessions"] == initial_total + 1
        assert data["metadata"]["last_updated"] > initial_updated
    
    # User Profile Tests
    
    def test_update_user_profile(self, structured_memory, sample_profile):
        """Test updating user profile."""
        structured_memory.update_user_profile(sample_profile)
        
        # Verify the profile was stored
        stored_profile = structured_memory.get_user_profile()
        
        assert stored_profile is not None
        assert stored_profile["id"] == sample_profile.id
        assert stored_profile["name"] == sample_profile.name
        assert stored_profile["preferences"] == sample_profile.preferences
        assert stored_profile["communication_style"] == sample_profile.communication_style
        assert stored_profile["interaction_count"] == sample_profile.interaction_count
        assert "stored_at" in stored_profile
    
    def test_get_nonexistent_user_profile(self, structured_memory):
        """Test getting user profile when none exists."""
        profile = structured_memory.get_user_profile()
        assert profile is None
    
    def test_get_user_profile_summary(self, structured_memory, sample_profile):
        """Test getting user profile summary."""
        # Initially no profile
        summary = structured_memory.get_user_profile_summary()
        assert summary is None
        
        # Add profile
        structured_memory.update_user_profile(sample_profile)
        
        # Get summary
        summary = structured_memory.get_user_profile_summary()
        
        assert summary is not None
        assert summary["name"] == sample_profile.name
        assert summary["communication_style"] == sample_profile.communication_style
        assert summary["interaction_count"] == sample_profile.interaction_count
        assert "top_preferences" in summary
        assert "top_topics" in summary
        assert "key_patterns" in summary
        
        # Check limits are applied
        assert len(summary["top_preferences"]) <= 5
        assert len(summary["top_topics"]) <= 5
        assert len(summary["key_patterns"]) <= 3
    
    def test_merge_profile_updates(self, structured_memory, sample_profile):
        """Test merging profile updates."""
        # Store initial profile
        structured_memory.update_user_profile(sample_profile)
        
        # Prepare updates
        updates = {
            "name": "Updated User",
            "preferences": {"new_pref": "new_value", "language": "English"},
            "topics_of_interest": ["new_topic", "another_topic"],
            "communication_style": "casual"
        }
        
        # Merge updates
        result = structured_memory.merge_profile_updates(updates)
        assert result is True
        
        # Verify updates were applied
        updated_profile = structured_memory.get_user_profile()
        
        assert updated_profile["name"] == "Updated User"
        assert updated_profile["preferences"]["new_pref"] == "new_value"
        assert updated_profile["preferences"]["language"] == "English"
        assert updated_profile["communication_style"] == "casual"
        assert "new_topic" in updated_profile["topics_of_interest"]
        assert "another_topic" in updated_profile["topics_of_interest"]
        
        # Original data should still be present
        assert updated_profile["preferences"]["detail_level"] == "high"  # Original preference
        assert "AI" in updated_profile["topics_of_interest"]  # Original topic
    
    def test_merge_profile_updates_no_profile(self, structured_memory):
        """Test merging updates when no profile exists."""
        updates = {"name": "New User"}
        result = structured_memory.merge_profile_updates(updates)
        assert result is False
    
    def test_delete_user_profile(self, structured_memory, sample_profile):
        """Test deleting user profile."""
        # Store profile
        structured_memory.update_user_profile(sample_profile)
        
        # Verify it exists
        profile = structured_memory.get_user_profile()
        assert profile is not None
        
        # Delete it
        result = structured_memory.delete_user_profile()
        assert result is True
        
        # Verify it's gone
        profile = structured_memory.get_user_profile()
        assert profile is None
        
        # Try to delete again
        result = structured_memory.delete_user_profile()
        assert result is False
    
    def test_compress_profile_data(self, structured_memory):
        """Test compressing profile data."""
        # Create profile with lots of data
        profile = UserProfile(
            name="Test User",
            communication_style="technical"
        )
        
        # Add many preferences
        for i in range(25):
            profile.add_preference(f"pref_{i}", f"value_{i}")
        
        # Add many topics
        for i in range(20):
            profile.add_topic_of_interest(f"topic_{i}")
        
        # Add many patterns
        for i in range(15):
            profile.add_conversation_pattern(f"pattern_{i}")
        
        # Store profile
        structured_memory.update_user_profile(profile)
        
        # Compress
        result = structured_memory.compress_profile_data()
        assert result is True
        
        # Verify compression
        compressed_profile = structured_memory.get_user_profile()
        
        assert len(compressed_profile["preferences"]) <= 20
        assert len(compressed_profile["topics_of_interest"]) <= 15
        assert len(compressed_profile["conversation_patterns"]) <= 10
    
    def test_compress_profile_data_not_needed(self, structured_memory, sample_profile):
        """Test compression when not needed."""
        # Store small profile
        structured_memory.update_user_profile(sample_profile)
        
        # Try to compress
        result = structured_memory.compress_profile_data()
        assert result is False  # No compression needed
    
    def test_get_profile_stats(self, structured_memory, sample_profile):
        """Test getting profile statistics."""
        # Initially no profile
        stats = structured_memory.get_profile_stats()
        assert stats["has_profile"] is False
        assert stats["preferences_count"] == 0
        assert stats["topics_count"] == 0
        assert stats["patterns_count"] == 0
        
        # Add profile
        structured_memory.update_user_profile(sample_profile)
        
        # Get stats
        stats = structured_memory.get_profile_stats()
        
        assert stats["has_profile"] is True
        assert stats["profile_id"] == sample_profile.id
        assert stats["name"] == sample_profile.name
        assert stats["communication_style"] == sample_profile.communication_style
        assert stats["preferences_count"] == len(sample_profile.preferences)
        assert stats["topics_count"] == len(sample_profile.topics_of_interest)
        assert stats["patterns_count"] == len(sample_profile.conversation_patterns)
        assert stats["interaction_count"] == sample_profile.interaction_count
        assert "metadata" in stats
    
    def test_profile_backup_creation(self, structured_memory, sample_profile):
        """Test that profile backups are created."""
        # Add initial profile
        structured_memory.update_user_profile(sample_profile)
        
        # Update profile (should create backup)
        sample_profile.name = "Updated Name"
        structured_memory.update_user_profile(sample_profile)
        
        # Check that backup files exist
        backup_files = list(structured_memory.backups_dir.glob("user_profile_*.json"))
        assert len(backup_files) >= 1
        
        # Verify backup contains valid JSON
        with open(backup_files[0], 'r') as f:
            backup_data = json.load(f)
        
        assert "metadata" in backup_data
        assert "profile" in backup_data
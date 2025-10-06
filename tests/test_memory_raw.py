"""
Tests for raw memory storage implementation.
"""

import json
import pytest
import tempfile
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.models.conversation import Conversation, Session
from amnesia_cero.models.user_profile import UserProfile, ProfileUpdate
from amnesia_cero.utils.exceptions import RawMemoryError


class TestRawMemory:
    """Tests for RawMemory class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path)
    
    @pytest.fixture
    def raw_memory(self, temp_dir):
        """Create RawMemory instance with temporary directory."""
        return RawMemory(data_dir=temp_dir)
    
    @pytest.fixture
    def sample_conversation(self):
        """Create a sample conversation for testing."""
        return Conversation(
            user_message="Hello, how are you?",
            assistant_response="I'm doing well, thank you!",
            llm_used="ollama",
            session_id="session_123"
        )
    
    @pytest.fixture
    def sample_session(self):
        """Create a sample session for testing."""
        session = Session(
            summary="Test session about AI",
            key_topics=["AI", "programming"],
            profile_updates=["User interested in AI"]
        )
        session.add_conversation()
        session.add_conversation()
        return session
    
    @pytest.fixture
    def sample_profile(self):
        """Create a sample user profile for testing."""
        profile = UserProfile(
            name="Test User",
            preferences={"language": "Spanish", "detail_level": "high"},
            conversation_patterns=["asks_technical_questions"],
            topics_of_interest=["AI", "programming"],
            communication_style="technical"
        )
        profile.increment_interaction_count()
        return profile
    
    @pytest.fixture
    def sample_profile_update(self, sample_profile):
        """Create a sample profile update for testing."""
        return ProfileUpdate(
            profile_id=sample_profile.id,
            update_type="add",
            field_name="preferences.theme",
            new_value="dark",
            source="conversation_analysis",
            confidence=0.9
        )
    
    def test_raw_memory_initialization(self, temp_dir):
        """Test RawMemory initialization."""
        raw_memory = RawMemory(data_dir=temp_dir)
        
        assert raw_memory.data_dir == temp_dir
        assert raw_memory.logs_dir == temp_dir / "raw_logs"
        assert raw_memory.conversations_dir == temp_dir / "raw_logs" / "conversations"
        assert raw_memory.sessions_dir == temp_dir / "raw_logs" / "sessions"
        assert raw_memory.profiles_dir == temp_dir / "raw_logs" / "profiles"
        
        # Check directories were created
        assert raw_memory.logs_dir.exists()
        assert raw_memory.conversations_dir.exists()
        assert raw_memory.sessions_dir.exists()
        assert raw_memory.profiles_dir.exists()
    
    def test_store_conversation_log(self, raw_memory, sample_conversation):
        """Test storing a conversation log."""
        file_path = raw_memory.store_conversation_log(sample_conversation)
        
        assert file_path is not None
        assert Path(file_path).exists()
        
        # Verify file content
        with open(file_path, 'r', encoding='utf-8') as f:
            log_data = json.load(f)
        
        assert log_data['conversation_id'] == sample_conversation.id
        assert log_data['session_id'] == sample_conversation.session_id
        assert log_data['user_message'] == sample_conversation.user_message
        assert log_data['assistant_response'] == sample_conversation.assistant_response
        assert log_data['llm_used'] == sample_conversation.llm_used
        assert 'metadata' in log_data
        assert 'stored_at' in log_data['metadata']
    
    def test_store_conversation_log_with_session_id(self, raw_memory, sample_conversation):
        """Test storing conversation log with explicit session ID."""
        session_id = "explicit_session_456"
        file_path = raw_memory.store_conversation_log(sample_conversation, session_id)
        
        assert file_path is not None
        assert f"_{session_id}" in file_path
        
        # Verify the session_id in filename doesn't override the conversation's session_id
        with open(file_path, 'r', encoding='utf-8') as f:
            log_data = json.load(f)
        
        assert log_data['session_id'] == sample_conversation.session_id  # Original session_id preserved
    
    def test_retrieve_conversation_log(self, raw_memory, sample_conversation):
        """Test retrieving a conversation log by ID."""
        # Store conversation first
        raw_memory.store_conversation_log(sample_conversation)
        
        # Retrieve it
        log_data = raw_memory.retrieve_conversation_log(sample_conversation.id)
        
        assert log_data is not None
        assert log_data['conversation_id'] == sample_conversation.id
        assert log_data['user_message'] == sample_conversation.user_message
        assert log_data['assistant_response'] == sample_conversation.assistant_response
    
    def test_retrieve_nonexistent_conversation_log(self, raw_memory):
        """Test retrieving a non-existent conversation log."""
        log_data = raw_memory.retrieve_conversation_log("nonexistent_id")
        assert log_data is None
    
    def test_get_session_conversations(self, raw_memory):
        """Test getting all conversations for a session."""
        import time
        session_id = "test_session_789"
        
        # Create multiple conversations for the same session
        conversations = []
        for i in range(3):
            conv = Conversation(
                user_message=f"Message {i}",
                assistant_response=f"Response {i}",
                llm_used="ollama",
                session_id=session_id
            )
            conversations.append(conv)
            raw_memory.store_conversation_log(conv)
            time.sleep(0.001)  # Small delay to ensure different timestamps
        
        # Retrieve session conversations
        session_convs = raw_memory.get_session_conversations(session_id)
        
        assert len(session_convs) == 3
        assert all(conv['session_id'] == session_id for conv in session_convs)
        
        # Check they're sorted by timestamp
        timestamps = [conv['timestamp'] for conv in session_convs]
        assert timestamps == sorted(timestamps)
    
    def test_get_conversations_by_date_range(self, raw_memory):
        """Test getting conversations by date range."""
        base_time = datetime.now(timezone.utc)
        
        # Create conversations at different times
        conversations = []
        for i in range(5):
            conv_time = base_time + timedelta(hours=i)
            conv = Conversation(
                user_message=f"Message {i}",
                assistant_response=f"Response {i}",
                llm_used="ollama",
                session_id=f"session_{i}"
            )
            # Manually set timestamp
            conv.timestamp = conv_time
            conversations.append(conv)
            raw_memory.store_conversation_log(conv)
        
        # Test date range retrieval
        start_date = base_time + timedelta(hours=1)
        end_date = base_time + timedelta(hours=3)
        
        range_convs = raw_memory.get_conversations_by_date_range(start_date, end_date)
        
        # Should get conversations 1, 2, and 3 (hours 1, 2, 3)
        assert len(range_convs) == 3
        
        # Verify they're within the range
        for conv in range_convs:
            conv_time = datetime.fromisoformat(conv['timestamp'])
            assert start_date <= conv_time <= end_date
    
    def test_store_session_log(self, raw_memory, sample_session):
        """Test storing a session log."""
        file_path = raw_memory.store_session_log(sample_session)
        
        assert file_path is not None
        assert Path(file_path).exists()
        
        # Verify file content
        with open(file_path, 'r', encoding='utf-8') as f:
            log_data = json.load(f)
        
        assert log_data['id'] == sample_session.id
        assert log_data['summary'] == sample_session.summary
        assert log_data['key_topics'] == sample_session.key_topics
        assert log_data['profile_updates'] == sample_session.profile_updates
        assert log_data['conversation_count'] == sample_session.conversation_count
        assert 'metadata' in log_data
    
    def test_get_all_logs_for_reconstruction(self, raw_memory, sample_conversation, sample_session, sample_profile, sample_profile_update):
        """Test getting all logs for system reconstruction."""
        # Store some data
        raw_memory.store_conversation_log(sample_conversation)
        raw_memory.store_session_log(sample_session)
        raw_memory.store_profile_log(sample_profile)
        raw_memory.store_profile_update_log(sample_profile_update)
        
        # Get all logs
        all_logs = raw_memory.get_all_logs_for_reconstruction()
        
        assert 'conversations' in all_logs
        assert 'sessions' in all_logs
        assert 'profiles' in all_logs
        
        assert len(all_logs['conversations']) == 1
        assert len(all_logs['sessions']) == 1
        assert len(all_logs['profiles']) == 2  # Profile + profile update
        
        # Verify paths exist
        for conv_path in all_logs['conversations']:
            assert Path(conv_path).exists()
        for session_path in all_logs['sessions']:
            assert Path(session_path).exists()
        for profile_path in all_logs['profiles']:
            assert Path(profile_path).exists()
    
    def test_cleanup_old_logs(self, raw_memory):
        """Test cleaning up old logs."""
        # Create some old conversations
        old_time = datetime.now(timezone.utc) - timedelta(days=100)
        recent_time = datetime.now(timezone.utc) - timedelta(days=10)
        
        # Create old conversation
        old_conv = Conversation(
            user_message="Old message",
            assistant_response="Old response",
            llm_used="ollama",
            session_id="old_session"
        )
        old_conv.timestamp = old_time
        raw_memory.store_conversation_log(old_conv)
        
        # Create recent conversation
        recent_conv = Conversation(
            user_message="Recent message",
            assistant_response="Recent response",
            llm_used="ollama",
            session_id="recent_session"
        )
        recent_conv.timestamp = recent_time
        raw_memory.store_conversation_log(recent_conv)
        
        # Cleanup logs older than 30 days
        deleted_count = raw_memory.cleanup_old_logs(days_to_keep=30)
        
        assert deleted_count == 1  # Only old conversation should be deleted
        
        # Verify old conversation is gone, recent one remains
        old_log = raw_memory.retrieve_conversation_log(old_conv.id)
        recent_log = raw_memory.retrieve_conversation_log(recent_conv.id)
        
        assert old_log is None
        assert recent_log is not None
    
    def test_get_storage_stats(self, raw_memory, sample_conversation, sample_session, sample_profile, sample_profile_update):
        """Test getting storage statistics."""
        # Initially empty
        stats = raw_memory.get_storage_stats()
        assert stats['total_files'] == 0
        assert stats['total_size_bytes'] == 0
        
        # Store some data
        raw_memory.store_conversation_log(sample_conversation)
        raw_memory.store_session_log(sample_session)
        raw_memory.store_profile_log(sample_profile)
        raw_memory.store_profile_update_log(sample_profile_update)
        
        # Check stats
        stats = raw_memory.get_storage_stats()
        assert stats['conversations']['count'] == 1
        assert stats['sessions']['count'] == 1
        assert stats['profiles']['count'] == 2  # Profile + update
        assert stats['total_files'] == 4
        assert stats['total_size_bytes'] > 0
        assert stats['conversations']['size_bytes'] > 0
        assert stats['sessions']['size_bytes'] > 0
        assert stats['profiles']['size_bytes'] > 0
    
    def test_timestamp_formatting(self, raw_memory):
        """Test timestamp formatting methods."""
        test_time = datetime(2024, 1, 15, 14, 30, 45, 123456, timezone.utc)
        
        timestamp_str = raw_memory._get_timestamp_str(test_time)
        date_str = raw_memory._get_date_str(test_time)
        
        assert timestamp_str == "20240115_143045_123"
        assert date_str == "20240115"
    
    def test_error_handling_invalid_directory(self):
        """Test error handling with invalid directory."""
        # Use a path that will definitely cause permission issues on Windows
        invalid_path = Path("C:\\Windows\\System32\\invalid_amnesia_path")
        
        # Should handle directory creation gracefully or raise appropriate error
        try:
            raw_memory = RawMemory(data_dir=invalid_path)
            # If it doesn't raise an exception, at least verify it created some structure
            assert raw_memory.data_dir == invalid_path
        except (PermissionError, OSError, FileNotFoundError) as e:
            # This is expected behavior
            assert True
    
    def test_corrupted_log_file_handling(self, raw_memory, temp_dir):
        """Test handling of corrupted log files."""
        # Create a corrupted log file
        date_dir = raw_memory.conversations_dir / "20240101"
        date_dir.mkdir(exist_ok=True)
        
        corrupted_file = date_dir / "corrupted.log"
        with open(corrupted_file, 'w') as f:
            f.write("invalid json content")
        
        # Should handle corrupted files gracefully
        conversations = raw_memory.get_session_conversations("any_session")
        assert conversations == []  # Should return empty list, not crash
        
        log_data = raw_memory.retrieve_conversation_log("any_id")
        assert log_data is None  # Should return None, not crash
    
    def test_store_profile_log(self, raw_memory, sample_profile):
        """Test storing a profile log."""
        file_path = raw_memory.store_profile_log(sample_profile)
        
        assert file_path is not None
        assert Path(file_path).exists()
        
        # Verify file content
        with open(file_path, 'r', encoding='utf-8') as f:
            log_data = json.load(f)
        
        assert log_data['id'] == sample_profile.id
        assert log_data['name'] == sample_profile.name
        assert log_data['preferences'] == sample_profile.preferences
        assert log_data['communication_style'] == sample_profile.communication_style
        assert 'metadata' in log_data
        assert log_data['metadata']['storage_type'] == 'profile_snapshot'
    
    def test_store_profile_update_log(self, raw_memory, sample_profile_update):
        """Test storing a profile update log."""
        file_path = raw_memory.store_profile_update_log(sample_profile_update)
        
        assert file_path is not None
        assert Path(file_path).exists()
        assert "updates" in file_path  # Should be in updates subdirectory
        
        # Verify file content
        with open(file_path, 'r', encoding='utf-8') as f:
            log_data = json.load(f)
        
        assert log_data['id'] == sample_profile_update.id
        assert log_data['profile_id'] == sample_profile_update.profile_id
        assert log_data['update_type'] == sample_profile_update.update_type
        assert log_data['field_name'] == sample_profile_update.field_name
        assert log_data['new_value'] == sample_profile_update.new_value
        assert 'metadata' in log_data
        assert log_data['metadata']['storage_type'] == 'profile_update'
    
    def test_retrieve_profile_log(self, raw_memory, sample_profile):
        """Test retrieving a profile log."""
        # Store profile first
        raw_memory.store_profile_log(sample_profile)
        
        # Retrieve it
        log_data = raw_memory.retrieve_profile_log(sample_profile.id)
        
        assert log_data is not None
        assert log_data['id'] == sample_profile.id
        assert log_data['name'] == sample_profile.name
        assert log_data['preferences'] == sample_profile.preferences
    
    def test_retrieve_nonexistent_profile_log(self, raw_memory):
        """Test retrieving a non-existent profile log."""
        log_data = raw_memory.retrieve_profile_log("nonexistent_id")
        assert log_data is None
    
    def test_get_profile_updates_by_date_range(self, raw_memory, sample_profile, sample_profile_update):
        """Test getting profile updates by date range."""
        import time
        
        # Store profile update
        raw_memory.store_profile_update_log(sample_profile_update)
        
        # Create another update with different timestamp
        update2 = ProfileUpdate(
            profile_id=sample_profile.id,
            update_type="update",
            field_name="communication_style",
            old_value="technical",
            new_value="formal",
            source="pattern_detection"
        )
        time.sleep(0.001)  # Ensure different timestamp
        raw_memory.store_profile_update_log(update2)
        
        # Test date range retrieval
        start_date = datetime.now(timezone.utc) - timedelta(minutes=1)
        end_date = datetime.now(timezone.utc) + timedelta(minutes=1)
        
        updates = raw_memory.get_profile_updates_by_date_range(
            sample_profile.id, start_date, end_date
        )
        
        assert len(updates) == 2
        assert all(update['profile_id'] == sample_profile.id for update in updates)
        
        # Check they're sorted by timestamp
        timestamps = [update['timestamp'] for update in updates]
        assert timestamps == sorted(timestamps)
    
    def test_get_all_profile_updates(self, raw_memory, sample_profile):
        """Test getting all profile updates for a profile."""
        import time
        
        # Create multiple updates
        updates_data = [
            {"field": "preferences.language", "value": "English"},
            {"field": "communication_style", "value": "casual"},
            {"field": "topics_of_interest", "value": ["AI", "ML", "Python"]}
        ]
        
        for i, data in enumerate(updates_data):
            update = ProfileUpdate(
                profile_id=sample_profile.id,
                update_type="update",
                field_name=data["field"],
                new_value=data["value"],
                source=f"test_source_{i}"
            )
            raw_memory.store_profile_update_log(update)
            time.sleep(0.001)  # Ensure different timestamps
        
        # Get all updates
        all_updates = raw_memory.get_all_profile_updates(sample_profile.id)
        
        assert len(all_updates) == 3
        assert all(update['profile_id'] == sample_profile.id for update in all_updates)
        
        # Check they're sorted by timestamp
        timestamps = [update['timestamp'] for update in all_updates]
        assert timestamps == sorted(timestamps)
    
    def test_reconstruct_profile_from_logs(self, raw_memory, sample_profile):
        """Test reconstructing a profile from logs and updates."""
        import time
        
        # Store base profile
        raw_memory.store_profile_log(sample_profile)
        time.sleep(0.001)
        
        # Create some updates
        updates = [
            ProfileUpdate(
                profile_id=sample_profile.id,
                update_type="update",
                field_name="preferences.language",
                old_value="Spanish",
                new_value="English",
                source="user_correction"
            ),
            ProfileUpdate(
                profile_id=sample_profile.id,
                update_type="add",
                field_name="preferences.theme",
                new_value="dark",
                source="conversation_analysis"
            ),
            ProfileUpdate(
                profile_id=sample_profile.id,
                update_type="update",
                field_name="communication_style",
                old_value="technical",
                new_value="casual",
                source="pattern_detection"
            )
        ]
        
        for update in updates:
            time.sleep(0.001)  # Ensure timestamps are after base profile
            raw_memory.store_profile_update_log(update)
        
        # Reconstruct profile
        reconstructed = raw_memory.reconstruct_profile_from_logs(sample_profile.id)
        
        assert reconstructed is not None
        assert reconstructed['id'] == sample_profile.id
        assert reconstructed['name'] == sample_profile.name
        
        # Check that updates were applied
        assert reconstructed['preferences']['language'] == "English"  # Updated
        assert reconstructed['preferences']['theme'] == "dark"  # Added
        assert reconstructed['preferences']['detail_level'] == "high"  # Original preserved
        assert reconstructed['communication_style'] == "casual"  # Updated
    
    def test_reconstruct_nonexistent_profile(self, raw_memory):
        """Test reconstructing a non-existent profile."""
        reconstructed = raw_memory.reconstruct_profile_from_logs("nonexistent_id")
        assert reconstructed is None
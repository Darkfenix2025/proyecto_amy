"""
Tests for BackgroundProcessor system.
"""

import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import Mock, patch, AsyncMock

from amnesia_cero.orchestrator.background_processor import (
    BackgroundProcessor, BackgroundTask, TaskPriority, TaskStatus
)


class TestBackgroundProcessor:
    """Tests for BackgroundProcessor class."""
    
    @pytest.fixture
    def mock_vector_memory(self):
        """Mock vector memory for testing."""
        mock = Mock()
        mock.store_profile_embedding.return_value = None
        return mock
    
    @pytest.fixture
    def mock_structured_memory(self):
        """Mock structured memory for testing."""
        mock = Mock()
        mock.update_user_profile.return_value = None
        mock.update_session_summary.return_value = None
        mock.compress_old_data_to_vectors.return_value = 5
        return mock
    
    @pytest.fixture
    def mock_raw_memory(self):
        """Mock raw memory for testing."""
        mock = Mock()
        mock.get_conversation_logs.return_value = [
            {"user_message": "Hello", "assistant_response": "Hi there!"},
            {"user_message": "How are you?", "assistant_response": "I'm doing well!"},
            {"user_message": "What's the weather?", "assistant_response": "It's sunny today!"}
        ]
        mock.cleanup_old_logs.return_value = 10
        return mock
    
    @pytest.fixture
    def mock_llm_manager(self):
        """Mock LLM manager for testing."""
        mock = Mock()
        mock.generate_response.return_value = Mock(
            content="This is a comprehensive summary of the conversation session covering the main topics discussed."
        )
        return mock
    
    @pytest.fixture
    def background_processor(
        self,
        mock_vector_memory,
        mock_structured_memory,
        mock_raw_memory,
        mock_llm_manager
    ):
        """Create BackgroundProcessor instance with mocked dependencies."""
        return BackgroundProcessor(
            vector_memory=mock_vector_memory,
            structured_memory=mock_structured_memory,
            raw_memory=mock_raw_memory,
            llm_manager=mock_llm_manager,
            max_concurrent_tasks=2
        )
    
    def test_background_processor_initialization(self, background_processor):
        """Test BackgroundProcessor initialization."""
        assert background_processor.vector_memory is not None
        assert background_processor.structured_memory is not None
        assert background_processor.raw_memory is not None
        assert background_processor.llm_manager is not None
        assert background_processor.max_concurrent_tasks == 2
        assert not background_processor.is_running
        assert background_processor.task_queue.qsize() == 0
    
    @pytest.mark.asyncio
    async def test_start_and_stop(self, background_processor):
        """Test starting and stopping the background processor."""
        # Start the processor
        await background_processor.start()
        
        assert background_processor.is_running
        assert len(background_processor.workers) > 0
        
        # Stop the processor
        await background_processor.stop()
        
        assert not background_processor.is_running
        assert len(background_processor.workers) == 0
    
    @pytest.mark.asyncio
    async def test_schedule_profile_learning(self, background_processor):
        """Test scheduling profile learning task."""
        user_id = "test-user"
        conversation_data = {
            "user_message": "I love programming in Python",
            "assistant_response": "That's great! Python is a versatile language.",
            "context": {}
        }
        
        task_id = await background_processor.schedule_profile_learning(
            user_id, conversation_data, TaskPriority.HIGH
        )
        
        assert task_id.startswith("profile_learning_test-user_")
        assert background_processor.task_queue.qsize() == 1
        
        # Get the task from queue to verify
        task = await background_processor.task_queue.get()
        assert task.task_type == "profile_learning"
        assert task.priority == TaskPriority.HIGH
        assert task.data["user_id"] == user_id
        assert task.data["conversation_data"] == conversation_data
    
    @pytest.mark.asyncio
    async def test_schedule_session_summarization(self, background_processor):
        """Test scheduling session summarization task."""
        session_id = "test-session"
        
        task_id = await background_processor.schedule_session_summarization(
            session_id, TaskPriority.MEDIUM
        )
        
        assert task_id.startswith("session_summary_test-session_")
        assert background_processor.task_queue.qsize() == 1
        
        # Get the task from queue to verify
        task = await background_processor.task_queue.get()
        assert task.task_type == "session_summarization"
        assert task.priority == TaskPriority.MEDIUM
        assert task.data["session_id"] == session_id
    
    @pytest.mark.asyncio
    async def test_schedule_memory_optimization(self, background_processor):
        """Test scheduling memory optimization task."""
        task_id = await background_processor.schedule_memory_optimization(TaskPriority.LOW)
        
        assert task_id.startswith("memory_optimization_")
        assert background_processor.task_queue.qsize() == 1
        
        # Get the task from queue to verify
        task = await background_processor.task_queue.get()
        assert task.task_type == "memory_optimization"
        assert task.priority == TaskPriority.LOW
    
    @pytest.mark.asyncio
    async def test_schedule_vector_embedding_update(self, background_processor):
        """Test scheduling vector embedding update task."""
        user_id = "test-user"
        profile_updates = {
            "topics_of_interest": ["programming", "ai"],
            "communication_style": "detailed"
        }
        
        task_id = await background_processor.schedule_vector_embedding_update(
            user_id, profile_updates, TaskPriority.HIGH
        )
        
        assert task_id.startswith("vector_embedding_test-user_")
        assert background_processor.task_queue.qsize() == 1
        
        # Get the task from queue to verify
        task = await background_processor.task_queue.get()
        assert task.task_type == "vector_embedding_update"
        assert task.priority == TaskPriority.HIGH
        assert task.data["user_id"] == user_id
        assert task.data["profile_updates"] == profile_updates
    
    def test_get_task_status_not_found(self, background_processor):
        """Test getting status of non-existent task."""
        status = background_processor.get_task_status("nonexistent-task")
        assert status is None
    
    def test_get_statistics(self, background_processor):
        """Test getting background processor statistics."""
        stats = background_processor.get_statistics()
        
        assert "is_running" in stats
        assert "active_workers" in stats
        assert "queue_size" in stats
        assert "active_tasks" in stats
        assert "completed_tasks" in stats
        assert "stats" in stats
        
        assert stats["is_running"] is False
        assert stats["queue_size"] == 0
        assert stats["active_tasks"] == 0
        assert stats["completed_tasks"] == 0
    
    @pytest.mark.asyncio
    async def test_process_profile_learning_task(self, background_processor):
        """Test processing profile learning task."""
        # Create a profile learning task
        task = BackgroundTask(
            task_id="test-profile-task",
            task_type="profile_learning",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={
                "user_id": "test-user",
                "conversation_data": {
                    "user_message": "I love programming and machine learning",
                    "assistant_response": "That's great!",
                    "context": {}
                }
            }
        )
        
        # Process the task
        await background_processor._process_profile_learning(task)
        
        # Verify structured memory was called
        background_processor.structured_memory.update_user_profile.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_session_summarization_task(self, background_processor, mock_raw_memory, mock_llm_manager):
        """Test processing session summarization task."""
        # Create a session summarization task
        task = BackgroundTask(
            task_id="test-summary-task",
            task_type="session_summarization",
            priority=TaskPriority.LOW,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={"session_id": "test-session"}
        )
        
        # Process the task
        await background_processor._process_session_summarization(task)
        
        # Verify calls were made
        mock_raw_memory.get_conversation_logs.assert_called_once_with("test-session", limit=20)
        mock_llm_manager.generate_response.assert_called_once()
        background_processor.structured_memory.update_session_summary.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_memory_optimization_task(self, background_processor):
        """Test processing memory optimization task."""
        # Create a memory optimization task
        task = BackgroundTask(
            task_id="test-optimization-task",
            task_type="memory_optimization",
            priority=TaskPriority.LOW,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={}
        )
        
        # Process the task
        await background_processor._process_memory_optimization(task)
        
        # Verify memory operations were called
        background_processor.structured_memory.compress_old_data_to_vectors.assert_called_once()
        background_processor.raw_memory.cleanup_old_logs.assert_called_once()
        
        # Verify statistics were updated
        assert background_processor.stats["memory_optimizations"] == 1
        assert background_processor.stats["last_cleanup"] is not None
    
    @pytest.mark.asyncio
    async def test_process_vector_embedding_update_task(self, background_processor, mock_vector_memory):
        """Test processing vector embedding update task."""
        # Create a vector embedding update task
        task = BackgroundTask(
            task_id="test-embedding-task",
            task_type="vector_embedding_update",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={
                "user_id": "test-user",
                "profile_updates": {
                    "topics_of_interest": ["programming"],
                    "communication_style": "detailed"
                }
            }
        )
        
        # Process the task
        await background_processor._process_vector_embedding_update(task)
        
        # Verify vector memory was called
        mock_vector_memory.store_profile_embedding.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_extract_advanced_profile_insights(self, background_processor):
        """Test advanced profile insights extraction."""
        user_message = "I love programming in Python and machine learning. I'm interested in AI development."
        assistant_response = "That's great! Python is excellent for ML and AI."
        context = {"preferences": {"language": "python"}}
        
        insights = await background_processor._extract_advanced_profile_insights(
            user_message, assistant_response, context
        )
        
        assert "topics_of_interest" in insights
        assert "programming" in insights["topics_of_interest"]
        assert "ai_ml" in insights["topics_of_interest"]
        assert "communication_style" in insights
        assert "preferences" in insights
        assert insights["preferences"]["language"] == "python"
    
    @pytest.mark.asyncio
    async def test_generate_intelligent_summary(self, background_processor, mock_llm_manager):
        """Test intelligent summary generation."""
        conversations = [
            {"user_message": "Hello", "assistant_response": "Hi there!"},
            {"user_message": "How do I learn programming?", "assistant_response": "Start with Python basics."},
            {"user_message": "What about machine learning?", "assistant_response": "Try scikit-learn first."}
        ]
        
        summary = await background_processor._generate_intelligent_summary(conversations, "test-session")
        
        assert summary == "This is a comprehensive summary of the conversation session covering the main topics discussed."
        mock_llm_manager.generate_response.assert_called_once()
        
        # Verify the prompt contains conversation content
        call_args = mock_llm_manager.generate_response.call_args
        prompt = call_args[1]["prompt"]
        assert "Hello" in prompt
        assert "programming" in prompt
    
    def test_is_significant_update(self, background_processor):
        """Test significant update detection."""
        # Significant update
        significant_insights = {
            "topics_of_interest": ["programming"],
            "communication_style": "detailed"
        }
        assert background_processor._is_significant_update(significant_insights) is True
        
        # Non-significant update
        non_significant_insights = {
            "last_seen": "2024-01-01"
        }
        assert background_processor._is_significant_update(non_significant_insights) is False
    
    def test_profile_updates_to_text(self, background_processor):
        """Test profile updates to text conversion."""
        profile_updates = {
            "name": "John Doe",
            "topics_of_interest": ["programming", "ai"],
            "communication_style": "detailed"
        }
        
        text = background_processor._profile_updates_to_text(profile_updates)
        
        assert "name: John Doe" in text
        assert "topics_of_interest: programming, ai" in text
        assert "communication_style: detailed" in text
        assert ";" in text
    
    @pytest.mark.asyncio
    async def test_task_processing_with_retry(self, background_processor):
        """Test task processing with retry mechanism."""
        # Create a task that will fail initially
        task = BackgroundTask(
            task_id="test-retry-task",
            task_type="profile_learning",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={
                "user_id": "test-user",
                "conversation_data": {
                    "user_message": "Test message",
                    "assistant_response": "Test response",
                    "context": {}
                }
            },
            max_retries=2
        )
        
        # Make the first call fail, second succeed
        background_processor.structured_memory.update_user_profile.side_effect = [
            Exception("First failure"),
            None  # Success on retry
        ]
        
        # Process the task (should fail and be retried)
        await background_processor._process_task(task, "test-worker")
        
        # Task should be marked for retry
        assert task.retry_count == 1
        assert task.status == TaskStatus.PENDING
    
    @pytest.mark.asyncio
    async def test_full_task_processing_workflow(self, background_processor):
        """Test complete task processing workflow."""
        # Start the processor
        await background_processor.start()
        
        try:
            # Schedule a task
            task_id = await background_processor.schedule_profile_learning(
                "test-user",
                {
                    "user_message": "I love programming",
                    "assistant_response": "That's great!",
                    "context": {}
                },
                TaskPriority.HIGH
            )
            
            # Wait a bit for processing
            await asyncio.sleep(0.1)
            
            # Check task status
            task_status = background_processor.get_task_status(task_id)
            assert task_status is not None
            
            # Wait for task completion
            max_wait = 5  # seconds
            wait_time = 0
            while wait_time < max_wait:
                task_status = background_processor.get_task_status(task_id)
                if task_status and task_status.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                    break
                await asyncio.sleep(0.1)
                wait_time += 0.1
            
            # Verify task was processed
            assert task_status.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]
            
        finally:
            # Stop the processor
            await background_processor.stop()
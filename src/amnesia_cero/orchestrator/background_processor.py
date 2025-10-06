"""
Background processor for asynchronous memory updates and profile learning.
This module handles background tasks for memory optimization, profile learning,
and session summarization to improve system performance and user experience.
"""

import asyncio
import time
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass
from enum import Enum

from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.llm.llm_manager import LLMManager
from amnesia_cero.models.conversation import Conversation, Session
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import AmnesiaZeroException

logger = get_logger("background_processor")


class TaskPriority(Enum):
    """Priority levels for background tasks."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class TaskStatus(Enum):
    """Status of background tasks."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BackgroundTask:
    """Represents a background task."""
    task_id: str
    task_type: str
    priority: TaskPriority
    status: TaskStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


class BackgroundProcessor:
    """
    Handles background processing tasks for memory updates and profile learning.
    
    This class manages asynchronous tasks including:
    - Profile learning from conversations
    - Session summarization
    - Memory optimization and cleanup
    - Vector embedding updates
    """
    
    def __init__(
        self,
        vector_memory: VectorMemory,
        structured_memory: StructuredMemory,
        raw_memory: RawMemory,
        llm_manager: LLMManager,
        max_concurrent_tasks: int = 5
    ):
        """
        Initialize the background processor.
        
        Args:
            vector_memory: Vector memory system
            structured_memory: Structured memory system
            raw_memory: Raw memory system
            llm_manager: LLM manager for generating summaries
            max_concurrent_tasks: Maximum number of concurrent background tasks
        """
        self.vector_memory = vector_memory
        self.structured_memory = structured_memory
        self.raw_memory = raw_memory
        self.llm_manager = llm_manager
        self.max_concurrent_tasks = max_concurrent_tasks   
     
        # Task management
        self.task_queue: asyncio.Queue = asyncio.Queue()
        self.active_tasks: Dict[str, BackgroundTask] = {}
        self.completed_tasks: List[BackgroundTask] = []
        self.task_semaphore = asyncio.Semaphore(max_concurrent_tasks)
        
        # Worker management
        self.workers: List[asyncio.Task] = []
        self.shutdown_event = asyncio.Event()
        self.is_running = False
        
        # Statistics
        self.stats = {
            "tasks_processed": 0,
            "tasks_failed": 0,
            "total_processing_time": 0.0,
            "average_processing_time": 0.0,
            "last_cleanup": None,
            "memory_optimizations": 0
        }
        
        logger.info("BackgroundProcessor initialized")
    
    async def start(self) -> None:
        """Start the background processor workers."""
        if self.is_running:
            logger.warning("Background processor is already running")
            return
        
        self.is_running = True
        self.shutdown_event.clear()
        
        # Start worker tasks
        for i in range(self.max_concurrent_tasks):
            worker = asyncio.create_task(self._worker(f"worker-{i}"))
            self.workers.append(worker)
        
        # Start periodic cleanup task
        cleanup_task = asyncio.create_task(self._periodic_cleanup())
        self.workers.append(cleanup_task)
        
        logger.info(f"Started {len(self.workers)} background workers")
    
    async def stop(self) -> None:
        """Stop the background processor and wait for tasks to complete."""
        if not self.is_running:
            return
        
        logger.info("Stopping background processor...")
        
        # Signal shutdown
        self.shutdown_event.set()
        self.is_running = False
        
        # Cancel pending tasks
        while not self.task_queue.empty():
            try:
                task = self.task_queue.get_nowait()
                task.status = TaskStatus.CANCELLED
                self.task_queue.task_done()
            except asyncio.QueueEmpty:
                break
        
        # Wait for workers to complete
        if self.workers:
            await asyncio.gather(*self.workers, return_exceptions=True)
            self.workers.clear()
        
        logger.info("Background processor stopped")
    
    async def schedule_profile_learning(
        self, 
        user_id: str, 
        conversation_data: Dict[str, Any],
        priority: TaskPriority = TaskPriority.MEDIUM
    ) -> str:
        """
        Schedule a profile learning task.
        
        Args:
            user_id: User identifier
            conversation_data: Conversation data to learn from
            priority: Task priority
            
        Returns:
            Task ID
        """
        task_id = f"profile_learning_{user_id}_{int(time.time())}"
        
        task = BackgroundTask(
            task_id=task_id,
            task_type="profile_learning",
            priority=priority,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={
                "user_id": user_id,
                "conversation_data": conversation_data
            }
        )
        
        await self.task_queue.put(task)
        logger.debug(f"Scheduled profile learning task: {task_id}")
        
        return task_id
    
    async def schedule_session_summarization(
        self,
        session_id: str,
        priority: TaskPriority = TaskPriority.LOW
    ) -> str:
        """
        Schedule a session summarization task.
        
        Args:
            session_id: Session identifier
            priority: Task priority
            
        Returns:
            Task ID
        """
        task_id = f"session_summary_{session_id}_{int(time.time())}"
        
        task = BackgroundTask(
            task_id=task_id,
            task_type="session_summarization",
            priority=priority,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={"session_id": session_id}
        )
        
        await self.task_queue.put(task)
        logger.debug(f"Scheduled session summarization task: {task_id}")
        
        return task_id
    
    async def schedule_memory_optimization(
        self,
        priority: TaskPriority = TaskPriority.LOW
    ) -> str:
        """
        Schedule a memory optimization task.
        
        Args:
            priority: Task priority
            
        Returns:
            Task ID
        """
        task_id = f"memory_optimization_{int(time.time())}"
        
        task = BackgroundTask(
            task_id=task_id,
            task_type="memory_optimization",
            priority=priority,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={}
        )
        
        await self.task_queue.put(task)
        logger.debug(f"Scheduled memory optimization task: {task_id}")
        
        return task_id
    
    async def schedule_vector_embedding_update(
        self,
        user_id: str,
        profile_updates: Dict[str, Any],
        priority: TaskPriority = TaskPriority.MEDIUM
    ) -> str:
        """
        Schedule a vector embedding update task.
        
        Args:
            user_id: User identifier
            profile_updates: Profile updates to embed
            priority: Task priority
            
        Returns:
            Task ID
        """
        task_id = f"vector_embedding_{user_id}_{int(time.time())}"
        
        task = BackgroundTask(
            task_id=task_id,
            task_type="vector_embedding_update",
            priority=priority,
            status=TaskStatus.PENDING,
            created_at=datetime.now(timezone.utc),
            data={
                "user_id": user_id,
                "profile_updates": profile_updates
            }
        )
        
        await self.task_queue.put(task)
        logger.debug(f"Scheduled vector embedding update task: {task_id}")
        
        return task_id
    
    def get_task_status(self, task_id: str) -> Optional[BackgroundTask]:
        """
        Get the status of a background task.
        
        Args:
            task_id: Task identifier
            
        Returns:
            Task information or None if not found
        """
        # Check active tasks
        if task_id in self.active_tasks:
            return self.active_tasks[task_id]
        
        # Check completed tasks
        for task in self.completed_tasks:
            if task.task_id == task_id:
                return task
        
        return None
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get background processor statistics.
        
        Returns:
            Statistics dictionary
        """
        return {
            "is_running": self.is_running,
            "active_workers": len(self.workers),
            "queue_size": self.task_queue.qsize(),
            "active_tasks": len(self.active_tasks),
            "completed_tasks": len(self.completed_tasks),
            "stats": self.stats.copy()
        }
    
    async def _worker(self, worker_name: str) -> None:
        """
        Background worker that processes tasks from the queue.
        
        Args:
            worker_name: Name of the worker for logging
        """
        logger.info(f"Background worker {worker_name} started")
        
        while not self.shutdown_event.is_set():
            try:
                # Wait for a task with timeout
                task = await asyncio.wait_for(
                    self.task_queue.get(),
                    timeout=1.0
                )
                
                # Acquire semaphore to limit concurrent tasks
                async with self.task_semaphore:
                    await self._process_task(task, worker_name)
                
                self.task_queue.task_done()
                
            except asyncio.TimeoutError:
                # No task available, continue loop
                continue
            except Exception as e:
                logger.error(f"Worker {worker_name} encountered error: {e}")
        
        logger.info(f"Background worker {worker_name} stopped")
    
    async def _process_task(self, task: BackgroundTask, worker_name: str) -> None:
        """
        Process a single background task.
        
        Args:
            task: Task to process
            worker_name: Name of the processing worker
        """
        start_time = time.time()
        
        try:
            # Update task status
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.now(timezone.utc)
            self.active_tasks[task.task_id] = task
            
            logger.debug(f"Worker {worker_name} processing task {task.task_id} ({task.task_type})")
            
            # Process based on task type
            if task.task_type == "profile_learning":
                await self._process_profile_learning(task)
            elif task.task_type == "session_summarization":
                await self._process_session_summarization(task)
            elif task.task_type == "memory_optimization":
                await self._process_memory_optimization(task)
            elif task.task_type == "vector_embedding_update":
                await self._process_vector_embedding_update(task)
            else:
                raise ValueError(f"Unknown task type: {task.task_type}")
            
            # Mark as completed
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now(timezone.utc)
            
            # Update statistics
            processing_time = time.time() - start_time
            self.stats["tasks_processed"] += 1
            self.stats["total_processing_time"] += processing_time
            self.stats["average_processing_time"] = (
                self.stats["total_processing_time"] / self.stats["tasks_processed"]
            )
            
            logger.debug(f"Task {task.task_id} completed in {processing_time:.2f}s")
            
        except Exception as e:
            # Handle task failure
            task.status = TaskStatus.FAILED
            task.error = str(e)
            task.completed_at = datetime.now(timezone.utc)
            
            self.stats["tasks_failed"] += 1
            
            logger.error(f"Task {task.task_id} failed: {e}")
            
            # Retry if possible
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                task.status = TaskStatus.PENDING
                task.started_at = None
                task.error = None
                
                # Re-queue with delay
                await asyncio.sleep(2 ** task.retry_count)  # Exponential backoff
                await self.task_queue.put(task)
                
                logger.info(f"Retrying task {task.task_id} (attempt {task.retry_count + 1})")
        
        finally:
            # Move from active to completed
            if task.task_id in self.active_tasks:
                del self.active_tasks[task.task_id]
            
            self.completed_tasks.append(task)
            
            # Keep only recent completed tasks (last 100)
            if len(self.completed_tasks) > 100:
                self.completed_tasks = self.completed_tasks[-100:]  
  
    async def _process_profile_learning(self, task: BackgroundTask) -> None:
        """
        Process profile learning task.
        
        Args:
            task: Profile learning task to process
        """
        user_id = task.data["user_id"]
        conversation_data = task.data["conversation_data"]
        
        try:
            # Extract learning insights from conversation
            insights = await self._extract_advanced_profile_insights(
                conversation_data.get("user_message", ""),
                conversation_data.get("assistant_response", ""),
                conversation_data.get("context", {})
            )
            
            if insights:
                # Update user profile with insights
                self.structured_memory.update_user_profile(user_id, insights)
                
                # Update vector embeddings if significant insights
                if self._is_significant_update(insights):
                    await self._update_profile_embeddings(user_id, insights)
                
                logger.info(f"Profile learning completed for user {user_id}")
            
        except Exception as e:
            logger.error(f"Profile learning failed for user {user_id}: {e}")
            raise
    
    async def _process_session_summarization(self, task: BackgroundTask) -> None:
        """
        Process session summarization task.
        
        Args:
            task: Session summarization task to process
        """
        session_id = task.data["session_id"]
        
        try:
            # Get recent conversations for the session
            conversations = self.raw_memory.get_conversation_logs(session_id, limit=20)
            
            if len(conversations) >= 3:  # Need minimum conversations for meaningful summary
                # Generate summary using LLM
                summary = await self._generate_intelligent_summary(conversations, session_id)
                
                # Update session summary
                summary_data = {
                    "session_id": session_id,
                    "summary": summary,
                    "conversation_count": len(conversations),
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "generated_by": "background_processor",
                    "summary_version": "2.0"
                }
                
                # Create Session object and update summary
                session_obj = Session(
                    id=session_id,
                    conversation_count=summary_data["conversation_count"],
                    summary=f"Background processed session with {summary_data['conversation_count']} conversations"
                )
                self.structured_memory.update_session_summary(session_obj)
                
                logger.info(f"Session summarization completed for {session_id}")
            
        except Exception as e:
            logger.error(f"Session summarization failed for {session_id}: {e}")
            raise
    
    async def _process_memory_optimization(self, task: BackgroundTask) -> None:
        """
        Process memory optimization task.
        
        Args:
            task: Memory optimization task to process
        """
        try:
            # Compress old structured data to vectors
            compressed_count = self.structured_memory.compress_old_data_to_vectors()
            
            # Clean up old raw memory logs
            cleaned_count = self.raw_memory.cleanup_old_logs()
            
            # Optimize vector memory if needed
            optimized_collections = await self._optimize_vector_collections()
            
            # Update statistics
            self.stats["memory_optimizations"] += 1
            self.stats["last_cleanup"] = datetime.now(timezone.utc).isoformat()
            
            logger.info(f"Memory optimization completed: compressed {compressed_count}, cleaned {cleaned_count}, optimized {optimized_collections} collections")
            
        except Exception as e:
            logger.error(f"Memory optimization failed: {e}")
            raise
    
    async def _process_vector_embedding_update(self, task: BackgroundTask) -> None:
        """
        Process vector embedding update task.
        
        Args:
            task: Vector embedding update task to process
        """
        user_id = task.data["user_id"]
        profile_updates = task.data["profile_updates"]
        
        try:
            await self._update_profile_embeddings(user_id, profile_updates)
            logger.info(f"Vector embedding update completed for user {user_id}")
            
        except Exception as e:
            logger.error(f"Vector embedding update failed for user {user_id}: {e}")
            raise
    
    async def _extract_advanced_profile_insights(
        self,
        user_message: str,
        assistant_response: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Extract advanced profile insights from conversation data.
        
        Args:
            user_message: User's message
            assistant_response: Assistant's response
            context: Conversation context
            
        Returns:
            Dictionary of extracted insights
        """
        insights = {}
        
        # Analyze user message for interests and preferences
        message_lower = user_message.lower()
        
        # Extract topics of interest with more sophistication
        topics = []
        
        # Technology interests
        tech_keywords = {
            "programming": ["programming", "coding", "development", "software"],
            "ai_ml": ["ai", "artificial intelligence", "machine learning", "ml", "neural", "deep learning"],
            "web_dev": ["web development", "frontend", "backend", "javascript", "react", "node"],
            "data_science": ["data science", "analytics", "statistics", "data analysis"],
            "cybersecurity": ["security", "cybersecurity", "encryption", "hacking"],
            "mobile_dev": ["mobile", "android", "ios", "app development"]
        }
        
        for topic, keywords in tech_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                topics.append(topic)
        
        # General interests
        general_keywords = {
            "music": ["music", "song", "album", "artist", "concert"],
            "sports": ["sports", "football", "basketball", "soccer", "tennis"],
            "travel": ["travel", "vacation", "trip", "country", "city"],
            "cooking": ["cooking", "recipe", "food", "cuisine", "restaurant"],
            "reading": ["book", "novel", "reading", "author", "literature"],
            "gaming": ["game", "gaming", "video game", "console", "pc gaming"]
        }
        
        for topic, keywords in general_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                topics.append(topic)
        
        if topics:
            insights["topics_of_interest"] = list(set(topics))  # Remove duplicates
        
        # Analyze communication style more deeply
        word_count = len(user_message.split())
        sentence_count = len([s for s in user_message.split('.') if s.strip()])
        
        if word_count > 50:
            insights["communication_style"] = "detailed"
        elif word_count < 10:
            insights["communication_style"] = "concise"
        elif sentence_count > 3:
            insights["communication_style"] = "structured"
        else:
            insights["communication_style"] = "conversational"
        
        # Extract preferences from context
        if "preferences" in context:
            insights["preferences"] = context["preferences"]
        
        # Analyze question patterns
        question_words = ["what", "how", "why", "when", "where", "who", "which"]
        if any(word in message_lower for word in question_words):
            insights["interaction_pattern"] = "inquisitive"
        elif any(word in message_lower for word in ["please", "help", "can you"]):
            insights["interaction_pattern"] = "collaborative"
        elif any(word in message_lower for word in ["explain", "tell me", "describe"]):
            insights["interaction_pattern"] = "learning_focused"
        
        return insights
    
    async def _generate_intelligent_summary(
        self,
        conversations: List[Dict[str, Any]],
        session_id: str
    ) -> str:
        """
        Generate an intelligent summary of conversations using LLM.
        
        Args:
            conversations: List of conversations to summarize
            session_id: Session identifier
            
        Returns:
            Generated summary
        """
        # Build context from conversations
        conversation_text = []
        topics = set()
        
        for conv in conversations[-10:]:  # Last 10 conversations
            user_msg = conv.get("user_message", "")
            assistant_msg = conv.get("assistant_response", "")
            
            conversation_text.append(f"User: {user_msg}")
            conversation_text.append(f"Assistant: {assistant_msg}")
            
            # Extract topics for better summarization
            if "programming" in user_msg.lower():
                topics.add("programming")
            if any(word in user_msg.lower() for word in ["help", "how", "what"]):
                topics.add("questions")
        
        # Create enhanced summarization prompt
        prompt = f"""Please create a comprehensive summary of this conversation session.

Conversation History:
{chr(10).join(conversation_text)}

Topics Identified: {', '.join(topics) if topics else 'General conversation'}

Please provide a summary that includes:
1. Main topics and themes discussed
2. Key questions or requests from the user
3. Important information or solutions provided
4. User's apparent interests or goals
5. Overall conversation flow and progression

Keep the summary concise but informative (under 300 words)."""
        
        # Generate summary using LLM
        response = self.llm_manager.generate_response(
            prompt=prompt,
            temperature=0.3  # Lower temperature for more consistent summaries
        )
        
        return response.content
    
    async def _optimize_vector_collections(self) -> int:
        """
        Optimize vector memory collections.
        
        Returns:
            Number of collections optimized
        """
        try:
            # This would implement vector database optimization
            # For now, return a placeholder count
            return 2  # Placeholder for conversation and profile collections
            
        except Exception as e:
            logger.error(f"Vector collection optimization failed: {e}")
            return 0
    
    async def _update_profile_embeddings(
        self,
        user_id: str,
        profile_updates: Dict[str, Any]
    ) -> None:
        """
        Update profile embeddings in vector memory.
        
        Args:
            user_id: User identifier
            profile_updates: Profile updates to embed
        """
        # Convert profile updates to text for embedding
        profile_text = self._profile_updates_to_text(profile_updates)
        
        # Store in vector memory
        self.vector_memory.store_profile_embedding(
            profile_data=profile_text,
            metadata={
                "user_id": user_id,
                "update_type": "background_update",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "processor_version": "2.0"
            }
        )
    
    def _is_significant_update(self, insights: Dict[str, Any]) -> bool:
        """
        Determine if profile insights are significant enough to update embeddings.
        
        Args:
            insights: Profile insights
            
        Returns:
            True if update is significant
        """
        # Consider update significant if it contains new topics or preferences
        significant_keys = ["topics_of_interest", "preferences", "interaction_pattern"]
        return any(key in insights for key in significant_keys)
    
    def _profile_updates_to_text(self, profile_updates: Dict[str, Any]) -> str:
        """
        Convert profile updates to text for embedding.
        
        Args:
            profile_updates: Profile updates dictionary
            
        Returns:
            Text representation of profile updates
        """
        text_parts = []
        
        for key, value in profile_updates.items():
            if isinstance(value, list):
                text_parts.append(f"{key}: {', '.join(map(str, value))}")
            else:
                text_parts.append(f"{key}: {value}")
        
        return "; ".join(text_parts)
    
    async def _periodic_cleanup(self) -> None:
        """
        Periodic cleanup task that runs maintenance operations.
        """
        logger.info("Starting periodic cleanup task")
        
        while not self.shutdown_event.is_set():
            try:
                # Schedule memory optimization every hour
                await self.schedule_memory_optimization(TaskPriority.LOW)
                
                # Wait for 1 hour or until shutdown
                await asyncio.wait_for(
                    self.shutdown_event.wait(),
                    timeout=3600  # 1 hour
                )
                
            except asyncio.TimeoutError:
                # Timeout is expected, continue with next cleanup cycle
                continue
            except Exception as e:
                logger.error(f"Periodic cleanup error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
        
        logger.info("Periodic cleanup task stopped")
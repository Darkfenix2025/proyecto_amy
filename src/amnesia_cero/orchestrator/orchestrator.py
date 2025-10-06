"""
Main orchestrator for the Amnesia Cero conversational AI system.
This module coordinates memory systems, context injection, LLM management,
and conversation flow using LangGraph StatefulGraph.
"""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from dataclasses import asdict

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory as VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.context.context_injector_optimized import OptimizedContextInjector as ContextInjector
from amnesia_cero.llm.llm_manager import LLMManager
from amnesia_cero.orchestrator.conversation_graph import ConversationGraph
from amnesia_cero.orchestrator.background_processor import BackgroundProcessor, TaskPriority
from amnesia_cero.models.conversation import Conversation, Session
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.config.settings import get_settings
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import AmnesiaZeroException

logger = get_logger("orchestrator")


class OrchestratorError(AmnesiaZeroException):
    """Raised when there's an issue with orchestrator operations."""
    pass


class Orchestrator:
    """
    Main orchestrator for the Amnesia Cero conversational AI system.
    
    This class coordinates all system components including:
    - Memory systems (vector, structured, raw)
    - Context injection protocol
    - LLM management and selection
    - Conversation flow through LangGraph StatefulGraph
    - Background processing tasks
    """
    
    def __init__(
        self,
        vector_memory: Optional[VectorMemory] = None,
        structured_memory: Optional[StructuredMemory] = None,
        raw_memory: Optional[RawMemory] = None,
        context_injector: Optional[ContextInjector] = None,
        llm_manager: Optional[LLMManager] = None
    ):
        """
        Initialize the orchestrator with system components.
        
        Args:
            vector_memory: Vector memory system (Level 1)
            structured_memory: Structured memory system (Level 2)
            raw_memory: Raw memory system (Level 3)
            context_injector: Context injection protocol manager
            llm_manager: LLM management system
        """
        self.settings = get_settings()
        
        # Initialize memory systems
        self.vector_memory = vector_memory or VectorMemory()
        self.structured_memory = structured_memory or StructuredMemory()
        self.raw_memory = raw_memory or RawMemory()
        
        # Initialize context injector
        self.context_injector = context_injector or ContextInjector(
            vector_memory=self.vector_memory,
            structured_memory=self.structured_memory,
            raw_memory=self.raw_memory
        )
        
        # Initialize LLM manager
        self.llm_manager = llm_manager or LLMManager()
        
        # Initialize conversation graph
        self.conversation_graph = ConversationGraph(
            vector_memory=self.vector_memory,
            structured_memory=self.structured_memory,
            raw_memory=self.raw_memory,
            context_injector=self.context_injector,
            llm_manager=self.llm_manager
        )
        
        # Initialize background processor
        self.background_processor = BackgroundProcessor(
            vector_memory=self.vector_memory,
            structured_memory=self.structured_memory,
            raw_memory=self.raw_memory,
            llm_manager=self.llm_manager
        )
        
        # Background task management
        self._background_tasks = set()
        self._shutdown_event = asyncio.Event()
        
        # System statistics
        self.stats = {
            "conversations_processed": 0,
            "total_response_time": 0.0,
            "average_response_time": 0.0,
            "errors_count": 0,
            "background_tasks_completed": 0,
            "system_start_time": datetime.now(timezone.utc)
        }
        
        logger.info("Orchestrator initialized successfully")
    
    async def process_message(
        self,
        user_message: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        message_history: Optional[List[BaseMessage]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Process a user message through the complete conversation flow.
        
        Args:
            user_message: The user's input message
            session_id: Optional session identifier
            user_id: Optional user identifier
            message_history: Optional existing message history
            **kwargs: Additional parameters for processing
            
        Returns:
            Dictionary containing the conversation result and metadata
            
        Raises:
            OrchestratorError: If message processing fails
        """
        start_time = datetime.now(timezone.utc)
        
        try:
            # Generate session ID if not provided
            if not session_id:
                session_id = str(uuid.uuid4())
            
            logger.info(f"Processing message for session {session_id}")
            
            # Process through conversation graph
            result = self.conversation_graph.process_conversation(
                user_message=user_message,
                session_id=session_id,
                user_id=user_id,
                messages=message_history
            )
            
            # Calculate processing time
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            # Update statistics
            self._update_stats(processing_time, success=result["success"])
            
            # Schedule background tasks using the background processor
            if result["success"]:
                await self._schedule_enhanced_background_tasks(result, user_id)
            
            # Add orchestrator metadata
            result.update({
                "processing_time": processing_time,
                "orchestrator_version": "1.0",
                "timestamp": start_time.isoformat(),
                "system_stats": self.get_system_stats()
            })
            
            logger.info(f"Message processed successfully in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            self._update_stats(processing_time, success=False)
            
            error_msg = f"Failed to process message: {e}"
            logger.error(error_msg)
            
            return {
                "success": False,
                "error": error_msg,
                "assistant_response": "I apologize, but I encountered an error while processing your message. Please try again.",
                "session_id": session_id,
                "processing_time": processing_time,
                "timestamp": start_time.isoformat()
            }
    
    async def get_session_info(self, session_id: str) -> Dict[str, Any]:
        """
        Get information about a conversation session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session information dictionary
        """
        try:
            # Get session state from conversation graph
            session_state = self.conversation_graph.get_session_state(session_id)
            
            # Get additional session information
            session_summary = self.structured_memory.get_session_summary(session_id)
            conversation_logs = self.raw_memory.get_conversation_logs(session_id)
            
            return {
                "session_id": session_id,
                "state": session_state,
                "summary": session_summary,
                "conversation_count": len(conversation_logs) if conversation_logs else 0,
                "last_activity": session_summary.get("last_updated") if session_summary else None,
                "active": session_state.get("active", False)
            }
            
        except Exception as e:
            logger.error(f"Failed to get session info for {session_id}: {e}")
            return {
                "session_id": session_id,
                "error": str(e),
                "active": False
            }
    
    async def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """
        Get user profile information.
        
        Args:
            user_id: User identifier
            
        Returns:
            User profile information
        """
        try:
            # Get profile from structured memory
            profile_data = self.structured_memory.get_user_profile(user_id)
            
            if profile_data:
                return {
                    "user_id": user_id,
                    "profile": profile_data,
                    "exists": True
                }
            else:
                return {
                    "user_id": user_id,
                    "profile": None,
                    "exists": False
                }
                
        except Exception as e:
            logger.error(f"Failed to get user profile for {user_id}: {e}")
            return {
                "user_id": user_id,
                "error": str(e),
                "exists": False
            }
    
    async def update_user_profile(
        self, 
        user_id: str, 
        profile_updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update user profile information.
        
        Args:
            user_id: User identifier
            profile_updates: Profile updates to apply
            
        Returns:
            Update result information
        """
        try:
            # Update profile in structured memory
            self.structured_memory.update_user_profile(user_id, profile_updates)
            
            # Schedule background task to update vector embeddings
            await self.background_processor.schedule_vector_embedding_update(
                user_id, profile_updates, TaskPriority.MEDIUM
            )
            
            return {
                "user_id": user_id,
                "success": True,
                "updates_applied": list(profile_updates.keys()),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to update user profile for {user_id}: {e}")
            return {
                "user_id": user_id,
                "success": False,
                "error": str(e)
            }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """
        Get system performance statistics.
        
        Returns:
            System statistics dictionary
        """
        uptime = (datetime.now(timezone.utc) - self.stats["system_start_time"]).total_seconds()
        
        return {
            "uptime_seconds": uptime,
            "conversations_processed": self.stats["conversations_processed"],
            "average_response_time": self.stats["average_response_time"],
            "errors_count": self.stats["errors_count"],
            "background_tasks_completed": self.stats["background_tasks_completed"],
            "memory_stats": {
                "vector_memory": self.vector_memory.get_statistics(),
                "structured_memory": self.structured_memory.get_statistics(),
                "raw_memory": self.raw_memory.get_statistics()
            },
            "llm_stats": self.llm_manager.get_performance_stats(),
            "active_background_tasks": len(self._background_tasks),
            "background_processor_stats": self.background_processor.get_statistics()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform comprehensive system health check.
        
        Returns:
            Health check results
        """
        try:
            health_status = {
                "status": "healthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "components": {}
            }
            
            # Check memory systems
            try:
                vector_stats = self.vector_memory.get_statistics()
                health_status["components"]["vector_memory"] = {
                    "status": "healthy",
                    "collections": vector_stats.get("collections", 0)
                }
            except Exception as e:
                health_status["components"]["vector_memory"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["status"] = "degraded"
            
            try:
                structured_stats = self.structured_memory.get_statistics()
                health_status["components"]["structured_memory"] = {
                    "status": "healthy",
                    "sessions": structured_stats.get("total_sessions", 0)
                }
            except Exception as e:
                health_status["components"]["structured_memory"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["status"] = "degraded"
            
            try:
                raw_stats = self.raw_memory.get_statistics()
                health_status["components"]["raw_memory"] = {
                    "status": "healthy",
                    "conversations": raw_stats.get("total_conversations", 0)
                }
            except Exception as e:
                health_status["components"]["raw_memory"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["status"] = "degraded"
            
            # Check LLM systems
            llm_health = self.llm_manager.health_check()
            health_status["components"]["llm_manager"] = llm_health
            
            if any(llm["status"] != "healthy" for llm in llm_health.values()):
                health_status["status"] = "degraded"
            
            # Check conversation graph
            try:
                # Simple test - just verify the conversation graph exists and is initialized
                if self.conversation_graph and hasattr(self.conversation_graph, 'graph'):
                    health_status["components"]["conversation_graph"] = {
                        "status": "healthy"
                    }
                else:
                    health_status["components"]["conversation_graph"] = {
                        "status": "unhealthy",
                        "error": "Conversation graph not properly initialized"
                    }
                    health_status["status"] = "degraded"
            except Exception as e:
                health_status["components"]["conversation_graph"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["status"] = "degraded"
            
            return health_status
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    async def start(self) -> None:
        """
        Start the orchestrator and background processor.
        """
        logger.info("Starting orchestrator...")
        await self.background_processor.start()
        logger.info("Orchestrator started successfully")
    
    async def shutdown(self) -> None:
        """
        Gracefully shutdown the orchestrator and all background tasks.
        """
        logger.info("Shutting down orchestrator...")
        
        # Stop background processor
        await self.background_processor.stop()
        
        # Signal shutdown to background tasks
        self._shutdown_event.set()
        
        # Wait for background tasks to complete
        if self._background_tasks:
            logger.info(f"Waiting for {len(self._background_tasks)} background tasks to complete...")
            await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        logger.info("Orchestrator shutdown complete")
    
    def _update_stats(self, processing_time: float, success: bool) -> None:
        """
        Update system statistics.
        
        Args:
            processing_time: Time taken to process the request
            success: Whether the processing was successful
        """
        self.stats["conversations_processed"] += 1
        self.stats["total_response_time"] += processing_time
        self.stats["average_response_time"] = (
            self.stats["total_response_time"] / self.stats["conversations_processed"]
        )
        
        if not success:
            self.stats["errors_count"] += 1
    
    async def _schedule_background_tasks(
        self, 
        conversation_result: Dict[str, Any], 
        user_id: Optional[str]
    ) -> None:
        """
        Schedule background tasks for post-conversation processing.
        
        Args:
            conversation_result: Result from conversation processing
            user_id: Optional user identifier
        """
        try:
            # Schedule session summarization if needed
            if conversation_result.get("conversation_turn", 1) % 5 == 0:  # Every 5 turns
                task = asyncio.create_task(
                    self._background_session_summarization(conversation_result["session_id"])
                )
                self._background_tasks.add(task)
                task.add_done_callback(self._background_tasks.discard)
            
            # Schedule profile learning if user_id is available
            if user_id and conversation_result.get("success"):
                task = asyncio.create_task(
                    self._background_profile_learning(user_id, conversation_result)
                )
                self._background_tasks.add(task)
                task.add_done_callback(self._background_tasks.discard)
            
            # Schedule memory optimization if needed
            if self.stats["conversations_processed"] % 100 == 0:  # Every 100 conversations
                task = asyncio.create_task(self._background_memory_optimization())
                self._background_tasks.add(task)
                task.add_done_callback(self._background_tasks.discard)
                
        except Exception as e:
            logger.error(f"Failed to schedule background tasks: {e}")
    
    async def _schedule_enhanced_background_tasks(
        self, 
        conversation_result: Dict[str, Any], 
        user_id: Optional[str]
    ) -> None:
        """
        Schedule enhanced background tasks using the background processor.
        
        Args:
            conversation_result: Result from conversation processing
            user_id: Optional user identifier
        """
        try:
            # Schedule session summarization if needed (every 5 turns)
            if conversation_result.get("conversation_turn", 1) % 5 == 0:
                await self.background_processor.schedule_session_summarization(
                    conversation_result["session_id"],
                    TaskPriority.LOW
                )
            
            # Schedule profile learning if user_id is available
            if user_id and conversation_result.get("success"):
                await self.background_processor.schedule_profile_learning(
                    user_id,
                    {
                        "user_message": conversation_result.get("messages", [])[-2].content if len(conversation_result.get("messages", [])) >= 2 else "",
                        "assistant_response": conversation_result.get("assistant_response", ""),
                        "context": conversation_result.get("retrieved_context", {})
                    },
                    TaskPriority.MEDIUM
                )
            
            # Schedule memory optimization if needed (every 100 conversations)
            if self.stats["conversations_processed"] % 100 == 0:
                await self.background_processor.schedule_memory_optimization(
                    TaskPriority.LOW
                )
                
        except Exception as e:
            logger.error(f"Failed to schedule enhanced background tasks: {e}")
    
    async def _schedule_profile_embedding_update(
        self, 
        user_id: str, 
        profile_updates: Dict[str, Any]
    ) -> None:
        """
        Schedule background task to update profile embeddings.
        
        Args:
            user_id: User identifier
            profile_updates: Profile updates to embed
        """
        try:
            task = asyncio.create_task(
                self._background_profile_embedding_update(user_id, profile_updates)
            )
            self._background_tasks.add(task)
            task.add_done_callback(self._background_tasks.discard)
            
        except Exception as e:
            logger.error(f"Failed to schedule profile embedding update: {e}")
    
    async def _background_session_summarization(self, session_id: str) -> None:
        """
        Background task for session summarization.
        
        Args:
            session_id: Session to summarize
        """
        try:
            logger.info(f"Starting background session summarization for {session_id}")
            
            # Get recent conversations
            conversations = self.raw_memory.get_conversation_logs(session_id, limit=10)
            
            if conversations and len(conversations) >= 3:
                # Create summary using LLM
                summary_prompt = self._build_summarization_prompt(conversations)
                
                # Use LLM to generate summary
                llm_response = self.llm_manager.generate_response(
                    prompt=summary_prompt,
                    temperature=0.3  # Lower temperature for more consistent summaries
                )
                
                # Update session summary
                summary_data = {
                    "session_id": session_id,
                    "summary": llm_response.content,
                    "conversation_count": len(conversations),
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "generated_by": "background_task"
                }
                
                # Create Session object and update summary
                session_obj = Session(
                    id=session_id,
                    conversation_count=summary_data["conversation_count"],
                    summary=f"Background summarized session with {summary_data['conversation_count']} conversations"
                )
                self.structured_memory.update_session_summary(session_obj)
                
                self.stats["background_tasks_completed"] += 1
                logger.info(f"Completed session summarization for {session_id}")
            
        except Exception as e:
            logger.error(f"Background session summarization failed for {session_id}: {e}")
    
    async def _background_profile_learning(
        self, 
        user_id: str, 
        conversation_result: Dict[str, Any]
    ) -> None:
        """
        Background task for profile learning from conversations.
        
        Args:
            user_id: User identifier
            conversation_result: Conversation result to learn from
        """
        try:
            logger.info(f"Starting background profile learning for user {user_id}")
            
            # Extract learning insights from conversation
            user_message = conversation_result.get("messages", [])
            if user_message:
                # Find the user's message
                user_messages = [msg for msg in user_message if isinstance(msg, HumanMessage)]
                if user_messages:
                    latest_message = user_messages[-1].content
                    
                    # Analyze message for profile insights
                    insights = await self._extract_profile_insights(latest_message)
                    
                    if insights:
                        # Update user profile
                        await self.update_user_profile(user_id, insights)
                        
                        self.stats["background_tasks_completed"] += 1
                        logger.info(f"Completed profile learning for user {user_id}")
            
        except Exception as e:
            logger.error(f"Background profile learning failed for user {user_id}: {e}")
    
    async def _background_profile_embedding_update(
        self, 
        user_id: str, 
        profile_updates: Dict[str, Any]
    ) -> None:
        """
        Background task to update profile embeddings.
        
        Args:
            user_id: User identifier
            profile_updates: Profile updates to embed
        """
        try:
            logger.info(f"Starting profile embedding update for user {user_id}")
            
            # Convert profile updates to text for embedding
            profile_text = self._profile_updates_to_text(profile_updates)
            
            # Store in vector memory
            self.vector_memory.store_profile_embedding(
                profile_data=profile_text,
                metadata={
                    "user_id": user_id,
                    "update_type": "profile_update",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            )
            
            self.stats["background_tasks_completed"] += 1
            logger.info(f"Completed profile embedding update for user {user_id}")
            
        except Exception as e:
            logger.error(f"Profile embedding update failed for user {user_id}: {e}")
    
    async def _background_memory_optimization(self) -> None:
        """
        Background task for memory system optimization.
        """
        try:
            logger.info("Starting background memory optimization")
            
            # Compress old structured data to vectors if needed
            self.structured_memory.compress_old_data_to_vectors()
            
            # Clean up old raw memory logs if needed
            self.raw_memory.cleanup_old_logs()
            
            self.stats["background_tasks_completed"] += 1
            logger.info("Completed background memory optimization")
            
        except Exception as e:
            logger.error(f"Background memory optimization failed: {e}")
    
    def _build_summarization_prompt(self, conversations: List[Dict[str, Any]]) -> str:
        """
        Build prompt for session summarization.
        
        Args:
            conversations: List of conversations to summarize
            
        Returns:
            Summarization prompt
        """
        conversation_text = "\n".join([
            f"User: {conv.get('user_message', '')}\nAssistant: {conv.get('assistant_response', '')}"
            for conv in conversations[-5:]  # Last 5 conversations
        ])
        
        return f"""Please provide a concise summary of this conversation session:

{conversation_text}

Summary should include:
- Main topics discussed
- Key questions or requests from the user
- Important information shared
- Overall conversation flow

Keep the summary under 200 words and focus on the most relevant information."""
    
    async def _extract_profile_insights(self, message: str) -> Dict[str, Any]:
        """
        Extract profile insights from a user message.
        
        Args:
            message: User message to analyze
            
        Returns:
            Dictionary of profile insights
        """
        # Simple implementation - in practice, this could use NLP or LLM analysis
        insights = {}
        message_lower = message.lower()
        
        # Extract interests
        interests = []
        if any(word in message_lower for word in ["love", "enjoy", "like", "interested in"]):
            if "programming" in message_lower or "coding" in message_lower:
                interests.append("programming")
            if "music" in message_lower:
                interests.append("music")
            if "sports" in message_lower:
                interests.append("sports")
        
        if interests:
            insights["topics_of_interest"] = interests
        
        # Extract communication style
        if len(message.split()) > 30:
            insights["communication_style"] = "detailed"
        elif len(message.split()) < 5:
            insights["communication_style"] = "concise"
        
        return insights
    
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
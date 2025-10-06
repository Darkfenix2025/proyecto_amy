"""
Context injection protocol for coordinating memory retrieval and prompt construction.
This module implements the core context injection system that coordinates all three
memory levels (vector, structured, raw) to provide relevant context for LLM interactions.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass

from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.models.conversation import Conversation
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.utils.exceptions import ContextInjectionError
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.cache_manager import context_cache, cached_async
from amnesia_cero.utils.performance_profiler import profile_async

logger = get_logger("context_injector")


@dataclass
class ContextItem:
    """Represents a single piece of context with priority and token information."""
    content: str
    source: str  # "vector_conversation", "vector_profile", "structured_session", "structured_profile", "raw"
    relevance_score: float
    token_count: int
    timestamp: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class ContextBundle:
    """Bundle of context items organized by source and priority."""
    user_message: str
    vector_conversations: List[ContextItem]
    vector_profile: List[ContextItem]
    structured_session: Optional[ContextItem]
    structured_profile: Optional[ContextItem]
    raw_fallback: List[ContextItem]
    total_tokens: int
    max_tokens: int


class ContextInjector:
    """
    Coordinates memory retrieval from all three levels and constructs augmented prompts.
    
    This class implements the context injection protocol that:
    1. Retrieves relevant information from vector, structured, and raw memory
    2. Prioritizes context based on relevance and recency
    3. Manages token limits to prevent context window overflow
    4. Constructs optimized prompts for LLM consumption
    """
    
    def __init__(
        self,
        vector_memory: VectorMemory,
        structured_memory: StructuredMemory,
        raw_memory: RawMemory,
        max_context_tokens: int = 100000,  # Updated for larger context windows
        user_message_reserve: int = 500,
        response_reserve: int = 1000
    ):
        """
        Initialize the context injector.
        
        Args:
            vector_memory: Vector memory instance for semantic search
            structured_memory: Structured memory instance for summaries
            raw_memory: Raw memory instance for detailed logs
            max_context_tokens: Maximum tokens available for context
            user_message_reserve: Tokens reserved for user message
            response_reserve: Tokens reserved for LLM response
        """
        self.vector_memory = vector_memory
        self.structured_memory = structured_memory
        self.raw_memory = raw_memory
        
        # Token management
        self.max_context_tokens = max_context_tokens
        self.user_message_reserve = user_message_reserve
        self.response_reserve = response_reserve
        self.available_context_tokens = max_context_tokens - user_message_reserve - response_reserve
        
        logger.info(f"ContextInjector initialized with {self.available_context_tokens} tokens available for context")
    
    def estimate_token_count(self, text: str) -> int:
        """
        Estimate token count for text (rough approximation).
        
        Args:
            text: Text to estimate tokens for
            
        Returns:
            Estimated token count
        """
        # Rough estimation: ~4 characters per token for English text
        # This is a simplified approach; in production, use tiktoken or similar
        return max(1, len(text) // 4)
    
    async def retrieve_context(
        self,
        user_message: str,
        session_id: Optional[str] = None,
        user_profile_id: Optional[str] = None,
        max_vector_conversations: int = 5,
        max_vector_profile: int = 3,
        vector_similarity_threshold: float = 0.7
    ) -> ContextBundle:
        """
        Retrieve relevant context from all memory levels.
        
        Args:
            user_message: Current user message
            session_id: Current session ID for filtering
            user_profile_id: User profile ID for personalization
            max_vector_conversations: Maximum conversation embeddings to retrieve
            max_vector_profile: Maximum profile embeddings to retrieve
            vector_similarity_threshold: Minimum similarity for vector results
            
        Returns:
            ContextBundle with organized context items
            
        Raises:
            ContextInjectionError: If context retrieval fails
        """
        try:
            logger.debug(f"Retrieving context for message: {user_message[:50]}...")
            
            # Initialize context lists
            vector_conversations = []
            vector_profile = []
            structured_session = None
            structured_profile = None
            raw_fallback = []
            
            # 1. Retrieve vector memory - conversations
            try:
                conversation_results = self.vector_memory.similarity_search_with_threshold(
                    query=user_message,
                    similarity_threshold=vector_similarity_threshold,
                    max_results=max_vector_conversations
                )
                
                for result in conversation_results:
                    context_item = ContextItem(
                        content=result["document"],
                        source="vector_conversation",
                        relevance_score=result["similarity"],
                        token_count=self.estimate_token_count(result["document"]),
                        timestamp=datetime.fromisoformat(result["metadata"]["timestamp"]) if result.get("metadata", {}).get("timestamp") else None,
                        metadata=result.get("metadata", {})
                    )
                    vector_conversations.append(context_item)
                
                logger.debug(f"Retrieved {len(vector_conversations)} relevant conversations from vector memory")
                
            except Exception as e:
                logger.warning(f"Failed to retrieve vector conversations: {e}")
            
            # 2. Retrieve vector memory - profile
            if user_profile_id:
                try:
                    profile_results = self.vector_memory.profile_similarity_search_with_threshold(
                        query=user_message,
                        similarity_threshold=vector_similarity_threshold,
                        max_results=max_vector_profile
                    )
                    
                    for result in profile_results:
                        context_item = ContextItem(
                            content=result["document"],
                            source="vector_profile",
                            relevance_score=result["similarity"],
                            token_count=self.estimate_token_count(result["document"]),
                            metadata=result.get("metadata", {})
                        )
                        vector_profile.append(context_item)
                    
                    logger.debug(f"Retrieved {len(vector_profile)} relevant profile items from vector memory")
                    
                except Exception as e:
                    logger.warning(f"Failed to retrieve vector profile: {e}")
            
            # 3. Retrieve structured memory - session summary
            if session_id:
                try:
                    session_summary = self.structured_memory.get_session_summary(session_id)
                    if session_summary:
                        summary_text = f"Previous session context: {session_summary.get('summary', '')}"
                        structured_session = ContextItem(
                            content=summary_text,
                            source="structured_session",
                            relevance_score=0.8,  # High relevance for session context
                            token_count=self.estimate_token_count(summary_text),
                            timestamp=datetime.fromisoformat(session_summary.get("last_updated", datetime.now(timezone.utc).isoformat())),
                            metadata=session_summary
                        )
                        
                        logger.debug("Retrieved session summary from structured memory")
                        
                except Exception as e:
                    logger.warning(f"Failed to retrieve session summary: {e}")
            
            # 4. Retrieve structured memory - user profile
            if user_profile_id:
                try:
                    profile_summary = self.structured_memory.get_user_profile(user_profile_id)
                    if profile_summary:
                        profile_text = self._format_profile_summary(profile_summary)
                        structured_profile = ContextItem(
                            content=profile_text,
                            source="structured_profile",
                            relevance_score=0.9,  # Very high relevance for user profile
                            token_count=self.estimate_token_count(profile_text),
                            metadata=profile_summary
                        )
                        
                        logger.debug("Retrieved user profile from structured memory")
                        
                except Exception as e:
                    logger.warning(f"Failed to retrieve user profile: {e}")
            
            # 5. Raw memory fallback (if needed and available)
            # This is typically used when other memory levels don't provide enough context
            # For now, we'll implement a basic version
            
            # Calculate total tokens
            total_tokens = self.estimate_token_count(user_message)
            for item in vector_conversations + vector_profile:
                total_tokens += item.token_count
            if structured_session:
                total_tokens += structured_session.token_count
            if structured_profile:
                total_tokens += structured_profile.token_count
            
            context_bundle = ContextBundle(
                user_message=user_message,
                vector_conversations=vector_conversations,
                vector_profile=vector_profile,
                structured_session=structured_session,
                structured_profile=structured_profile,
                raw_fallback=raw_fallback,
                total_tokens=total_tokens,
                max_tokens=self.available_context_tokens
            )
            
            logger.info(f"Context retrieval completed: {total_tokens} tokens from {len(vector_conversations)} conversations, "
                       f"{len(vector_profile)} profile items, session: {structured_session is not None}, "
                       f"profile: {structured_profile is not None}")
            
            return context_bundle
            
        except Exception as e:
            error_msg = f"Failed to retrieve context: {e}"
            logger.error(error_msg)
            raise ContextInjectionError(error_msg) from e
    
    def _format_profile_summary(self, profile_data: Dict[str, Any]) -> str:
        """
        Format user profile data into a readable summary.
        
        Args:
            profile_data: Profile data dictionary
            
        Returns:
            Formatted profile summary text
        """
        parts = []
        
        if profile_data.get("name"):
            parts.append(f"User: {profile_data['name']}")
        
        if profile_data.get("communication_style"):
            parts.append(f"Communication style: {profile_data['communication_style']}")
        
        if profile_data.get("preferences"):
            prefs = profile_data["preferences"]
            if isinstance(prefs, dict) and prefs:
                pref_items = [f"{k}: {v}" for k, v in list(prefs.items())[:3]]  # Top 3 preferences
                parts.append(f"Preferences: {', '.join(pref_items)}")
        
        if profile_data.get("topics_of_interest"):
            topics = profile_data["topics_of_interest"]
            if isinstance(topics, list) and topics:
                parts.append(f"Interests: {', '.join(topics[:3])}")  # Top 3 interests
        
        return "User profile: " + "; ".join(parts) if parts else "User profile: No specific information available"
    
    def prioritize_context(self, context_bundle: ContextBundle) -> List[ContextItem]:
        """
        Prioritize context items based on relevance, recency, and source importance.
        
        Args:
            context_bundle: Bundle of context items to prioritize
            
        Returns:
            List of context items sorted by priority (highest first)
        """
        all_items = []
        
        # Add all context items with source-based priority weights
        source_weights = {
            "structured_profile": 1.0,      # Highest priority - user profile
            "structured_session": 0.9,      # High priority - session context
            "vector_profile": 0.8,          # High priority - profile embeddings
            "vector_conversation": 0.7,     # Medium priority - conversation embeddings
            "raw": 0.5                      # Lower priority - raw fallback
        }
        
        # Add structured items
        if context_bundle.structured_profile:
            context_bundle.structured_profile.relevance_score *= source_weights["structured_profile"]
            all_items.append(context_bundle.structured_profile)
        
        if context_bundle.structured_session:
            context_bundle.structured_session.relevance_score *= source_weights["structured_session"]
            all_items.append(context_bundle.structured_session)
        
        # Add vector items
        for item in context_bundle.vector_profile:
            item.relevance_score *= source_weights["vector_profile"]
            all_items.append(item)
        
        for item in context_bundle.vector_conversations:
            item.relevance_score *= source_weights["vector_conversation"]
            all_items.append(item)
        
        # Add raw fallback items
        for item in context_bundle.raw_fallback:
            item.relevance_score *= source_weights["raw"]
            all_items.append(item)
        
        # Sort by relevance score (descending) and recency (newer first)
        def priority_key(item: ContextItem) -> Tuple[float, float]:
            # Primary sort: relevance score (higher is better)
            # Secondary sort: timestamp (newer is better, handle None timestamps)
            timestamp_score = 0.0
            if item.timestamp:
                # Convert to score where newer timestamps get higher scores
                days_old = (datetime.now(timezone.utc) - item.timestamp).days
                timestamp_score = max(0, 1.0 - (days_old / 30))  # Decay over 30 days
            
            return (item.relevance_score, timestamp_score)
        
        prioritized_items = sorted(all_items, key=priority_key, reverse=True)
        
        logger.debug(f"Prioritized {len(prioritized_items)} context items")
        return prioritized_items
    
    def fit_context_to_tokens(
        self,
        prioritized_items: List[ContextItem],
        max_tokens: int
    ) -> List[ContextItem]:
        """
        Select context items that fit within the token limit.
        
        Args:
            prioritized_items: Context items sorted by priority
            max_tokens: Maximum tokens available for context
            
        Returns:
            List of context items that fit within token limit
        """
        selected_items = []
        used_tokens = 0
        
        for item in prioritized_items:
            if used_tokens + item.token_count <= max_tokens:
                selected_items.append(item)
                used_tokens += item.token_count
                logger.debug(f"Added {item.source} context ({item.token_count} tokens, "
                           f"relevance: {item.relevance_score:.3f})")
            else:
                logger.debug(f"Skipped {item.source} context ({item.token_count} tokens) - would exceed limit")
        
        logger.info(f"Selected {len(selected_items)} context items using {used_tokens}/{max_tokens} tokens")
        return selected_items
    
    @profile_async
    async def build_augmented_prompt(
        self,
        user_message: str,
        session_id: Optional[str] = None,
        user_profile_id: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Build an augmented prompt with relevant context from all memory levels (optimized with caching).
        
        Args:
            user_message: Current user message
            session_id: Current session ID
            user_profile_id: User profile ID
            system_prompt: Optional system prompt to include
            
        Returns:
            Complete augmented prompt ready for LLM
            
        Raises:
            ContextInjectionError: If prompt construction fails
        """
        # Check cache first
        if session_id:
            cached_context = context_cache.get_context(user_message, session_id)
            if cached_context is not None:
                logger.debug("Retrieved context from cache")
                return cached_context
        
        try:
            logger.debug(f"Building augmented prompt for message: {user_message[:50]}...")
            
            # 1. Retrieve context from all memory levels
            context_bundle = await self.retrieve_context(
                user_message=user_message,
                session_id=session_id,
                user_profile_id=user_profile_id
            )
            
            # 2. Prioritize context items
            prioritized_items = self.prioritize_context(context_bundle)
            
            # 3. Fit context within token limits
            selected_items = self.fit_context_to_tokens(
                prioritized_items,
                self.available_context_tokens
            )
            
            # 4. Construct the final prompt
            prompt_parts = []
            
            # Add system prompt if provided
            if system_prompt:
                prompt_parts.append(f"System: {system_prompt}")
            
            # Add context sections
            if selected_items:
                prompt_parts.append("Relevant Context:")
                
                # Group by source for better organization
                by_source = {}
                for item in selected_items:
                    if item.source not in by_source:
                        by_source[item.source] = []
                    by_source[item.source].append(item)
                
                # Add context in logical order
                source_order = [
                    "structured_profile",
                    "structured_session", 
                    "vector_profile",
                    "vector_conversation",
                    "raw"
                ]
                
                for source in source_order:
                    if source in by_source:
                        for item in by_source[source]:
                            prompt_parts.append(f"- {item.content}")
            
            # Add current user message
            prompt_parts.append(f"\nCurrent message: {user_message}")
            
            # Construct final prompt
            final_prompt = "\n".join(prompt_parts)
            
            # Verify token count
            final_token_count = self.estimate_token_count(final_prompt)
            
            logger.info(f"Augmented prompt constructed: {final_token_count} total tokens, "
                       f"{len(selected_items)} context items included")
            
            if final_token_count > self.max_context_tokens:
                logger.warning(f"Final prompt ({final_token_count} tokens) exceeds limit ({self.max_context_tokens})")
            
            return final_prompt
            
        except Exception as e:
            error_msg = f"Failed to build augmented prompt: {e}"
            logger.error(error_msg)
            raise ContextInjectionError(error_msg) from e
    
    def get_context_stats(self) -> Dict[str, Any]:
        """
        Get statistics about context injection performance.
        
        Returns:
            Dictionary with context injection statistics
        """
        try:
            # Get memory statistics
            vector_conv_stats = self.vector_memory.get_conversation_stats()
            vector_profile_stats = self.vector_memory.get_profile_stats()
            structured_session_stats = self.structured_memory.get_sessions_stats()
            structured_profile_stats = self.structured_memory.get_profile_stats()
            
            stats = {
                "token_limits": {
                    "max_context_tokens": self.max_context_tokens,
                    "available_context_tokens": self.available_context_tokens,
                    "user_message_reserve": self.user_message_reserve,
                    "response_reserve": self.response_reserve
                },
                "memory_stats": {
                    "vector_conversations": vector_conv_stats.get("total_embeddings", 0),
                    "vector_profiles": vector_profile_stats.get("total_embeddings", 0),
                    "structured_sessions": structured_session_stats.get("session_count", 0),
                    "structured_profiles": 1 if structured_profile_stats.get("profile_exists", False) else 0
                }
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get context stats: {e}")
            return {"error": str(e)}
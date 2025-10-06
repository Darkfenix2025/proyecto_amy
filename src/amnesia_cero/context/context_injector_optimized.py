"""
Context injection protocol - OPTIMIZED VERSION.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
import asyncio

from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.utils.exceptions import ContextInjectionError
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.cache_manager import context_cache

logger = get_logger("context_injector_optimized")


class OptimizedContextInjector:
    """
    Optimized context injector with performance improvements.
    """
    
    def __init__(
        self,
        vector_memory: OptimizedVectorMemory,
        structured_memory: StructuredMemory,
        raw_memory: RawMemory,
        max_context_tokens: int = 4000,  # Reduced for faster processing
        user_message_reserve: int = 500,
        response_reserve: int = 1000
    ):
        self.vector_memory = vector_memory
        self.structured_memory = structured_memory
        self.raw_memory = raw_memory
        
        # Token management (optimized)
        self.max_context_tokens = max_context_tokens
        self.user_message_reserve = user_message_reserve
        self.response_reserve = response_reserve
        self.available_context_tokens = max_context_tokens - user_message_reserve - response_reserve
        
        logger.info(f"OptimizedContextInjector initialized with {self.available_context_tokens} tokens")
    
    def estimate_token_count(self, text: str) -> int:
        """Fast token estimation."""
        return max(1, len(text) // 4)
    
    async def build_augmented_prompt_fast(
        self,
        user_message: str,
        session_id: Optional[str] = None,
        user_profile_id: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Build augmented prompt with optimized performance.
        """
        try:
            # Check cache first
            if session_id:
                cache_key = f"{user_message}:{session_id}"
                cached_context = context_cache.get_context(user_message, session_id)
                if cached_context is not None:
                    logger.debug("Using cached context")
                    return cached_context
            
            # Fast context retrieval (limited scope)
            context_parts = []
            
            # 1. System prompt (always include)
            if system_prompt:
                context_parts.append(f"System: {system_prompt}")
            else:
                context_parts.append("System: You are Amnesia Cero, an AI with perfect memory.")
            
            # 2. Quick profile check (structured only for speed)
            try:
                if user_profile_id:
                    profile = self.structured_memory.get_user_profile(user_profile_id)
                    if profile and profile.get('profile'):
                        profile_data = profile['profile']
                        profile_summary = []
                        
                        # Extract key info quickly
                        if 'personal_info' in profile_data:
                            personal = profile_data['personal_info']
                            if 'name' in personal:
                                profile_summary.append(f"User: {personal['name']}")
                        
                        if 'preferences' in profile_data:
                            prefs = profile_data['preferences']
                            if prefs:
                                top_prefs = list(prefs.items())[:2]  # Only top 2
                                pref_text = ", ".join([f"{k}: {v}" for k, v in top_prefs])
                                profile_summary.append(f"Preferences: {pref_text}")
                        
                        if profile_summary:
                            context_parts.append("User Info: " + "; ".join(profile_summary))
            
            except Exception as e:
                logger.debug(f"Profile retrieval failed (non-critical): {e}")
            
            # 3. Recent conversations (limited to 2 for speed)
            try:
                if session_id:
                    recent_conversations = self.raw_memory.get_recent_conversations(limit=2)
                    if recent_conversations:
                        context_parts.append("Recent context:")
                        for conv in recent_conversations[-1:]:  # Only last one
                            user_msg = conv.get('user_message', '')[:100]  # Truncate
                            assistant_msg = conv.get('assistant_response', '')[:100]
                            if user_msg and assistant_msg:
                                context_parts.append(f"User: {user_msg}")
                                context_parts.append(f"Assistant: {assistant_msg}")
            
            except Exception as e:
                logger.debug(f"Recent conversations failed (non-critical): {e}")
            
            # 4. Build final prompt (fast)
            context_parts.append(f"Current message: {user_message}")
            final_prompt = "\n".join(context_parts)
            
            # Cache result
            if session_id:
                context_cache.set_context(user_message, session_id, final_prompt)
            
            logger.debug(f"Fast augmented prompt built: {len(final_prompt)} chars")
            return final_prompt
            
        except Exception as e:
            error_msg = f"Failed to build fast augmented prompt: {e}"
            logger.error(error_msg)
            # Fallback to simple prompt
            return f"System: You are Amnesia Cero, an AI assistant.\n\nCurrent message: {user_message}"

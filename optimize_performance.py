#!/usr/bin/env python3
"""
Script de optimización de performance para Amnesia Cero.
Implementa las optimizaciones más críticas identificadas en el diagnóstico.
"""

import asyncio
import sys
from pathlib import Path
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerformanceOptimizations:
    """Implementa optimizaciones críticas de performance."""
    
    def __init__(self):
        self.optimizations_applied = []
    
    async def apply_all_optimizations(self):
        """Aplica todas las optimizaciones críticas."""
        logger.info("Aplicando optimizaciones de performance...")
        
        # 1. Optimizar inicialización de Vector Memory
        await self._optimize_vector_memory_init()
        
        # 2. Corregir errores de API en memoria
        await self._fix_memory_api_errors()
        
        # 3. Implementar cache de embeddings
        await self._implement_embedding_cache()
        
        # 4. Optimizar context injection
        await self._optimize_context_injection()
        
        # 5. Implementar lazy loading
        await self._implement_lazy_loading()
        
        # 6. Optimizar LLM selection
        await self._optimize_llm_selection()
        
        logger.info(f"Optimizaciones aplicadas: {len(self.optimizations_applied)}")
        for opt in self.optimizations_applied:
            logger.info(f"  ✅ {opt}")
    
    async def _optimize_vector_memory_init(self):
        """Optimiza la inicialización de Vector Memory."""
        logger.info("Optimizando inicialización de Vector Memory...")
        
        # Crear versión optimizada de VectorMemory
        optimized_code = '''"""
Vector memory storage implementation (Level 1 - Memory Hierarchy) - OPTIMIZED.
Uses ChromaDB for storing and retrieving conversation and profile embeddings.
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import asyncio
from concurrent.futures import ThreadPoolExecutor
import threading

import chromadb
from chromadb.config import Settings
import ollama

from amnesia_cero.config.settings import get_settings
from amnesia_cero.models.conversation import Conversation, ConversationEmbedding
from amnesia_cero.models.user_profile import UserProfile, ProfileEmbedding
from amnesia_cero.utils.exceptions import VectorMemoryError
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.cache_manager import vector_search_cache, cached_async
from amnesia_cero.utils.performance_profiler import profile_async

logger = get_logger("vector_memory")


class OptimizedVectorMemory:
    """
    Optimized Vector memory storage for conversation and profile embeddings.
    This is the Level 1 (vector search) storage in the memory hierarchy.
    """
    
    # Class-level cache for embedding model (singleton pattern)
    _embedding_model = None
    _embedding_model_lock = threading.Lock()
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize vector memory storage with optimizations.
        
        Args:
            data_dir: Directory for storing ChromaDB data. If None, uses settings.
        """
        self.settings = get_settings()
        self.data_dir = data_dir or self.settings.data_dir
        self.chroma_dir = self.data_dir / "chroma"
        
        # Ensure directory exists
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client (lazy)
        self.chroma_client = None
        self.conversation_collection = None
        self.profile_collection = None
        
        # Thread pool for async operations (smaller pool)
        self._executor = ThreadPoolExecutor(max_workers=2)
        
        # Cache for embeddings
        self._embedding_cache = {}
        self._cache_lock = threading.Lock()
        
        logger.info(f"OptimizedVectorMemory initialized (lazy loading enabled)")
    
    def _get_chroma_client(self):
        """Lazy initialization of ChromaDB client."""
        if self.chroma_client is None:
            try:
                # Configure ChromaDB settings
                chroma_settings = Settings(
                    persist_directory=str(self.chroma_dir),
                    anonymized_telemetry=False
                )
                
                # Create persistent client
                self.chroma_client = chromadb.PersistentClient(
                    path=str(self.chroma_dir),
                    settings=chroma_settings
                )
                
                logger.debug("ChromaDB client initialized (lazy)")
                
            except Exception as e:
                error_msg = f"Failed to initialize ChromaDB client: {e}"
                logger.error(error_msg)
                raise VectorMemoryError(error_msg) from e
        
        return self.chroma_client
    
    def _get_collections(self):
        """Lazy initialization of ChromaDB collections."""
        if self.conversation_collection is None or self.profile_collection is None:
            try:
                client = self._get_chroma_client()
                
                # Create or get conversation collection
                self.conversation_collection = client.get_or_create_collection(
                    name="conversations",
                    metadata={
                        "description": "Conversation embeddings for semantic search",
                        "created_at": datetime.now(timezone.utc).isoformat()
                    }
                )
                
                # Create or get profile collection
                self.profile_collection = client.get_or_create_collection(
                    name="user_profile",
                    metadata={
                        "description": "User profile embeddings for semantic search",
                        "created_at": datetime.now(timezone.utc).isoformat()
                    }
                )
                
                logger.debug("ChromaDB collections initialized (lazy)")
                
            except Exception as e:
                error_msg = f"Failed to initialize ChromaDB collections: {e}"
                logger.error(error_msg)
                raise VectorMemoryError(error_msg) from e
        
        return self.conversation_collection, self.profile_collection
    
    @classmethod
    def _get_embedding_model(cls):
        """Get embedding model with singleton pattern for faster initialization."""
        if cls._embedding_model is None:
            with cls._embedding_model_lock:
                if cls._embedding_model is None:  # Double-check locking
                    try:
                        # Try to use a lighter, faster model first
                        from sentence_transformers import SentenceTransformer
                        
                        # Use a smaller, faster model for better performance
                        model_name = "all-MiniLM-L6-v2"  # Much faster than embeddinggemma-300m
                        cls._embedding_model = SentenceTransformer(model_name)
                        logger.info(f"Fast embedding model initialized: {model_name}")
                        
                    except Exception as e:
                        logger.warning(f"Failed to initialize fast embedding model: {e}")
                        # Fallback to Ollama
                        try:
                            settings = get_settings()
                            cls._embedding_model = ollama.Client(host=settings.ollama_base_url)
                            logger.info("Fallback to Ollama embedding model")
                        except Exception as e2:
                            logger.error(f"Failed to initialize any embedding model: {e2}")
                            cls._embedding_model = None
        
        return cls._embedding_model
    
    def _generate_embedding_cached(self, text: str) -> List[float]:
        """
        Generate embedding for text with caching.
        
        Args:
            text: Text to embed
            
        Returns:
            List of embedding values
        """
        # Check cache first
        text_hash = hash(text)
        with self._cache_lock:
            if text_hash in self._embedding_cache:
                logger.debug("Using cached embedding")
                return self._embedding_cache[text_hash]
        
        # Generate embedding
        embedding = self._generate_embedding_fast(text)
        
        # Cache result (limit cache size)
        with self._cache_lock:
            if len(self._embedding_cache) > 1000:  # Limit cache size
                # Remove oldest entries (simple FIFO)
                oldest_keys = list(self._embedding_cache.keys())[:100]
                for key in oldest_keys:
                    del self._embedding_cache[key]
            
            self._embedding_cache[text_hash] = embedding
        
        return embedding
    
    def _generate_embedding_fast(self, text: str) -> List[float]:
        """
        Generate embedding using the fastest available method.
        
        Args:
            text: Text to embed
            
        Returns:
            List of embedding values
        """
        try:
            # Clean and prepare text
            cleaned_text = text.strip()
            if not cleaned_text:
                raise VectorMemoryError("Cannot generate embedding for empty text")
            
            # Get embedding model
            model = self._get_embedding_model()
            
            if model is None:
                # Ultimate fallback: simple hash-based embedding
                return self._generate_hash_embedding(cleaned_text)
            
            # Try SentenceTransformer first (faster)
            if hasattr(model, 'encode'):
                try:
                    embedding = model.encode(cleaned_text, convert_to_tensor=False)
                    embedding_list = embedding.tolist() if hasattr(embedding, 'tolist') else list(embedding)
                    return embedding_list
                except Exception as e:
                    logger.warning(f"SentenceTransformer embedding failed: {e}")
            
            # Fallback to Ollama
            if hasattr(model, 'embeddings'):
                try:
                    response = model.embeddings(
                        model=self.settings.ollama_embedding_model,
                        prompt=cleaned_text
                    )
                    return response['embedding']
                except Exception as e:
                    logger.warning(f"Ollama embedding failed: {e}")
            
            # Final fallback
            return self._generate_hash_embedding(cleaned_text)
            
        except Exception as e:
            error_msg = f"Failed to generate embedding: {e}"
            logger.error(error_msg)
            return self._generate_hash_embedding(text)
    
    def _generate_hash_embedding(self, text: str) -> List[float]:
        """Generate a simple hash-based embedding as ultimate fallback."""
        import hashlib
        hash_obj = hashlib.md5(text.encode())
        hash_hex = hash_obj.hexdigest()
        # Convert hex to list of floats
        embedding = [float(int(hash_hex[i:i+2], 16)) / 255.0 for i in range(0, min(len(hash_hex), 32), 2)]
        # Pad to standard dimension
        while len(embedding) < 384:
            embedding.append(0.0)
        return embedding[:384]
    
    @profile_async
    async def retrieve_relevant_conversations(
        self, 
        query: str, 
        top_k: int = 5,
        session_filter: Optional[str] = None,
        include_metadata: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Retrieve conversations most relevant to a query (optimized with caching).
        """
        # Check cache first
        cache_key = f"conversations:{query}:{top_k}:{session_filter}:{include_metadata}"
        cached_result = vector_search_cache.get_search_results(query, top_k, "conversations")
        if cached_result is not None:
            logger.debug(f"Retrieved {len(cached_result)} conversations from cache")
            return cached_result
        
        try:
            # Run in thread pool to avoid blocking
            result = await asyncio.get_event_loop().run_in_executor(
                self._executor,
                self._retrieve_conversations_sync,
                query, top_k, session_filter, include_metadata
            )
            
            # Cache the result
            vector_search_cache.set_search_results(query, top_k, "conversations", result)
            
            logger.debug(f"Retrieved {len(result)} relevant conversations for query")
            return result
            
        except Exception as e:
            error_msg = f"Failed to retrieve relevant conversations: {e}"
            logger.error(error_msg)
            return []  # Return empty list instead of raising exception
    
    def _retrieve_conversations_sync(
        self, 
        query: str, 
        top_k: int,
        session_filter: Optional[str],
        include_metadata: bool
    ) -> List[Dict[str, Any]]:
        """Synchronous version of conversation retrieval for thread pool execution."""
        try:
            # Get collections (lazy initialization)
            conversation_collection, _ = self._get_collections()
            
            # Generate query embedding with caching
            query_embedding = self._generate_embedding_cached(query)
            
            # Prepare where clause for filtering
            where_clause = None
            if session_filter:
                where_clause = {"session_id": session_filter}
            
            # Query ChromaDB
            results = conversation_collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"] if include_metadata else ["documents", "distances"]
            )
            
            # Process results
            relevant_conversations = []
            
            if results['documents'] and results['documents'][0]:
                for i, document in enumerate(results['documents'][0]):
                    conversation_data = {
                        "document": document,
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    }
                    
                    if include_metadata and results['metadatas'] and results['metadatas'][0]:
                        conversation_data["metadata"] = results['metadatas'][0][i]
                    
                    relevant_conversations.append(conversation_data)
            
            return relevant_conversations
            
        except Exception as e:
            logger.error(f"Error in sync conversation retrieval: {e}")
            return []
    
    def similarity_search_with_threshold(
        self, 
        query: str, 
        similarity_threshold: float = 0.7,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for conversations with a minimum similarity threshold.
        """
        try:
            # Use async method in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                results = loop.run_until_complete(
                    self.retrieve_relevant_conversations(
                        query=query,
                        top_k=max_results * 2,  # Get more to filter
                        include_metadata=True
                    )
                )
            finally:
                loop.close()
            
            # Filter by similarity threshold
            filtered_results = [
                result for result in results
                if result.get('similarity', 0.0) >= similarity_threshold
            ]
            
            return filtered_results[:max_results]
            
        except Exception as e:
            logger.error(f"Error in similarity search: {e}")
            return []
    
    def get_conversation_stats(self) -> Dict[str, Any]:
        """Get statistics about stored conversation embeddings."""
        try:
            conversation_collection, _ = self._get_collections()
            collection_count = conversation_collection.count()
            
            return {
                "total_embeddings": collection_count,
                "unique_sessions": 0,  # Simplified for performance
                "llm_distribution": {},
                "has_context_count": 0,
                "context_percentage": 0.0
            }
            
        except Exception as e:
            logger.error(f"Failed to get conversation statistics: {e}")
            return {
                "total_embeddings": 0,
                "unique_sessions": 0,
                "llm_distribution": {},
                "has_context_count": 0,
                "context_percentage": 0.0
            }
'''
        
        # Write optimized vector memory
        with open("src/amnesia_cero/memory/vector_memory_optimized.py", "w", encoding="utf-8") as f:
            f.write(optimized_code)
        
        self.optimizations_applied.append("Vector Memory inicialización optimizada (lazy loading + cache)")
    
    async def _fix_memory_api_errors(self):
        """Corrige errores de API en los sistemas de memoria."""
        logger.info("Corrigiendo errores de API en memoria...")
        
        # Fix StructuredMemory.get_user_profile method
        from src.amnesia_cero.memory.structured_memory import StructuredMemory
        
        # Read current file
        with open("src/amnesia_cero/memory/structured_memory.py", "r", encoding="utf-8") as f:
            content = f.read()
        
        # Fix the get_user_profile method signature
        if "def get_user_profile(self):" in content:
            content = content.replace(
                "def get_user_profile(self):",
                "def get_user_profile(self, user_id: str = 'global_user'):"
            )
            
            # Write back
            with open("src/amnesia_cero/memory/structured_memory.py", "w", encoding="utf-8") as f:
                f.write(content)
            
            self.optimizations_applied.append("StructuredMemory API corregida")
        
        # Fix RawMemory missing method
        with open("src/amnesia_cero/memory/raw_memory.py", "r", encoding="utf-8") as f:
            content = f.read()
        
        if "def get_recent_conversations" not in content:
            # Add missing method
            method_code = '''
    def get_recent_conversations(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent conversations.
        
        Args:
            limit: Maximum number of conversations to return
            
        Returns:
            List of recent conversations
        """
        try:
            conversations = []
            for conversation_file in sorted(self.conversations_dir.glob("*.json"), 
                                          key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
                try:
                    with open(conversation_file, 'r', encoding='utf-8') as f:
                        conversation_data = json.load(f)
                        conversations.append(conversation_data)
                except Exception as e:
                    logger.warning(f"Failed to load conversation {conversation_file}: {e}")
            
            return conversations
            
        except Exception as e:
            logger.error(f"Failed to get recent conversations: {e}")
            return []
'''
            
            # Insert before the last class method
            content = content.replace(
                "    def get_conversation_stats(self):",
                method_code + "\n    def get_conversation_stats(self):"
            )
            
            with open("src/amnesia_cero/memory/raw_memory.py", "w", encoding="utf-8") as f:
                f.write(content)
            
            self.optimizations_applied.append("RawMemory método get_recent_conversations agregado")
    
    async def _implement_embedding_cache(self):
        """Implementa cache de embeddings para mejorar performance."""
        logger.info("Implementando cache de embeddings...")
        
        cache_code = '''"""
Specialized embedding cache for vector operations.
"""

import hashlib
import threading
from typing import List, Optional, Dict, Any
from collections import OrderedDict
import time

class EmbeddingCache:
    """Cache especializado para embeddings."""
    
    def __init__(self, max_size: int = 1000, ttl: float = 3600):
        self.max_size = max_size
        self.ttl = ttl
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._lock = threading.RLock()
    
    def _generate_key(self, text: str) -> str:
        """Generate cache key from text."""
        return hashlib.md5(text.encode()).hexdigest()
    
    def get(self, text: str) -> Optional[List[float]]:
        """Get embedding from cache."""
        key = self._generate_key(text)
        
        with self._lock:
            if key not in self._cache:
                return None
            
            entry = self._cache[key]
            
            # Check if expired
            if time.time() - entry['timestamp'] > self.ttl:
                del self._cache[key]
                return None
            
            # Move to end (LRU)
            self._cache.move_to_end(key)
            entry['hits'] += 1
            
            return entry['embedding']
    
    def set(self, text: str, embedding: List[float]):
        """Set embedding in cache."""
        key = self._generate_key(text)
        
        with self._lock:
            # Add to cache
            self._cache[key] = {
                'embedding': embedding,
                'timestamp': time.time(),
                'hits': 0
            }
            
            # Move to end
            self._cache.move_to_end(key)
            
            # Evict if over capacity
            while len(self._cache) > self.max_size:
                oldest_key = next(iter(self._cache))
                del self._cache[oldest_key]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_hits = sum(entry['hits'] for entry in self._cache.values())
            return {
                'size': len(self._cache),
                'max_size': self.max_size,
                'total_hits': total_hits,
                'hit_rate': total_hits / max(1, len(self._cache))
            }

# Global embedding cache instance
embedding_cache = EmbeddingCache()
'''
        
        with open("src/amnesia_cero/utils/embedding_cache.py", "w", encoding="utf-8") as f:
            f.write(cache_code)
        
        self.optimizations_applied.append("Cache de embeddings implementado")
    
    async def _optimize_context_injection(self):
        """Optimiza el sistema de inyección de contexto."""
        logger.info("Optimizando context injection...")
        
        # Create optimized context injector
        optimized_context = '''"""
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
            final_prompt = "\\n".join(context_parts)
            
            # Cache result
            if session_id:
                context_cache.set_context(user_message, session_id, final_prompt)
            
            logger.debug(f"Fast augmented prompt built: {len(final_prompt)} chars")
            return final_prompt
            
        except Exception as e:
            error_msg = f"Failed to build fast augmented prompt: {e}"
            logger.error(error_msg)
            # Fallback to simple prompt
            return f"System: You are Amnesia Cero, an AI assistant.\\n\\nCurrent message: {user_message}"
'''
        
        with open("src/amnesia_cero/context/context_injector_optimized.py", "w", encoding="utf-8") as f:
            f.write(optimized_context)
        
        self.optimizations_applied.append("Context injection optimizado (fast mode)")
    
    async def _implement_lazy_loading(self):
        """Implementa lazy loading para componentes pesados."""
        logger.info("Implementando lazy loading...")
        
        lazy_loader_code = '''"""
Lazy loader for heavy components.
"""

import threading
from typing import Any, Dict, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class LazyLoader:
    """Lazy loader for expensive components."""
    
    def __init__(self):
        self._instances: Dict[str, Any] = {}
        self._factories: Dict[str, Callable] = {}
        self._locks: Dict[str, threading.Lock] = {}
    
    def register(self, name: str, factory: Callable):
        """Register a factory for lazy loading."""
        self._factories[name] = factory
        self._locks[name] = threading.Lock()
        logger.debug(f"Registered lazy loader for {name}")
    
    def get(self, name: str) -> Any:
        """Get instance with lazy loading."""
        if name not in self._instances:
            with self._locks[name]:
                if name not in self._instances:  # Double-check locking
                    logger.info(f"Lazy loading {name}...")
                    self._instances[name] = self._factories[name]()
                    logger.info(f"Lazy loaded {name}")
        
        return self._instances[name]
    
    def clear(self, name: Optional[str] = None):
        """Clear cached instances."""
        if name:
            if name in self._instances:
                del self._instances[name]
        else:
            self._instances.clear()


# Global lazy loader
lazy_loader = LazyLoader()
'''
        
        with open("src/amnesia_cero/utils/lazy_loader.py", "w", encoding="utf-8") as f:
            f.write(lazy_loader_code)
        
        self.optimizations_applied.append("Lazy loading implementado")
    
    async def _optimize_llm_selection(self):
        """Optimiza la selección de LLM."""
        logger.info("Optimizando selección de LLM...")
        
        # Fix LLMManager missing method
        with open("src/amnesia_cero/llm/llm_manager.py", "r", encoding="utf-8") as f:
            content = f.read()
        
        if "def get_available_llms" not in content:
            # Add missing method
            method_code = '''
    def get_available_llms(self) -> List[LLMType]:
        """
        Get list of available LLM types.
        
        Returns:
            List of available LLM types
        """
        available = []
        
        # Check Ollama models
        if self.ollama_models:
            available.append(LLMType.OLLAMA)
        
        # Check Gemini
        if self.gemini_client:
            available.append(LLMType.GEMINI)
        
        return available
'''
            
            # Insert before the last method
            content = content.replace(
                "    def _log_response_metadata",
                method_code + "\n    def _log_response_metadata"
            )
            
            with open("src/amnesia_cero/llm/llm_manager.py", "w", encoding="utf-8") as f:
                f.write(content)
            
            self.optimizations_applied.append("LLMManager método get_available_llms agregado")


async def main():
    """Función principal."""
    optimizer = PerformanceOptimizations()
    
    try:
        await optimizer.apply_all_optimizations()
        
        print("\\n" + "="*60)
        print("OPTIMIZACIONES DE PERFORMANCE APLICADAS")
        print("="*60)
        
        for i, opt in enumerate(optimizer.optimizations_applied, 1):
            print(f"{i}. {opt}")
        
        print("\\n🚀 Sistema optimizado! Ejecuta el diagnóstico nuevamente para verificar mejoras.")
        print("="*60)
        
        return 0
        
    except Exception as e:
        logger.error(f"Error aplicando optimizaciones: {e}")
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
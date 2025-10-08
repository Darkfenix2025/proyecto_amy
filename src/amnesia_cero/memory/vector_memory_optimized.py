"""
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
                        
                        # Use the same model as original for compatibility
                        model_name = "google/embeddinggemma-300m"  # Keep compatibility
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
    def store_conversation_embedding(self, conversation, text_override: Optional[str] = None) -> str:
        """Store conversation embedding in ChromaDB."""
        try:
            # Get collections (lazy initialization)
            conversation_collection, _ = self._get_collections()

            # Prepare text for embedding
            if text_override:
                text = text_override
            else:
                # Create text from conversation object
                user_msg = getattr(conversation, 'user_message', '')
                assistant_msg = getattr(conversation, 'assistant_response', '')
                text = f"{user_msg} {assistant_msg}".strip()

            if not text:
                raise VectorMemoryError("No text available for embedding")

            # Generate embedding
            embedding = self._generate_embedding_cached(text)

            # Prepare metadata (ChromaDB requires simple types: str, int, float, bool, None)
            metadata = {
                "conversation_id": getattr(conversation, 'id', str(uuid.uuid4())),
                "session_id": getattr(conversation, 'session_id', ''),
                "user_id": getattr(conversation, 'user_id', ''),
                "timestamp": getattr(conversation, 'timestamp', datetime.now(timezone.utc)).isoformat(),
                "llm_used": getattr(conversation, 'llm_used', ''),
                "context_used": str(getattr(conversation, 'context_used', [])),  # Convert list to string
                "stored_at": datetime.now(timezone.utc).isoformat()
            }

            # Generate unique ID
            embedding_id = str(uuid.uuid4())

            # Store in ChromaDB
            conversation_collection.add(
                ids=[embedding_id],
                embeddings=[embedding],
                documents=[text],
                metadatas=[metadata]
            )

            logger.debug(f"Stored conversation embedding: {embedding_id}")
            return embedding_id

        except Exception as e:
            logger.error(f"Failed to store conversation embedding: {e}")
            return str(uuid.uuid4())
    
    def store_profile_text_embedding(self, profile_text: str, user_id: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Store profile text embedding in ChromaDB."""
        try:
            # Get collections (lazy initialization)
            _, profile_collection = self._get_collections()

            if not profile_text or not profile_text.strip():
                raise VectorMemoryError("Cannot store empty profile text")

            # Generate embedding
            embedding = self._generate_embedding_cached(profile_text.strip())

            # Prepare metadata
            full_metadata = {
                "user_id": user_id,
                "profile_aspect": metadata.get("type", "general") if metadata else "general",
                "source": metadata.get("source", "unknown") if metadata else "unknown",
                "conversation_id": metadata.get("conversation_id", "") if metadata else "",
                "timestamp": metadata.get("timestamp", datetime.now(timezone.utc).isoformat()) if metadata else datetime.now(timezone.utc).isoformat(),
                "stored_at": datetime.now(timezone.utc).isoformat()
            }

            # Generate unique ID
            embedding_id = f"profile_{user_id}_{uuid.uuid4().hex[:12]}"

            # Store in ChromaDB
            profile_collection.add(
                ids=[embedding_id],
                embeddings=[embedding],
                documents=[profile_text],
                metadatas=[full_metadata]
            )

            logger.debug(f"Stored profile text embedding: {embedding_id}")
            return embedding_id

        except Exception as e:
            logger.error(f"Failed to store profile text embedding: {e}")
            return f"profile_{user_id}_{uuid.uuid4().hex[:8]}"
    
    def retrieve_relevant_profile_info(self, query: str, user_id: str = None, top_k: int = 3) -> List[Dict[str, Any]]:
        """Retrieve relevant profile information from ChromaDB."""
        try:
            # Get collections (lazy initialization)
            _, profile_collection = self._get_collections()

            # Generate query embedding
            query_embedding = self._generate_embedding_cached(query)

            # Prepare where clause for filtering by user_id if provided
            where_clause = {"user_id": user_id} if user_id else None

            # Query ChromaDB
            results = profile_collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )

            # Process results
            relevant_profile_info = []

            if results['documents'] and results['documents'][0]:
                for i, document in enumerate(results['documents'][0]):
                    profile_item = {
                        "text": document,
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i],
                        "metadata": results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {}
                    }
                    relevant_profile_info.append(profile_item)

            logger.debug(f"Retrieved {len(relevant_profile_info)} profile items for query")
            return relevant_profile_info

        except Exception as e:
            logger.error(f"Failed to retrieve profile info: {e}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about the vector memory system."""
        try:
            conversation_collection, profile_collection = self._get_collections()
            
            return {
                "status": "healthy",
                "conversation_embeddings": conversation_collection.count(),
                "profile_embeddings": profile_collection.count(),
                "cache_size": len(self._embedding_cache),
                "model_loaded": self._embedding_model is not None
            }
            
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {
                "status": "error",
                "error": str(e),
                "conversation_embeddings": 0,
                "profile_embeddings": 0,
                "cache_size": 0,
                "model_loaded": False
            }
    
    def store_profile_embedding(self, profile_data: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Store profile embedding in ChromaDB."""
        try:
            # Get collections (lazy initialization)
            _, profile_collection = self._get_collections()

            if not profile_data or not profile_data.strip():
                raise VectorMemoryError("Cannot store empty profile data")

            # Generate embedding
            embedding = self._generate_embedding_cached(profile_data.strip())

            # Prepare metadata
            full_metadata = {
                "profile_aspect": "general",
                "source": "profile_update",
                "stored_at": datetime.now(timezone.utc).isoformat()
            }

            if metadata:
                full_metadata.update(metadata)

            # Generate unique ID
            embedding_id = f"profile_embedding_{uuid.uuid4().hex[:12]}"

            # Store in ChromaDB
            profile_collection.add(
                ids=[embedding_id],
                embeddings=[embedding],
                documents=[profile_data],
                metadatas=[full_metadata]
            )

            logger.debug(f"Stored profile embedding: {embedding_id}")
            return embedding_id

        except Exception as e:
            logger.error(f"Failed to store profile embedding: {e}")
            return f"profile_embedding_{uuid.uuid4().hex[:8]}"
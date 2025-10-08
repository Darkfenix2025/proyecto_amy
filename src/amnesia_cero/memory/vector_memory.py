"""
Vector memory storage implementation (Level 1 - Memory Hierarchy).
Uses ChromaDB for storing and retrieving conversation and profile embeddings.
"""

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import asyncio
from concurrent.futures import ThreadPoolExecutor

import chromadb
from chromadb.config import Settings
import ollama
from sentence_transformers import SentenceTransformer

from amnesia_cero.config.settings import get_settings
from amnesia_cero.models.conversation import Conversation, ConversationEmbedding
from amnesia_cero.models.user_profile import UserProfile, ProfileEmbedding
from amnesia_cero.utils.exceptions import VectorMemoryError
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.cache_manager import vector_search_cache, cached_async
from amnesia_cero.utils.performance_profiler import profile_async

logger = get_logger("vector_memory")


class VectorMemory:
    """
    Vector memory storage for conversation and profile embeddings.
    This is the Level 1 (vector search) storage in the memory hierarchy.
    """
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize vector memory storage.
        
        Args:
            data_dir: Directory for storing ChromaDB data. If None, uses settings.
        """
        self.settings = get_settings()
        self.data_dir = data_dir or self.settings.data_dir
        self.chroma_dir = self.data_dir / "chroma"
        
        # Ensure directory exists
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client
        self._initialize_chroma_client()
        
        # Initialize collections
        self._initialize_collections()
        
        # Initialize embedding models
        self._initialize_embedding_models()
        
        # Thread pool for async operations
        self._executor = ThreadPoolExecutor(max_workers=4)
        
        logger.info(f"VectorMemory initialized with chroma_dir: {self.chroma_dir}")
    
    def _initialize_chroma_client(self) -> None:
        """Initialize ChromaDB client with persistent storage."""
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
            
            logger.debug("ChromaDB client initialized")
            
        except Exception as e:
            error_msg = f"Failed to initialize ChromaDB client: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def _initialize_collections(self) -> None:
        """Initialize ChromaDB collections for conversations and profiles."""
        try:
            # Create or get conversation collection
            self.conversation_collection = self.chroma_client.get_or_create_collection(
                name="conversations",
                metadata={
                    "description": "Conversation embeddings for semantic search",
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
            )
            
            # Create or get profile collection
            self.profile_collection = self.chroma_client.get_or_create_collection(
                name="user_profile",
                metadata={
                    "description": "User profile embeddings for semantic search",
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
            )
            
            logger.debug("ChromaDB collections initialized")
            
        except Exception as e:
            error_msg = f"Failed to initialize ChromaDB collections: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def _initialize_embedding_models(self) -> None:
        """Initialize embedding models (Hugging Face and Ollama fallback)."""
        # Initialize Hugging Face model
        try:
            hf_model = getattr(self.settings, 'huggingface_embedding_model', 'google/embeddinggemma-300m')
            self.hf_embedding_model = SentenceTransformer(hf_model)
            logger.info(f"Hugging Face embedding model initialized: {hf_model}")
        except Exception as e:
            logger.warning(f"Failed to initialize Hugging Face model: {e}")
            self.hf_embedding_model = None
        
        # Initialize Ollama client as fallback
        try:
            self.ollama_client = ollama.Client(host=self.settings.ollama_base_url)
            # Test connection
            self.ollama_client.list()
            logger.debug(f"Ollama client initialized as fallback: {self.settings.ollama_base_url}")
        except Exception as e:
            logger.warning(f"Failed to initialize Ollama client: {e}")
            self.ollama_client = None
    
    def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using Hugging Face (primary) or Ollama (fallback).
        
        Args:
            text: Text to embed
            
        Returns:
            List of embedding values
            
        Raises:
            VectorMemoryError: If embedding generation fails
        """
        try:
            # Clean and prepare text
            cleaned_text = text.strip()
            if not cleaned_text:
                raise VectorMemoryError("Cannot generate embedding for empty text")
            
            # Try Hugging Face model first
            if self.hf_embedding_model:
                try:
                    embedding = self.hf_embedding_model.encode(cleaned_text, convert_to_tensor=False)
                    embedding_list = embedding.tolist() if hasattr(embedding, 'tolist') else list(embedding)
                    logger.debug(f"Generated HF embedding of dimension {len(embedding_list)}")
                    return embedding_list
                except Exception as e:
                    logger.warning(f"Hugging Face embedding failed, trying Ollama fallback: {e}")
            
            # Fallback to Ollama
            if self.ollama_client:
                try:
                    response = self.ollama_client.embeddings(
                        model=self.settings.ollama_embedding_model,
                        prompt=cleaned_text
                    )
                    
                    embedding = response['embedding']
                    
                    if not embedding or not isinstance(embedding, list):
                        raise VectorMemoryError("Invalid embedding response from Ollama")
                    
                    logger.debug(f"Generated Ollama embedding of dimension {len(embedding)}")
                    return embedding
                except Exception as e:
                    logger.warning(f"Ollama embedding failed: {e}")
            
            # Final fallback: hash-based embedding
            logger.warning("Using hash-based fallback embedding")
            import hashlib
            hash_obj = hashlib.md5(cleaned_text.encode())
            hash_hex = hash_obj.hexdigest()
            # Convert hex to list of floats (simple fallback)
            embedding = [float(int(hash_hex[i:i+2], 16)) / 255.0 for i in range(0, min(len(hash_hex), 32), 2)]
            # Pad to standard dimension
            while len(embedding) < 384:  # Standard embedding dimension
                embedding.append(0.0)
            return embedding[:384]
            
        except Exception as e:
            error_msg = f"Failed to generate embedding: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def store_conversation_embedding(
        self, 
        conversation: Conversation, 
        text_override: Optional[str] = None
    ) -> str:
        """
        Store a conversation embedding in the vector database.
        
        Args:
            conversation: Conversation object to embed
            text_override: Optional text to embed instead of conversation content
            
        Returns:
            ID of the stored embedding
            
        Raises:
            VectorMemoryError: If storage fails
        """
        try:
            # Prepare text for embedding
            if text_override:
                embed_text = text_override
            else:
                # Combine user message and assistant response
                embed_text = f"User: {conversation.user_message}\nAssistant: {conversation.assistant_response}"
            
            # Generate embedding
            embedding = self._generate_embedding(embed_text)
            
            # Create embedding ID
            embedding_id = str(uuid.uuid4())
            
            # Prepare metadata
            metadata = {
                "conversation_id": conversation.id,
                "session_id": conversation.session_id,
                "timestamp": conversation.timestamp.isoformat(),
                "llm_used": conversation.llm_used,
                "user_message_length": len(conversation.user_message),
                "assistant_response_length": len(conversation.assistant_response),
                "context_count": len(conversation.context_used),
                "stored_at": datetime.now(timezone.utc).isoformat()
            }
            
            # Add context information if available
            if conversation.context_used:
                metadata["has_context"] = True
                # Convert list to string for ChromaDB compatibility
                metadata["context_types"] = ",".join(conversation.context_used[:5])  # Limit to prevent metadata overflow
            else:
                metadata["has_context"] = False
            
            # Store in ChromaDB
            self.conversation_collection.add(
                embeddings=[embedding],
                documents=[embed_text],
                metadatas=[metadata],
                ids=[embedding_id]
            )
            
            logger.info(f"Stored conversation embedding: {embedding_id}")
            return embedding_id
            
        except Exception as e:
            error_msg = f"Failed to store conversation embedding: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def retrieve_relevant_conversations(
        self,
        query: str,
        top_k: int = 5,
        session_filter: Optional[str] = None,
        include_metadata: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Retrieve conversations most relevant to a query (optimized with caching).

        Args:
            query: Query text to search for
            top_k: Number of results to return
            session_filter: Optional session ID to filter by
            include_metadata: Whether to include metadata in results

        Returns:
            List of relevant conversation data

        Raises:
            VectorMemoryError: If retrieval fails
        """
        # Check cache first
        cache_key = f"conversations:{query}:{top_k}:{session_filter}:{include_metadata}"
        cached_result = vector_search_cache.get_search_results(query, top_k, "conversations")
        if cached_result is not None:
            logger.debug(f"Retrieved {len(cached_result)} conversations from cache")
            return cached_result

        try:
            # Call the sync method directly
            result = self._retrieve_conversations_sync(
                query, top_k, session_filter, include_metadata
            )

            # Cache the result
            vector_search_cache.set_search_results(query, top_k, "conversations", result)

            logger.debug(f"Retrieved {len(result)} relevant conversations for query")
            return result

        except Exception as e:
            error_msg = f"Failed to retrieve relevant conversations: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def _retrieve_conversations_sync(
        self, 
        query: str, 
        top_k: int,
        session_filter: Optional[str],
        include_metadata: bool
    ) -> List[Dict[str, Any]]:
        """Synchronous version of conversation retrieval for thread pool execution."""
        # Generate query embedding
        query_embedding = self._generate_embedding(query)
        
        # Prepare where clause for filtering
        where_clause = None
        if session_filter:
            where_clause = {"session_id": session_filter}
        
        # Query ChromaDB
        results = self.conversation_collection.query(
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
                    "similarity": 1 - results['distances'][0][i]  # Convert distance to similarity
                }
                
                if include_metadata and results['metadatas'] and results['metadatas'][0]:
                    conversation_data["metadata"] = results['metadatas'][0][i]
                
                relevant_conversations.append(conversation_data)
        
        return relevant_conversations
    
    def get_conversation_by_id(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific conversation embedding by conversation ID.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            Conversation embedding data or None if not found
            
        Raises:
            VectorMemoryError: If retrieval fails
        """
        try:
            # Query by conversation_id in metadata
            results = self.conversation_collection.get(
                where={"conversation_id": conversation_id},
                include=["documents", "metadatas"]
            )
            
            if not results['documents']:
                logger.debug(f"Conversation embedding not found: {conversation_id}")
                return None
            
            # Return first match (should be unique)
            conversation_data = {
                "id": results['ids'][0],
                "document": results['documents'][0],
                "metadata": results['metadatas'][0] if results['metadatas'] else None
            }
            
            logger.debug(f"Retrieved conversation embedding: {conversation_id}")
            return conversation_data
            
        except Exception as e:
            error_msg = f"Failed to get conversation by ID {conversation_id}: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def delete_conversation_embedding(self, conversation_id: str) -> bool:
        """
        Delete a conversation embedding by conversation ID.
        
        Args:
            conversation_id: ID of the conversation to delete
            
        Returns:
            True if deleted, False if not found
            
        Raises:
            VectorMemoryError: If deletion fails
        """
        try:
            # First, find the embedding ID
            results = self.conversation_collection.get(
                where={"conversation_id": conversation_id},
                include=["metadatas"]
            )
            
            if not results['ids']:
                logger.debug(f"Conversation embedding not found for deletion: {conversation_id}")
                return False
            
            # Delete by embedding ID
            embedding_ids = results['ids']
            self.conversation_collection.delete(ids=embedding_ids)
            
            logger.info(f"Deleted conversation embedding: {conversation_id}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to delete conversation embedding {conversation_id}: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def get_conversation_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored conversation embeddings.
        
        Returns:
            Dictionary with conversation embedding statistics
            
        Raises:
            VectorMemoryError: If operation fails
        """
        try:
            # Get collection info
            collection_count = self.conversation_collection.count()
            
            if collection_count == 0:
                return {
                    "total_embeddings": 0,
                    "unique_sessions": 0,
                    "llm_distribution": {},
                    "has_context_count": 0,
                    "average_similarity_threshold": 0.0
                }
            
            # Get all metadata to calculate statistics
            all_data = self.conversation_collection.get(include=["metadatas"])
            metadatas = all_data['metadatas'] or []
            
            # Calculate statistics
            unique_sessions = set()
            llm_counts = {}
            has_context_count = 0
            
            for metadata in metadatas:
                if metadata:
                    # Count unique sessions
                    if 'session_id' in metadata:
                        unique_sessions.add(metadata['session_id'])
                    
                    # Count LLM usage
                    llm_used = metadata.get('llm_used', 'unknown')
                    llm_counts[llm_used] = llm_counts.get(llm_used, 0) + 1
                    
                    # Count conversations with context
                    if metadata.get('has_context', False):
                        has_context_count += 1
            
            stats = {
                "total_embeddings": collection_count,
                "unique_sessions": len(unique_sessions),
                "llm_distribution": llm_counts,
                "has_context_count": has_context_count,
                "context_percentage": (has_context_count / collection_count) * 100 if collection_count > 0 else 0
            }
            
            logger.debug("Retrieved conversation embedding statistics")
            return stats
            
        except Exception as e:
            error_msg = f"Failed to get conversation statistics: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def cleanup_old_embeddings(self, days_to_keep: int = 90) -> int:
        """
        Clean up old conversation embeddings beyond the retention period.
        
        Args:
            days_to_keep: Number of days to keep embeddings
            
        Returns:
            Number of embeddings deleted
            
        Raises:
            VectorMemoryError: If cleanup fails
        """
        try:
            from datetime import timedelta
            
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_to_keep)
            cutoff_iso = cutoff_date.isoformat()
            
            # Get all embeddings with timestamps
            all_data = self.conversation_collection.get(include=["metadatas"])
            
            # Find old embeddings
            old_embedding_ids = []
            for i, metadata in enumerate(all_data['metadatas'] or []):
                if metadata and 'timestamp' in metadata:
                    try:
                        embedding_timestamp = datetime.fromisoformat(metadata['timestamp'])
                        if embedding_timestamp < cutoff_date:
                            old_embedding_ids.append(all_data['ids'][i])
                    except (ValueError, TypeError):
                        # Skip embeddings with invalid timestamps
                        continue
            
            # Delete old embeddings
            if old_embedding_ids:
                self.conversation_collection.delete(ids=old_embedding_ids)
                logger.info(f"Cleaned up {len(old_embedding_ids)} old conversation embeddings")
            else:
                logger.debug("No old conversation embeddings to clean up")
            
            return len(old_embedding_ids)
            
        except Exception as e:
            error_msg = f"Failed to cleanup old conversation embeddings: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def similarity_search_with_threshold(
        self, 
        query: str, 
        similarity_threshold: float = 0.7,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for conversations with a minimum similarity threshold.
        
        Args:
            query: Query text to search for
            similarity_threshold: Minimum similarity score (0.0 to 1.0)
            max_results: Maximum number of results to return
            
        Returns:
            List of conversations above the similarity threshold
            
        Raises:
            VectorMemoryError: If search fails
        """
        try:
            # Get more results than needed to filter by threshold
            search_limit = min(max_results * 3, 50)  # Search more, filter later
            
            # Retrieve conversations
            results = self.retrieve_relevant_conversations(
                query=query,
                top_k=search_limit,
                include_metadata=True
            )
            
            # Filter by similarity threshold
            filtered_results = [
                result for result in results
                if result.get('similarity', 0.0) >= similarity_threshold
            ]
            
            # Limit to max_results
            filtered_results = filtered_results[:max_results]
            
            logger.debug(f"Found {len(filtered_results)} conversations above similarity threshold {similarity_threshold}")
            return filtered_results
            
        except Exception as e:
            error_msg = f"Failed to perform similarity search with threshold: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    # User Profile Vector Storage Methods
    
    def store_profile_embedding(
        self,
        profile: UserProfile,
        profile_aspect: str,
        text_override: Optional[str] = None
    ) -> str:
        """
        Store a user profile embedding in the vector database.
        
        Args:
            profile: UserProfile object to embed
            profile_aspect: Aspect of profile being embedded (preference, pattern, interest, etc.)
            text_override: Optional text to embed instead of generated profile text
            
        Returns:
            ID of the stored embedding
            
        Raises:
            VectorMemoryError: If storage fails
        """
        try:
            # Validate profile aspect
            allowed_aspects = [
                'preference', 'pattern', 'interest', 'communication_style',
                'general', 'behavior', 'context'
            ]
            if profile_aspect not in allowed_aspects:
                raise VectorMemoryError(f"Profile aspect must be one of {allowed_aspects}")

            # Prepare text for embedding based on aspect
            if text_override:
                embed_text = text_override
            else:
                embed_text = self._generate_profile_text(profile, profile_aspect)

            # Generate embedding
            embedding = self._generate_embedding(embed_text)

            # Create embedding ID
            embedding_id = str(uuid.uuid4())

            # Prepare metadata
            metadata = {
                "profile_id": profile.id,
                "profile_aspect": profile_aspect,
                "profile_name": profile.name or "anonymous",
                "communication_style": profile.communication_style,
                "interaction_count": profile.interaction_count,
                "last_profile_update": profile.last_updated.isoformat(),
                "stored_at": datetime.now(timezone.utc).isoformat(),
                "text_length": len(embed_text)
            }

            # Add aspect-specific metadata
            if profile_aspect == "preference":
                metadata["preference_count"] = len(profile.preferences)
            elif profile_aspect == "interest":
                metadata["interest_count"] = len(profile.topics_of_interest)
            elif profile_aspect == "pattern":
                metadata["pattern_count"] = len(profile.conversation_patterns)

            # Store in ChromaDB
            self.profile_collection.add(
                embeddings=[embedding],
                documents=[embed_text],
                metadatas=[metadata],
                ids=[embedding_id]
            )

            logger.info(f"Stored profile embedding: {embedding_id} (aspect: {profile_aspect})")
            return embedding_id
            
        except Exception as e:
            error_msg = f"Failed to store profile embedding: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def store_profile_text_embedding(
        self,
        profile_text: str,
        user_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Store a profile text embedding directly (simplified version).
        
        Args:
            profile_text: Text to embed and store
            user_id: User identifier
            metadata: Optional metadata dictionary
            
        Returns:
            ID of the stored embedding
            
        Raises:
            VectorMemoryError: If storage fails
        """
        try:
            # Generate embedding
            embedding = self._generate_embedding(profile_text)
            
            # Prepare metadata
            storage_metadata = {
                "user_id": user_id,
                "text": profile_text,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "profile_learning"
            }
            
            if metadata:
                storage_metadata.update(metadata)
            
            # Generate unique ID
            embedding_id = f"profile_{user_id}_{uuid.uuid4().hex[:8]}"
            
            # Store in ChromaDB
            self.profile_collection.add(
                embeddings=[embedding],
                documents=[profile_text],
                metadatas=[storage_metadata],
                ids=[embedding_id]
            )
            
            logger.debug(f"Stored profile text embedding: {embedding_id}")
            return embedding_id
            
        except Exception as e:
            error_msg = f"Failed to store profile text embedding: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
            
            # Prepare text for embedding based on aspect
            if text_override:
                embed_text = text_override
            else:
                embed_text = self._generate_profile_text(profile, profile_aspect)
            
            # Generate embedding
            embedding = self._generate_embedding(embed_text)
            
            # Create embedding ID
            embedding_id = str(uuid.uuid4())
            
            # Prepare metadata
            metadata = {
                "profile_id": profile.id,
                "profile_aspect": profile_aspect,
                "profile_name": profile.name or "anonymous",
                "communication_style": profile.communication_style,
                "interaction_count": profile.interaction_count,
                "last_profile_update": profile.last_updated.isoformat(),
                "stored_at": datetime.now(timezone.utc).isoformat(),
                "text_length": len(embed_text)
            }
            
            # Add aspect-specific metadata
            if profile_aspect == "preference":
                metadata["preference_count"] = len(profile.preferences)
            elif profile_aspect == "interest":
                metadata["interest_count"] = len(profile.topics_of_interest)
            elif profile_aspect == "pattern":
                metadata["pattern_count"] = len(profile.conversation_patterns)
            
            # Store in ChromaDB
            self.profile_collection.add(
                embeddings=[embedding],
                documents=[embed_text],
                metadatas=[metadata],
                ids=[embedding_id]
            )
            
            logger.info(f"Stored profile embedding: {embedding_id} (aspect: {profile_aspect})")
            return embedding_id
            
        except Exception as e:
            error_msg = f"Failed to store profile embedding: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def _generate_profile_text(self, profile: UserProfile, aspect: str) -> str:
        """
        Generate text representation of a profile aspect for embedding.
        
        Args:
            profile: UserProfile object
            aspect: Aspect to generate text for
            
        Returns:
            Text representation of the profile aspect
        """
        if aspect == "preference":
            if not profile.preferences:
                return f"User has no specific preferences recorded."
            prefs_text = ", ".join([f"{k}: {v}" for k, v in profile.preferences.items()])
            return f"User preferences: {prefs_text}"
        
        elif aspect == "interest":
            if not profile.topics_of_interest:
                return f"User has no specific topics of interest recorded."
            interests_text = ", ".join(profile.topics_of_interest)
            return f"User is interested in: {interests_text}"
        
        elif aspect == "pattern":
            if not profile.conversation_patterns:
                return f"User has no specific conversation patterns recorded."
            patterns_text = ", ".join(profile.conversation_patterns)
            return f"User conversation patterns: {patterns_text}"
        
        elif aspect == "communication_style":
            return f"User prefers {profile.communication_style} communication style"
        
        elif aspect == "general":
            parts = []
            if profile.name:
                parts.append(f"Name: {profile.name}")
            parts.append(f"Communication style: {profile.communication_style}")
            if profile.topics_of_interest:
                parts.append(f"Interests: {', '.join(profile.topics_of_interest[:3])}")
            if profile.preferences:
                top_prefs = list(profile.preferences.items())[:3]
                parts.append(f"Preferences: {', '.join([f'{k}: {v}' for k, v in top_prefs])}")
            return f"User profile summary: {'; '.join(parts)}"
        
        else:
            # Default to general summary
            return self._generate_profile_text(profile, "general")
    
    def retrieve_relevant_profile_info(
        self,
        query: str,
        top_k: int = 3,
        profile_id_filter: Optional[str] = None,
        aspect_filter: Optional[str] = None,
        include_metadata: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Retrieve profile information most relevant to a query.
        
        Args:
            query: Query text to search for
            top_k: Number of results to return
            profile_id_filter: Optional profile ID to filter by
            aspect_filter: Optional aspect to filter by
            include_metadata: Whether to include metadata in results
            
        Returns:
            List of relevant profile data
            
        Raises:
            VectorMemoryError: If retrieval fails
        """
        try:
            # Generate query embedding
            query_embedding = self._generate_embedding(query)
            
            # Prepare where clause for filtering
            where_clause = None
            if profile_id_filter and aspect_filter:
                where_clause = {
                    "$and": [
                        {"profile_id": profile_id_filter},
                        {"profile_aspect": aspect_filter}
                    ]
                }
            elif profile_id_filter:
                where_clause = {"profile_id": profile_id_filter}
            elif aspect_filter:
                where_clause = {"profile_aspect": aspect_filter}
            
            # Query ChromaDB
            results = self.profile_collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"] if include_metadata else ["documents", "distances"]
            )
            
            # Process results
            relevant_profile_info = []
            
            if results['documents'] and results['documents'][0]:
                for i, document in enumerate(results['documents'][0]):
                    profile_data = {
                        "document": document,
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]  # Convert distance to similarity
                    }
                    
                    if include_metadata and results['metadatas'] and results['metadatas'][0]:
                        profile_data["metadata"] = results['metadatas'][0][i]
                    
                    relevant_profile_info.append(profile_data)
            
            logger.debug(f"Retrieved {len(relevant_profile_info)} relevant profile info items for query")
            return relevant_profile_info
            
        except Exception as e:
            error_msg = f"Failed to retrieve relevant profile info: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def get_profile_embeddings_by_id(self, profile_id: str) -> List[Dict[str, Any]]:
        """
        Get all profile embeddings for a specific profile ID.
        
        Args:
            profile_id: ID of the profile
            
        Returns:
            List of profile embedding data
            
        Raises:
            VectorMemoryError: If retrieval fails
        """
        try:
            # Query by profile_id in metadata
            results = self.profile_collection.get(
                where={"profile_id": profile_id},
                include=["documents", "metadatas"]
            )
            
            if not results['documents']:
                logger.debug(f"No profile embeddings found for profile: {profile_id}")
                return []
            
            # Process all matches
            profile_embeddings = []
            for i, document in enumerate(results['documents']):
                embedding_data = {
                    "id": results['ids'][i],
                    "document": document,
                    "metadata": results['metadatas'][i] if results['metadatas'] else None
                }
                profile_embeddings.append(embedding_data)
            
            logger.debug(f"Retrieved {len(profile_embeddings)} profile embeddings for profile: {profile_id}")
            return profile_embeddings
            
        except Exception as e:
            error_msg = f"Failed to get profile embeddings by ID {profile_id}: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def delete_profile_embeddings(self, profile_id: str, aspect_filter: Optional[str] = None) -> int:
        """
        Delete profile embeddings by profile ID and optionally by aspect.
        
        Args:
            profile_id: ID of the profile
            aspect_filter: Optional aspect to filter deletions
            
        Returns:
            Number of embeddings deleted
            
        Raises:
            VectorMemoryError: If deletion fails
        """
        try:
            # Prepare where clause
            if aspect_filter:
                where_clause = {
                    "$and": [
                        {"profile_id": profile_id},
                        {"profile_aspect": aspect_filter}
                    ]
                }
            else:
                where_clause = {"profile_id": profile_id}
            
            # Find embeddings to delete
            results = self.profile_collection.get(
                where=where_clause,
                include=["metadatas"]
            )
            
            if not results['ids']:
                logger.debug(f"No profile embeddings found for deletion: {profile_id}")
                return 0
            
            # Delete by embedding IDs
            embedding_ids = results['ids']
            self.profile_collection.delete(ids=embedding_ids)
            
            deleted_count = len(embedding_ids)
            aspect_msg = f" (aspect: {aspect_filter})" if aspect_filter else ""
            logger.info(f"Deleted {deleted_count} profile embeddings for profile: {profile_id}{aspect_msg}")
            return deleted_count
            
        except Exception as e:
            error_msg = f"Failed to delete profile embeddings for {profile_id}: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def update_profile_embedding(
        self,
        profile: UserProfile,
        profile_aspect: str,
        text_override: Optional[str] = None
    ) -> str:
        """
        Update or create a profile embedding for a specific aspect.
        Deletes existing embeddings for the same profile and aspect, then creates new one.
        
        Args:
            profile: UserProfile object to embed
            profile_aspect: Aspect of profile being embedded
            text_override: Optional text to embed instead of generated profile text
            
        Returns:
            ID of the new embedding
            
        Raises:
            VectorMemoryError: If update fails
        """
        try:
            # Delete existing embeddings for this profile and aspect
            deleted_count = self.delete_profile_embeddings(profile.id, aspect_filter=profile_aspect)
            
            # Create new embedding
            embedding_id = self.store_profile_embedding(profile, profile_aspect, text_override)
            
            logger.info(f"Updated profile embedding for {profile.id} (aspect: {profile_aspect}): "
                       f"deleted {deleted_count}, created {embedding_id}")
            return embedding_id
            
        except Exception as e:
            error_msg = f"Failed to update profile embedding: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def get_profile_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored profile embeddings.
        
        Returns:
            Dictionary with profile embedding statistics
            
        Raises:
            VectorMemoryError: If operation fails
        """
        try:
            # Get collection info
            collection_count = self.profile_collection.count()
            
            if collection_count == 0:
                return {
                    "total_embeddings": 0,
                    "unique_profiles": 0,
                    "aspect_distribution": {},
                    "communication_style_distribution": {},
                    "average_interaction_count": 0.0
                }
            
            # Get all metadata to calculate statistics
            all_data = self.profile_collection.get(include=["metadatas"])
            metadatas = all_data['metadatas'] or []
            
            # Calculate statistics
            unique_profiles = set()
            aspect_counts = {}
            style_counts = {}
            interaction_counts = []
            
            for metadata in metadatas:
                if metadata:
                    # Count unique profiles
                    if 'profile_id' in metadata:
                        unique_profiles.add(metadata['profile_id'])
                    
                    # Count aspects
                    aspect = metadata.get('profile_aspect', 'unknown')
                    aspect_counts[aspect] = aspect_counts.get(aspect, 0) + 1
                    
                    # Count communication styles
                    style = metadata.get('communication_style', 'unknown')
                    style_counts[style] = style_counts.get(style, 0) + 1
                    
                    # Collect interaction counts
                    interaction_count = metadata.get('interaction_count', 0)
                    if isinstance(interaction_count, (int, float)):
                        interaction_counts.append(interaction_count)
            
            avg_interactions = sum(interaction_counts) / len(interaction_counts) if interaction_counts else 0.0
            
            stats = {
                "total_embeddings": collection_count,
                "unique_profiles": len(unique_profiles),
                "aspect_distribution": aspect_counts,
                "communication_style_distribution": style_counts,
                "average_interaction_count": avg_interactions
            }
            
            logger.debug("Retrieved profile embedding statistics")
            return stats
            
        except Exception as e:
            error_msg = f"Failed to get profile statistics: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def profile_similarity_search_with_threshold(
        self,
        query: str,
        similarity_threshold: float = 0.7,
        max_results: int = 5,
        aspect_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for profile information with a minimum similarity threshold.
        
        Args:
            query: Query text to search for
            similarity_threshold: Minimum similarity score (0.0 to 1.0)
            max_results: Maximum number of results to return
            aspect_filter: Optional aspect to filter by
            
        Returns:
            List of profile info above the similarity threshold
            
        Raises:
            VectorMemoryError: If search fails
        """
        try:
            # Get more results than needed to filter by threshold
            search_limit = min(max_results * 3, 30)  # Search more, filter later
            
            # Retrieve profile info
            results = self.retrieve_relevant_profile_info(
                query=query,
                top_k=search_limit,
                aspect_filter=aspect_filter,
                include_metadata=True
            )
            
            # Filter by similarity threshold
            filtered_results = [
                result for result in results
                if result.get('similarity', 0.0) >= similarity_threshold
            ]
            
            # Limit to max_results
            filtered_results = filtered_results[:max_results]
            
            logger.debug(f"Found {len(filtered_results)} profile info items above similarity threshold {similarity_threshold}")
            return filtered_results
            
        except Exception as e:
            error_msg = f"Failed to perform profile similarity search with threshold: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def store_document_chunk(
        self,
        document_id: str,
        chunk_content: str,
        chunk_index: int,
        metadata: Dict[str, Any]
    ) -> str:
        """
        Store a document chunk in the vector database.
        
        Args:
            document_id: Unique document identifier
            chunk_content: Text content of the chunk
            chunk_index: Index of the chunk within the document
            metadata: Additional metadata for the chunk
            
        Returns:
            ID of the stored chunk embedding
            
        Raises:
            VectorMemoryError: If storage fails
        """
        try:
            # Generate embedding for the chunk
            embedding = self._generate_embedding(chunk_content)
            
            # Create chunk ID
            chunk_id = f"{document_id}_chunk_{chunk_index}"
            
            # Prepare metadata with chunk-specific information
            # Filter out None values to avoid ChromaDB errors
            filtered_metadata = {k: v for k, v in metadata.items() if v is not None}
            chunk_metadata = {
                **filtered_metadata,
                "chunk_id": chunk_id,
                "chunk_index": chunk_index,
                "chunk_length": len(chunk_content),
                "stored_at": datetime.now(timezone.utc).isoformat()
            }
            
            # Store in ChromaDB (create documents collection if it doesn't exist)
            try:
                documents_collection = self.chroma_client.get_collection("documents")
            except:
                documents_collection = self.chroma_client.create_collection("documents")
            
            documents_collection.add(
                embeddings=[embedding],
                documents=[chunk_content],
                metadatas=[chunk_metadata],
                ids=[chunk_id]
            )
            
            logger.debug(f"Stored document chunk: {chunk_id}")
            return chunk_id
            
        except Exception as e:
            error_msg = f"Failed to store document chunk: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e
    
    def search_similar_documents(
        self,
        query: str,
        limit: int = 5,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar document chunks using semantic search.
        
        Args:
            query: Search query
            limit: Maximum number of results to return
            metadata_filter: Optional metadata filter
            
        Returns:
            List of similar document chunks with metadata
            
        Raises:
            VectorMemoryError: If search fails
        """
        try:
            # Generate query embedding
            query_embedding = self._generate_embedding(query)
            
            # Get documents collection
            try:
                documents_collection = self.chroma_client.get_collection("documents")
            except:
                logger.debug("Documents collection not found, returning empty results")
                return []
            
            # Query ChromaDB
            results = documents_collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=metadata_filter,
                include=["documents", "metadatas", "distances"]
            )
            
            # Process results
            similar_documents = []
            
            if results['documents'] and results['documents'][0]:
                for i, document in enumerate(results['documents'][0]):
                    doc_data = {
                        "content": document,
                        "distance": results['distances'][0][i],
                        "score": 1 - results['distances'][0][i],  # Convert distance to similarity score
                        "metadata": results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {}
                    }
                    
                    # Extract common fields from metadata
                    metadata = doc_data["metadata"]
                    doc_data["document_id"] = metadata.get("document_id", "")
                    doc_data["chunk_index"] = metadata.get("chunk_index", 0)
                    
                    similar_documents.append(doc_data)
            
            logger.debug(f"Found {len(similar_documents)} similar document chunks")
            return similar_documents
            
        except Exception as e:
            error_msg = f"Failed to search similar documents: {e}"
            logger.error(error_msg)
            raise VectorMemoryError(error_msg) from e

    def get_statistics(self) -> Dict[str, Any]:
        """Get vector memory statistics."""
        try:
            stats = {
                "collections": {},
                "total_documents": 0,
                "total_chunks": 0,
                "chroma_directory": str(self.chroma_dir),
                "status": "healthy"
            }
            
            # Get collection statistics
            collections = self.chroma_client.list_collections()
            for collection in collections:
                collection_stats = {
                    "name": collection.name,
                    "count": collection.count(),
                }
                stats["collections"][collection.name] = collection_stats
                stats["total_documents"] += collection_stats["count"]
                
                # Count chunks specifically for documents collection
                if collection.name == "documents":
                    stats["total_chunks"] = collection_stats["count"]
            
            return stats
        except Exception as e:
            logger.error(f"Failed to get vector memory statistics: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
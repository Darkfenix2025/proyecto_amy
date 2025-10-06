"""
Memory Integration Service for connecting document processing with the memory system.
This service handles storing document content and analysis results in the memory systems.
"""

import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
from dataclasses import dataclass

from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.utils.document_processor import DocumentProcessor, DocumentAnalyzer, ProcessingResult, AnalysisResult
from amnesia_cero.config.settings import get_settings
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import DocumentProcessingError

logger = get_logger("memory_integration")


@dataclass
class DocumentMemoryResult:
    """Result of storing document in memory systems."""
    success: bool
    document_id: str
    vector_stored: bool
    structured_stored: bool
    raw_stored: bool
    error: Optional[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class MemoryIntegrationService:
    """
    Service for integrating document processing with memory systems.

    This service handles:
    - Storing document content in vector memory for semantic search
    - Storing document metadata in structured memory
    - Storing document analysis results in raw memory
    - Retrieving relevant document content for conversations
    """

    def __init__(
        self,
        vector_memory: Optional[VectorMemory] = None,
        structured_memory: Optional[StructuredMemory] = None,
        raw_memory: Optional[RawMemory] = None
    ):
        """
        Initialize the memory integration service.

        Args:
            vector_memory: Vector memory system instance
            structured_memory: Structured memory system instance
            raw_memory: Raw memory system instance
        """
        self.settings = get_settings()

        # Initialize memory systems
        self.vector_memory = vector_memory or VectorMemory()
        self.structured_memory = structured_memory or StructuredMemory()
        self.raw_memory = raw_memory or RawMemory()

        logger.info("MemoryIntegrationService initialized")

    def store_document_in_memory(
        self,
        processing_result: ProcessingResult,
        analysis_results: Optional[List[AnalysisResult]] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> DocumentMemoryResult:
        """
        Store document content and analysis results in memory systems.

        Args:
            processing_result: Result from document processing
            analysis_results: Optional list of analysis results
            user_id: Optional user ID who uploaded the document
            session_id: Optional session ID where document was processed

        Returns:
            DocumentMemoryResult with storage results
        """
        document_id = str(uuid.uuid4())

        try:
            # Prepare metadata
            metadata = {
                "document_id": document_id,
                "original_filename": processing_result.metadata.get("file_name", ""),
                "document_type": processing_result.document_type.value,
                "file_size": processing_result.metadata.get("file_size", 0),
                "content_length": len(processing_result.content),
                "upload_timestamp": datetime.now(timezone.utc).isoformat(),
                "user_id": user_id,
                "session_id": session_id,
                "processing_time": processing_result.processing_time,
                **processing_result.metadata
            }

            # Store in vector memory for semantic search
            vector_stored = self._store_in_vector_memory(
                document_id, processing_result.content, metadata
            )

            # Store in structured memory for organized access
            structured_stored = self._store_in_structured_memory(
                document_id, processing_result, metadata
            )

            # Store in raw memory for detailed logging
            raw_stored = self._store_in_raw_memory(
                document_id, processing_result, analysis_results, metadata
            )

            # Store analysis results if available
            if analysis_results:
                for analysis_result in analysis_results:
                    self._store_analysis_result(
                        document_id, analysis_result, user_id, session_id
                    )

            success = vector_stored and structured_stored and raw_stored

            return DocumentMemoryResult(
                success=success,
                document_id=document_id,
                vector_stored=vector_stored,
                structured_stored=structured_stored,
                raw_stored=raw_stored,
                metadata=metadata
            )

        except Exception as e:
            logger.error(f"Failed to store document {document_id} in memory: {e}")
            return DocumentMemoryResult(
                success=False,
                document_id=document_id,
                vector_stored=False,
                structured_stored=False,
                raw_stored=False,
                error=str(e),
                metadata={"original_filename": processing_result.metadata.get("file_name", "")}
            )

    def _store_in_vector_memory(
        self,
        document_id: str,
        content: str,
        metadata: Dict[str, Any]
    ) -> bool:
        """
        Store document content in vector memory for semantic search.

        Args:
            document_id: Unique document identifier
            content: Document text content
            metadata: Document metadata

        Returns:
            True if storage was successful
        """
        try:
            # Split content into chunks for better retrieval
            chunks = self._chunk_content(content, chunk_size=1000, overlap=100)

            for i, chunk in enumerate(chunks):
                chunk_metadata = {
                    **metadata,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "chunk_content": chunk[:200] + "..." if len(chunk) > 200 else chunk
                }

                # Store chunk in vector memory
                self.vector_memory.store_document_chunk(
                    document_id=document_id,
                    chunk_content=chunk,
                    chunk_index=i,
                    metadata=chunk_metadata
                )

            logger.info(f"Stored {len(chunks)} chunks for document {document_id} in vector memory")
            return True

        except Exception as e:
            logger.error(f"Failed to store document {document_id} in vector memory: {e}")
            return False

    def _store_in_structured_memory(
        self,
        document_id: str,
        processing_result: ProcessingResult,
        metadata: Dict[str, Any]
    ) -> bool:
        """
        Store document metadata in structured memory.

        Args:
            document_id: Unique document identifier
            processing_result: Document processing result
            metadata: Document metadata

        Returns:
            True if storage was successful
        """
        try:
            # Create document record for structured memory
            document_record = {
                "document_id": document_id,
                "document_type": processing_result.document_type.value,
                "file_name": metadata.get("original_filename", ""),
                "file_size": metadata.get("file_size", 0),
                "content_length": len(processing_result.content),
                "content_preview": processing_result.content[:500] + "..." if len(processing_result.content) > 500 else processing_result.content,
                "upload_timestamp": metadata.get("upload_timestamp", ""),
                "user_id": metadata.get("user_id"),
                "session_id": metadata.get("session_id"),
                "metadata": metadata
            }

            # Store in structured memory (create a simple document collection)
            self.structured_memory.store_generic_data(
                data_type="documents",
                data_id=document_id,
                data=document_record
            )

            logger.info(f"Stored document {document_id} metadata in structured memory")
            return True

        except Exception as e:
            logger.error(f"Failed to store document {document_id} in structured memory: {e}")
            return False

    def _store_in_raw_memory(
        self,
        document_id: str,
        processing_result: ProcessingResult,
        analysis_results: Optional[List[AnalysisResult]],
        metadata: Dict[str, Any]
    ) -> bool:
        """
        Store document processing details in raw memory.

        Args:
            document_id: Unique document identifier
            processing_result: Document processing result
            analysis_results: Optional analysis results
            metadata: Document metadata

        Returns:
            True if storage was successful
        """
        try:
            # Create raw memory entry
            raw_entry = {
                "document_id": document_id,
                "event_type": "document_processed",
                "document_type": processing_result.document_type.value,
                "file_name": metadata.get("original_filename", ""),
                "processing_timestamp": datetime.now(timezone.utc).isoformat(),
                "content_length": len(processing_result.content),
                "processing_time": processing_result.processing_time,
                "user_id": metadata.get("user_id"),
                "session_id": metadata.get("session_id"),
                "metadata": metadata,
                "analysis_results": [
                    {
                        "analysis_type": result.analysis_type,
                        "result": result.result,
                        "processing_time": result.processing_time,
                        "llm_used": result.llm_used,
                        "timestamp": result.timestamp.isoformat()
                    }
                    for result in (analysis_results or [])
                ]
            }

            # Store in raw memory
            self.raw_memory.store_raw_data(
                data_type="document_processing",
                data=raw_entry
            )

            logger.info(f"Stored document {document_id} processing details in raw memory")
            return True

        except Exception as e:
            logger.error(f"Failed to store document {document_id} in raw memory: {e}")
            return False

    def _store_analysis_result(
        self,
        document_id: str,
        analysis_result: AnalysisResult,
        user_id: Optional[str],
        session_id: Optional[str]
    ) -> None:
        """
        Store individual analysis result in memory systems.

        Args:
            document_id: Document identifier
            analysis_result: Analysis result to store
            user_id: User who requested the analysis
            session_id: Session where analysis was performed
        """
        try:
            # Store analysis in raw memory for detailed tracking
            analysis_entry = {
                "document_id": document_id,
                "event_type": f"document_analysis_{analysis_result.analysis_type}",
                "analysis_type": analysis_result.analysis_type,
                "result": analysis_result.result,
                "processing_time": analysis_result.processing_time,
                "llm_used": analysis_result.llm_used,
                "user_id": user_id,
                "session_id": session_id,
                "timestamp": analysis_result.timestamp.isoformat(),
                "metadata": analysis_result.metadata
            }

            self.raw_memory.store_raw_data(
                data_type="document_analysis",
                data=analysis_entry
            )

            # Store analysis summary in structured memory for quick access
            analysis_summary = {
                "document_id": document_id,
                "analysis_type": analysis_result.analysis_type,
                "summary": analysis_result.result[:200] + "..." if len(analysis_result.result) > 200 else analysis_result.result,
                "timestamp": analysis_result.timestamp.isoformat(),
                "user_id": user_id,
                "session_id": session_id
            }

            self.structured_memory.store_generic_data(
                data_type=f"document_analysis_{analysis_result.analysis_type}",
                data_id=f"{document_id}_{analysis_result.analysis_type}",
                data=analysis_summary
            )

            logger.info(f"Stored {analysis_result.analysis_type} analysis for document {document_id}")

        except Exception as e:
            logger.error(f"Failed to store analysis result for document {document_id}: {e}")

    def retrieve_relevant_documents(
        self,
        query: str,
        user_id: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Retrieve documents relevant to a query using semantic search.

        Args:
            query: Search query
            user_id: Optional user ID to filter documents
            limit: Maximum number of documents to retrieve

        Returns:
            List of relevant document chunks with metadata
        """
        try:
            # Search in vector memory
            search_results = self.vector_memory.search_similar_documents(
                query=query,
                limit=limit * 2,  # Get more results to filter
                metadata_filter={"user_id": user_id} if user_id else None
            )

            # Filter and format results
            relevant_docs = []
            seen_documents = set()

            for result in search_results:
                doc_id = result.get("document_id")
                if doc_id and doc_id not in seen_documents:
                    seen_documents.add(doc_id)

                    # Get document metadata from structured memory
                    doc_metadata = self.structured_memory.get_generic_data("documents", doc_id)

                    if doc_metadata:
                        relevant_docs.append({
                            "document_id": doc_id,
                            "content": result.get("content", ""),
                            "similarity_score": result.get("score", 0.0),
                            "metadata": doc_metadata,
                            "chunk_index": result.get("chunk_index", 0)
                        })

                        if len(relevant_docs) >= limit:
                            break

            logger.info(f"Retrieved {len(relevant_docs)} relevant documents for query")
            return relevant_docs

        except Exception as e:
            logger.error(f"Failed to retrieve relevant documents: {e}")
            return []

    def get_document_analysis_history(
        self,
        document_id: str,
        analysis_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get analysis history for a document.

        Args:
            document_id: Document identifier
            analysis_type: Optional analysis type filter

        Returns:
            List of analysis results
        """
        try:
            # Get analysis results from raw memory
            analysis_logs = self.raw_memory.get_raw_data_by_type("document_analysis")

            # Filter by document_id and analysis_type
            filtered_analyses = []
            for log in analysis_logs:
                if log.get("document_id") == document_id:
                    if analysis_type is None or log.get("analysis_type") == analysis_type:
                        filtered_analyses.append({
                            "analysis_type": log.get("analysis_type"),
                            "result": log.get("result"),
                            "timestamp": log.get("timestamp"),
                            "processing_time": log.get("processing_time"),
                            "llm_used": log.get("llm_used")
                        })

            # Sort by timestamp (most recent first)
            filtered_analyses.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

            return filtered_analyses

        except Exception as e:
            logger.error(f"Failed to get analysis history for document {document_id}: {e}")
            return []

    def _chunk_content(self, content: str, chunk_size: int = 1000, overlap: int = 100) -> List[str]:
        """
        Split content into overlapping chunks for better retrieval.

        Args:
            content: Text content to chunk
            chunk_size: Size of each chunk in characters
            overlap: Overlap between chunks in characters

        Returns:
            List of content chunks
        """
        if not content:
            return []

        chunks = []
        start = 0

        while start < len(content):
            end = start + chunk_size

            # Find the last complete sentence within the chunk
            if end < len(content):
                # Look for sentence endings
                last_period = content.rfind('.', start, end)
                last_exclamation = content.rfind('!', start, end)
                last_question = content.rfind('?', start, end)

                sentence_end = max(last_period, last_exclamation, last_question)

                if sentence_end > start + chunk_size * 0.5:  # If we found a sentence end in the second half
                    end = sentence_end + 1

            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)

            # Move start position with overlap
            start = max(start + 1, end - overlap)

            # Prevent infinite loop
            if start >= end:
                break

        return chunks

    def get_document_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about stored documents.

        Returns:
            Dictionary with document statistics
        """
        try:
            # Get vector memory statistics for documents
            vector_stats = self.vector_memory.get_statistics()

            # Get structured memory statistics
            structured_stats = self.structured_memory.get_statistics()

            # Get raw memory statistics for document processing
            raw_stats = self.raw_memory.get_statistics()

            return {
                "total_documents": structured_stats.get("documents", 0),
                "vector_chunks": vector_stats.get("total_chunks", 0),
                "analysis_results": raw_stats.get("document_analysis", 0),
                "memory_usage": {
                    "vector": vector_stats,
                    "structured": structured_stats,
                    "raw": raw_stats
                }
            }

        except Exception as e:
            logger.error(f"Failed to get document statistics: {e}")
            return {"error": str(e)}
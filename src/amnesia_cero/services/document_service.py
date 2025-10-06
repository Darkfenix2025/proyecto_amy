"""
Document Service for handling file uploads, processing, and analysis.
Integrates document processing with the LLM system for comprehensive document handling.
"""

import os
import uuid
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
from dataclasses import dataclass

from amnesia_cero.utils.document_processor import DocumentProcessor, DocumentAnalyzer, DocumentType, ProcessingResult, AnalysisResult
from amnesia_cero.llm.llm_manager import LLMManager, LLMType
from amnesia_cero.services.memory_integration import MemoryIntegrationService
from amnesia_cero.config.settings import get_settings
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import DocumentProcessingError

logger = get_logger("document_service")


@dataclass
class DocumentUploadResult:
    """Result of document upload operation."""
    success: bool
    document_id: str
    file_path: str
    document_type: DocumentType
    metadata: Dict[str, Any]
    error: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)


@dataclass
class DocumentAnalysisRequest:
    """Request for document analysis."""
    document_id: str
    analysis_type: str
    parameters: Dict[str, Any]
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class DocumentService:
    """
    Service for handling document upload, processing, and analysis.

    This service manages the complete document lifecycle from upload through
    processing and analysis using the configured LLM models.
    """

    def __init__(self, upload_dir: Optional[str] = None):
        """
        Initialize the document service.

        Args:
            upload_dir: Directory for storing uploaded files (uses default if not provided)
        """
        self.settings = get_settings()
        self.document_processor = DocumentProcessor()
        self.document_analyzer = DocumentAnalyzer()
        self.llm_manager = LLMManager()
        self.memory_integration = MemoryIntegrationService()

        # Setup upload directory
        if upload_dir is None:
            upload_dir = self.settings.data_dir / "uploads"
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

        # In-memory storage for document metadata
        self._document_metadata: Dict[str, Dict[str, Any]] = {}

        logger.info(f"DocumentService initialized with upload directory: {self.upload_dir}")

    def upload_document(self, file_path: str, user_id: Optional[str] = None) -> DocumentUploadResult:
        """
        Upload and process a document file.

        Args:
            file_path: Path to the file to upload
            user_id: ID of the user uploading the document

        Returns:
            DocumentUploadResult with upload details
        """
        try:
            file_path = Path(file_path)

            # Validate file
            is_valid, error_msg = self.document_processor.validate_file(file_path)
            if not is_valid:
                return DocumentUploadResult(
                    success=False,
                    document_id="",
                    file_path=str(file_path),
                    document_type=DocumentType.UNKNOWN,
                    metadata={},
                    error=error_msg
                )

            # Generate unique document ID
            document_id = str(uuid.uuid4())

            # Copy file to upload directory
            file_extension = file_path.suffix
            new_filename = f"{document_id}{file_extension}"
            destination_path = self.upload_dir / new_filename

            shutil.copy2(file_path, destination_path)

            # Detect document type
            document_type = self.document_processor.detect_document_type(file_path)

            # Process document to extract content
            processing_result = self.document_processor.process_document(destination_path)

            if not processing_result.success:
                return DocumentUploadResult(
                    success=False,
                    document_id=document_id,
                    file_path=str(destination_path),
                    document_type=document_type,
                    metadata={"processing_error": processing_result.error},
                    error=f"Failed to process document: {processing_result.error}"
                )

            # Store metadata
            metadata = {
                "document_id": document_id,
                "original_filename": file_path.name,
                "uploaded_filename": new_filename,
                "file_path": str(destination_path),
                "file_size": destination_path.stat().st_size,
                "document_type": document_type.value,
                "content_length": len(processing_result.content),
                "processing_time": processing_result.processing_time,
                "upload_timestamp": datetime.now(timezone.utc).isoformat(),
                "user_id": user_id,
                "content_preview": processing_result.content[:500] + "..." if len(processing_result.content) > 500 else processing_result.content,
                **processing_result.metadata
            }

            self._document_metadata[document_id] = metadata

            # Store document in memory systems
            memory_result = self.memory_integration.store_document_in_memory(
                processing_result=processing_result,
                user_id=user_id,
                session_id=None  # Will be set when document is used in conversation
            )

            if memory_result.success:
                logger.info(f"Document {document_id} stored in memory systems successfully")
                metadata["memory_stored"] = True
                metadata["vector_chunks"] = memory_result.metadata.get("vector_chunks", 0)
            else:
                logger.warning(f"Failed to store document {document_id} in memory systems: {memory_result.error}")
                metadata["memory_stored"] = False
                metadata["memory_error"] = memory_result.error

            self._document_metadata[document_id] = metadata

            logger.info(f"Document uploaded successfully: {document_id} ({document_type.value})")

            return DocumentUploadResult(
                success=True,
                document_id=document_id,
                file_path=str(destination_path),
                document_type=document_type,
                metadata=metadata
            )

        except Exception as e:
            logger.error(f"Failed to upload document {file_path}: {e}")
            return DocumentUploadResult(
                success=False,
                document_id="",
                file_path=str(file_path),
                document_type=DocumentType.UNKNOWN,
                metadata={},
                error=str(e)
            )

    def get_document_content(self, document_id: str) -> Tuple[Optional[str], str]:
        """
        Get the content of a processed document.

        Args:
            document_id: ID of the document

        Returns:
            Tuple of (content, error_message)
        """
        if document_id not in self._document_metadata:
            return None, f"Document not found: {document_id}"

        try:
            metadata = self._document_metadata[document_id]
            file_path = metadata["file_path"]

            # Re-process the document to get fresh content
            processing_result = self.document_processor.process_document(file_path)

            if processing_result.success:
                return processing_result.content, ""
            else:
                return None, f"Failed to process document: {processing_result.error}"

        except Exception as e:
            return None, f"Error retrieving document content: {e}"

    def analyze_document(
        self,
        document_id: str,
        analysis_type: str,
        parameters: Dict[str, Any] = None,
        llm_type: LLMType = LLMType.AUTO
    ) -> AnalysisResult:
        """
        Analyze a document using the specified analysis type.

        Args:
            document_id: ID of the document to analyze
            analysis_type: Type of analysis ("summary", "question", "key_points", "topics", "sentiment")
            parameters: Additional parameters for the analysis
            llm_type: LLM type to use for analysis

        Returns:
            AnalysisResult with analysis results
        """
        if parameters is None:
            parameters = {}

        # Get document content
        content, error = self.get_document_content(document_id)
        if content is None:
            return AnalysisResult(
                success=False,
                result="",
                analysis_type=analysis_type,
                metadata={"document_id": document_id},
                error=error
            )

            # Perform analysis based on type
        try:
            analysis_result = None
            
            if analysis_type == "summary":
                detail_level = parameters.get("detail_level", "medium")
                max_length = parameters.get("max_length")
                analysis_result = self.document_analyzer.summarize_document(
                    content, max_length, detail_level, llm_type
                )

            elif analysis_type == "question":
                question = parameters.get("question")
                if not question:
                    return AnalysisResult(
                        success=False,
                        result="",
                        analysis_type=analysis_type,
                        metadata={"document_id": document_id},
                        error="Question parameter is required for question analysis"
                    )
                analysis_result = self.document_analyzer.answer_question(content, question, llm_type)

            elif analysis_type == "key_points":
                max_points = parameters.get("max_points", 10)
                analysis_result = self.document_analyzer.extract_key_points(content, max_points, llm_type)

            elif analysis_type == "topics":
                max_topics = parameters.get("max_topics", 5)
                analysis_result = self.document_analyzer.identify_topics(content, max_topics, llm_type)

            elif analysis_type == "sentiment":
                analysis_result = self.document_analyzer.analyze_sentiment(content, llm_type)

            else:
                return AnalysisResult(
                    success=False,
                    result="",
                    analysis_type=analysis_type,
                    metadata={"document_id": document_id},
                    error=f"Unsupported analysis type: {analysis_type}"
                )

            # Store analysis result in memory systems if analysis was successful
            if analysis_result and analysis_result.success:
                try:
                    self.memory_integration._store_analysis_result(
                        document_id=document_id,
                        analysis_result=analysis_result,
                        user_id=None,  # Will be updated when we have user context
                        session_id=None  # Will be updated when we have session context
                    )
                    logger.info(f"Analysis result for document {document_id} stored in memory")
                except Exception as e:
                    logger.warning(f"Failed to store analysis result in memory: {e}")
                    # Don't fail the analysis if memory storage fails
            
            return analysis_result

        except Exception as e:
            logger.error(f"Failed to analyze document {document_id}: {e}")
            return AnalysisResult(
                success=False,
                result="",
                analysis_type=analysis_type,
                metadata={"document_id": document_id},
                error=str(e)
            )

    def get_document_metadata(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata for a document.

        Args:
            document_id: ID of the document

        Returns:
            Document metadata or None if not found
        """
        return self._document_metadata.get(document_id)

    def list_documents(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all documents or filter by user.

        Args:
            user_id: Optional user ID to filter by

        Returns:
            List of document metadata
        """
        documents = []

        for doc_id, metadata in self._document_metadata.items():
            if user_id is None or metadata.get("user_id") == user_id:
                # Create a copy without sensitive content
                doc_info = metadata.copy()
                doc_info.pop("content_preview", None)  # Remove content preview for list view
                documents.append(doc_info)

        return documents

    def delete_document(self, document_id: str) -> Tuple[bool, str]:
        """
        Delete a document and its associated files.

        Args:
            document_id: ID of the document to delete

        Returns:
            Tuple of (success, error_message)
        """
        if document_id not in self._document_metadata:
            return False, f"Document not found: {document_id}"

        try:
            metadata = self._document_metadata[document_id]
            file_path = Path(metadata["file_path"])

            # Delete physical file
            if file_path.exists():
                file_path.unlink()

            # Remove metadata
            del self._document_metadata[document_id]

            logger.info(f"Document deleted: {document_id}")
            return True, ""

        except Exception as e:
            error_msg = f"Failed to delete document {document_id}: {e}"
            logger.error(error_msg)
            return False, error_msg

    def get_supported_analysis_types(self) -> List[str]:
        """
        Get list of supported analysis types.

        Returns:
            List of supported analysis type strings
        """
        return ["summary", "question", "key_points", "topics", "sentiment"]

    def get_supported_file_types(self) -> List[str]:
        """
        Get list of supported file types.

        Returns:
            List of supported file extensions
        """
        return self.document_processor.get_supported_formats()

    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on the document service.

        Returns:
            Health check results
        """
        return {
            "status": "healthy",
            "upload_directory": str(self.upload_dir),
            "upload_directory_exists": self.upload_dir.exists(),
            "upload_directory_writable": self._is_directory_writable(self.upload_dir),
            "total_documents": len(self._document_metadata),
            "supported_formats": self.get_supported_file_types(),
            "supported_analysis_types": self.get_supported_analysis_types(),
            "llm_available": {
                "ollama": self.llm_manager.is_ollama_available(),
                "gemini": self.llm_manager.is_gemini_available()
            },
            "memory_integration": {
                "status": "healthy",
                "statistics": self.memory_integration.get_document_statistics()
            }
        }

    def _is_directory_writable(self, directory: Path) -> bool:
        """
        Check if a directory is writable.

        Args:
            directory: Directory path to check

        Returns:
            True if directory is writable
        """
        try:
            test_file = directory / ".write_test"
            test_file.write_text("test")
            test_file.unlink()
            return True
        except Exception:
            return False
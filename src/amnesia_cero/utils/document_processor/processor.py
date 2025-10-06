"""
Document Processor for extracting and processing content from PDF, TXT, and DOCX files.
Supports text extraction, summarization, and analysis capabilities.
"""

import os
import io
import logging
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import dataclass
from enum import Enum

# Document processing libraries
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    from docx import Document
except ImportError:
    Document = None

try:
    import chardet
except ImportError:
    chardet = None

from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import DocumentProcessingError

logger = get_logger("document_processor")


class DocumentType(Enum):
    """Supported document types."""
    PDF = "pdf"
    TXT = "txt"
    DOCX = "docx"
    UNKNOWN = "unknown"


@dataclass
class ProcessingResult:
    """Result of document processing operation."""
    success: bool
    content: str
    document_type: DocumentType
    metadata: Dict[str, Any]
    error: Optional[str] = None
    processing_time: float = 0.0
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)


class DocumentProcessor:
    """
    Main document processor class for handling various file formats.

    Supports PDF, TXT, and DOCX files with text extraction and basic analysis.
    """

    def __init__(self):
        """Initialize the document processor."""
        self.supported_extensions = {'.pdf', '.txt', '.docx'}
        self.max_file_size = 50 * 1024 * 1024  # 50MB limit
        self._check_dependencies()

    def _check_dependencies(self) -> None:
        """Check if required dependencies are available."""
        missing_deps = []

        if PyPDF2 is None:
            missing_deps.append("PyPDF2 (for PDF processing)")
        if Document is None:
            missing_deps.append("python-docx (for DOCX processing)")
        if chardet is None:
            missing_deps.append("chardet (for text encoding detection)")

        if missing_deps:
            logger.warning(f"Missing optional dependencies: {', '.join(missing_deps)}")
            logger.warning("Install with: pip install PyPDF2 python-docx chardet")

    def detect_document_type(self, file_path: Union[str, Path]) -> DocumentType:
        """
        Detect document type based on file extension.

        Args:
            file_path: Path to the document file

        Returns:
            DocumentType enum value
        """
        file_path = Path(file_path)
        extension = file_path.suffix.lower()

        if extension == '.pdf':
            return DocumentType.PDF
        elif extension == '.txt':
            return DocumentType.TXT
        elif extension == '.docx':
            return DocumentType.DOCX
        else:
            return DocumentType.UNKNOWN

    def validate_file(self, file_path: Union[str, Path]) -> Tuple[bool, str]:
        """
        Validate if file can be processed.

        Args:
            file_path: Path to the file to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        file_path = Path(file_path)

        # Check if file exists
        if not file_path.exists():
            return False, f"File does not exist: {file_path}"

        # Check file size
        file_size = file_path.stat().st_size
        if file_size > self.max_file_size:
            return False, f"File too large: {file_size} bytes (max: {self.max_file_size})"

        # Check extension
        if file_path.suffix.lower() not in self.supported_extensions:
            return False, f"Unsupported file type: {file_path.suffix}"

        return True, ""

    def extract_text_from_pdf(self, file_path: Union[str, Path]) -> str:
        """
        Extract text content from PDF file.

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text content

        Raises:
            DocumentProcessingError: If PDF processing fails
        """
        if PyPDF2 is None:
            raise DocumentProcessingError("PyPDF2 not available. Install with: pip install PyPDF2")

        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)

                # Check if PDF is encrypted
                if pdf_reader.is_encrypted:
                    logger.warning(f"PDF file is encrypted: {file_path}")
                    return ""

                text_content = []
                total_pages = len(pdf_reader.pages)

                for page_num in range(total_pages):
                    try:
                        page = pdf_reader.pages[page_num]
                        text = page.extract_text()
                        if text.strip():  # Only add non-empty pages
                            text_content.append(text)
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                        continue

                return "\n\n".join(text_content)

        except Exception as e:
            error_msg = f"Failed to extract text from PDF {file_path}: {e}"
            logger.error(error_msg)
            raise DocumentProcessingError(error_msg) from e

    def extract_text_from_txt(self, file_path: Union[str, Path]) -> str:
        """
        Extract text content from TXT file with encoding detection.

        Args:
            file_path: Path to TXT file

        Returns:
            Extracted text content

        Raises:
            DocumentProcessingError: If text file processing fails
        """
        try:
            # Detect file encoding
            if chardet:
                with open(file_path, 'rb') as f:
                    raw_data = f.read()
                    encoding_result = chardet.detect(raw_data)
                    encoding = encoding_result.get('encoding', 'utf-8')
            else:
                encoding = 'utf-8'

            # Read file with detected encoding
            with open(file_path, 'r', encoding=encoding) as file:
                return file.read()

        except UnicodeDecodeError as e:
            # Fallback to utf-8 if encoding detection fails
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    return file.read()
            except Exception:
                error_msg = f"Failed to read text file {file_path}: {e}"
                logger.error(error_msg)
                raise DocumentProcessingError(error_msg) from e
        except Exception as e:
            error_msg = f"Failed to extract text from TXT {file_path}: {e}"
            logger.error(error_msg)
            raise DocumentProcessingError(error_msg) from e

    def extract_text_from_docx(self, file_path: Union[str, Path]) -> str:
        """
        Extract text content from DOCX file.

        Args:
            file_path: Path to DOCX file

        Returns:
            Extracted text content

        Raises:
            DocumentProcessingError: If DOCX processing fails
        """
        if Document is None:
            raise DocumentProcessingError("python-docx not available. Install with: pip install python-docx")

        try:
            doc = Document(file_path)
            text_content = []

            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)

            return "\n\n".join(text_content)

        except Exception as e:
            error_msg = f"Failed to extract text from DOCX {file_path}: {e}"
            logger.error(error_msg)
            raise DocumentProcessingError(error_msg) from e

    def extract_text(self, file_path: Union[str, Path]) -> str:
        """
        Extract text content from any supported document type.

        Args:
            file_path: Path to document file

        Returns:
            Extracted text content

        Raises:
            DocumentProcessingError: If extraction fails
        """
        # Validate file first
        is_valid, error_msg = self.validate_file(file_path)
        if not is_valid:
            raise DocumentProcessingError(error_msg)

        document_type = self.detect_document_type(file_path)

        if document_type == DocumentType.PDF:
            return self.extract_text_from_pdf(file_path)
        elif document_type == DocumentType.TXT:
            return self.extract_text_from_txt(file_path)
        elif document_type == DocumentType.DOCX:
            return self.extract_text_from_docx(file_path)
        else:
            raise DocumentProcessingError(f"Unsupported document type: {document_type}")

    def process_document(self, file_path: Union[str, Path]) -> ProcessingResult:
        """
        Process a document and return structured result.

        Args:
            file_path: Path to document file

        Returns:
            ProcessingResult with extracted content and metadata
        """
        import time
        start_time = time.time()

        try:
            # Extract text content
            content = self.extract_text(file_path)
            document_type = self.detect_document_type(file_path)

            # Gather metadata
            file_path = Path(file_path)
            metadata = {
                "file_name": file_path.name,
                "file_size": file_path.stat().st_size,
                "file_path": str(file_path),
                "document_type": document_type.value,
                "content_length": len(content),
                "content_preview": content[:200] + "..." if len(content) > 200 else content,
                "pages": 0,  # Will be updated for PDFs
                "encoding": "utf-8"  # Default, could be enhanced
            }

            # Add PDF-specific metadata
            if document_type == DocumentType.PDF and PyPDF2:
                try:
                    with open(file_path, 'rb') as file:
                        pdf_reader = PyPDF2.PdfReader(file)
                        metadata["pages"] = len(pdf_reader.pages)
                except Exception:
                    pass  # Ignore metadata extraction errors

            processing_time = time.time() - start_time

            return ProcessingResult(
                success=True,
                content=content,
                document_type=document_type,
                metadata=metadata,
                processing_time=processing_time
            )

        except Exception as e:
            processing_time = time.time() - start_time

            return ProcessingResult(
                success=False,
                content="",
                document_type=self.detect_document_type(file_path),
                metadata={"file_path": str(file_path)},
                error=str(e),
                processing_time=processing_time
            )

    def get_supported_formats(self) -> List[str]:
        """
        Get list of supported file formats.

        Returns:
            List of supported file extensions
        """
        return list(self.supported_extensions)

    def is_format_supported(self, file_path: Union[str, Path]) -> bool:
        """
        Check if file format is supported.

        Args:
            file_path: Path to file

        Returns:
            True if format is supported
        """
        return Path(file_path).suffix.lower() in self.supported_extensions
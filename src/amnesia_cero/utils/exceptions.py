"""
Custom exceptions for the Amnesia Cero system.
"""


class AmnesiaZeroException(Exception):
    """Base exception for all Amnesia Cero errors."""
    pass


class ConfigurationError(AmnesiaZeroException):
    """Raised when there's a configuration issue."""
    pass


class MemoryError(AmnesiaZeroException):
    """Raised when there's an issue with memory operations."""
    pass


class VectorMemoryError(MemoryError):
    """Raised when there's an issue with vector memory operations."""
    pass


class StructuredMemoryError(MemoryError):
    """Raised when there's an issue with structured memory operations."""
    pass


class RawMemoryError(MemoryError):
    """Raised when there's an issue with raw memory operations."""
    pass


class LLMError(AmnesiaZeroException):
    """Raised when there's an issue with LLM operations."""
    pass


class OllamaError(LLMError):
    """Raised when there's an issue with Ollama integration."""
    pass


class GeminiError(LLMError):
    """Raised when there's an issue with Gemini API."""
    pass


class ContextInjectionError(AmnesiaZeroException):
    """Raised when there's an issue with context injection."""
    pass


class SessionError(AmnesiaZeroException):
    """Raised when there's an issue with session management."""
    pass


class ValidationError(AmnesiaZeroException):
    """Raised when data validation fails."""
    pass


class ConversationError(AmnesiaZeroException):
    """Raised when there's an issue with conversation processing."""
    pass


class DocumentProcessingError(AmnesiaZeroException):
    """Raised when there's an issue with document processing."""
    pass
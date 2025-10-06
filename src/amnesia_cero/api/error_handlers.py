"""
Comprehensive error handling for the Amnesia Cero API server.
"""

import uuid
import traceback
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from amnesia_cero.api.models import ErrorResponse
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import AmnesiaZeroException

logger = get_logger("error_handlers")


class APIErrorHandler:
    """Centralized error handling for API endpoints."""
    
    @staticmethod
    def create_error_response(
        error_message: str,
        error_code: str = "InternalServerError",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        request_id: Optional[str] = None
    ) -> JSONResponse:
        """
        Create a standardized error response.
        
        Args:
            error_message: Human-readable error message
            error_code: Error code for programmatic handling
            status_code: HTTP status code
            request_id: Optional request identifier
            
        Returns:
            JSONResponse with error details
        """
        if not request_id:
            request_id = str(uuid.uuid4())
        
        error_response = ErrorResponse(
            error=error_message,
            error_code=error_code,
            timestamp=datetime.now(timezone.utc).isoformat(),
            request_id=request_id
        )
        
        return JSONResponse(
            status_code=status_code,
            content=error_response.model_dump()
        )
    
    @staticmethod
    def log_error(
        error: Exception,
        request: Request,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Log error with context information.
        
        Args:
            error: The exception that occurred
            request: FastAPI request object
            additional_context: Additional context to log
            
        Returns:
            Request ID for tracking
        """
        request_id = str(uuid.uuid4())
        
        context = {
            "request_id": request_id,
            "method": request.method,
            "url": str(request.url),
            "client_host": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", "unknown"),
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": traceback.format_exc()
        }
        
        if additional_context:
            context.update(additional_context)
        
        logger.error(f"API Error: {context}")
        
        return request_id


async def amnesia_zero_exception_handler(request: Request, exc: AmnesiaZeroException):
    """Handle custom Amnesia Cero exceptions."""
    request_id = APIErrorHandler.log_error(exc, request)
    
    # Map specific exception types to appropriate HTTP status codes
    status_code_map = {
        "ValidationError": status.HTTP_400_BAD_REQUEST,
        "NotFoundError": status.HTTP_404_NOT_FOUND,
        "AuthenticationError": status.HTTP_401_UNAUTHORIZED,
        "AuthorizationError": status.HTTP_403_FORBIDDEN,
        "RateLimitError": status.HTTP_429_TOO_MANY_REQUESTS,
        "ServiceUnavailableError": status.HTTP_503_SERVICE_UNAVAILABLE,
    }
    
    status_code = status_code_map.get(
        exc.__class__.__name__, 
        status.HTTP_500_INTERNAL_SERVER_ERROR
    )
    
    return APIErrorHandler.create_error_response(
        error_message=str(exc),
        error_code=exc.__class__.__name__,
        status_code=status_code,
        request_id=request_id
    )


async def validation_exception_handler(request: Request, exc: ValidationError):
    """Handle Pydantic validation errors."""
    request_id = APIErrorHandler.log_error(exc, request)
    
    # Format validation errors for better user experience
    error_details = []
    for error in exc.errors():
        field = " -> ".join(str(loc) for loc in error["loc"])
        message = error["msg"]
        error_details.append(f"{field}: {message}")
    
    error_message = "Validation failed: " + "; ".join(error_details)
    
    return APIErrorHandler.create_error_response(
        error_message=error_message,
        error_code="ValidationError",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        request_id=request_id
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    request_id = APIErrorHandler.log_error(exc, request)
    
    # Don't expose internal error details in production
    error_message = "An internal server error occurred"
    
    return APIErrorHandler.create_error_response(
        error_message=error_message,
        error_code="InternalServerError",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        request_id=request_id
    )


async def http_exception_handler(request: Request, exc):
    """Handle FastAPI HTTP exceptions."""
    request_id = APIErrorHandler.log_error(exc, request)
    
    return APIErrorHandler.create_error_response(
        error_message=exc.detail,
        error_code="HTTPException",
        status_code=exc.status_code,
        request_id=request_id
    )


class ErrorRecoveryManager:
    """Manages error recovery strategies for different components."""
    
    def __init__(self):
        self.recovery_strategies = {
            "orchestrator_unavailable": self._handle_orchestrator_unavailable,
            "memory_system_error": self._handle_memory_system_error,
            "llm_error": self._handle_llm_error,
            "network_error": self._handle_network_error,
        }
        self.error_counts = {}
        self.max_retries = 3
    
    async def handle_error(
        self, 
        error_type: str, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Handle error with appropriate recovery strategy.
        
        Args:
            error_type: Type of error for recovery strategy selection
            error: The exception that occurred
            context: Additional context for recovery
            
        Returns:
            Recovery result dictionary
        """
        # Track error frequency
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
        
        # Apply recovery strategy if available
        if error_type in self.recovery_strategies:
            try:
                return await self.recovery_strategies[error_type](error, context)
            except Exception as recovery_error:
                logger.error(f"Recovery strategy failed for {error_type}: {recovery_error}")
        
        # Default recovery response
        return {
            "recovered": False,
            "error_type": error_type,
            "error_message": str(error),
            "retry_suggested": self.error_counts[error_type] < self.max_retries
        }
    
    async def _handle_orchestrator_unavailable(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle orchestrator unavailability."""
        return {
            "recovered": False,
            "error_type": "orchestrator_unavailable",
            "error_message": "System is temporarily unavailable. Please try again later.",
            "retry_suggested": True,
            "estimated_recovery_time": "30 seconds"
        }
    
    async def _handle_memory_system_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle memory system errors."""
        return {
            "recovered": False,
            "error_type": "memory_system_error",
            "error_message": "Memory system error. Some features may be limited.",
            "retry_suggested": True,
            "fallback_available": True
        }
    
    async def _handle_llm_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle LLM errors."""
        return {
            "recovered": False,
            "error_type": "llm_error",
            "error_message": "AI service temporarily unavailable. Please try again.",
            "retry_suggested": True,
            "fallback_available": True
        }
    
    async def _handle_network_error(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle network errors."""
        return {
            "recovered": False,
            "error_type": "network_error",
            "error_message": "Network connectivity issue. Please check your connection.",
            "retry_suggested": True
        }
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics for monitoring."""
        return {
            "error_counts": self.error_counts.copy(),
            "total_errors": sum(self.error_counts.values()),
            "error_types": list(self.error_counts.keys()),
            "max_retries": self.max_retries
        }
    
    def reset_error_counts(self) -> None:
        """Reset error counts (useful for periodic cleanup)."""
        self.error_counts.clear()


# Global error recovery manager instance
error_recovery_manager = ErrorRecoveryManager()
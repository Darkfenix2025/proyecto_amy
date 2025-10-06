"""
API request and response models for the Amnesia Cero FastAPI server.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    """Request model for sending a chat message."""
    
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    session_id: Optional[str] = Field(default=None, description="Session identifier")
    user_id: Optional[str] = Field(default=None, description="User identifier")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")


class ChatMessageResponse(BaseModel):
    """Response model for chat message processing."""
    
    success: bool = Field(..., description="Whether the request was successful")
    assistant_response: str = Field(..., description="AI assistant response")
    session_id: str = Field(..., description="Session identifier")
    conversation_id: Optional[str] = Field(default=None, description="Conversation identifier")
    processing_time: float = Field(..., description="Processing time in seconds")
    timestamp: str = Field(..., description="Response timestamp")
    context_used: Optional[List[str]] = Field(default=None, description="Context sources used")
    llm_used: Optional[str] = Field(default=None, description="LLM that generated the response")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class SessionCreateRequest(BaseModel):
    """Request model for creating a new session."""
    
    user_id: Optional[str] = Field(default=None, description="User identifier")
    initial_context: Optional[Dict[str, Any]] = Field(default=None, description="Initial session context")


class SessionCreateResponse(BaseModel):
    """Response model for session creation."""
    
    success: bool = Field(..., description="Whether the session was created successfully")
    session_id: str = Field(..., description="New session identifier")
    timestamp: str = Field(..., description="Session creation timestamp")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class SessionInfoResponse(BaseModel):
    """Response model for session information."""
    
    session_id: str = Field(..., description="Session identifier")
    active: bool = Field(..., description="Whether the session is active")
    conversation_count: int = Field(..., description="Number of conversations in session")
    last_activity: Optional[str] = Field(default=None, description="Last activity timestamp")
    summary: Optional[Dict[str, Any]] = Field(default=None, description="Session summary")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class ConversationHistoryResponse(BaseModel):
    """Response model for conversation history."""
    
    session_id: str = Field(..., description="Session identifier")
    conversations: List[Dict[str, Any]] = Field(..., description="List of conversations")
    total_count: int = Field(..., description="Total number of conversations")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Number of items per page")
    has_more: bool = Field(..., description="Whether there are more conversations")


class UserProfileResponse(BaseModel):
    """Response model for user profile information."""
    
    user_id: str = Field(..., description="User identifier")
    exists: bool = Field(..., description="Whether the user profile exists")
    profile: Optional[Dict[str, Any]] = Field(default=None, description="User profile data")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class UserProfileUpdateRequest(BaseModel):
    """Request model for updating user profile."""
    
    name: Optional[str] = Field(default=None, max_length=100, description="User name")
    preferences: Optional[Dict[str, Any]] = Field(default=None, description="User preferences")
    communication_style: Optional[str] = Field(default=None, description="Communication style")
    topics_of_interest: Optional[List[str]] = Field(default=None, description="Topics of interest")


class UserProfileUpdateResponse(BaseModel):
    """Response model for user profile updates."""
    
    success: bool = Field(..., description="Whether the update was successful")
    user_id: str = Field(..., description="User identifier")
    updates_applied: List[str] = Field(..., description="List of fields that were updated")
    timestamp: str = Field(..., description="Update timestamp")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class HealthCheckResponse(BaseModel):
    """Response model for system health check."""
    
    status: str = Field(..., description="Overall system status")
    timestamp: str = Field(..., description="Health check timestamp")
    components: Dict[str, Dict[str, Any]] = Field(..., description="Component health status")
    uptime_seconds: Optional[float] = Field(default=None, description="System uptime in seconds")


class SystemStatsResponse(BaseModel):
    """Response model for system statistics."""
    
    uptime_seconds: float = Field(..., description="System uptime in seconds")
    conversations_processed: int = Field(..., description="Total conversations processed")
    average_response_time: float = Field(..., description="Average response time in seconds")
    errors_count: int = Field(..., description="Total number of errors")
    background_tasks_completed: int = Field(..., description="Background tasks completed")
    memory_stats: Dict[str, Any] = Field(..., description="Memory system statistics")
    llm_stats: Dict[str, Any] = Field(..., description="LLM system statistics")
    active_background_tasks: int = Field(..., description="Number of active background tasks")


class ErrorResponse(BaseModel):
    """Standard error response model."""

    success: bool = Field(default=False, description="Always false for error responses")
    error: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(default=None, description="Error code")
    timestamp: str = Field(..., description="Error timestamp")
    request_id: Optional[str] = Field(default=None, description="Request identifier for tracking")


# Document processing models
class DocumentUploadRequest(BaseModel):
    """Request model for document upload."""
    pass  # File upload will be handled via form data


class DocumentUploadResponse(BaseModel):
    """Response model for document upload."""
    success: bool = Field(..., description="Whether the upload was successful")
    document_id: str = Field(..., description="Unique document identifier")
    document_type: str = Field(..., description="Type of the uploaded document")
    file_size: int = Field(..., description="Size of the uploaded file in bytes")
    content_length: int = Field(..., description="Length of extracted content")
    processing_time: float = Field(..., description="Processing time in seconds")
    timestamp: str = Field(..., description="Upload timestamp")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class DocumentAnalysisRequest(BaseModel):
    """Request model for document analysis."""
    analysis_type: str = Field(..., description="Type of analysis to perform")
    parameters: Optional[Dict[str, Any]] = Field(default=None, description="Analysis parameters")
    llm_type: Optional[str] = Field(default="auto", description="LLM type to use (auto, ollama, gemini)")


class DocumentAnalysisResponse(BaseModel):
    """Response model for document analysis."""
    success: bool = Field(..., description="Whether the analysis was successful")
    document_id: str = Field(..., description="Document identifier")
    analysis_type: str = Field(..., description="Type of analysis performed")
    result: str = Field(..., description="Analysis result")
    processing_time: float = Field(..., description="Processing time in seconds")
    llm_used: Optional[str] = Field(default=None, description="LLM model used")
    timestamp: str = Field(..., description="Analysis timestamp")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class DocumentInfoResponse(BaseModel):
    """Response model for document information."""
    document_id: str = Field(..., description="Document identifier")
    original_filename: str = Field(..., description="Original filename")
    document_type: str = Field(..., description="Document type")
    file_size: int = Field(..., description="File size in bytes")
    content_length: int = Field(..., description="Content length")
    upload_timestamp: str = Field(..., description="Upload timestamp")
    user_id: Optional[str] = Field(default=None, description="User who uploaded the document")


class DocumentListResponse(BaseModel):
    """Response model for document listing."""
    documents: List[DocumentInfoResponse] = Field(..., description="List of documents")
    total_count: int = Field(..., description="Total number of documents")
    user_id: Optional[str] = Field(default=None, description="User ID filter if applied")


class DocumentDeleteResponse(BaseModel):
    """Response model for document deletion."""
    success: bool = Field(..., description="Whether the deletion was successful")
    document_id: str = Field(..., description="Document identifier that was deleted")
    timestamp: str = Field(..., description="Deletion timestamp")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class DocumentServiceHealthResponse(BaseModel):
    """Response model for document service health check."""
    status: str = Field(..., description="Service status")
    upload_directory: str = Field(..., description="Upload directory path")
    upload_directory_exists: bool = Field(..., description="Whether upload directory exists")
    upload_directory_writable: bool = Field(..., description="Whether upload directory is writable")
    total_documents: int = Field(..., description="Total number of uploaded documents")
    supported_formats: List[str] = Field(..., description="Supported file formats")
    supported_analysis_types: List[str] = Field(..., description="Supported analysis types")
    llm_available: Dict[str, bool] = Field(..., description="Available LLM services")
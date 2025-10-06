"""
FastAPI server for the Amnesia Cero conversational AI system.
Provides REST API endpoints for chat, session management, and user profiles.
"""

import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from fastapi import FastAPI, HTTPException, Request, Response, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
import uvicorn

from amnesia_cero.api.models import (
    ChatMessageRequest,
    ChatMessageResponse,
    SessionCreateRequest,
    SessionCreateResponse,
    SessionInfoResponse,
    ConversationHistoryResponse,
    UserProfileResponse,
    UserProfileUpdateRequest,
    UserProfileUpdateResponse,
    HealthCheckResponse,
    SystemStatsResponse,
    ErrorResponse,
    DocumentUploadResponse,
    DocumentAnalysisRequest,
    DocumentAnalysisResponse,
    DocumentInfoResponse,
    DocumentListResponse,
    DocumentDeleteResponse,
    DocumentServiceHealthResponse,
)
from amnesia_cero.orchestrator.orchestrator import Orchestrator
from amnesia_cero.services.document_service import DocumentService
from amnesia_cero.llm.llm_manager import LLMType
from amnesia_cero.config.settings import get_settings
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import AmnesiaZeroException
from amnesia_cero.api.error_handlers import (
    amnesia_zero_exception_handler,
    validation_exception_handler,
    general_exception_handler,
    http_exception_handler,
    error_recovery_manager
)
from amnesia_cero.api.health_monitor import health_monitor

logger = get_logger("api_server")

# Global service instances
orchestrator: Optional[Orchestrator] = None
document_service: Optional[DocumentService] = None


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        Configured FastAPI application
    """
    settings = get_settings()
    
    app = FastAPI(
        title="Amnesia Cero API",
        description="API for the Amnesia Cero conversational AI system with persistent memory",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Mount static files
    static_path = Path("static")
    if static_path.exists():
        app.mount("/static", StaticFiles(directory="static", html=True), name="static")
    
    # Add request monitoring middleware
    @app.middleware("http")
    async def monitor_requests(request: Request, call_next):
        """Monitor request metrics for health monitoring."""
        start_time = time.time()
        
        try:
            response = await call_next(request)
            
            # Record request based on status code
            processing_time = time.time() - start_time
            is_error = response.status_code >= 400
            health_monitor.record_request(processing_time, is_error=is_error)
            
            # Add alert for high error rate
            if is_error:
                error_rate = health_monitor.calculate_error_rate()
                if error_rate > 0.3:  # 30% threshold - less sensitive
                    health_monitor.add_alert(
                        "high_error_rate", 
                        f"Error rate is {error_rate:.2%}", 
                        "info"
                    )
            
            return response
            
        except Exception as e:
            # Record failed request
            processing_time = time.time() - start_time
            health_monitor.record_request(processing_time, is_error=True)
            
            # Add alert for high error rate
            error_rate = health_monitor.calculate_error_rate()
            if error_rate > 0.3:  # 30% threshold - less sensitive
                health_monitor.add_alert(
                    "high_error_rate", 
                    f"Error rate is {error_rate:.2%}", 
                    "warning"
                )
            
            raise
    
    # Add exception handlers
    app.add_exception_handler(AmnesiaZeroException, amnesia_zero_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
    
    return app


app = create_app()

# Add static files support for web frontend
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

# Mount static files
static_dir = Path(__file__).parent.parent.parent.parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    


# Exception handlers are now registered in create_app()


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    global orchestrator, document_service
    try:
        logger.info("Starting Amnesia Cero API server...")

        # Initialize orchestrator
        orchestrator = Orchestrator()
        await orchestrator.start()

        # Initialize document service
        document_service = DocumentService()

        logger.info("API server started successfully")
    except Exception as e:
        logger.error(f"Failed to start services: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    global orchestrator, document_service
    logger.info("Shutting down API server...")

    if orchestrator:
        await orchestrator.shutdown()

    # Document service cleanup is handled automatically
    logger.info("API server shutdown complete")


# Web interface endpoint
@app.get("/web")
async def web_interface():
    """Redirect to web interface."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/index.html")

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with basic system information."""
    return {
        "name": "Amnesia Cero API",
        "version": "1.0.0",
        "description": "Sistema conversacional con memoria persistente",
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "health": "/system/health",
            "chat": "/chat/message",
            "sessions": "/chat/session/new",
            "documents": {
                "upload": "/documents/upload",
                "analyze": "/documents/analyze",
                "list": "/documents/list",
                "info": "/documents/info/{document_id}",
                "delete": "/documents/delete/{document_id}"
            }
        }
    }

# Chat endpoints
@app.post("/chat/message", response_model=ChatMessageResponse)
async def send_message(request: ChatMessageRequest) -> ChatMessageResponse:
    """
    Send a message to the AI assistant and get a response.
    
    Args:
        request: Chat message request
        
    Returns:
        Chat message response
        
    Raises:
        HTTPException: If message processing fails
    """
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Orchestrator not initialized"
        )
    
    try:
        logger.info(f"Processing chat message for session {request.session_id}")
        
        # Process message through orchestrator
        result = await orchestrator.process_message(
            user_message=request.message,
            session_id=request.session_id,
            user_id=request.user_id,
            **request.context or {}
        )
        
        return ChatMessageResponse(
            success=result["success"],
            assistant_response=result.get("assistant_response", ""),
            session_id=result.get("session_id", ""),
            conversation_id=result.get("conversation_id"),
            processing_time=result.get("processing_time", 0.0),
            timestamp=result.get("timestamp", datetime.now(timezone.utc).isoformat()),
            context_used=result.get("context_used"),
            llm_used=result.get("llm_used"),
            error=result.get("error")
        )
        
    except Exception as e:
        logger.error(f"Failed to process chat message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process message: {str(e)}"
        )


@app.get("/chat/history", response_model=ConversationHistoryResponse)
async def get_conversation_history(
    session_id: str,
    page: int = 1,
    page_size: int = 20
) -> ConversationHistoryResponse:
    """
    Get conversation history for a session.
    
    Args:
        session_id: Session identifier
        page: Page number (1-based)
        page_size: Number of conversations per page
        
    Returns:
        Conversation history response
        
    Raises:
        HTTPException: If history retrieval fails
    """
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Orchestrator not initialized"
        )
    
    try:
        # Get conversations from raw memory
        all_conversations = orchestrator.raw_memory.get_conversation_logs(session_id)
        
        # Apply pagination
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        conversations = all_conversations[start_idx:end_idx]
        
        # Get total count
        total_count = len(all_conversations)
        
        return ConversationHistoryResponse(
            session_id=session_id,
            conversations=conversations or [],
            total_count=total_count,
            page=page,
            page_size=page_size,
            has_more=total_count > page * page_size
        )
        
    except Exception as e:
        logger.error(f"Failed to get conversation history for {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get conversation history: {str(e)}"
        )


# Session endpoints
@app.post("/sessions", response_model=SessionCreateResponse)
@app.post("/chat/session/new", response_model=SessionCreateResponse)
async def create_new_session(request: SessionCreateRequest) -> SessionCreateResponse:
    """
    Create a new conversation session.
    
    Args:
        request: Session creation request
        
    Returns:
        Session creation response
        
    Raises:
        HTTPException: If session creation fails
    """
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Orchestrator not initialized"
        )
    
    try:
        # Generate new session ID
        session_id = str(uuid.uuid4())
        
        # Initialize session in structured memory
        session_data = {
            "session_id": session_id,
            "user_id": request.user_id,
            "start_time": datetime.now(timezone.utc).isoformat(),
            "initial_context": request.initial_context or {},
            "active": True
        }
        
        orchestrator.structured_memory.create_session(session_id)
        
        logger.info(f"Created new session {session_id} for user {request.user_id}")
        
        return SessionCreateResponse(
            success=True,
            session_id=session_id,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to create new session: {e}")
        return SessionCreateResponse(
            success=False,
            session_id="",
            timestamp=datetime.now(timezone.utc).isoformat(),
            error=str(e)
        )


@app.get("/chat/session/{session_id}", response_model=SessionInfoResponse)
async def get_session_info(session_id: str) -> SessionInfoResponse:
    """
    Get information about a conversation session.
    
    Args:
        session_id: Session identifier
        
    Returns:
        Session information response
        
    Raises:
        HTTPException: If session info retrieval fails
    """
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Orchestrator not initialized"
        )
    
    try:
        session_info = await orchestrator.get_session_info(session_id)
        
        return SessionInfoResponse(
            session_id=session_id,
            active=session_info.get("active", False),
            conversation_count=session_info.get("conversation_count", 0),
            last_activity=session_info.get("last_activity"),
            summary=session_info.get("summary"),
            error=session_info.get("error")
        )
        
    except Exception as e:
        logger.error(f"Failed to get session info for {session_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get session info: {str(e)}"
        )


# User profile endpoints
@app.get("/user/profile/{user_id}", response_model=UserProfileResponse)
async def get_user_profile(user_id: str) -> UserProfileResponse:
    """
    Get user profile information.
    
    Args:
        user_id: User identifier
        
    Returns:
        User profile response
        
    Raises:
        HTTPException: If profile retrieval fails
    """
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Orchestrator not initialized"
        )
    
    try:
        profile_info = await orchestrator.get_user_profile(user_id)
        
        return UserProfileResponse(
            user_id=user_id,
            exists=profile_info.get("exists", False),
            profile=profile_info.get("profile"),
            error=profile_info.get("error")
        )
        
    except Exception as e:
        logger.error(f"Failed to get user profile for {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get user profile: {str(e)}"
        )


@app.put("/user/profile/{user_id}", response_model=UserProfileUpdateResponse)
async def update_user_profile(
    user_id: str, 
    request: UserProfileUpdateRequest
) -> UserProfileUpdateResponse:
    """
    Update user profile information.
    
    Args:
        user_id: User identifier
        request: Profile update request
        
    Returns:
        Profile update response
        
    Raises:
        HTTPException: If profile update fails
    """
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Orchestrator not initialized"
        )
    
    try:
        # Convert request to dictionary, excluding None values
        profile_updates = {
            k: v for k, v in request.model_dump().items() 
            if v is not None
        }
        
        if not profile_updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid profile updates provided"
            )
        
        update_result = await orchestrator.update_user_profile(user_id, profile_updates)
        
        return UserProfileUpdateResponse(
            success=update_result.get("success", False),
            user_id=user_id,
            updates_applied=update_result.get("updates_applied", []),
            timestamp=update_result.get("timestamp", datetime.now(timezone.utc).isoformat()),
            error=update_result.get("error")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user profile for {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update user profile: {str(e)}"
        )


# Document endpoints
@app.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    user_id: Optional[str] = Form(None)
) -> DocumentUploadResponse:
    """
    Upload and process a document file.

    Args:
        file: Document file to upload
        user_id: Optional user ID

    Returns:
        Document upload response

    Raises:
        HTTPException: If upload or processing fails
    """
    if not document_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document service not initialized"
        )

    try:
        # Validate file type
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )

        # Check supported file types
        supported_extensions = {'.pdf', '.txt', '.docx'}
        file_extension = Path(file.filename).suffix.lower()

        if file_extension not in supported_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type: {file_extension}. Supported: {', '.join(supported_extensions)}"
            )

        # Save uploaded file temporarily
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name

        try:
            # Process document through document service
            result = document_service.upload_document(temp_file_path, user_id)

            if result.success:
                return DocumentUploadResponse(
                    success=True,
                    document_id=result.document_id,
                    document_type=result.document_type.value,
                    file_size=result.metadata.get("file_size", 0),
                    content_length=result.metadata.get("content_length", 0),
                    processing_time=result.metadata.get("processing_time", 0.0),
                    timestamp=result.timestamp.isoformat()
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=result.error or "Failed to process document"
                )

        finally:
            # Clean up temporary file
            Path(temp_file_path).unlink(missing_ok=True)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload document: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload document: {str(e)}"
        )


@app.post("/documents/analyze/{document_id}", response_model=DocumentAnalysisResponse)
async def analyze_document(
    document_id: str,
    request: DocumentAnalysisRequest
) -> DocumentAnalysisResponse:
    """
    Analyze a document using AI models.

    Args:
        document_id: ID of the document to analyze
        request: Analysis request parameters

    Returns:
        Document analysis response

    Raises:
        HTTPException: If analysis fails
    """
    if not document_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document service not initialized"
        )

    try:
        # Validate analysis type
        supported_types = document_service.get_supported_analysis_types()
        if request.analysis_type not in supported_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported analysis type: {request.analysis_type}. Supported: {', '.join(supported_types)}"
            )

        # Map string LLM type to enum
        llm_type_map = {
            "auto": LLMType.AUTO,
            "ollama": LLMType.OLLAMA,
            "gemini": LLMType.GEMINI
        }
        llm_type = llm_type_map.get(request.llm_type or "auto", LLMType.AUTO)

        # Perform analysis
        analysis_result = document_service.analyze_document(
            document_id=document_id,
            analysis_type=request.analysis_type,
            parameters=request.parameters or {},
            llm_type=llm_type
        )

        if analysis_result.success:
            return DocumentAnalysisResponse(
                success=True,
                document_id=document_id,
                analysis_type=analysis_result.analysis_type,
                result=analysis_result.result,
                processing_time=analysis_result.processing_time,
                llm_used=analysis_result.llm_used,
                timestamp=analysis_result.timestamp.isoformat()
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=analysis_result.error or "Failed to analyze document"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to analyze document {document_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze document: {str(e)}"
        )


@app.get("/documents/list", response_model=DocumentListResponse)
async def list_documents(user_id: Optional[str] = None) -> DocumentListResponse:
    """
    List uploaded documents.

    Args:
        user_id: Optional user ID to filter documents

    Returns:
        Document list response

    Raises:
        HTTPException: If listing fails
    """
    if not document_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document service not initialized"
        )

    try:
        documents = document_service.list_documents(user_id)

        # Convert to response format
        document_infos = []
        for doc in documents:
            document_infos.append(DocumentInfoResponse(
                document_id=doc["document_id"],
                original_filename=doc["original_filename"],
                document_type=doc["document_type"],
                file_size=doc["file_size"],
                content_length=doc["content_length"],
                upload_timestamp=doc["upload_timestamp"],
                user_id=doc.get("user_id")
            ))

        return DocumentListResponse(
            documents=document_infos,
            total_count=len(document_infos),
            user_id=user_id
        )

    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list documents: {str(e)}"
        )


@app.get("/documents/info/{document_id}", response_model=DocumentInfoResponse)
async def get_document_info(document_id: str) -> DocumentInfoResponse:
    """
    Get information about a specific document.

    Args:
        document_id: ID of the document

    Returns:
        Document information response

    Raises:
        HTTPException: If document not found or retrieval fails
    """
    if not document_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document service not initialized"
        )

    try:
        metadata = document_service.get_document_metadata(document_id)

        if not metadata:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document not found: {document_id}"
            )

        return DocumentInfoResponse(
            document_id=metadata["document_id"],
            original_filename=metadata["original_filename"],
            document_type=metadata["document_type"],
            file_size=metadata["file_size"],
            content_length=metadata["content_length"],
            upload_timestamp=metadata["upload_timestamp"],
            user_id=metadata.get("user_id")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get document info for {document_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get document info: {str(e)}"
        )


@app.delete("/documents/delete/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(document_id: str) -> DocumentDeleteResponse:
    """
    Delete a document and its associated files.

    Args:
        document_id: ID of the document to delete

    Returns:
        Document deletion response

    Raises:
        HTTPException: If deletion fails
    """
    if not document_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document service not initialized"
        )

    try:
        success, error = document_service.delete_document(document_id)

        if success:
            return DocumentDeleteResponse(
                success=True,
                document_id=document_id,
                timestamp=datetime.now(timezone.utc).isoformat()
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND if "not found" in error else status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=error
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document {document_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {str(e)}"
        )


@app.get("/documents/health", response_model=DocumentServiceHealthResponse)
async def get_document_service_health() -> DocumentServiceHealthResponse:
    """
    Get health status of the document service.

    Returns:
        Document service health response
    """
    if not document_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document service not initialized"
        )

    try:
        health = document_service.health_check()

        return DocumentServiceHealthResponse(
            status=health["status"],
            upload_directory=health["upload_directory"],
            upload_directory_exists=health["upload_directory_exists"],
            upload_directory_writable=health["upload_directory_writable"],
            total_documents=health["total_documents"],
            supported_formats=health["supported_formats"],
            supported_analysis_types=health["supported_analysis_types"],
            llm_available=health["llm_available"]
        )

    except Exception as e:
        logger.error(f"Failed to get document service health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get document service health: {str(e)}"
        )


# System endpoints
@app.get("/health", response_model=HealthCheckResponse)
@app.get("/system/health", response_model=HealthCheckResponse)
async def health_check() -> HealthCheckResponse:
    """
    Perform comprehensive system health check.
    
    Returns:
        Health check response
    """
    try:
        health_result = await health_monitor.perform_comprehensive_health_check(orchestrator)
        
        return HealthCheckResponse(
            status=health_result.get("status", "unknown"),
            timestamp=health_result.get("timestamp", datetime.now(timezone.utc).isoformat()),
            components=health_result.get("components", {}),
            uptime_seconds=health_result.get("uptime_seconds")
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        health_monitor.add_alert("health_check_failed", str(e), "error")
        return HealthCheckResponse(
            status="unhealthy",
            timestamp=datetime.now(timezone.utc).isoformat(),
            components={"error": {"status": "failed", "error": str(e)}}
        )


@app.get("/system/stats", response_model=SystemStatsResponse)
async def get_system_stats() -> SystemStatsResponse:
    """
    Get system performance statistics.
    
    Returns:
        System statistics response
        
    Raises:
        HTTPException: If stats retrieval fails
    """
    if not orchestrator:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Orchestrator not initialized"
        )
    
    try:
        stats = orchestrator.get_system_stats()
        
        return SystemStatsResponse(
            uptime_seconds=stats.get("uptime_seconds", 0.0),
            conversations_processed=stats.get("conversations_processed", 0),
            average_response_time=stats.get("average_response_time", 0.0),
            errors_count=stats.get("errors_count", 0),
            background_tasks_completed=stats.get("background_tasks_completed", 0),
            memory_stats=stats.get("memory_stats", {}),
            llm_stats=stats.get("llm_stats", {}),
            active_background_tasks=stats.get("active_background_tasks", 0)
        )
        
    except Exception as e:
        logger.error(f"Failed to get system stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system stats: {str(e)}"
        )


@app.get("/system/health/detailed")
async def get_detailed_health() -> Dict[str, Any]:
    """
    Get detailed health information including system metrics and alerts.
    
    Returns:
        Detailed health information
    """
    try:
        health_result = await health_monitor.perform_comprehensive_health_check(orchestrator)
        
        # Add additional monitoring data (avoid circular references)
        health_result.update({
            "error_statistics": error_recovery_manager.get_error_statistics(),
            "health_history_count": len(health_monitor.get_health_history()),
            "recent_alerts": health_monitor.get_recent_alerts(20)
        })
        
        return health_result
        
    except Exception as e:
        logger.error(f"Detailed health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get detailed health info: {str(e)}"
        )


@app.get("/system/metrics")
async def get_system_metrics() -> Dict[str, Any]:
    """
    Get detailed system metrics.
    
    Returns:
        System metrics
    """
    try:
        return await health_monitor.get_system_metrics()
        
    except Exception as e:
        logger.error(f"Failed to get system metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system metrics: {str(e)}"
        )


@app.get("/system/alerts")
async def get_system_alerts(limit: int = 50) -> Dict[str, Any]:
    """
    Get system alerts.
    
    Args:
        limit: Maximum number of alerts to return
        
    Returns:
        System alerts
    """
    try:
        return {
            "alerts": health_monitor.get_recent_alerts(limit),
            "total_alerts": len(health_monitor.alerts),
            "error_statistics": error_recovery_manager.get_error_statistics()
        }
        
    except Exception as e:
        logger.error(f"Failed to get system alerts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get system alerts: {str(e)}"
        )


@app.post("/system/alerts/clear")
async def clear_system_alerts() -> Dict[str, Any]:
    """
    Clear system alerts.
    
    Returns:
        Clear operation result
    """
    try:
        alerts_count = len(health_monitor.alerts)
        health_monitor.clear_alerts()
        error_recovery_manager.reset_error_counts()
        
        return {
            "success": True,
            "cleared_alerts": alerts_count,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to clear system alerts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear system alerts: {str(e)}"
        )


def start_server(settings):
    """
    Start the FastAPI server with the given settings.
    
    Args:
        settings: Settings object with configuration
    """
    logger.info(f"Starting API server on {settings.api_host}:{settings.api_port}")
    uvicorn.run(
        "amnesia_cero.api.server:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload,
        log_level="info"
    )


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """
    Run the FastAPI server.
    
    Args:
        host: Host to bind to
        port: Port to bind to
        reload: Enable auto-reload for development
    """
    uvicorn.run(
        "amnesia_cero.api.server:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )


if __name__ == "__main__":
    run_server(reload=True)
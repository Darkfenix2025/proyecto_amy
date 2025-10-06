"""
Integration tests for API error handling and health monitoring.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from amnesia_cero.api.server import app
from amnesia_cero.api.error_handlers import error_recovery_manager
from amnesia_cero.api.health_monitor import health_monitor
from amnesia_cero.utils.exceptions import AmnesiaZeroException


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_monitoring():
    """Reset monitoring state before each test."""
    health_monitor.reset_metrics()
    health_monitor.clear_alerts()
    error_recovery_manager.reset_error_counts()


class TestErrorHandling:
    """Test comprehensive error handling."""
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_amnesia_zero_exception_handling(self, mock_orch, client):
        """Test handling of custom Amnesia Cero exceptions."""
        # Setup mock to raise custom exception
        mock_orch.process_message = AsyncMock(
            side_effect=AmnesiaZeroException("Custom error occurred")
        )
        
        # Make request
        response = client.post(
            "/chat/message",
            json={"message": "Hello"}
        )
        
        # Verify error response
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert "Custom error occurred" in data["error"]
        assert data["error_code"] == "AmnesiaZeroException"
        assert "request_id" in data
        assert "timestamp" in data
    
    def test_validation_error_handling(self, client):
        """Test handling of validation errors."""
        # Send invalid request (missing required field)
        response = client.post(
            "/chat/message",
            json={}  # Missing required 'message' field
        )
        
        # Verify validation error response
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data  # FastAPI validation errors use 'detail'
    
    def test_http_exception_handling(self, client):
        """Test handling of HTTP exceptions."""
        # Request non-existent endpoint
        response = client.get("/nonexistent/endpoint")
        
        # Verify HTTP error response
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data  # FastAPI HTTP errors use 'detail'
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_general_exception_handling(self, mock_orch, client):
        """Test handling of general exceptions."""
        # Setup mock to raise unexpected exception
        mock_orch.process_message = AsyncMock(
            side_effect=RuntimeError("Unexpected error")
        )
        
        # Make request
        response = client.post(
            "/chat/message",
            json={"message": "Hello"}
        )
        
        # Verify general error response
        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert "Unexpected error" in data["error"]
        assert data["error_code"] == "InternalServerError"
        assert "request_id" in data
    
    async def test_error_recovery_manager(self):
        """Test error recovery manager functionality."""
        # Test error handling
        recovery_result = await error_recovery_manager.handle_error(
            "orchestrator_unavailable",
            Exception("Orchestrator down"),
            {"context": "test"}
        )
        
        # Verify recovery response
        assert recovery_result["recovered"] is False
        assert recovery_result["error_type"] == "orchestrator_unavailable"
        assert recovery_result["retry_suggested"] is True
        
        # Test error statistics
        stats = error_recovery_manager.get_error_statistics()
        assert stats["total_errors"] == 1
        assert "orchestrator_unavailable" in stats["error_types"]


class TestHealthMonitoring:
    """Test health monitoring functionality."""
    
    def test_health_check_no_orchestrator(self, client):
        """Test health check when orchestrator is not available."""
        response = client.get("/system/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert "orchestrator" in data["components"]
        assert data["components"]["orchestrator"]["status"] == "not_initialized"
        assert "uptime_seconds" in data
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_health_check_with_orchestrator(self, mock_orch, client):
        """Test health check with orchestrator available."""
        # Setup mock orchestrator health check
        mock_orch.health_check = AsyncMock(return_value={
            "status": "healthy",
            "timestamp": "2024-01-01T12:00:00Z",
            "components": {
                "vector_memory": {"status": "healthy"},
                "structured_memory": {"status": "healthy"},
                "llm_manager": {"status": "healthy"}
            }
        })
        
        response = client.get("/system/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "orchestrator" in data["components"]
        assert "api_server" in data["components"]
        assert "system_resources" in data["components"]
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_health_check_degraded_system(self, mock_orch, client):
        """Test health check with degraded system."""
        # Setup mock orchestrator with degraded status
        mock_orch.health_check = AsyncMock(return_value={
            "status": "degraded",
            "timestamp": "2024-01-01T12:00:00Z",
            "components": {
                "vector_memory": {"status": "healthy"},
                "structured_memory": {"status": "unhealthy", "error": "Connection failed"},
                "llm_manager": {"status": "healthy"}
            }
        })
        
        response = client.get("/system/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"
        assert data["components"]["orchestrator"]["status"] == "degraded"
    
    def test_detailed_health_endpoint(self, client):
        """Test detailed health endpoint."""
        response = client.get("/system/health/detailed")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "components" in data
        assert "system_metrics" in data
        assert "performance_metrics" in data
        assert "error_statistics" in data
        assert "health_history_count" in data  # Changed to avoid circular reference
        assert "recent_alerts" in data
    
    def test_system_metrics_endpoint(self, client):
        """Test system metrics endpoint."""
        response = client.get("/system/metrics")
        
        assert response.status_code == 200
        data = response.json()
        assert "cpu" in data
        assert "memory" in data
        assert "disk" in data
        assert "network" in data
        assert "process" in data
    
    def test_system_alerts_endpoint(self, client):
        """Test system alerts endpoint."""
        # Add some test alerts
        health_monitor.add_alert("test_alert", "Test message", "warning")
        health_monitor.add_alert("another_alert", "Another message", "error")
        
        response = client.get("/system/alerts")
        
        assert response.status_code == 200
        data = response.json()
        assert "alerts" in data
        assert "total_alerts" in data
        assert "error_statistics" in data
        assert len(data["alerts"]) == 2
    
    def test_clear_alerts_endpoint(self, client):
        """Test clear alerts endpoint."""
        # Add some test alerts
        health_monitor.add_alert("test_alert", "Test message", "warning")
        health_monitor.add_alert("another_alert", "Another message", "error")
        
        # Clear alerts
        response = client.post("/system/alerts/clear")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["cleared_alerts"] == 2
        
        # Verify alerts are cleared
        response = client.get("/system/alerts")
        data = response.json()
        assert len(data["alerts"]) == 0
    
    def test_request_monitoring_middleware(self, client):
        """Test request monitoring middleware."""
        # Make several requests to generate metrics
        for i in range(5):
            client.get("/system/health")
        
        # Check that metrics were recorded
        metrics = health_monitor.get_performance_metrics()
        assert metrics["request_count"] >= 5
        assert metrics["average_response_time"] > 0
        assert metrics["error_count"] == 0
    
    def test_error_rate_monitoring(self, client):
        """Test error rate monitoring and alerting."""
        # Make requests that will fail
        for i in range(3):
            client.post("/chat/message", json={})  # Invalid request
        
        # Check that errors were recorded
        metrics = health_monitor.get_performance_metrics()
        assert metrics["error_count"] >= 3
        
        # Check error rate calculation
        error_rate = health_monitor.calculate_error_rate()
        assert error_rate > 0
    
    def test_health_monitor_alerts(self):
        """Test health monitor alert system."""
        # Add alerts of different severities
        health_monitor.add_alert("cpu_high", "CPU usage is high", "warning")
        health_monitor.add_alert("memory_critical", "Memory usage critical", "error")
        health_monitor.add_alert("disk_full", "Disk space low", "critical")
        
        # Get recent alerts
        alerts = health_monitor.get_recent_alerts(10)
        assert len(alerts) == 3
        
        # Check alert structure
        alert = alerts[0]
        assert "type" in alert
        assert "message" in alert
        assert "severity" in alert
        assert "timestamp" in alert
        
        # Test alert limit
        for i in range(150):  # Add more than max_alerts
            health_monitor.add_alert(f"test_{i}", f"Test message {i}", "info")
        
        # Should only keep max_alerts
        all_alerts = health_monitor.alerts
        assert len(all_alerts) == health_monitor.max_alerts


class TestErrorRecovery:
    """Test error recovery scenarios."""
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_orchestrator_recovery_scenario(self, mock_orch, client):
        """Test recovery when orchestrator becomes unavailable."""
        # First request succeeds
        mock_orch.process_message = AsyncMock(return_value={
            "success": True,
            "assistant_response": "Hello!",
            "session_id": "test-123",
            "processing_time": 1.0,
            "timestamp": "2024-01-01T12:00:00Z"
        })
        
        response = client.post("/chat/message", json={"message": "Hello"})
        assert response.status_code == 200
        
        # Second request fails (orchestrator unavailable)
        mock_orch.process_message = AsyncMock(
            side_effect=Exception("Orchestrator unavailable")
        )
        
        response = client.post("/chat/message", json={"message": "Hello again"})
        assert response.status_code == 500
        
        # Check that error was recorded
        stats = error_recovery_manager.get_error_statistics()
        assert stats["total_errors"] > 0
    
    async def test_multiple_error_types(self):
        """Test handling of multiple error types."""
        # Simulate different types of errors
        await error_recovery_manager.handle_error(
            "memory_system_error",
            Exception("Memory error"),
            {}
        )
        
        await error_recovery_manager.handle_error(
            "llm_error",
            Exception("LLM error"),
            {}
        )
        
        await error_recovery_manager.handle_error(
            "network_error",
            Exception("Network error"),
            {}
        )
        
        # Check statistics
        stats = error_recovery_manager.get_error_statistics()
        assert stats["total_errors"] == 3
        assert len(stats["error_types"]) == 3
        assert "memory_system_error" in stats["error_types"]
        assert "llm_error" in stats["error_types"]
        assert "network_error" in stats["error_types"]


class TestSystemResilience:
    """Test system resilience under various conditions."""
    
    def test_high_load_simulation(self, client):
        """Test system behavior under high load."""
        # Simulate high load with many concurrent requests
        responses = []
        for i in range(20):
            response = client.get("/system/health")
            responses.append(response)
        
        # All requests should succeed
        for response in responses:
            assert response.status_code == 200
        
        # Check metrics
        metrics = health_monitor.get_performance_metrics()
        assert metrics["request_count"] >= 20
    
    @patch('amnesia_cero.api.server.orchestrator')
    def test_intermittent_failures(self, mock_orch, client):
        """Test handling of intermittent failures."""
        # Simulate intermittent failures
        call_count = 0
        
        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count % 3 == 0:  # Every third call fails
                raise Exception("Intermittent failure")
            return {
                "success": True,
                "assistant_response": "Response",
                "session_id": "test",
                "processing_time": 1.0,
                "timestamp": "2024-01-01T12:00:00Z"
            }
        
        mock_orch.process_message = AsyncMock(side_effect=side_effect)
        
        # Make multiple requests
        success_count = 0
        error_count = 0
        
        for i in range(9):
            response = client.post("/chat/message", json={"message": f"Message {i}"})
            if response.status_code == 200:
                success_count += 1
            else:
                error_count += 1
        
        # Should have both successes and failures
        assert success_count > 0
        assert error_count > 0
        
        # Check error rate
        error_rate = health_monitor.calculate_error_rate()
        assert 0 < error_rate < 1
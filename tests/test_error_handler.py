"""
Unit tests for the comprehensive error handling framework.
"""

import pytest
import asyncio
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import tempfile
import json

from amnesia_cero.utils.error_handler import (
    ErrorHandler, ComponentErrorHandler, ErrorContext, RecoveryResult,
    RecoveryStrategy, ErrorSeverity, ErrorRecord
)
from amnesia_cero.utils.component_error_handlers import (
    MemoryErrorHandler, LLMErrorHandler, ContextInjectionErrorHandler,
    SessionErrorHandler, OrchestratorErrorHandler, APIErrorHandler,
    register_all_component_handlers
)
from amnesia_cero.utils.error_monitoring import (
    ErrorMonitor, MetricsCollector, AlertManager, Alert, AlertRule, AlertChannel
)
from amnesia_cero.utils.exceptions import (
    AmnesiaZeroException, MemoryError, VectorMemoryError, StructuredMemoryError,
    LLMError, OllamaError, GeminiError, ContextInjectionError
)


class TestErrorHandler:
    """Test the main ErrorHandler class."""
    
    @pytest.fixture
    def temp_error_log(self):
        """Create a temporary error log file."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)
        yield temp_path
        if temp_path.exists():
            temp_path.unlink()
    
    @pytest.fixture
    def error_handler(self, temp_error_log):
        """Create an ErrorHandler instance for testing."""
        return ErrorHandler(error_log_path=temp_error_log)
    
    @pytest.fixture
    def error_context(self):
        """Create a test error context."""
        return ErrorContext(
            component="test_component",
            operation="test_operation",
            user_id="test_user",
            session_id="test_session",
            request_id="test_request"
        )
    
    def test_error_handler_initialization(self, error_handler):
        """Test ErrorHandler initialization."""
        assert error_handler is not None
        assert error_handler.component_handlers == {}
        assert error_handler.error_records == []
        assert error_handler.max_error_records == 1000
    
    def test_register_component_handler(self, error_handler):
        """Test registering component handlers."""
        handler = ComponentErrorHandler("test_component")
        error_handler.register_component_handler("test_component", handler)
        
        assert "test_component" in error_handler.component_handlers
        assert error_handler.component_handlers["test_component"] == handler
    
    @pytest.mark.asyncio
    async def test_handle_error_basic(self, error_handler, error_context):
        """Test basic error handling."""
        error = ValueError("Test error")
        
        result = await error_handler.handle_error(
            error, error_context, ErrorSeverity.MEDIUM
        )
        
        assert isinstance(result, RecoveryResult)
        assert result.strategy_used in [
            RecoveryStrategy.GRACEFUL_DEGRADATION,
            RecoveryStrategy.FALLBACK
        ]
        assert len(error_handler.error_records) == 1
        
        error_record = error_handler.error_records[0]
        assert error_record.error_type == "ValueError"
        assert error_record.error_message == "Test error"
        assert error_record.component == "test_component"
        assert error_record.severity == ErrorSeverity.MEDIUM
    
    @pytest.mark.asyncio
    async def test_handle_error_with_component_handler(self, error_handler, error_context):
        """Test error handling with component-specific handler."""
        # Register a mock component handler
        mock_handler = Mock(spec=ComponentErrorHandler)
        mock_handler.handle_error = AsyncMock(return_value=RecoveryResult(
            success=True,
            strategy_used=RecoveryStrategy.RETRY,
            recovery_data={"test": "data"}
        ))
        
        error_handler.register_component_handler("test_component", mock_handler)
        
        error = ValueError("Test error")
        result = await error_handler.handle_error(
            error, error_context, ErrorSeverity.MEDIUM
        )
        
        assert result.success is True
        assert result.strategy_used == RecoveryStrategy.RETRY
        mock_handler.handle_error.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_critical_error(self, error_handler, error_context):
        """Test handling of critical errors."""
        error = RuntimeError("Critical system error")
        
        result = await error_handler.handle_error(
            error, error_context, ErrorSeverity.CRITICAL
        )
        
        assert result.strategy_used == RecoveryStrategy.GRACEFUL_DEGRADATION
        assert "degraded mode" in result.error_message.lower()
        
        error_record = error_handler.error_records[0]
        assert error_record.severity == ErrorSeverity.CRITICAL
    
    def test_get_error_statistics(self, error_handler, error_context):
        """Test getting error statistics."""
        # Add some test errors
        error_handler.error_records = [
            ErrorRecord(
                timestamp=datetime.now(timezone.utc),
                error_type="ValueError",
                error_message="Test error 1",
                component="test_component",
                operation="test_op",
                severity=ErrorSeverity.MEDIUM,
                context=error_context
            ),
            ErrorRecord(
                timestamp=datetime.now(timezone.utc) - timedelta(minutes=30),
                error_type="RuntimeError",
                error_message="Test error 2",
                component="test_component",
                operation="test_op",
                severity=ErrorSeverity.CRITICAL,
                context=error_context
            )
        ]
        
        # Update statistics
        for record in error_handler.error_records:
            error_handler._update_global_statistics(record)
        
        stats = error_handler.get_error_statistics()
        
        assert "global_error_counts" in stats
        assert "component_error_rates" in stats
        assert stats["total_error_records"] == 2
        assert "test_component.ValueError" in stats["global_error_counts"]
        assert "test_component.RuntimeError" in stats["global_error_counts"]
    
    def test_get_component_health(self, error_handler, error_context):
        """Test getting component health status."""
        # Add a critical error
        error_record = ErrorRecord(
            timestamp=datetime.now(timezone.utc),
            error_type="CriticalError",
            error_message="Critical error",
            component="test_component",
            operation="test_op",
            severity=ErrorSeverity.CRITICAL,
            context=error_context
        )
        
        error_handler._update_global_statistics(error_record)
        
        health = error_handler.get_component_health("test_component")
        
        assert health["status"] == "critical"
        assert health["critical_errors"] == 1
        assert health["error_count"] == 1


class TestComponentErrorHandler:
    """Test the base ComponentErrorHandler class."""
    
    @pytest.fixture
    def component_handler(self):
        """Create a ComponentErrorHandler for testing."""
        return ComponentErrorHandler("test_component")
    
    @pytest.fixture
    def error_context(self):
        """Create a test error context."""
        return ErrorContext(
            component="test_component",
            operation="test_operation"
        )
    
    @pytest.mark.asyncio
    async def test_handle_error_retry_strategy(self, component_handler, error_context):
        """Test retry strategy."""
        error = ConnectionError("Connection failed")
        
        result = await component_handler.handle_error(error, error_context)
        
        assert isinstance(result, RecoveryResult)
        # Should try retry first for connection errors
        assert result.strategy_used in [RecoveryStrategy.RETRY, RecoveryStrategy.FALLBACK]
    
    @pytest.mark.asyncio
    async def test_circuit_breaker(self, component_handler, error_context):
        """Test circuit breaker functionality."""
        error = ConnectionError("Connection failed")
        
        # Mock the retry strategy to always fail so circuit breaker gets triggered
        original_retry = component_handler._retry_operation
        async def failing_retry(error, context):
            return RecoveryResult(
                success=False,
                strategy_used=RecoveryStrategy.RETRY,
                error_message="Retry failed"
            )
        component_handler._retry_operation = failing_retry
        
        # Trigger multiple errors to reach circuit breaker threshold
        for _ in range(component_handler.circuit_breaker_threshold):
            result = await component_handler.handle_error(error, error_context)
            assert not result.success  # All should fail
        
        # Next error should trigger circuit breaker
        result = await component_handler.handle_error(error, error_context)
        
        assert result.strategy_used == RecoveryStrategy.CIRCUIT_BREAKER
        assert "circuit breaker" in result.error_message.lower()
        
        # Restore original method
        component_handler._retry_operation = original_retry
    
    def test_get_default_recovery_strategies(self, component_handler):
        """Test default recovery strategy selection."""
        # Test connection error
        strategies = component_handler._get_default_recovery_strategies(
            ConnectionError("Connection failed")
        )
        assert RecoveryStrategy.RETRY in strategies
        assert RecoveryStrategy.FALLBACK in strategies
        
        # Test memory error
        strategies = component_handler._get_default_recovery_strategies(
            MemoryError("Memory error")
        )
        assert RecoveryStrategy.GRACEFUL_DEGRADATION in strategies
        
        # Test validation error
        strategies = component_handler._get_default_recovery_strategies(
            ValueError("Validation error")
        )
        assert RecoveryStrategy.GRACEFUL_DEGRADATION in strategies


class TestMemoryErrorHandler:
    """Test the MemoryErrorHandler class."""
    
    @pytest.fixture
    def memory_handler(self):
        """Create a MemoryErrorHandler for testing."""
        return MemoryErrorHandler()
    
    @pytest.fixture
    def error_context(self):
        """Create a test error context."""
        return ErrorContext(
            component="memory",
            operation="store_conversation"
        )
    
    @pytest.mark.asyncio
    async def test_vector_memory_fallback(self, memory_handler, error_context):
        """Test vector memory fallback to structured memory."""
        error = VectorMemoryError("ChromaDB connection failed")
        
        result = await memory_handler._vector_memory_fallback(error, error_context)
        
        assert result.success is True
        assert result.strategy_used == RecoveryStrategy.FALLBACK
        assert result.recovery_data["fallback_type"] == "structured_memory"
    
    @pytest.mark.asyncio
    async def test_structured_memory_fallback(self, memory_handler, error_context):
        """Test structured memory fallback to raw memory."""
        error = StructuredMemoryError("JSON file corrupted")
        
        result = await memory_handler._structured_memory_fallback(error, error_context)
        
        assert result.success is True
        assert result.strategy_used == RecoveryStrategy.FALLBACK
        assert result.recovery_data["fallback_type"] == "raw_memory"
    
    @pytest.mark.asyncio
    async def test_graceful_degradation(self, memory_handler, error_context):
        """Test memory graceful degradation."""
        error = MemoryError("General memory error")
        
        result = await memory_handler._graceful_degradation(error, error_context)
        
        assert result.success is True
        assert result.strategy_used == RecoveryStrategy.GRACEFUL_DEGRADATION
        assert result.recovery_data["degraded_mode"] is True


class TestLLMErrorHandler:
    """Test the LLMErrorHandler class."""
    
    @pytest.fixture
    def llm_handler(self):
        """Create an LLMErrorHandler for testing."""
        return LLMErrorHandler()
    
    @pytest.fixture
    def error_context(self):
        """Create a test error context."""
        return ErrorContext(
            component="llm",
            operation="generate_response"
        )
    
    @pytest.mark.asyncio
    async def test_ollama_fallback(self, llm_handler, error_context):
        """Test Ollama fallback to Gemini."""
        error = OllamaError("Ollama service unavailable")
        
        result = await llm_handler._ollama_fallback(error, error_context)
        
        assert result.success is True
        assert result.strategy_used == RecoveryStrategy.FALLBACK
        assert result.recovery_data["fallback_llm"] == "gemini"
    
    @pytest.mark.asyncio
    async def test_gemini_fallback(self, llm_handler, error_context):
        """Test Gemini fallback to Ollama."""
        error = GeminiError("Gemini API rate limited")
        
        result = await llm_handler._gemini_fallback(error, error_context)
        
        assert result.success is True
        assert result.strategy_used == RecoveryStrategy.FALLBACK
        assert result.recovery_data["fallback_llm"] == "ollama"
    
    @pytest.mark.asyncio
    async def test_provide_fallback_response(self, llm_handler, error_context):
        """Test providing canned fallback responses."""
        error = TimeoutError("Request timeout")
        
        result = await llm_handler._provide_fallback_response(error, error_context)
        
        assert result.success is True
        assert result.strategy_used == RecoveryStrategy.FALLBACK
        assert "fallback_response" in result.recovery_data
        assert result.recovery_data["response_type"] == "canned"


class TestErrorMonitoring:
    """Test the error monitoring system."""
    
    @pytest.fixture
    def metrics_collector(self):
        """Create a MetricsCollector for testing."""
        return MetricsCollector()
    
    @pytest.fixture
    def error_record(self):
        """Create a test error record."""
        return ErrorRecord(
            timestamp=datetime.now(timezone.utc),
            error_type="TestError",
            error_message="Test error message",
            component="test_component",
            operation="test_operation",
            severity=ErrorSeverity.MEDIUM,
            context=ErrorContext(
                component="test_component",
                operation="test_operation"
            )
        )
    
    def test_metrics_collector_update_error_metrics(self, metrics_collector, error_record):
        """Test updating error metrics."""
        metrics_collector.update_error_metrics(error_record)
        
        assert "test_component.TestError" in metrics_collector.metrics["error_counts"]
        assert metrics_collector.metrics["error_counts"]["test_component.TestError"] == 1
        assert "test_component" in metrics_collector.metrics["component_health"]
        
        health = metrics_collector.metrics["component_health"]["test_component"]
        assert health["error_count"] == 1
        assert health["status"] == "warning"
    
    def test_metrics_collector_update_response_time(self, metrics_collector):
        """Test updating response time metrics."""
        metrics_collector.update_response_time("test_component", "test_operation", 1.5)
        
        key = "test_component.test_operation"
        assert key in metrics_collector.metrics["response_times"]
        
        rt_metrics = metrics_collector.metrics["response_times"][key]
        assert rt_metrics["count"] == 1
        assert rt_metrics["average"] == 1.5
        assert rt_metrics["max"] == 1.5
        assert rt_metrics["min"] == 1.5
    
    def test_metrics_collector_calculate_error_rate(self, metrics_collector, error_record):
        """Test error rate calculation."""
        # Add some errors
        for _ in range(5):
            metrics_collector.update_error_metrics(error_record)
        
        error_rate = metrics_collector.calculate_error_rate("test_component")
        assert 0 <= error_rate <= 1.0
    
    def test_metrics_collector_get_snapshot(self, metrics_collector, error_record):
        """Test getting metrics snapshot."""
        metrics_collector.update_error_metrics(error_record)
        
        snapshot = metrics_collector.get_metrics_snapshot()
        
        assert "timestamp" in snapshot
        assert "metrics" in snapshot
        assert "calculated" in snapshot
        assert snapshot["calculated"]["total_errors"] == 1
        assert snapshot["calculated"]["components_with_errors"] == 1


class TestAlertManager:
    """Test the alert management system."""
    
    @pytest.fixture
    def temp_config_path(self):
        """Create a temporary config path."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = Path(f.name)
        yield temp_path
        if temp_path.exists():
            temp_path.unlink()
    
    @pytest.fixture
    def alert_manager(self, temp_config_path):
        """Create an AlertManager for testing."""
        return AlertManager(config_path=temp_config_path)
    
    def test_alert_manager_initialization(self, alert_manager):
        """Test AlertManager initialization."""
        assert alert_manager is not None
        assert len(alert_manager.alert_rules) > 0  # Should have default rules
        assert alert_manager.active_alerts == []
    
    @pytest.mark.asyncio
    async def test_evaluate_condition_error_rate(self, alert_manager):
        """Test evaluating error rate conditions."""
        metrics = {
            "calculated": {"total_errors": 15}  # 15% error rate
        }
        
        result = await alert_manager._evaluate_condition("error_rate > 0.1", metrics)
        assert result is True
        
        result = await alert_manager._evaluate_condition("error_rate > 0.2", metrics)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_evaluate_condition_critical_errors(self, alert_manager):
        """Test evaluating critical error conditions."""
        metrics = {
            "component_health": {
                "comp1": {"status": "critical"},
                "comp2": {"status": "critical"},
                "comp3": {"status": "healthy"}
            }
        }
        
        result = await alert_manager._evaluate_condition("critical_errors >= 2", metrics)
        assert result is True
        
        result = await alert_manager._evaluate_condition("critical_errors >= 3", metrics)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_trigger_alert(self, alert_manager):
        """Test triggering an alert."""
        rule = AlertRule(
            name="test_rule",
            condition="error_rate > 0.1",
            severity=ErrorSeverity.HIGH,
            channels=[AlertChannel.LOG]
        )
        
        metrics = {"test": "data"}
        
        await alert_manager._trigger_alert(rule, metrics)
        
        assert len(alert_manager.active_alerts) == 1
        assert len(alert_manager.alert_history) == 1
        
        alert = alert_manager.active_alerts[0]
        assert alert.rule_name == "test_rule"
        assert alert.severity == ErrorSeverity.HIGH
        assert not alert.acknowledged
    
    def test_acknowledge_alert(self, alert_manager):
        """Test acknowledging alerts."""
        # Add a test alert
        alert = Alert(
            rule_name="test_rule",
            message="Test alert",
            severity=ErrorSeverity.MEDIUM,
            timestamp=datetime.now(timezone.utc)
        )
        alert_manager.active_alerts.append(alert)
        
        # Acknowledge the alert
        result = alert_manager.acknowledge_alert(0)
        assert result is True
        assert alert_manager.active_alerts[0].acknowledged is True
        
        # Test invalid index
        result = alert_manager.acknowledge_alert(10)
        assert result is False


class TestErrorMonitor:
    """Test the main ErrorMonitor class."""
    
    @pytest.fixture
    def error_monitor(self):
        """Create an ErrorMonitor for testing."""
        return ErrorMonitor()
    
    @pytest.fixture
    def error_record(self):
        """Create a test error record."""
        return ErrorRecord(
            timestamp=datetime.now(timezone.utc),
            error_type="TestError",
            error_message="Test error message",
            component="test_component",
            operation="test_operation",
            severity=ErrorSeverity.MEDIUM,
            context=ErrorContext(
                component="test_component",
                operation="test_operation"
            )
        )
    
    def test_error_monitor_initialization(self, error_monitor):
        """Test ErrorMonitor initialization."""
        assert error_monitor is not None
        assert error_monitor.metrics_collector is not None
        assert error_monitor.alert_manager is not None
        assert error_monitor.monitoring_active is False
    
    def test_record_error(self, error_monitor, error_record):
        """Test recording an error."""
        error_monitor.record_error(error_record)
        
        # Check that metrics were updated
        metrics = error_monitor.metrics_collector.metrics
        assert "test_component.TestError" in metrics["error_counts"]
        assert metrics["error_counts"]["test_component.TestError"] == 1
    
    def test_record_response_time(self, error_monitor):
        """Test recording response time."""
        error_monitor.record_response_time("test_component", "test_operation", 2.5)
        
        # Check that response time was recorded
        metrics = error_monitor.metrics_collector.metrics
        key = "test_component.test_operation"
        assert key in metrics["response_times"]
        assert metrics["response_times"][key]["average"] == 2.5
    
    def test_get_monitoring_status(self, error_monitor):
        """Test getting monitoring status."""
        status = error_monitor.get_monitoring_status()
        
        assert "monitoring_active" in status
        assert "monitoring_interval" in status
        assert "metrics" in status
        assert "active_alerts" in status
        assert "alert_rules_count" in status
        
        assert status["monitoring_active"] is False
        assert status["monitoring_interval"] == 60


class TestIntegration:
    """Integration tests for the error handling system."""
    
    @pytest.fixture
    def integrated_system(self):
        """Create an integrated error handling system."""
        error_handler = ErrorHandler()
        register_all_component_handlers(error_handler)
        error_monitor = ErrorMonitor()
        return error_handler, error_monitor
    
    @pytest.mark.asyncio
    async def test_end_to_end_error_handling(self, integrated_system):
        """Test end-to-end error handling flow."""
        error_handler, error_monitor = integrated_system
        
        # Create an error context
        context = ErrorContext(
            component="memory",
            operation="store_conversation",
            user_id="test_user",
            session_id="test_session"
        )
        
        # Handle a vector memory error
        error = VectorMemoryError("ChromaDB connection failed")
        result = await error_handler.handle_error(error, context, ErrorSeverity.HIGH)
        
        # Verify recovery was attempted
        assert result is not None
        assert result.strategy_used in [
            RecoveryStrategy.FALLBACK,
            RecoveryStrategy.GRACEFUL_DEGRADATION
        ]
        
        # Verify error was recorded
        assert len(error_handler.error_records) == 1
        error_record = error_handler.error_records[0]
        
        # Record error in monitoring system
        error_monitor.record_error(error_record)
        
        # Verify monitoring recorded the error
        status = error_monitor.get_monitoring_status()
        assert status["metrics"]["calculated"]["total_errors"] == 1
    
    @pytest.mark.asyncio
    async def test_multiple_component_errors(self, integrated_system):
        """Test handling errors from multiple components."""
        error_handler, error_monitor = integrated_system
        
        # Test errors from different components
        test_cases = [
            ("memory", VectorMemoryError("Vector DB error")),
            ("llm", OllamaError("Ollama service down")),
            ("context_injection", ContextInjectionError("Context too large")),
            ("session", ValueError("Session validation failed"))
        ]
        
        for component, error in test_cases:
            context = ErrorContext(component=component, operation="test_operation")
            result = await error_handler.handle_error(error, context, ErrorSeverity.MEDIUM)
            
            assert result is not None
            assert result.strategy_used in [
                RecoveryStrategy.RETRY,
                RecoveryStrategy.FALLBACK,
                RecoveryStrategy.GRACEFUL_DEGRADATION
            ]
        
        # Verify all errors were recorded
        assert len(error_handler.error_records) == len(test_cases)
        
        # Verify component health status
        for component, _ in test_cases:
            health = error_handler.get_component_health(component)
            assert health["error_count"] > 0
            assert health["status"] in ["warning", "degraded", "critical"]


if __name__ == "__main__":
    pytest.main([__file__])
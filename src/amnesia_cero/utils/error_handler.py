"""
Comprehensive error handling framework for the Amnesia Cero system.
Provides centralized error handling, recovery strategies, and monitoring.
"""

import asyncio
import traceback
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Callable, Union
from dataclasses import dataclass, field
from pathlib import Path
import json

from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import (
    AmnesiaZeroException, MemoryError, LLMError, ContextInjectionError,
    SessionError, ValidationError, ConversationError, ConfigurationError
)

logger = get_logger("error_handler")


class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecoveryStrategy(Enum):
    """Available recovery strategies."""
    RETRY = "retry"
    FALLBACK = "fallback"
    GRACEFUL_DEGRADATION = "graceful_degradation"
    CIRCUIT_BREAKER = "circuit_breaker"
    RESTART_COMPONENT = "restart_component"
    NO_RECOVERY = "no_recovery"


@dataclass
class ErrorContext:
    """Context information for error handling."""
    component: str
    operation: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    additional_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RecoveryResult:
    """Result of a recovery attempt."""
    success: bool
    strategy_used: RecoveryStrategy
    error_message: Optional[str] = None
    recovery_data: Dict[str, Any] = field(default_factory=dict)
    retry_after: Optional[int] = None  # seconds
    fallback_available: bool = False


@dataclass
class ErrorRecord:
    """Record of an error occurrence."""
    timestamp: datetime
    error_type: str
    error_message: str
    component: str
    operation: str
    severity: ErrorSeverity
    context: ErrorContext
    recovery_attempted: bool = False
    recovery_result: Optional[RecoveryResult] = None
    traceback: Optional[str] = None


class ComponentErrorHandler:
    """Base class for component-specific error handlers."""
    
    def __init__(self, component_name: str):
        self.component_name = component_name
        self.logger = get_logger(f"error_handler.{component_name}")
        self.error_counts = {}
        self.circuit_breaker_state = {}
        self.max_retries = 3
        self.circuit_breaker_threshold = 5
        self.circuit_breaker_timeout = 60  # seconds
    
    async def handle_error(
        self,
        error: Exception,
        context: ErrorContext,
        recovery_strategies: List[RecoveryStrategy] = None
    ) -> RecoveryResult:
        """
        Handle an error with appropriate recovery strategies.
        
        Args:
            error: The exception that occurred
            context: Context information about the error
            recovery_strategies: List of recovery strategies to try
            
        Returns:
            RecoveryResult indicating the outcome
        """
        error_type = type(error).__name__
        
        # Update error counts first
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
        
        # Check circuit breaker after updating count
        if self._is_circuit_breaker_open(error_type):
            return RecoveryResult(
                success=False,
                strategy_used=RecoveryStrategy.CIRCUIT_BREAKER,
                error_message="Circuit breaker is open",
                retry_after=self.circuit_breaker_timeout
            )
        
        # Check if we should open circuit breaker now
        if self.error_counts[error_type] >= self.circuit_breaker_threshold:
            self._update_circuit_breaker(error_type)
            return RecoveryResult(
                success=False,
                strategy_used=RecoveryStrategy.CIRCUIT_BREAKER,
                error_message="Circuit breaker opened due to error threshold",
                retry_after=self.circuit_breaker_timeout
            )
        
        # Try recovery strategies
        if recovery_strategies is None:
            recovery_strategies = self._get_default_recovery_strategies(error)
        
        for strategy in recovery_strategies:
            try:
                result = await self._apply_recovery_strategy(strategy, error, context)
                if result.success:
                    self._reset_error_count(error_type)
                    return result
            except Exception as recovery_error:
                self.logger.error(
                    f"Recovery strategy {strategy} failed: {recovery_error}"
                )
        
        # All recovery strategies failed
        return RecoveryResult(
            success=False,
            strategy_used=RecoveryStrategy.NO_RECOVERY,
            error_message=str(error)
        )
    
    def _get_default_recovery_strategies(self, error: Exception) -> List[RecoveryStrategy]:
        """Get default recovery strategies based on error type."""
        if isinstance(error, (ConnectionError, TimeoutError)):
            return [RecoveryStrategy.RETRY, RecoveryStrategy.FALLBACK]
        elif isinstance(error, MemoryError):
            return [RecoveryStrategy.GRACEFUL_DEGRADATION, RecoveryStrategy.FALLBACK]
        elif isinstance(error, LLMError):
            return [RecoveryStrategy.FALLBACK, RecoveryStrategy.RETRY]
        elif isinstance(error, ValidationError):
            return [RecoveryStrategy.GRACEFUL_DEGRADATION]
        else:
            return [RecoveryStrategy.RETRY, RecoveryStrategy.GRACEFUL_DEGRADATION]
    
    async def _apply_recovery_strategy(
        self,
        strategy: RecoveryStrategy,
        error: Exception,
        context: ErrorContext
    ) -> RecoveryResult:
        """Apply a specific recovery strategy."""
        if strategy == RecoveryStrategy.RETRY:
            return await self._retry_operation(error, context)
        elif strategy == RecoveryStrategy.FALLBACK:
            return await self._fallback_operation(error, context)
        elif strategy == RecoveryStrategy.GRACEFUL_DEGRADATION:
            return await self._graceful_degradation(error, context)
        elif strategy == RecoveryStrategy.RESTART_COMPONENT:
            return await self._restart_component(error, context)
        else:
            return RecoveryResult(
                success=False,
                strategy_used=strategy,
                error_message="Strategy not implemented"
            )
    
    async def _retry_operation(self, error: Exception, context: ErrorContext) -> RecoveryResult:
        """Implement retry logic."""
        error_type = type(error).__name__
        retry_count = self.error_counts.get(error_type, 0)
        
        if retry_count < self.max_retries:
            # Wait before retry (exponential backoff)
            wait_time = min(2 ** retry_count, 30)
            await asyncio.sleep(wait_time)
            
            return RecoveryResult(
                success=True,
                strategy_used=RecoveryStrategy.RETRY,
                recovery_data={"retry_count": retry_count, "wait_time": wait_time}
            )
        
        return RecoveryResult(
            success=False,
            strategy_used=RecoveryStrategy.RETRY,
            error_message="Max retries exceeded"
        )
    
    async def _fallback_operation(self, error: Exception, context: ErrorContext) -> RecoveryResult:
        """Implement fallback logic - to be overridden by subclasses."""
        return RecoveryResult(
            success=False,
            strategy_used=RecoveryStrategy.FALLBACK,
            error_message="Fallback not implemented for this component"
        )
    
    async def _graceful_degradation(self, error: Exception, context: ErrorContext) -> RecoveryResult:
        """Implement graceful degradation - to be overridden by subclasses."""
        return RecoveryResult(
            success=True,
            strategy_used=RecoveryStrategy.GRACEFUL_DEGRADATION,
            recovery_data={"degraded_mode": True},
            fallback_available=True
        )
    
    async def _restart_component(self, error: Exception, context: ErrorContext) -> RecoveryResult:
        """Implement component restart - to be overridden by subclasses."""
        return RecoveryResult(
            success=False,
            strategy_used=RecoveryStrategy.RESTART_COMPONENT,
            error_message="Component restart not implemented"
        )
    
    def _is_circuit_breaker_open(self, error_type: str) -> bool:
        """Check if circuit breaker is open for this error type."""
        if error_type not in self.circuit_breaker_state:
            return False
        
        state = self.circuit_breaker_state[error_type]
        if state["open_until"] > datetime.now(timezone.utc):
            return True
        
        # Circuit breaker timeout expired, reset
        del self.circuit_breaker_state[error_type]
        return False
    
    def _update_circuit_breaker(self, error_type: str):
        """Update circuit breaker state."""
        error_count = self.error_counts.get(error_type, 0)
        if error_count >= self.circuit_breaker_threshold:
            self.circuit_breaker_state[error_type] = {
                "open_until": datetime.now(timezone.utc) + timedelta(seconds=self.circuit_breaker_timeout)
            }
            self.logger.warning(
                f"Circuit breaker opened for {error_type} in {self.component_name}"
            )
    
    def _reset_error_count(self, error_type: str):
        """Reset error count for successful recovery."""
        if error_type in self.error_counts:
            self.error_counts[error_type] = 0


class ErrorHandler:
    """
    Comprehensive error handling framework for the Amnesia Cero system.
    Coordinates error handling across all components with recovery strategies.
    """
    
    def __init__(self, error_log_path: Optional[Path] = None):
        self.logger = get_logger("error_handler")
        self.component_handlers: Dict[str, ComponentErrorHandler] = {}
        self.error_records: List[ErrorRecord] = []
        self.max_error_records = 1000
        self.error_log_path = error_log_path or Path("logs/errors.json")
        self.error_log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Global error statistics
        self.global_error_counts = {}
        self.component_error_rates = {}
        
        # Alert thresholds
        self.error_rate_threshold = 0.1  # 10% error rate
        self.critical_error_threshold = 5  # 5 critical errors
        
        # Load existing error records
        self._load_error_records()
    
    def register_component_handler(
        self,
        component_name: str,
        handler: ComponentErrorHandler
    ):
        """Register a component-specific error handler."""
        self.component_handlers[component_name] = handler
        self.logger.info(f"Registered error handler for component: {component_name}")
    
    async def handle_error(
        self,
        error: Exception,
        context: ErrorContext,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        recovery_strategies: Optional[List[RecoveryStrategy]] = None
    ) -> RecoveryResult:
        """
        Handle an error with comprehensive logging and recovery.
        
        Args:
            error: The exception that occurred
            context: Context information about the error
            severity: Severity level of the error
            recovery_strategies: Optional recovery strategies to try
            
        Returns:
            RecoveryResult indicating the outcome
        """
        error_type = type(error).__name__
        
        # Create error record
        error_record = ErrorRecord(
            timestamp=datetime.now(timezone.utc),
            error_type=error_type,
            error_message=str(error),
            component=context.component,
            operation=context.operation,
            severity=severity,
            context=context,
            traceback=traceback.format_exc()
        )
        
        # Log the error
        self._log_error(error_record)
        
        # Update global statistics
        self._update_global_statistics(error_record)
        
        # Try component-specific handler first
        recovery_result = None
        if context.component in self.component_handlers:
            handler = self.component_handlers[context.component]
            recovery_result = await handler.handle_error(
                error, context, recovery_strategies
            )
            error_record.recovery_attempted = True
            error_record.recovery_result = recovery_result
        
        # If no component handler or recovery failed, try global recovery
        if not recovery_result or not recovery_result.success:
            recovery_result = await self._global_recovery(error, context, severity)
            error_record.recovery_attempted = True
            error_record.recovery_result = recovery_result
        
        # Store error record
        self._store_error_record(error_record)
        
        # Check for alerts
        await self._check_alert_conditions(error_record)
        
        return recovery_result
    
    async def _global_recovery(
        self,
        error: Exception,
        context: ErrorContext,
        severity: ErrorSeverity
    ) -> RecoveryResult:
        """Global recovery strategies when component-specific recovery fails."""
        if severity == ErrorSeverity.CRITICAL:
            # For critical errors, try to maintain system stability
            return RecoveryResult(
                success=True,
                strategy_used=RecoveryStrategy.GRACEFUL_DEGRADATION,
                error_message="System operating in degraded mode",
                fallback_available=True
            )
        elif severity == ErrorSeverity.HIGH:
            # For high severity, try fallback mechanisms
            return RecoveryResult(
                success=True,
                strategy_used=RecoveryStrategy.FALLBACK,
                error_message="Using fallback mechanisms",
                fallback_available=True
            )
        else:
            # For medium/low severity, graceful degradation
            return RecoveryResult(
                success=True,
                strategy_used=RecoveryStrategy.GRACEFUL_DEGRADATION,
                error_message="Continuing with reduced functionality",
                fallback_available=True
            )
    
    def _log_error(self, error_record: ErrorRecord):
        """Log error with appropriate level based on severity."""
        log_message = (
            f"Error in {error_record.component}.{error_record.operation}: "
            f"{error_record.error_message}"
        )
        
        if error_record.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message)
        elif error_record.severity == ErrorSeverity.HIGH:
            self.logger.error(log_message)
        elif error_record.severity == ErrorSeverity.MEDIUM:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
    
    def _update_global_statistics(self, error_record: ErrorRecord):
        """Update global error statistics."""
        # Update global error counts
        error_key = f"{error_record.component}.{error_record.error_type}"
        self.global_error_counts[error_key] = (
            self.global_error_counts.get(error_key, 0) + 1
        )
        
        # Update component error rates
        component = error_record.component
        if component not in self.component_error_rates:
            self.component_error_rates[component] = {
                "total_errors": 0,
                "critical_errors": 0,
                "last_error": None
            }
        
        self.component_error_rates[component]["total_errors"] += 1
        if error_record.severity == ErrorSeverity.CRITICAL:
            self.component_error_rates[component]["critical_errors"] += 1
        self.component_error_rates[component]["last_error"] = error_record.timestamp
    
    def _store_error_record(self, error_record: ErrorRecord):
        """Store error record in memory and persistent storage."""
        self.error_records.append(error_record)
        
        # Maintain maximum number of records
        if len(self.error_records) > self.max_error_records:
            self.error_records = self.error_records[-self.max_error_records:]
        
        # Save to persistent storage
        self._save_error_records()
    
    async def _check_alert_conditions(self, error_record: ErrorRecord):
        """Check if alert conditions are met."""
        component = error_record.component
        
        # Check critical error threshold
        if (self.component_error_rates[component]["critical_errors"] >= 
            self.critical_error_threshold):
            await self._trigger_alert(
                "critical_error_threshold",
                f"Component {component} has exceeded critical error threshold",
                ErrorSeverity.CRITICAL
            )
        
        # Check error rate
        error_rate = self._calculate_component_error_rate(component)
        if error_rate > self.error_rate_threshold:
            await self._trigger_alert(
                "high_error_rate",
                f"Component {component} has high error rate: {error_rate:.2%}",
                ErrorSeverity.HIGH
            )
    
    def _calculate_component_error_rate(self, component: str) -> float:
        """Calculate error rate for a component."""
        # This is a simplified calculation
        # In a real system, you'd calculate based on total operations
        recent_errors = [
            r for r in self.error_records[-100:]  # Last 100 records
            if r.component == component
        ]
        return len(recent_errors) / 100.0
    
    async def _trigger_alert(
        self,
        alert_type: str,
        message: str,
        severity: ErrorSeverity
    ):
        """Trigger an alert for monitoring systems."""
        alert_data = {
            "type": alert_type,
            "message": message,
            "severity": severity.value,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.critical(f"ALERT: {alert_data}")
        
        # Here you could integrate with external alerting systems
        # like email, Slack, PagerDuty, etc.
    
    def _load_error_records(self):
        """Load error records from persistent storage."""
        try:
            if self.error_log_path.exists():
                with open(self.error_log_path, 'r') as f:
                    data = json.load(f)
                    # Convert back to ErrorRecord objects
                    # This is simplified - in practice you'd need proper deserialization
                    self.logger.info(f"Loaded {len(data)} error records")
        except Exception as e:
            self.logger.warning(f"Failed to load error records: {e}")
    
    def _save_error_records(self):
        """Save error records to persistent storage."""
        try:
            # Convert error records to JSON-serializable format
            data = []
            for record in self.error_records[-100:]:  # Save last 100 records
                data.append({
                    "timestamp": record.timestamp.isoformat(),
                    "error_type": record.error_type,
                    "error_message": record.error_message,
                    "component": record.component,
                    "operation": record.operation,
                    "severity": record.severity.value,
                    "recovery_attempted": record.recovery_attempted
                })
            
            with open(self.error_log_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            self.logger.warning(f"Failed to save error records: {e}")
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get comprehensive error statistics."""
        return {
            "global_error_counts": self.global_error_counts.copy(),
            "component_error_rates": self.component_error_rates.copy(),
            "total_error_records": len(self.error_records),
            "recent_errors": len([
                r for r in self.error_records
                if (datetime.now(timezone.utc) - r.timestamp).seconds < 3600
            ]),
            "critical_errors_last_hour": len([
                r for r in self.error_records
                if (r.severity == ErrorSeverity.CRITICAL and
                    (datetime.now(timezone.utc) - r.timestamp).seconds < 3600)
            ])
        }
    
    def get_component_health(self, component: str) -> Dict[str, Any]:
        """Get health status for a specific component."""
        if component not in self.component_error_rates:
            return {"status": "healthy", "error_count": 0}
        
        stats = self.component_error_rates[component]
        error_rate = self._calculate_component_error_rate(component)
        
        if stats["critical_errors"] > 0:
            status = "critical"
        elif error_rate > self.error_rate_threshold:
            status = "degraded"
        elif stats["total_errors"] > 0:
            status = "warning"
        else:
            status = "healthy"
        
        return {
            "status": status,
            "error_count": stats["total_errors"],
            "critical_errors": stats["critical_errors"],
            "error_rate": error_rate,
            "last_error": stats["last_error"].isoformat() if stats["last_error"] else None
        }


# Global error handler instance
error_handler = ErrorHandler()
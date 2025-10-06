"""
Performance monitoring and alerting system.
"""

import time
import asyncio
import logging
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path

from .performance_profiler import profiler
from .cache_manager import cache_manager

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class PerformanceAlert:
    """Performance alert data structure."""
    level: AlertLevel
    metric: str
    value: float
    threshold: float
    message: str
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceThreshold:
    """Performance threshold configuration."""
    metric: str
    warning_threshold: float
    critical_threshold: float
    check_interval: float = 60.0  # seconds
    enabled: bool = True


class PerformanceMonitor:
    """System performance monitor with alerting."""
    
    def __init__(self, config_file: Optional[Path] = None):
        self.thresholds: Dict[str, PerformanceThreshold] = {}
        self.alerts: List[PerformanceAlert] = []
        self.alert_handlers: List[Callable[[PerformanceAlert], None]] = []
        self.monitoring = False
        self.monitor_task: Optional[asyncio.Task] = None
        
        # Load configuration
        if config_file and config_file.exists():
            self.load_config(config_file)
        else:
            self._setup_default_thresholds()
    
    def _setup_default_thresholds(self):
        """Setup default performance thresholds."""
        self.thresholds = {
            "memory_percent": PerformanceThreshold(
                metric="memory_percent",
                warning_threshold=70.0,
                critical_threshold=90.0,
                check_interval=30.0
            ),
            "cpu_usage": PerformanceThreshold(
                metric="cpu_usage",
                warning_threshold=80.0,
                critical_threshold=95.0,
                check_interval=30.0
            ),
            "response_time": PerformanceThreshold(
                metric="response_time",
                warning_threshold=2.0,
                critical_threshold=5.0,
                check_interval=60.0
            ),
            "vector_search_time": PerformanceThreshold(
                metric="vector_search_time",
                warning_threshold=1.0,
                critical_threshold=3.0,
                check_interval=60.0
            ),
            "context_build_time": PerformanceThreshold(
                metric="context_build_time",
                warning_threshold=0.5,
                critical_threshold=2.0,
                check_interval=60.0
            )
        }
    
    def load_config(self, config_file: Path):
        """Load monitoring configuration from file."""
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            self.thresholds = {}
            for threshold_data in config.get("thresholds", []):
                threshold = PerformanceThreshold(**threshold_data)
                self.thresholds[threshold.metric] = threshold
            
            logger.info(f"Loaded performance monitoring config from {config_file}")
        except Exception as e:
            logger.error(f"Failed to load monitoring config: {e}")
            self._setup_default_thresholds()
    
    def save_config(self, config_file: Path):
        """Save monitoring configuration to file."""
        try:
            config = {
                "thresholds": [
                    {
                        "metric": t.metric,
                        "warning_threshold": t.warning_threshold,
                        "critical_threshold": t.critical_threshold,
                        "check_interval": t.check_interval,
                        "enabled": t.enabled
                    }
                    for t in self.thresholds.values()
                ]
            }
            
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            logger.info(f"Saved performance monitoring config to {config_file}")
        except Exception as e:
            logger.error(f"Failed to save monitoring config: {e}")
    
    def add_alert_handler(self, handler: Callable[[PerformanceAlert], None]):
        """Add alert handler function."""
        self.alert_handlers.append(handler)
    
    def remove_alert_handler(self, handler: Callable[[PerformanceAlert], None]):
        """Remove alert handler function."""
        if handler in self.alert_handlers:
            self.alert_handlers.remove(handler)
    
    def start_monitoring(self):
        """Start performance monitoring."""
        if self.monitoring:
            return
        
        self.monitoring = True
        profiler.start_monitoring()
        cache_manager.start_cleanup_task()
        
        self.monitor_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Performance monitoring started")
    
    def stop_monitoring(self):
        """Stop performance monitoring."""
        self.monitoring = False
        profiler.stop_monitoring()
        cache_manager.stop_cleanup_task()
        
        if self.monitor_task and not self.monitor_task.done():
            self.monitor_task.cancel()
        
        logger.info("Performance monitoring stopped")
    
    async def _monitoring_loop(self):
        """Main monitoring loop."""
        while self.monitoring:
            try:
                await self._check_all_thresholds()
                await asyncio.sleep(10)  # Check every 10 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(10)
    
    async def _check_all_thresholds(self):
        """Check all performance thresholds."""
        current_time = time.time()
        
        for threshold in self.thresholds.values():
            if not threshold.enabled:
                continue
            
            # Check if it's time to evaluate this threshold
            last_check_key = f"last_check_{threshold.metric}"
            last_check = getattr(self, last_check_key, 0)
            
            if current_time - last_check < threshold.check_interval:
                continue
            
            setattr(self, last_check_key, current_time)
            
            # Get current metric value
            value = await self._get_metric_value(threshold.metric)
            if value is None:
                continue
            
            # Check thresholds
            if value >= threshold.critical_threshold:
                alert = PerformanceAlert(
                    level=AlertLevel.CRITICAL,
                    metric=threshold.metric,
                    value=value,
                    threshold=threshold.critical_threshold,
                    message=f"CRITICAL: {threshold.metric} is {value:.2f} (threshold: {threshold.critical_threshold})"
                )
                await self._handle_alert(alert)
            
            elif value >= threshold.warning_threshold:
                alert = PerformanceAlert(
                    level=AlertLevel.WARNING,
                    metric=threshold.metric,
                    value=value,
                    threshold=threshold.warning_threshold,
                    message=f"WARNING: {threshold.metric} is {value:.2f} (threshold: {threshold.warning_threshold})"
                )
                await self._handle_alert(alert)
    
    async def _get_metric_value(self, metric: str) -> Optional[float]:
        """Get current value for a metric."""
        try:
            if metric in ["memory_percent", "cpu_usage", "thread_count"]:
                stats = profiler.get_metric_stats(metric)
                return stats["latest"] if stats else None
            
            elif metric == "response_time":
                # Get average response time from function profiles
                profiles = profiler.get_all_profiles()
                response_functions = [p for p in profiles if "process_message" in p.function_name]
                if response_functions:
                    return response_functions[0].average_time
                return None
            
            elif metric == "vector_search_time":
                profiles = profiler.get_all_profiles()
                search_functions = [p for p in profiles if "retrieve_relevant" in p.function_name]
                if search_functions:
                    return search_functions[0].average_time
                return None
            
            elif metric == "context_build_time":
                profiles = profiler.get_all_profiles()
                context_functions = [p for p in profiles if "build_augmented_prompt" in p.function_name]
                if context_functions:
                    return context_functions[0].average_time
                return None
            
            return None
        
        except Exception as e:
            logger.error(f"Error getting metric value for {metric}: {e}")
            return None
    
    async def _handle_alert(self, alert: PerformanceAlert):
        """Handle a performance alert."""
        self.alerts.append(alert)
        
        # Keep only recent alerts (last 100)
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]
        
        # Log alert
        log_level = logging.CRITICAL if alert.level == AlertLevel.CRITICAL else logging.WARNING
        logger.log(log_level, alert.message)
        
        # Call alert handlers
        for handler in self.alert_handlers:
            try:
                handler(alert)
            except Exception as e:
                logger.error(f"Error in alert handler: {e}")
    
    def get_recent_alerts(self, hours: int = 24) -> List[PerformanceAlert]:
        """Get recent alerts within specified hours."""
        cutoff_time = time.time() - (hours * 3600)
        return [alert for alert in self.alerts if alert.timestamp >= cutoff_time]
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health status."""
        health = {
            "status": "healthy",
            "timestamp": time.time(),
            "metrics": {},
            "alerts": {
                "critical": 0,
                "warning": 0,
                "info": 0
            },
            "cache_stats": cache_manager.get_all_stats(),
            "recommendations": []
        }
        
        # Get current metrics
        for metric in self.thresholds:
            value = asyncio.run(self._get_metric_value(metric))
            if value is not None:
                health["metrics"][metric] = value
        
        # Count recent alerts
        recent_alerts = self.get_recent_alerts(1)  # Last hour
        for alert in recent_alerts:
            health["alerts"][alert.level.value] += 1
        
        # Determine overall status
        if health["alerts"]["critical"] > 0:
            health["status"] = "critical"
        elif health["alerts"]["warning"] > 0:
            health["status"] = "warning"
        
        # Generate recommendations
        health["recommendations"] = self._generate_health_recommendations(health)
        
        return health
    
    def _generate_health_recommendations(self, health: Dict[str, Any]) -> List[str]:
        """Generate health recommendations based on current status."""
        recommendations = []
        
        # Memory recommendations
        memory_percent = health["metrics"].get("memory_percent", 0)
        if memory_percent > 80:
            recommendations.append("Consider increasing available memory or optimizing memory usage")
        
        # CPU recommendations
        cpu_usage = health["metrics"].get("cpu_usage", 0)
        if cpu_usage > 80:
            recommendations.append("High CPU usage detected - consider optimizing CPU-intensive operations")
        
        # Response time recommendations
        response_time = health["metrics"].get("response_time", 0)
        if response_time > 2.0:
            recommendations.append("Slow response times - consider optimizing LLM processing or context injection")
        
        # Cache recommendations
        cache_stats = health.get("cache_stats", {})
        for cache_name, stats in cache_stats.items():
            if stats.get("hit_rate", 0) < 0.5:
                recommendations.append(f"Low cache hit rate for {cache_name} - consider adjusting cache size or TTL")
        
        # Alert-based recommendations
        if health["alerts"]["critical"] > 5:
            recommendations.append("Multiple critical alerts - immediate attention required")
        elif health["alerts"]["warning"] > 10:
            recommendations.append("Many warning alerts - system optimization recommended")
        
        return recommendations


# Default alert handlers
def log_alert_handler(alert: PerformanceAlert):
    """Default alert handler that logs to file."""
    alert_data = {
        "timestamp": alert.timestamp,
        "level": alert.level.value,
        "metric": alert.metric,
        "value": alert.value,
        "threshold": alert.threshold,
        "message": alert.message,
        "metadata": alert.metadata
    }
    
    # Log to alerts file
    alerts_file = Path("logs/performance_alerts.json")
    alerts_file.parent.mkdir(exist_ok=True)
    
    try:
        with open(alerts_file, "a") as f:
            f.write(json.dumps(alert_data) + "\n")
    except Exception as e:
        logger.error(f"Failed to write alert to file: {e}")


# Global performance monitor instance
performance_monitor = PerformanceMonitor()
performance_monitor.add_alert_handler(log_alert_handler)
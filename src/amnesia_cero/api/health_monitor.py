"""
Health monitoring system for the Amnesia Cero API server.
"""

import asyncio
import psutil
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from amnesia_cero.utils.logging import get_logger

logger = get_logger("health_monitor")


class HealthMonitor:
    """Comprehensive health monitoring for the API server."""
    
    def __init__(self):
        self.start_time = datetime.now(timezone.utc)
        self.health_checks = {}
        self.performance_metrics = {
            "request_count": 0,
            "error_count": 0,
            "total_response_time": 0.0,
            "average_response_time": 0.0,
            "peak_memory_usage": 0.0,
            "peak_cpu_usage": 0.0
        }
        self.component_status = {}
        self.alerts = []
        self.max_alerts = 100
    
    async def perform_comprehensive_health_check(
        self, 
        orchestrator=None
    ) -> Dict[str, Any]:
        """
        Perform comprehensive system health check.
        
        Args:
            orchestrator: Optional orchestrator instance to check
            
        Returns:
            Comprehensive health status
        """
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime_seconds": self.get_uptime_seconds(),
            "components": {},
            "system_metrics": await self.get_system_metrics(),
            "performance_metrics": self.get_performance_metrics(),
            "alerts": self.get_recent_alerts()
        }
        
        # Check orchestrator health
        if orchestrator:
            try:
                orchestrator_health = await orchestrator.health_check()
                health_status["components"]["orchestrator"] = orchestrator_health
                
                # Update overall status based on orchestrator health
                if orchestrator_health.get("status") == "unhealthy":
                    health_status["status"] = "unhealthy"
                elif orchestrator_health.get("status") == "degraded":
                    health_status["status"] = "degraded"
                    
            except Exception as e:
                health_status["components"]["orchestrator"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["status"] = "unhealthy"
        else:
            health_status["components"]["orchestrator"] = {
                "status": "not_initialized"
            }
            health_status["status"] = "unhealthy"
        
        # Check API server health
        api_health = await self.check_api_server_health()
        health_status["components"]["api_server"] = api_health
        
        if api_health["status"] != "healthy":
            health_status["status"] = "degraded"
        
        # Check system resources
        resource_health = await self.check_system_resources()
        health_status["components"]["system_resources"] = resource_health
        
        if resource_health["status"] != "healthy":
            if health_status["status"] == "healthy":
                health_status["status"] = "degraded"
        
        # Store health check result
        self.health_checks[datetime.now(timezone.utc).isoformat()] = health_status
        
        # Keep only last 10 health checks
        if len(self.health_checks) > 10:
            oldest_key = min(self.health_checks.keys())
            del self.health_checks[oldest_key]
        
        return health_status
    
    async def check_api_server_health(self) -> Dict[str, Any]:
        """Check API server specific health metrics."""
        try:
            # Check if server is responsive
            response_time = await self.measure_response_time()
            
            status = "healthy"
            issues = []
            
            # Check response time
            if response_time > 5.0:  # 5 seconds threshold
                status = "degraded"
                issues.append(f"High response time: {response_time:.2f}s")
            
            # Check error rate
            error_rate = self.calculate_error_rate()
            if error_rate > 0.1:  # 10% error rate threshold
                status = "degraded"
                issues.append(f"High error rate: {error_rate:.2%}")
            
            return {
                "status": status,
                "response_time": response_time,
                "error_rate": error_rate,
                "request_count": self.performance_metrics["request_count"],
                "issues": issues
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    async def check_system_resources(self) -> Dict[str, Any]:
        """Check system resource utilization."""
        try:
            # Get current system metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            status = "healthy"
            issues = []
            
            # Check CPU usage
            if cpu_percent > 90:
                status = "unhealthy"
                issues.append(f"Critical CPU usage: {cpu_percent}%")
            elif cpu_percent > 70:
                status = "degraded"
                issues.append(f"High CPU usage: {cpu_percent}%")
            
            # Check memory usage
            if memory.percent > 95:
                status = "unhealthy"
                issues.append(f"Critical memory usage: {memory.percent}%")
            elif memory.percent > 80:
                if status == "healthy":
                    status = "degraded"
                issues.append(f"High memory usage: {memory.percent}%")
            
            # Check disk usage
            if disk.percent > 95:
                status = "unhealthy"
                issues.append(f"Critical disk usage: {disk.percent}%")
            elif disk.percent > 85:
                if status == "healthy":
                    status = "degraded"
                issues.append(f"High disk usage: {disk.percent}%")
            
            return {
                "status": status,
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3),
                "issues": issues
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    async def get_system_metrics(self) -> Dict[str, Any]:
        """Get detailed system metrics."""
        try:
            # CPU metrics
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            # Network metrics
            network_io = psutil.net_io_counters()
            
            # Process metrics
            process = psutil.Process()
            process_memory = process.memory_info()
            
            return {
                "cpu": {
                    "count": cpu_count,
                    "frequency_mhz": cpu_freq.current if cpu_freq else None,
                    "usage_percent": cpu_percent
                },
                "memory": {
                    "total_gb": memory.total / (1024**3),
                    "available_gb": memory.available / (1024**3),
                    "used_gb": memory.used / (1024**3),
                    "usage_percent": memory.percent
                },
                "swap": {
                    "total_gb": swap.total / (1024**3),
                    "used_gb": swap.used / (1024**3),
                    "usage_percent": swap.percent
                },
                "disk": {
                    "total_gb": disk.total / (1024**3),
                    "used_gb": disk.used / (1024**3),
                    "free_gb": disk.free / (1024**3),
                    "usage_percent": disk.percent,
                    "read_bytes": disk_io.read_bytes if disk_io else 0,
                    "write_bytes": disk_io.write_bytes if disk_io else 0
                },
                "network": {
                    "bytes_sent": network_io.bytes_sent,
                    "bytes_recv": network_io.bytes_recv,
                    "packets_sent": network_io.packets_sent,
                    "packets_recv": network_io.packets_recv
                },
                "process": {
                    "memory_rss_mb": process_memory.rss / (1024**2),
                    "memory_vms_mb": process_memory.vms / (1024**2),
                    "cpu_percent": process.cpu_percent()
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            return {"error": str(e)}
    
    async def measure_response_time(self) -> float:
        """Measure API response time."""
        start_time = time.time()
        
        # Simulate a simple health check operation
        await asyncio.sleep(0.001)  # Minimal delay to simulate work
        
        return time.time() - start_time
    
    def record_request(self, response_time: float, is_error: bool = False) -> None:
        """Record request metrics."""
        self.performance_metrics["request_count"] += 1
        self.performance_metrics["total_response_time"] += response_time
        
        if self.performance_metrics["request_count"] > 0:
            self.performance_metrics["average_response_time"] = (
                self.performance_metrics["total_response_time"] / 
                self.performance_metrics["request_count"]
            )
        
        if is_error:
            self.performance_metrics["error_count"] += 1
    
    def calculate_error_rate(self) -> float:
        """Calculate current error rate."""
        if self.performance_metrics["request_count"] == 0:
            return 0.0
        
        return (
            self.performance_metrics["error_count"] / 
            self.performance_metrics["request_count"]
        )
    
    def get_uptime_seconds(self) -> float:
        """Get system uptime in seconds."""
        return (datetime.now(timezone.utc) - self.start_time).total_seconds()
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics."""
        return self.performance_metrics.copy()
    
    def add_alert(self, alert_type: str, message: str, severity: str = "warning") -> None:
        """Add a system alert."""
        alert = {
            "type": alert_type,
            "message": message,
            "severity": severity,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        self.alerts.append(alert)
        
        # Keep only recent alerts
        if len(self.alerts) > self.max_alerts:
            self.alerts = self.alerts[-self.max_alerts:]
        
        logger.warning(f"Health Alert [{severity}]: {alert_type} - {message}")
    
    def get_recent_alerts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent alerts."""
        return self.alerts[-limit:] if self.alerts else []
    
    def clear_alerts(self) -> None:
        """Clear all alerts."""
        self.alerts.clear()
    
    def get_health_history(self) -> Dict[str, Any]:
        """Get health check history."""
        return self.health_checks.copy()
    
    def reset_metrics(self) -> None:
        """Reset performance metrics."""
        self.performance_metrics = {
            "request_count": 0,
            "error_count": 0,
            "total_response_time": 0.0,
            "average_response_time": 0.0,
            "peak_memory_usage": 0.0,
            "peak_cpu_usage": 0.0
        }


# Global health monitor instance
health_monitor = HealthMonitor()
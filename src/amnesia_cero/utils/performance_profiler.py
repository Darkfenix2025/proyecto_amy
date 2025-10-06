"""
Performance profiler for monitoring and optimizing system performance.
"""

import time
import psutil
import threading
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict, deque
import asyncio
import functools
import logging

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetric:
    """Performance metric data structure."""
    name: str
    value: float
    timestamp: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProfileResult:
    """Result of performance profiling."""
    function_name: str
    execution_time: float
    memory_usage: float
    call_count: int
    average_time: float
    max_time: float
    min_time: float


class PerformanceProfiler:
    """System performance profiler and monitor."""
    
    def __init__(self, max_metrics_history: int = 1000):
        self.max_metrics_history = max_metrics_history
        self.metrics_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_metrics_history))
        self.function_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "call_count": 0,
            "total_time": 0.0,
            "max_time": 0.0,
            "min_time": float('inf'),
            "memory_usage": []
        })
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
    
    def start_monitoring(self, interval: float = 1.0):
        """Start continuous system monitoring."""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_system,
            args=(interval,),
            daemon=True
        )
        self._monitor_thread.start()
        logger.info("Performance monitoring started")
    
    def stop_monitoring(self):
        """Stop continuous system monitoring."""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)
        logger.info("Performance monitoring stopped")
    
    def _monitor_system(self, interval: float):
        """Monitor system resources continuously."""
        process = psutil.Process()
        
        while self._monitoring:
            try:
                # CPU usage
                cpu_percent = process.cpu_percent()
                self.record_metric("cpu_usage", cpu_percent)
                
                # Memory usage
                memory_info = process.memory_info()
                memory_mb = memory_info.rss / 1024 / 1024
                self.record_metric("memory_usage_mb", memory_mb)
                
                # Memory percentage
                memory_percent = process.memory_percent()
                self.record_metric("memory_percent", memory_percent)
                
                # Thread count
                thread_count = process.num_threads()
                self.record_metric("thread_count", thread_count)
                
                # File descriptors (Unix only)
                try:
                    fd_count = process.num_fds()
                    self.record_metric("file_descriptors", fd_count)
                except (AttributeError, psutil.AccessDenied):
                    pass
                
                time.sleep(interval)
                
            except Exception as e:
                logger.error(f"Error in system monitoring: {e}")
                time.sleep(interval)
    
    def record_metric(self, name: str, value: float, metadata: Optional[Dict[str, Any]] = None):
        """Record a performance metric."""
        metric = PerformanceMetric(
            name=name,
            value=value,
            timestamp=time.time(),
            metadata=metadata or {}
        )
        
        with self._lock:
            self.metrics_history[name].append(metric)
    
    def get_metric_stats(self, name: str) -> Optional[Dict[str, float]]:
        """Get statistics for a specific metric."""
        with self._lock:
            if name not in self.metrics_history:
                return None
            
            values = [m.value for m in self.metrics_history[name]]
            if not values:
                return None
            
            return {
                "count": len(values),
                "average": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "latest": values[-1]
            }
    
    def profile_function(self, func):
        """Decorator to profile function performance."""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            start_memory = psutil.Process().memory_info().rss
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                end_time = time.time()
                end_memory = psutil.Process().memory_info().rss
                
                execution_time = end_time - start_time
                memory_delta = (end_memory - start_memory) / 1024 / 1024  # MB
                
                self._update_function_stats(func.__name__, execution_time, memory_delta)
        
        return wrapper
    
    def profile_async_function(self, func):
        """Decorator to profile async function performance."""
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            start_memory = psutil.Process().memory_info().rss
            
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                end_time = time.time()
                end_memory = psutil.Process().memory_info().rss
                
                execution_time = end_time - start_time
                memory_delta = (end_memory - start_memory) / 1024 / 1024  # MB
                
                self._update_function_stats(func.__name__, execution_time, memory_delta)
        
        return wrapper
    
    def _update_function_stats(self, func_name: str, execution_time: float, memory_delta: float):
        """Update function performance statistics."""
        with self._lock:
            stats = self.function_stats[func_name]
            stats["call_count"] += 1
            stats["total_time"] += execution_time
            stats["max_time"] = max(stats["max_time"], execution_time)
            stats["min_time"] = min(stats["min_time"], execution_time)
            stats["memory_usage"].append(memory_delta)
            
            # Keep only recent memory usage data
            if len(stats["memory_usage"]) > 100:
                stats["memory_usage"] = stats["memory_usage"][-100:]
    
    def get_function_profile(self, func_name: str) -> Optional[ProfileResult]:
        """Get performance profile for a specific function."""
        with self._lock:
            if func_name not in self.function_stats:
                return None
            
            stats = self.function_stats[func_name]
            if stats["call_count"] == 0:
                return None
            
            return ProfileResult(
                function_name=func_name,
                execution_time=stats["total_time"],
                memory_usage=sum(stats["memory_usage"]) / len(stats["memory_usage"]) if stats["memory_usage"] else 0,
                call_count=stats["call_count"],
                average_time=stats["total_time"] / stats["call_count"],
                max_time=stats["max_time"],
                min_time=stats["min_time"] if stats["min_time"] != float('inf') else 0
            )
    
    def get_all_profiles(self) -> List[ProfileResult]:
        """Get performance profiles for all functions."""
        profiles = []
        for func_name in self.function_stats:
            profile = self.get_function_profile(func_name)
            if profile:
                profiles.append(profile)
        
        return sorted(profiles, key=lambda p: p.total_time, reverse=True)
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        report = {
            "timestamp": time.time(),
            "system_metrics": {},
            "function_profiles": [],
            "recommendations": []
        }
        
        # System metrics
        for metric_name in self.metrics_history:
            stats = self.get_metric_stats(metric_name)
            if stats:
                report["system_metrics"][metric_name] = stats
        
        # Function profiles
        profiles = self.get_all_profiles()
        report["function_profiles"] = [
            {
                "name": p.function_name,
                "call_count": p.call_count,
                "total_time": p.execution_time,
                "average_time": p.average_time,
                "max_time": p.max_time,
                "memory_usage": p.memory_usage
            }
            for p in profiles
        ]
        
        # Generate recommendations
        report["recommendations"] = self._generate_recommendations(profiles)
        
        return report
    
    def _generate_recommendations(self, profiles: List[ProfileResult]) -> List[str]:
        """Generate performance optimization recommendations."""
        recommendations = []
        
        # Check for slow functions
        slow_functions = [p for p in profiles if p.average_time > 1.0]
        if slow_functions:
            recommendations.append(
                f"Consider optimizing slow functions: {', '.join(p.function_name for p in slow_functions[:3])}"
            )
        
        # Check for memory-intensive functions
        memory_intensive = [p for p in profiles if p.memory_usage > 10.0]  # > 10MB
        if memory_intensive:
            recommendations.append(
                f"Consider optimizing memory usage in: {', '.join(p.function_name for p in memory_intensive[:3])}"
            )
        
        # Check for frequently called functions
        frequent_functions = [p for p in profiles if p.call_count > 100]
        if frequent_functions:
            recommendations.append(
                f"Consider caching results for frequently called functions: {', '.join(p.function_name for p in frequent_functions[:3])}"
            )
        
        # Check system metrics
        memory_stats = self.get_metric_stats("memory_percent")
        if memory_stats and memory_stats["average"] > 80:
            recommendations.append("High memory usage detected - consider memory optimization")
        
        cpu_stats = self.get_metric_stats("cpu_usage")
        if cpu_stats and cpu_stats["average"] > 80:
            recommendations.append("High CPU usage detected - consider performance optimization")
        
        return recommendations


# Global profiler instance
profiler = PerformanceProfiler()


def profile(func):
    """Decorator for profiling functions."""
    return profiler.profile_function(func)


def profile_async(func):
    """Decorator for profiling async functions."""
    return profiler.profile_async_function(func)
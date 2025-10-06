"""
Tests for performance optimizations and monitoring.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch, MagicMock

from amnesia_cero.utils.performance_profiler import PerformanceProfiler, profile, profile_async
from amnesia_cero.utils.cache_manager import CacheManager, LRUCache, cached, cached_async
from amnesia_cero.utils.performance_monitor import PerformanceMonitor, AlertLevel
from amnesia_cero.utils.performance_optimizer import PerformanceOptimizer


class TestPerformanceProfiler:
    """Test performance profiler functionality."""
    
    def test_profiler_initialization(self):
        """Test profiler initialization."""
        profiler = PerformanceProfiler(max_metrics_history=100)
        assert profiler.max_metrics_history == 100
        assert len(profiler.metrics_history) == 0
        assert len(profiler.function_stats) == 0
    
    def test_record_metric(self):
        """Test metric recording."""
        profiler = PerformanceProfiler()
        
        profiler.record_metric("test_metric", 42.0, {"source": "test"})
        
        stats = profiler.get_metric_stats("test_metric")
        assert stats is not None
        assert stats["count"] == 1
        assert stats["average"] == 42.0
        assert stats["latest"] == 42.0
    
    def test_function_profiling_decorator(self):
        """Test function profiling decorator."""
        profiler = PerformanceProfiler()
        
        @profiler.profile_function
        def test_function(x, y):
            time.sleep(0.01)  # Small delay
            return x + y
        
        result = test_function(1, 2)
        assert result == 3
        
        profile_result = profiler.get_function_profile("test_function")
        assert profile_result is not None
        assert profile_result.call_count == 1
        assert profile_result.execution_time > 0
    
    @pytest.mark.asyncio
    async def test_async_function_profiling(self):
        """Test async function profiling decorator."""
        profiler = PerformanceProfiler()
        
        @profiler.profile_async_function
        async def async_test_function(x):
            await asyncio.sleep(0.01)
            return x * 2
        
        result = await async_test_function(5)
        assert result == 10
        
        profile_result = profiler.get_function_profile("async_test_function")
        assert profile_result is not None
        assert profile_result.call_count == 1
        assert profile_result.execution_time > 0
    
    def test_performance_report_generation(self):
        """Test performance report generation."""
        profiler = PerformanceProfiler()
        
        # Add some test data
        profiler.record_metric("cpu_usage", 50.0)
        profiler.record_metric("memory_usage", 75.0)
        
        @profiler.profile_function
        def test_func():
            return "test"
        
        test_func()
        
        report = profiler.generate_report()
        
        assert "timestamp" in report
        assert "system_metrics" in report
        assert "function_profiles" in report
        assert "recommendations" in report
        
        assert "cpu_usage" in report["system_metrics"]
        assert len(report["function_profiles"]) == 1


class TestCacheManager:
    """Test cache manager functionality."""
    
    def test_lru_cache_basic_operations(self):
        """Test basic LRU cache operations."""
        cache = LRUCache(max_size=3)
        
        # Test set and get
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Test miss
        assert cache.get("nonexistent") is None
        
        # Test eviction
        cache.set("key2", "value2")
        cache.set("key3", "value3")
        cache.set("key4", "value4")  # Should evict key1
        
        assert cache.get("key1") is None
        assert cache.get("key4") == "value4"
        assert cache.size() == 3
    
    def test_cache_ttl(self):
        """Test cache TTL functionality."""
        cache = LRUCache(max_size=10, default_ttl=0.1)  # 100ms TTL
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Wait for expiration
        time.sleep(0.15)
        assert cache.get("key1") is None
    
    def test_cache_stats(self):
        """Test cache statistics."""
        cache = LRUCache(max_size=10)
        
        # Generate some hits and misses
        cache.set("key1", "value1")
        cache.get("key1")  # Hit
        cache.get("key2")  # Miss
        
        stats = cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["hit_rate"] == 0.5
    
    def test_cached_decorator(self):
        """Test cached decorator."""
        call_count = 0
        
        @cached(cache_name="test_cache", ttl=1.0)
        def expensive_function(x):
            nonlocal call_count
            call_count += 1
            return x * 2
        
        # First call should execute function
        result1 = expensive_function(5)
        assert result1 == 10
        assert call_count == 1
        
        # Second call should use cache
        result2 = expensive_function(5)
        assert result2 == 10
        assert call_count == 1  # Function not called again
        
        # Different argument should execute function
        result3 = expensive_function(10)
        assert result3 == 20
        assert call_count == 2
    
    @pytest.mark.asyncio
    async def test_cached_async_decorator(self):
        """Test async cached decorator."""
        call_count = 0
        
        @cached_async(cache_name="async_test_cache", ttl=1.0)
        async def async_expensive_function(x):
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.01)
            return x * 3
        
        # First call should execute function
        result1 = await async_expensive_function(5)
        assert result1 == 15
        assert call_count == 1
        
        # Second call should use cache
        result2 = await async_expensive_function(5)
        assert result2 == 15
        assert call_count == 1  # Function not called again


class TestPerformanceMonitor:
    """Test performance monitor functionality."""
    
    def test_monitor_initialization(self):
        """Test monitor initialization."""
        monitor = PerformanceMonitor()
        assert len(monitor.thresholds) > 0
        assert not monitor.monitoring
    
    @pytest.mark.asyncio
    async def test_alert_handling(self):
        """Test alert handling."""
        monitor = PerformanceMonitor()
        alerts_received = []
        
        def test_alert_handler(alert):
            alerts_received.append(alert)
        
        monitor.add_alert_handler(test_alert_handler)
        
        # Simulate an alert
        from amnesia_cero.utils.performance_monitor import PerformanceAlert
        test_alert = PerformanceAlert(
            level=AlertLevel.WARNING,
            metric="test_metric",
            value=85.0,
            threshold=80.0,
            message="Test alert"
        )
        
        await monitor._handle_alert(test_alert)
        
        assert len(alerts_received) == 1
        assert alerts_received[0].metric == "test_metric"
    
    def test_system_health_status(self):
        """Test system health status generation."""
        monitor = PerformanceMonitor()
        
        health = monitor.get_system_health()
        
        assert "status" in health
        assert "timestamp" in health
        assert "metrics" in health
        assert "alerts" in health
        assert "cache_stats" in health
        assert "recommendations" in health


class TestPerformanceOptimizer:
    """Test performance optimizer functionality."""
    
    def test_optimizer_initialization(self):
        """Test optimizer initialization."""
        optimizer = PerformanceOptimizer()
        assert not optimizer.running
        assert optimizer.config is not None
    
    @pytest.mark.asyncio
    async def test_optimization_lifecycle(self):
        """Test optimization start/stop lifecycle."""
        optimizer = PerformanceOptimizer()
        
        # Start optimization
        await optimizer.start_optimization()
        assert optimizer.running
        
        # Stop optimization
        await optimizer.stop_optimization()
        assert not optimizer.running
    
    def test_optimization_status(self):
        """Test optimization status reporting."""
        optimizer = PerformanceOptimizer()
        
        status = optimizer.get_optimization_status()
        
        assert "running" in status
        assert "config" in status
        assert "cache_stats" in status
        assert "system_health" in status
    
    @pytest.mark.asyncio
    async def test_workload_optimization(self):
        """Test workload-specific optimization."""
        optimizer = PerformanceOptimizer()
        
        # Test different workload optimizations
        await optimizer.optimize_for_workload("high_throughput")
        await optimizer.optimize_for_workload("low_latency")
        await optimizer.optimize_for_workload("memory_constrained")
        
        # Should not raise exceptions


class TestIntegratedPerformanceSystem:
    """Test integrated performance system."""
    
    @pytest.mark.asyncio
    async def test_full_performance_system(self):
        """Test the full performance system integration."""
        # Initialize components
        profiler = PerformanceProfiler()
        cache_manager = CacheManager()
        monitor = PerformanceMonitor()
        optimizer = PerformanceOptimizer()
        
        try:
            # Start all components
            profiler.start_monitoring()
            monitor.start_monitoring()
            await optimizer.start_optimization()
            
            # Simulate some work
            @profile
            @cached(cache_name="integration_test")
            def test_work_function(x):
                time.sleep(0.01)
                return x * 2
            
            # Execute work
            for i in range(10):
                result = test_work_function(i)
                assert result == i * 2
            
            # Check that profiling worked
            profile_result = profiler.get_function_profile("test_work_function")
            assert profile_result is not None
            assert profile_result.call_count == 10
            
            # Check that caching worked
            cache_stats = cache_manager.get_cache("integration_test").get_stats()
            assert cache_stats["hits"] > 0 or cache_stats["misses"] > 0
            
            # Check system health
            health = monitor.get_system_health()
            assert health["status"] in ["healthy", "warning", "critical"]
            
        finally:
            # Clean up
            profiler.stop_monitoring()
            monitor.stop_monitoring()
            await optimizer.stop_optimization()
    
    def test_performance_decorators_integration(self):
        """Test integration of performance decorators."""
        
        @profile
        @cached(cache_name="decorator_test", ttl=1.0)
        def decorated_function(x, y):
            time.sleep(0.01)
            return x + y
        
        # First call - should be profiled and cached
        result1 = decorated_function(1, 2)
        assert result1 == 3
        
        # Second call - should use cache and still be profiled
        result2 = decorated_function(1, 2)
        assert result2 == 3
        
        # Verify profiling worked
        from amnesia_cero.utils.performance_profiler import profiler
        profile_result = profiler.get_function_profile("decorated_function")
        assert profile_result is not None
        assert profile_result.call_count >= 2
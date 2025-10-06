"""
Performance optimization service that coordinates all performance improvements.
"""

import asyncio
import gc
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
import psutil

from .performance_profiler import profiler
from .performance_monitor import performance_monitor
from .cache_manager import cache_manager

logger = logging.getLogger(__name__)


class PerformanceOptimizer:
    """Central performance optimization coordinator."""
    
    def __init__(self, config_file: Optional[Path] = None):
        self.config_file = config_file or Path("config/performance_config.json")
        self.config = self._load_config()
        self.optimization_task: Optional[asyncio.Task] = None
        self.running = False
    
    def _load_config(self) -> Dict[str, Any]:
        """Load performance optimization configuration."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                logger.info(f"Loaded performance config from {self.config_file}")
                return config
            else:
                logger.warning(f"Config file not found: {self.config_file}, using defaults")
                return self._get_default_config()
        except Exception as e:
            logger.error(f"Failed to load performance config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default performance configuration."""
        return {
            "cache_settings": {
                "vector_search_cache": {"max_size": 500, "ttl": 3600, "enabled": True},
                "context_cache": {"max_size": 200, "ttl": 1800, "enabled": True},
                "default_cache": {"max_size": 1000, "ttl": 7200, "enabled": True}
            },
            "optimization_settings": {
                "thread_pool_size": 4,
                "batch_size": 10,
                "embedding_cache_size": 1000,
                "max_context_tokens": 4000,
                "cleanup_interval": 300,
                "profiling_enabled": True,
                "monitoring_enabled": True
            },
            "memory_optimization": {
                "vector_search_batch_size": 5,
                "context_compression_threshold": 8000,
                "memory_cleanup_interval": 600,
                "gc_threshold": 0.8
            }
        }
    
    async def start_optimization(self):
        """Start performance optimization services."""
        if self.running:
            return
        
        self.running = True
        
        # Start profiling if enabled
        if self.config["optimization_settings"]["profiling_enabled"]:
            profiler.start_monitoring()
        
        # Start performance monitoring if enabled
        if self.config["optimization_settings"]["monitoring_enabled"]:
            performance_monitor.start_monitoring()
        
        # Start cache cleanup
        cache_manager.start_cleanup_task()
        
        # Start optimization loop
        self.optimization_task = asyncio.create_task(self._optimization_loop())
        
        logger.info("Performance optimization started")
    
    async def stop_optimization(self):
        """Stop performance optimization services."""
        self.running = False
        
        # Stop profiling
        profiler.stop_monitoring()
        
        # Stop monitoring
        performance_monitor.stop_monitoring()
        
        # Stop cache cleanup
        cache_manager.stop_cleanup_task()
        
        # Stop optimization loop
        if self.optimization_task and not self.optimization_task.done():
            self.optimization_task.cancel()
        
        logger.info("Performance optimization stopped")
    
    async def _optimization_loop(self):
        """Main optimization loop."""
        cleanup_interval = self.config["optimization_settings"]["cleanup_interval"]
        memory_cleanup_interval = self.config["memory_optimization"]["memory_cleanup_interval"]
        
        last_memory_cleanup = 0
        
        while self.running:
            try:
                current_time = asyncio.get_event_loop().time()
                
                # Regular cleanup
                await self._perform_regular_cleanup()
                
                # Memory cleanup (less frequent)
                if current_time - last_memory_cleanup > memory_cleanup_interval:
                    await self._perform_memory_cleanup()
                    last_memory_cleanup = current_time
                
                # Apply dynamic optimizations
                await self._apply_dynamic_optimizations()
                
                await asyncio.sleep(cleanup_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in optimization loop: {e}")
                await asyncio.sleep(cleanup_interval)
    
    async def _perform_regular_cleanup(self):
        """Perform regular cleanup operations."""
        try:
            # Clean up expired cache entries
            cleanup_results = cache_manager.cleanup_all_caches()
            if any(count > 0 for count in cleanup_results.values()):
                logger.debug(f"Cache cleanup: {cleanup_results}")
            
            # Clean up old performance metrics
            self._cleanup_old_metrics()
            
        except Exception as e:
            logger.error(f"Error in regular cleanup: {e}")
    
    async def _perform_memory_cleanup(self):
        """Perform memory cleanup operations."""
        try:
            # Check memory usage
            process = psutil.Process()
            memory_percent = process.memory_percent()
            gc_threshold = self.config["memory_optimization"]["gc_threshold"]
            
            if memory_percent > gc_threshold * 100:
                logger.info(f"High memory usage ({memory_percent:.1f}%), triggering garbage collection")
                
                # Force garbage collection
                collected = gc.collect()
                logger.debug(f"Garbage collection freed {collected} objects")
                
                # Clear some caches if memory is still high
                new_memory_percent = process.memory_percent()
                if new_memory_percent > gc_threshold * 100:
                    logger.warning(f"Memory still high ({new_memory_percent:.1f}%), clearing caches")
                    await self._emergency_cache_cleanup()
            
        except Exception as e:
            logger.error(f"Error in memory cleanup: {e}")
    
    async def _emergency_cache_cleanup(self):
        """Emergency cache cleanup when memory is critically high."""
        try:
            # Clear least important caches first
            cache_manager.get_cache("default").clear()
            
            # If still high, clear more caches
            process = psutil.Process()
            if process.memory_percent() > 90:
                cache_manager.clear_all_caches()
                logger.warning("Emergency cache cleanup performed")
            
        except Exception as e:
            logger.error(f"Error in emergency cache cleanup: {e}")
    
    def _cleanup_old_metrics(self):
        """Clean up old performance metrics."""
        try:
            # This would clean up old metrics from profiler
            # Implementation depends on profiler's internal structure
            pass
        except Exception as e:
            logger.error(f"Error cleaning up old metrics: {e}")
    
    async def _apply_dynamic_optimizations(self):
        """Apply dynamic optimizations based on current performance."""
        try:
            # Get current system health
            health = performance_monitor.get_system_health()
            
            # Adjust cache sizes based on memory usage
            memory_percent = health["metrics"].get("memory_percent", 0)
            if memory_percent > 80:
                await self._reduce_cache_sizes()
            elif memory_percent < 50:
                await self._increase_cache_sizes()
            
            # Adjust thread pool size based on CPU usage
            cpu_usage = health["metrics"].get("cpu_usage", 0)
            if cpu_usage > 90:
                await self._reduce_thread_pool_size()
            elif cpu_usage < 30:
                await self._increase_thread_pool_size()
            
        except Exception as e:
            logger.error(f"Error applying dynamic optimizations: {e}")
    
    async def _reduce_cache_sizes(self):
        """Reduce cache sizes to free memory."""
        try:
            # Reduce cache sizes by 25%
            for cache_name, cache in cache_manager.caches.items():
                current_size = cache.max_size
                new_size = max(50, int(current_size * 0.75))  # Minimum 50 entries
                cache.max_size = new_size
                
                # Clear excess entries
                while cache.size() > new_size:
                    oldest_key = next(iter(cache._cache))
                    cache.delete(oldest_key)
            
            logger.debug("Reduced cache sizes due to high memory usage")
            
        except Exception as e:
            logger.error(f"Error reducing cache sizes: {e}")
    
    async def _increase_cache_sizes(self):
        """Increase cache sizes when memory is available."""
        try:
            # Increase cache sizes by 25% up to configured maximum
            config_cache_settings = self.config["cache_settings"]
            
            for cache_name, cache in cache_manager.caches.items():
                if cache_name in config_cache_settings:
                    max_configured = config_cache_settings[cache_name]["max_size"]
                    current_size = cache.max_size
                    new_size = min(max_configured, int(current_size * 1.25))
                    
                    if new_size > current_size:
                        cache.max_size = new_size
            
            logger.debug("Increased cache sizes due to available memory")
            
        except Exception as e:
            logger.error(f"Error increasing cache sizes: {e}")
    
    async def _reduce_thread_pool_size(self):
        """Reduce thread pool size to reduce CPU usage."""
        # This would require modifying the thread pool in vector memory
        # Implementation depends on how thread pools are managed
        logger.debug("Would reduce thread pool size due to high CPU usage")
    
    async def _increase_thread_pool_size(self):
        """Increase thread pool size when CPU is available."""
        # This would require modifying the thread pool in vector memory
        # Implementation depends on how thread pools are managed
        logger.debug("Would increase thread pool size due to available CPU")
    
    def get_optimization_status(self) -> Dict[str, Any]:
        """Get current optimization status."""
        return {
            "running": self.running,
            "config": self.config,
            "profiler_active": profiler._monitoring,
            "monitor_active": performance_monitor.monitoring,
            "cache_stats": cache_manager.get_all_stats(),
            "system_health": performance_monitor.get_system_health()
        }
    
    async def optimize_for_workload(self, workload_type: str):
        """Optimize system for specific workload type."""
        try:
            if workload_type == "high_throughput":
                # Optimize for high throughput
                await self._optimize_for_throughput()
            elif workload_type == "low_latency":
                # Optimize for low latency
                await self._optimize_for_latency()
            elif workload_type == "memory_constrained":
                # Optimize for memory constraints
                await self._optimize_for_memory()
            else:
                logger.warning(f"Unknown workload type: {workload_type}")
        
        except Exception as e:
            logger.error(f"Error optimizing for workload {workload_type}: {e}")
    
    async def _optimize_for_throughput(self):
        """Optimize system for high throughput."""
        # Increase cache sizes
        await self._increase_cache_sizes()
        
        # Increase batch sizes
        # This would require modifying batch processing logic
        
        logger.info("Optimized for high throughput workload")
    
    async def _optimize_for_latency(self):
        """Optimize system for low latency."""
        # Reduce cache TTL for fresher data
        for cache in cache_manager.caches.values():
            cache.default_ttl = min(cache.default_ttl or 3600, 1800)  # Max 30 minutes
        
        logger.info("Optimized for low latency workload")
    
    async def _optimize_for_memory(self):
        """Optimize system for memory-constrained environments."""
        # Reduce cache sizes
        await self._reduce_cache_sizes()
        
        # Force garbage collection
        gc.collect()
        
        logger.info("Optimized for memory-constrained workload")


# Global performance optimizer instance
performance_optimizer = PerformanceOptimizer()
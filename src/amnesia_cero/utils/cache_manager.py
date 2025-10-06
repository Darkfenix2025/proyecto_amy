"""
Caching system for frequently accessed data to improve performance.
"""

import time
import asyncio
import hashlib
import pickle
from typing import Any, Optional, Dict, Callable, Union
from dataclasses import dataclass
from collections import OrderedDict
import threading
import logging

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Cache entry with metadata."""
    value: Any
    timestamp: float
    access_count: int = 0
    last_access: float = 0.0
    ttl: Optional[float] = None
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired."""
        if self.ttl is None:
            return False
        return time.time() - self.timestamp > self.ttl
    
    def access(self):
        """Mark entry as accessed."""
        self.access_count += 1
        self.last_access = time.time()


class LRUCache:
    """Thread-safe LRU cache implementation."""
    
    def __init__(self, max_size: int = 1000, default_ttl: Optional[float] = None):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
        self._stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "expired": 0
        }
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        with self._lock:
            if key not in self._cache:
                self._stats["misses"] += 1
                return None
            
            entry = self._cache[key]
            
            # Check if expired
            if entry.is_expired():
                del self._cache[key]
                self._stats["expired"] += 1
                self._stats["misses"] += 1
                return None
            
            # Move to end (most recently used)
            self._cache.move_to_end(key)
            entry.access()
            self._stats["hits"] += 1
            
            return entry.value
    
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set value in cache."""
        with self._lock:
            # Use default TTL if not specified
            if ttl is None:
                ttl = self.default_ttl
            
            # Create cache entry
            entry = CacheEntry(
                value=value,
                timestamp=time.time(),
                ttl=ttl
            )
            
            # Add to cache
            self._cache[key] = entry
            self._cache.move_to_end(key)
            
            # Evict if over capacity
            while len(self._cache) > self.max_size:
                oldest_key = next(iter(self._cache))
                del self._cache[oldest_key]
                self._stats["evictions"] += 1
    
    def delete(self, key: str) -> bool:
        """Delete key from cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            self._cache.clear()
    
    def size(self) -> int:
        """Get current cache size."""
        with self._lock:
            return len(self._cache)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self._stats["hits"] + self._stats["misses"]
            hit_rate = self._stats["hits"] / total_requests if total_requests > 0 else 0
            
            return {
                **self._stats,
                "size": len(self._cache),
                "max_size": self.max_size,
                "hit_rate": hit_rate,
                "total_requests": total_requests
            }
    
    def cleanup_expired(self) -> int:
        """Remove expired entries and return count."""
        with self._lock:
            expired_keys = []
            for key, entry in self._cache.items():
                if entry.is_expired():
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self._cache[key]
            
            self._stats["expired"] += len(expired_keys)
            return len(expired_keys)


class CacheManager:
    """Central cache manager for the application."""
    
    def __init__(self):
        self.caches: Dict[str, LRUCache] = {}
        self._lock = threading.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None
        self._cleanup_interval = 300  # 5 minutes
    
    def get_cache(self, name: str, max_size: int = 1000, default_ttl: Optional[float] = None) -> LRUCache:
        """Get or create a named cache."""
        with self._lock:
            if name not in self.caches:
                self.caches[name] = LRUCache(max_size=max_size, default_ttl=default_ttl)
            return self.caches[name]
    
    def start_cleanup_task(self):
        """Start background cleanup task."""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
    
    def stop_cleanup_task(self):
        """Stop background cleanup task."""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
    
    async def _cleanup_loop(self):
        """Background cleanup loop."""
        while True:
            try:
                await asyncio.sleep(self._cleanup_interval)
                self.cleanup_all_caches()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cache cleanup: {e}")
    
    def cleanup_all_caches(self) -> Dict[str, int]:
        """Cleanup expired entries in all caches."""
        results = {}
        with self._lock:
            for name, cache in self.caches.items():
                expired_count = cache.cleanup_expired()
                results[name] = expired_count
                if expired_count > 0:
                    logger.debug(f"Cleaned up {expired_count} expired entries from cache '{name}'")
        return results
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all caches."""
        with self._lock:
            return {name: cache.get_stats() for name, cache in self.caches.items()}
    
    def clear_all_caches(self):
        """Clear all caches."""
        with self._lock:
            for cache in self.caches.values():
                cache.clear()


# Global cache manager instance
cache_manager = CacheManager()


def cache_key(*args, **kwargs) -> str:
    """Generate cache key from arguments."""
    # Create a string representation of arguments
    key_data = str(args) + str(sorted(kwargs.items()))
    # Hash to create consistent key
    return hashlib.md5(key_data.encode()).hexdigest()


def cached(cache_name: str = "default", ttl: Optional[float] = None, max_size: int = 1000):
    """Decorator for caching function results."""
    def decorator(func: Callable):
        cache = cache_manager.get_cache(cache_name, max_size=max_size, default_ttl=ttl)
        
        def wrapper(*args, **kwargs):
            # Generate cache key
            key = f"{func.__name__}:{cache_key(*args, **kwargs)}"
            
            # Try to get from cache
            result = cache.get(key)
            if result is not None:
                return result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache.set(key, result, ttl=ttl)
            return result
        
        return wrapper
    return decorator


def cached_async(cache_name: str = "default", ttl: Optional[float] = None, max_size: int = 1000):
    """Decorator for caching async function results."""
    def decorator(func: Callable):
        cache = cache_manager.get_cache(cache_name, max_size=max_size, default_ttl=ttl)
        
        async def wrapper(*args, **kwargs):
            # Generate cache key
            key = f"{func.__name__}:{cache_key(*args, **kwargs)}"
            
            # Try to get from cache
            result = cache.get(key)
            if result is not None:
                return result
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            cache.set(key, result, ttl=ttl)
            return result
        
        return wrapper
    return decorator


class VectorSearchCache:
    """Specialized cache for vector search results."""
    
    def __init__(self, max_size: int = 500, ttl: float = 3600):  # 1 hour TTL
        self.cache = LRUCache(max_size=max_size, default_ttl=ttl)
    
    def get_search_results(self, query: str, top_k: int, collection: str) -> Optional[Any]:
        """Get cached search results."""
        key = f"vector_search:{collection}:{query}:{top_k}"
        return self.cache.get(key)
    
    def set_search_results(self, query: str, top_k: int, collection: str, results: Any):
        """Cache search results."""
        key = f"vector_search:{collection}:{query}:{top_k}"
        self.cache.set(key, results)
    
    def invalidate_collection(self, collection: str):
        """Invalidate all cached results for a collection."""
        # This is a simple implementation - in production, you might want
        # a more sophisticated approach
        keys_to_delete = []
        for key in self.cache._cache.keys():
            if key.startswith(f"vector_search:{collection}:"):
                keys_to_delete.append(key)
        
        for key in keys_to_delete:
            self.cache.delete(key)


class ContextCache:
    """Specialized cache for context injection results."""
    
    def __init__(self, max_size: int = 200, ttl: float = 1800):  # 30 minutes TTL
        self.cache = LRUCache(max_size=max_size, default_ttl=ttl)
    
    def get_context(self, user_message: str, session_id: str) -> Optional[str]:
        """Get cached context for a message."""
        key = f"context:{session_id}:{cache_key(user_message)}"
        return self.cache.get(key)
    
    def set_context(self, user_message: str, session_id: str, context: str):
        """Cache context for a message."""
        key = f"context:{session_id}:{cache_key(user_message)}"
        self.cache.set(key, context)
    
    def invalidate_session(self, session_id: str):
        """Invalidate all cached context for a session."""
        keys_to_delete = []
        for key in self.cache._cache.keys():
            if key.startswith(f"context:{session_id}:"):
                keys_to_delete.append(key)
        
        for key in keys_to_delete:
            self.cache.delete(key)


# Specialized cache instances
vector_search_cache = VectorSearchCache()
context_cache = ContextCache()
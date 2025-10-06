"""
Specialized embedding cache for vector operations.
"""

import hashlib
import threading
from typing import List, Optional, Dict, Any
from collections import OrderedDict
import time

class EmbeddingCache:
    """Cache especializado para embeddings."""
    
    def __init__(self, max_size: int = 1000, ttl: float = 3600):
        self.max_size = max_size
        self.ttl = ttl
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._lock = threading.RLock()
    
    def _generate_key(self, text: str) -> str:
        """Generate cache key from text."""
        return hashlib.md5(text.encode()).hexdigest()
    
    def get(self, text: str) -> Optional[List[float]]:
        """Get embedding from cache."""
        key = self._generate_key(text)
        
        with self._lock:
            if key not in self._cache:
                return None
            
            entry = self._cache[key]
            
            # Check if expired
            if time.time() - entry['timestamp'] > self.ttl:
                del self._cache[key]
                return None
            
            # Move to end (LRU)
            self._cache.move_to_end(key)
            entry['hits'] += 1
            
            return entry['embedding']
    
    def set(self, text: str, embedding: List[float]):
        """Set embedding in cache."""
        key = self._generate_key(text)
        
        with self._lock:
            # Add to cache
            self._cache[key] = {
                'embedding': embedding,
                'timestamp': time.time(),
                'hits': 0
            }
            
            # Move to end
            self._cache.move_to_end(key)
            
            # Evict if over capacity
            while len(self._cache) > self.max_size:
                oldest_key = next(iter(self._cache))
                del self._cache[oldest_key]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_hits = sum(entry['hits'] for entry in self._cache.values())
            return {
                'size': len(self._cache),
                'max_size': self.max_size,
                'total_hits': total_hits,
                'hit_rate': total_hits / max(1, len(self._cache))
            }

# Global embedding cache instance
embedding_cache = EmbeddingCache()

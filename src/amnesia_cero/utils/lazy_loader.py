"""
Lazy loader for heavy components.
"""

import threading
from typing import Any, Dict, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class LazyLoader:
    """Lazy loader for expensive components."""
    
    def __init__(self):
        self._instances: Dict[str, Any] = {}
        self._factories: Dict[str, Callable] = {}
        self._locks: Dict[str, threading.Lock] = {}
    
    def register(self, name: str, factory: Callable):
        """Register a factory for lazy loading."""
        self._factories[name] = factory
        self._locks[name] = threading.Lock()
        logger.debug(f"Registered lazy loader for {name}")
    
    def get(self, name: str) -> Any:
        """Get instance with lazy loading."""
        if name not in self._instances:
            with self._locks[name]:
                if name not in self._instances:  # Double-check locking
                    logger.info(f"Lazy loading {name}...")
                    self._instances[name] = self._factories[name]()
                    logger.info(f"Lazy loaded {name}")
        
        return self._instances[name]
    
    def clear(self, name: Optional[str] = None):
        """Clear cached instances."""
        if name:
            if name in self._instances:
                del self._instances[name]
        else:
            self._instances.clear()


# Global lazy loader
lazy_loader = LazyLoader()

"""
Logging configuration and utilities for Amnesia Cero system.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from amnesia_cero.config.settings import get_settings


def setup_logging(
    log_level: Optional[str] = None,
    log_file: Optional[Path] = None,
    format_string: Optional[str] = None
) -> logging.Logger:
    """
    Set up logging configuration for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path for logging output
        format_string: Custom format string for log messages
    
    Returns:
        Configured logger instance
    """
    settings = get_settings()
    
    # Use provided values or defaults from settings
    level = log_level or settings.log_level
    log_path = log_file or (settings.logs_dir / "amnesia_cero.log")
    
    # Default format string
    if format_string is None:
        format_string = (
            "%(asctime)s - %(name)s - %(levelname)s - "
            "%(filename)s:%(lineno)d - %(message)s"
        )
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=format_string,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_path, encoding='utf-8')
        ]
    )
    
    # Get logger for the application
    logger = logging.getLogger("amnesia_cero")
    
    # Set specific log levels for external libraries
    logging.getLogger("chromadb").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    
    logger.info(f"Logging initialized - Level: {level}, File: {log_path}")
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.
    
    Args:
        name: Name of the module/component
    
    Returns:
        Logger instance
    """
    return logging.getLogger(f"amnesia_cero.{name}")


# Initialize default logger
logger = setup_logging()
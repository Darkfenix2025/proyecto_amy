"""
Main entry point for the Amnesia Cero system.
"""

import argparse
import sys
from pathlib import Path

from amnesia_cero.config.settings import get_settings
from amnesia_cero.utils.logging import setup_logging, get_logger


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(description="Amnesia Cero - Sistema Conversacional")
    parser.add_argument(
        "--config", 
        type=Path, 
        help="Path to configuration file"
    )
    parser.add_argument(
        "--log-level", 
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set logging level"
    )
    parser.add_argument(
        "--host", 
        default="localhost",
        help="API server host"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=8000,
        help="API server port"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging(log_level=args.log_level)
    logger.info("Starting Amnesia Cero system...")
    
    try:
        # Get settings
        settings = get_settings()
        
        # Override settings with command line arguments
        if args.host:
            settings.api_host = args.host
        if args.port:
            settings.api_port = args.port
            
        logger.info(f"Configuration loaded - Host: {settings.api_host}, Port: {settings.api_port}")
        
        # Import and start the API server
        from amnesia_cero.api.server import start_server
        start_server(settings)
        
    except KeyboardInterrupt:
        logger.info("Shutting down Amnesia Cero system...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Failed to start system: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
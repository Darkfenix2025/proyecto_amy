#!/usr/bin/env python3
"""
Script de inicio optimizado para Amnesia Cero.
Incluye todas las optimizaciones de performance.
"""

import asyncio
import sys
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.api.server import app
from amnesia_cero.utils.performance_optimizer import performance_optimizer
from amnesia_cero.utils.cache_manager import cache_manager
import uvicorn

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def start_optimized_system():
    """Inicia el sistema con todas las optimizaciones."""
    logger.info("🚀 Iniciando Amnesia Cero - Modo Optimizado")
    
    try:
        # 1. Start performance optimization services
        logger.info("Iniciando servicios de optimización...")
        await performance_optimizer.start_optimization()
        
        # 2. Start cache cleanup
        logger.info("Iniciando gestión de cache...")
        cache_manager.start_cleanup_task()
        
        # 3. Optimize for low latency workload
        logger.info("Optimizando para baja latencia...")
        await performance_optimizer.optimize_for_workload("low_latency")
        
        logger.info("✅ Sistema optimizado iniciado correctamente")
        
        # 4. Start the API server
        logger.info("Iniciando servidor API...")
        config = uvicorn.Config(
            app, 
            host="0.0.0.0", 
            port=8000,
            log_level="info",
            # Performance optimizations
            workers=1,  # Single worker for better memory management
            loop="asyncio",
            http="httptools",
            lifespan="on"
        )
        server = uvicorn.Server(config)
        await server.serve()
        
    except Exception as e:
        logger.error(f"Error iniciando sistema optimizado: {e}")
        sys.exit(1)
    finally:
        # Cleanup
        await performance_optimizer.stop_optimization()
        cache_manager.stop_cleanup_task()


def main():
    """Función principal."""
    try:
        asyncio.run(start_optimized_system())
    except KeyboardInterrupt:
        logger.info("Sistema detenido por el usuario")
    except Exception as e:
        logger.error(f"Error crítico: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Script para iniciar Amnesia Cero optimizado con frontend web integrado.
"""

import asyncio
import sys
import logging
import uvicorn
import webbrowser
import time
import threading
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def open_browser_delayed():
    """Abre el navegador después de un delay."""
    time.sleep(3)  # Wait for server to start
    try:
        webbrowser.open("http://localhost:8001")
        logger.info("🌐 Navegador abierto automáticamente")
    except Exception as e:
        logger.warning(f"No se pudo abrir el navegador automáticamente: {e}")


def main():
    """Inicia el sistema Amnesia Cero optimizado con frontend web."""
    print("🧠 AMNESIA CERO - SISTEMA OPTIMIZADO CON FRONTEND WEB")
    print("="*65)
    
    try:
        print("🔧 Iniciando servidor con frontend web integrado...")
        print("📡 Servidor: http://localhost:8001")
        print("🌐 Frontend Web: http://localhost:8001")
        print("📚 API Docs: http://localhost:8001/docs")
        print("⚡ Optimizaciones: ACTIVAS")
        print("🤖 LLM: Gemini + Ollama (fallback)")
        print("💾 Memoria: Persistente con cache")
        print("🚀 Vector Memory: Optimizado con lazy loading")
        print("⚡ Context Injection: Ultra-rápido")
        print("🎨 Frontend: Interfaz web moderna")
        print("-" * 65)
        print("⏹️  Para detener: Ctrl+C")
        print("🌐 El navegador se abrirá automáticamente...")
        print("=" * 65)
        
        # Start browser opener in background
        browser_thread = threading.Thread(target=open_browser_delayed, daemon=True)
        browser_thread.start()
        
        # Import the optimized app
        from amnesia_cero.api.server import app
        
        # Start the server with optimized settings
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8001,
            log_level="info",
            reload=False,  # Disable reload for better performance
            workers=1,     # Single worker for better memory management
            loop="asyncio",
            http="httptools",
            access_log=True
        )
        
    except KeyboardInterrupt:
        print("\n⏹️  Sistema detenido por el usuario")
        print("✅ Amnesia Cero cerrado correctamente")
    except Exception as e:
        print(f"\n❌ Error iniciando el sistema: {e}")
        print("💡 Verifica que:")
        print("   - Ollama esté ejecutándose (si usas modelos locales)")
        print("   - Las API keys estén configuradas en .env")
        print("   - El puerto 8001 esté disponible")
        print("   - El directorio static/ exista con index.html")
        sys.exit(1)


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Script para iniciar Amnesia Cero optimizado en puerto 8001.
"""

import asyncio
import sys
import logging
import uvicorn
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Inicia el sistema Amnesia Cero optimizado en puerto 8001."""
    print("🧠 AMNESIA CERO - SISTEMA OPTIMIZADO")
    print("="*50)
    
    try:
        print("🔧 Iniciando servidor API optimizado...")
        print("📡 Servidor: http://localhost:8001")
        print("📚 API Docs: http://localhost:8001/docs")
        print("🌐 Interfaz Web: http://localhost:8001")
        print("⚡ Optimizaciones: ACTIVAS")
        print("🤖 LLM: Gemini + Ollama (fallback)")
        print("💾 Memoria: Persistente con cache")
        print("🚀 Vector Memory: Optimizado con lazy loading")
        print("⚡ Context Injection: Ultra-rápido")
        print("-" * 50)
        print("⏹️  Para detener: Ctrl+C")
        print("=" * 50)
        
        # Import the optimized app
        from amnesia_cero.api.server import app
        
        # Start the server with optimized settings
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8001,  # Puerto diferente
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
        sys.exit(1)


if __name__ == "__main__":
    main()
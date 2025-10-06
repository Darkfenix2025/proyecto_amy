#!/usr/bin/env python3
"""
Script para iniciar Amnesia Cero con interfaz web.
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
    """Abre el navegador después de un delay para que el servidor esté listo."""
    time.sleep(3)  # Esperar 3 segundos
    try:
        webbrowser.open('http://localhost:8001/static/index.html')
        print("🌐 Navegador abierto en: http://localhost:8001/static/index.html")
    except Exception as e:
        print(f"⚠️  No se pudo abrir el navegador automáticamente: {e}")
        print("🌐 Abre manualmente: http://localhost:8001/static/index.html")


def main():
    """Inicia el sistema Amnesia Cero con interfaz web."""
    print("🧠 AMNESIA CERO - SISTEMA COMPLETO CON INTERFAZ WEB")
    print("="*60)
    
    # Crear interfaz web si no existe
    static_dir = Path("static")
    if not static_dir.exists() or not (static_dir / "index.html").exists():
        print("🔧 Creando interfaz web...")
        from create_simple_web_interface import create_simple_web_interface
        create_simple_web_interface()
    
    try:
        print("🚀 Iniciando servidor API optimizado...")
        print("📡 Servidor API: http://localhost:8001")
        print("📚 API Docs: http://localhost:8001/docs")
        print("🌐 Interfaz Web: http://localhost:8001/static/index.html")
        print("⚡ Optimizaciones: ACTIVAS")
        print("🤖 LLM: Gemini + Ollama (fallback)")
        print("💾 Memoria: Persistente con cache")
        print("🚀 Vector Memory: Optimizado con lazy loading")
        print("⚡ Context Injection: Ultra-rápido")
        print("-" * 60)
        print("⏹️  Para detener: Ctrl+C")
        print("🌐 El navegador se abrirá automáticamente...")
        print("=" * 60)
        
        # Abrir navegador en un hilo separado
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
        print("   - Los archivos estáticos estén en la carpeta 'static'")
        sys.exit(1)


if __name__ == "__main__":
    main()
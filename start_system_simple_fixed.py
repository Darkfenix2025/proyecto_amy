#!/usr/bin/env python3
"""
Servidor simplificado sin health monitoring agresivo.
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

# Configure logging to be less verbose
logging.basicConfig(
    level=logging.WARNING,  # Only show warnings and errors
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def open_browser_delayed(port):
    """Abre el navegador después de un delay."""
    time.sleep(3)
    try:
        webbrowser.open(f"http://localhost:{port}")
        print(f"🌐 Navegador abierto: http://localhost:{port}")
    except:
        pass

def main():
    """Inicia el sistema simplificado."""
    print("🧠 AMNESIA CERO - SERVIDOR SIMPLIFICADO")
    print("="*50)
    
    port = 8001
    
    print(f"🔧 Iniciando servidor simplificado en puerto {port}...")
    print(f"📡 Servidor: http://localhost:{port}")
    print(f"🌐 Frontend: http://localhost:{port}")
    print(f"📚 API Docs: http://localhost:{port}/docs")
    print("⚡ Health monitoring: Reducido")
    print("-" * 50)
    print("⏹️  Para detener: Ctrl+C")
    print("=" * 50)
    
    # Start browser opener
    browser_thread = threading.Thread(target=open_browser_delayed, args=(port,), daemon=True)
    browser_thread.start()
    
    try:
        # Import app with reduced logging
        import logging
        logging.getLogger("amnesia_cero.health_monitor").setLevel(logging.ERROR)
        logging.getLogger("amnesia_cero.api_server").setLevel(logging.WARNING)
        
        from amnesia_cero.api.server import app
        
        # Start server with minimal logging
        uvicorn.run(
            app,
            host="127.0.0.1",
            port=port,
            log_level="warning",  # Reduced logging
            reload=False,
            workers=1,
            loop="asyncio",
            http="httptools",
            access_log=False  # Disable access logs
        )
        
    except KeyboardInterrupt:
        print("\n⏹️  Sistema detenido")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

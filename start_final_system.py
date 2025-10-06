#!/usr/bin/env python3
"""
Sistema final de Amnesia Cero con todas las correcciones aplicadas.
"""

import asyncio
import sys
import logging
import uvicorn
import webbrowser
import time
import threading
import socket
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Configure logging to reduce noise
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Reduce logging for noisy components
logging.getLogger("sentence_transformers").setLevel(logging.ERROR)
logging.getLogger("transformers").setLevel(logging.ERROR)
logging.getLogger("amnesia_cero.health_monitor").setLevel(logging.ERROR)
logging.getLogger("watchfiles").setLevel(logging.ERROR)

logger = logging.getLogger(__name__)


def check_port_available(port):
    """Verifica si un puerto está disponible."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(('localhost', port))
        sock.close()
        return True
    except OSError:
        return False


def find_available_port(start_port=8001):
    """Encuentra un puerto disponible."""
    for port in range(start_port, start_port + 10):
        if check_port_available(port):
            return port
    return None


def open_browser_delayed(port):
    """Abre el navegador después de un delay."""
    time.sleep(4)
    try:
        url = f"http://localhost:{port}"
        webbrowser.open(url)
        logger.info(f"🌐 Navegador abierto: {url}")
    except Exception as e:
        logger.warning(f"No se pudo abrir navegador: {e}")


def create_frontend_if_missing():
    """Crea el frontend si no existe."""
    static_dir = Path("static")
    index_file = static_dir / "index.html"
    
    if not index_file.exists():
        logger.info("📁 Creando frontend...")
        try:
            import subprocess
            result = subprocess.run([sys.executable, "create_web_frontend.py"], 
                                  capture_output=True, text=True, timeout=30)
            return result.returncode == 0
        except:
            return False
    return True


def main():
    """Función principal."""
    print("🧠 AMNESIA CERO - SISTEMA FINAL OPTIMIZADO")
    print("="*55)
    
    try:
        # 1. Verificar/crear frontend
        if not create_frontend_if_missing():
            print("⚠️  No se pudo crear frontend, continuando sin él...")
        
        # 2. Encontrar puerto disponible
        port = find_available_port()
        if not port:
            print("❌ No hay puertos disponibles")
            return False
        
        print(f"🔧 Iniciando sistema en puerto {port}...")
        print(f"📡 Servidor: http://localhost:{port}")
        print(f"🌐 Frontend: http://localhost:{port}")
        print(f"📚 API Docs: http://localhost:{port}/docs")
        print("⚡ Optimizaciones: ACTIVAS")
        print("🔇 Logging: Reducido para mejor performance")
        print("🏥 Health monitoring: Optimizado")
        print("-" * 55)
        print("⏹️  Para detener: Ctrl+C")
        print("🌐 El navegador se abrirá automáticamente...")
        print("=" * 55)
        
        # 3. Iniciar navegador
        browser_thread = threading.Thread(
            target=open_browser_delayed, 
            args=(port,), 
            daemon=True
        )
        browser_thread.start()
        
        # 4. Configurar e iniciar servidor
        try:
            from amnesia_cero.api.server import app
            
            # Configuración optimizada
            config = uvicorn.Config(
                app=app,
                host="127.0.0.1",
                port=port,
                log_level="warning",  # Menos logs
                reload=False,
                workers=1,
                loop="asyncio",
                http="httptools",
                access_log=False,  # Sin logs de acceso
                server_header=False,
                date_header=False,
            )
            
            server = uvicorn.Server(config)
            logger.info("🚀 Iniciando servidor...")
            
            # Ejecutar servidor
            server.run()
            
        except ImportError as e:
            print(f"❌ Error de importación: {e}")
            print("💡 Ejecuta: pip install -r requirements.txt")
            return False
        except Exception as e:
            print(f"❌ Error del servidor: {e}")
            return False
        
        return True
        
    except KeyboardInterrupt:
        print("\n⏹️  Sistema detenido por el usuario")
        print("✅ Amnesia Cero cerrado correctamente")
        return True
    except Exception as e:
        print(f"\n💥 Error crítico: {e}")
        logger.exception("Error crítico")
        return False


if __name__ == "__main__":
    try:
        success = main()
        if not success:
            print("\n🔧 SOLUCIONES POSIBLES:")
            print("1. Verifica que Python y las dependencias estén instaladas")
            print("2. Verifica que el puerto esté disponible")
            print("3. Revisa el archivo .env con las configuraciones")
            print("4. Ejecuta: pip install fastapi uvicorn")
            sys.exit(1)
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        sys.exit(1)
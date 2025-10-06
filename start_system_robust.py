#!/usr/bin/env python3
"""
Script robusto para iniciar Amnesia Cero con manejo de errores mejorado.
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

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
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


def find_available_port(start_port=8001, max_attempts=10):
    """Encuentra un puerto disponible."""
    for port in range(start_port, start_port + max_attempts):
        if check_port_available(port):
            return port
    return None


def create_frontend_if_missing():
    """Crea el frontend si no existe."""
    static_dir = Path("static")
    index_file = static_dir / "index.html"
    
    if not index_file.exists():
        logger.info("📁 Creando frontend web...")
        try:
            import subprocess
            result = subprocess.run([sys.executable, "create_web_frontend.py"], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                logger.info("✅ Frontend creado exitosamente")
                return True
            else:
                logger.error(f"❌ Error creando frontend: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"❌ Error ejecutando create_web_frontend.py: {e}")
            return False
    return True


def open_browser_delayed(port):
    """Abre el navegador después de un delay."""
    time.sleep(5)  # Wait longer for server to start
    try:
        url = f"http://localhost:{port}"
        webbrowser.open(url)
        logger.info(f"🌐 Navegador abierto: {url}")
    except Exception as e:
        logger.warning(f"No se pudo abrir el navegador: {e}")


def test_server_health(port, max_attempts=30):
    """Prueba la salud del servidor."""
    import requests
    
    for attempt in range(max_attempts):
        try:
            response = requests.get(f"http://localhost:{port}/health", timeout=2)
            if response.status_code == 200:
                logger.info("✅ Servidor respondiendo correctamente")
                return True
        except:
            pass
        
        if attempt < max_attempts - 1:
            logger.info(f"⏳ Esperando servidor... ({attempt + 1}/{max_attempts})")
            time.sleep(2)
    
    logger.warning("⚠️  Servidor no responde a health check")
    return False


def main():
    """Inicia el sistema con manejo robusto de errores."""
    print("🧠 AMNESIA CERO - INICIO ROBUSTO")
    print("="*50)
    
    try:
        # 1. Verificar y crear frontend
        if not create_frontend_if_missing():
            print("❌ No se pudo crear el frontend")
            return False
        
        # 2. Encontrar puerto disponible
        port = find_available_port()
        if not port:
            print("❌ No se encontró un puerto disponible")
            return False
        
        if port != 8001:
            logger.info(f"⚠️  Puerto 8001 ocupado, usando puerto {port}")
        
        print(f"🔧 Iniciando servidor en puerto {port}...")
        print(f"📡 Servidor: http://localhost:{port}")
        print(f"🌐 Frontend Web: http://localhost:{port}")
        print(f"📚 API Docs: http://localhost:{port}/docs")
        print("⚡ Optimizaciones: ACTIVAS")
        print("-" * 50)
        
        # 3. Iniciar navegador en background
        browser_thread = threading.Thread(
            target=open_browser_delayed, 
            args=(port,), 
            daemon=True
        )
        browser_thread.start()
        
        # 4. Iniciar servidor con configuración robusta
        try:
            from amnesia_cero.api.server import app
            
            # Configuración robusta de uvicorn
            config = uvicorn.Config(
                app=app,
                host="127.0.0.1",  # Solo localhost para seguridad
                port=port,
                log_level="info",
                reload=False,
                workers=1,
                loop="asyncio",
                http="httptools",
                access_log=False,  # Reduce logs
                server_header=False,  # Reduce overhead
                date_header=False,  # Reduce overhead
            )
            
            server = uvicorn.Server(config)
            
            # Iniciar servidor
            logger.info("🚀 Iniciando servidor...")
            server.run()
            
        except ImportError as e:
            print(f"❌ Error importando módulos: {e}")
            print("💡 Verifica que todas las dependencias estén instaladas")
            return False
        except Exception as e:
            print(f"❌ Error iniciando servidor: {e}")
            return False
        
        return True
        
    except KeyboardInterrupt:
        print("\n⏹️  Sistema detenido por el usuario")
        return True
    except Exception as e:
        print(f"\n💥 Error crítico: {e}")
        logger.exception("Error crítico en main()")
        return False


if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("✅ Sistema ejecutado correctamente")
        else:
            print("❌ Error ejecutando el sistema")
            print("\n🔧 SOLUCIONES POSIBLES:")
            print("1. Verifica que Ollama esté ejecutándose (opcional)")
            print("2. Verifica tu conexión a internet (para Gemini)")
            print("3. Revisa el archivo .env con las API keys")
            print("4. Ejecuta: pip install -r requirements.txt")
            sys.exit(1)
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        sys.exit(1)
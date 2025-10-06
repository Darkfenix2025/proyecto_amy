#!/usr/bin/env python3
"""
Script completo para iniciar Amnesia Cero optimizado con Backend + Frontend Electron.
"""

import asyncio
import sys
import logging
import subprocess
import threading
import time
import os
import signal
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AmnesiaZeroLauncher:
    """Lanzador completo del sistema Amnesia Cero."""
    
    def __init__(self):
        self.backend_process = None
        self.frontend_process = None
        self.running = False
        
    def start_backend(self):
        """Inicia el servidor backend en un hilo separado."""
        def run_backend():
            try:
                import uvicorn
                from amnesia_cero.api.server import app
                
                logger.info("🔧 Iniciando servidor backend optimizado...")
                
                # Start the server with optimized settings
                uvicorn.run(
                    app,
                    host="0.0.0.0",
                    port=8001,
                    log_level="info",
                    reload=False,
                    workers=1,
                    loop="asyncio",
                    http="httptools",
                    access_log=False  # Reduce logs for better performance
                )
                
            except Exception as e:
                logger.error(f"Error en backend: {e}")
        
        # Start backend in a separate thread
        backend_thread = threading.Thread(target=run_backend, daemon=True)
        backend_thread.start()
        
        return backend_thread
    
    def start_frontend(self):
        """Inicia el frontend Electron."""
        try:
            # Change to frontend directory
            frontend_dir = Path(__file__).parent / "frontend"
            
            if not frontend_dir.exists():
                logger.error("❌ Directorio frontend no encontrado")
                return None
            
            # Check if node_modules exists
            node_modules = frontend_dir / "node_modules"
            if not node_modules.exists():
                logger.info("📦 Instalando dependencias del frontend...")
                subprocess.run(["npm", "install"], cwd=frontend_dir, check=True)
            
            logger.info("🖥️  Iniciando aplicación Electron...")
            
            # Start Electron
            self.frontend_process = subprocess.Popen(
                ["npm", "start"],
                cwd=frontend_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            return self.frontend_process
            
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Error instalando dependencias: {e}")
            return None
        except FileNotFoundError:
            logger.error("❌ npm no encontrado. Instala Node.js primero.")
            return None
        except Exception as e:
            logger.error(f"❌ Error iniciando frontend: {e}")
            return None
    
    def wait_for_backend(self, max_attempts=30):
        """Espera a que el backend esté listo."""
        import requests
        
        for attempt in range(max_attempts):
            try:
                response = requests.get("http://localhost:8001/health", timeout=2)
                if response.status_code == 200:
                    logger.info("✅ Backend listo")
                    return True
            except:
                pass
            
            logger.info(f"⏳ Esperando backend... ({attempt + 1}/{max_attempts})")
            time.sleep(2)
        
        logger.error("❌ Backend no se pudo conectar")
        return False
    
    def start_system(self):
        """Inicia el sistema completo."""
        print("🧠 AMNESIA CERO - SISTEMA COMPLETO OPTIMIZADO")
        print("="*60)
        print("🚀 Iniciando sistema completo...")
        print("📡 Backend: http://localhost:8001")
        print("📚 API Docs: http://localhost:8001/docs")
        print("🖥️  Frontend: Aplicación Electron")
        print("⚡ Optimizaciones: ACTIVAS")
        print("💾 Memoria: Persistente con cache")
        print("-" * 60)
        
        try:
            # 1. Start backend
            backend_thread = self.start_backend()
            
            # 2. Wait for backend to be ready
            if not self.wait_for_backend():
                logger.error("❌ No se pudo iniciar el backend")
                return False
            
            # 3. Start frontend
            frontend_process = self.start_frontend()
            if not frontend_process:
                logger.error("❌ No se pudo iniciar el frontend")
                return False
            
            self.running = True
            
            print("=" * 60)
            print("✅ SISTEMA INICIADO CORRECTAMENTE")
            print("=" * 60)
            print("🖥️  Aplicación Electron: Abierta automáticamente")
            print("🌐 Interfaz web: http://localhost:8001")
            print("📚 API Docs: http://localhost:8001/docs")
            print("⏹️  Para detener: Ctrl+C")
            print("=" * 60)
            
            # Keep the main process alive
            try:
                while self.running:
                    time.sleep(1)
                    
                    # Check if frontend is still running
                    if frontend_process.poll() is not None:
                        logger.info("Frontend cerrado por el usuario")
                        break
                        
            except KeyboardInterrupt:
                logger.info("⏹️  Deteniendo sistema...")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error iniciando sistema: {e}")
            return False
        finally:
            self.stop_system()
    
    def stop_system(self):
        """Detiene el sistema completo."""
        self.running = False
        
        logger.info("🧹 Deteniendo componentes...")
        
        # Stop frontend
        if self.frontend_process:
            try:
                self.frontend_process.terminate()
                self.frontend_process.wait(timeout=5)
                logger.info("✅ Frontend detenido")
            except:
                try:
                    self.frontend_process.kill()
                except:
                    pass
        
        logger.info("✅ Sistema detenido completamente")


def main():
    """Función principal."""
    launcher = AmnesiaZeroLauncher()
    
    try:
        success = launcher.start_system()
        if success:
            logger.info("✅ Sistema ejecutado exitosamente")
        else:
            logger.error("❌ Error ejecutando el sistema")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("⏹️  Sistema interrumpido por el usuario")
    except Exception as e:
        logger.error(f"💥 Error crítico: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
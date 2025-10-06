#!/usr/bin/env python3
"""
Script que replica exactamente lo que hace start_complete_system.bat
"""

import subprocess
import sys
import time
import os
import threading
from pathlib import Path

def run_verification():
    """Ejecuta la verificación del sistema."""
    print("🔍 Verificando sistema...")
    try:
        result = subprocess.run([sys.executable, "scripts/final_verification.py"], 
                              capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ Verificación exitosa")
            return True
        else:
            print("❌ Verificación falló")
            print(result.stdout)
            print(result.stderr)
            return False
    except Exception as e:
        print(f"❌ Error en verificación: {e}")
        return False

def start_backend():
    """Inicia el backend usando el mismo comando que el .bat"""
    print("📡 Iniciando servidor backend...")
    try:
        # Usar el mismo comando que el .bat: python -m amnesia_cero.api.server
        backend_process = subprocess.Popen(
            [sys.executable, "-m", "amnesia_cero.api.server"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=Path.cwd()
        )
        
        print("🔧 Backend Server")
        print("Servidor disponible en: http://localhost:8000")
        print("Documentación API: http://localhost:8000/docs")
        
        return backend_process
    except Exception as e:
        print(f"❌ Error iniciando backend: {e}")
        return None

def check_backend():
    """Verifica que el backend esté funcionando."""
    print("🔍 Verificando conexión al backend...")
    try:
        result = subprocess.run([sys.executable, "scripts/check_backend.py"], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ Backend funcionando correctamente")
            return True
        else:
            print("❌ Backend no responde")
            print(result.stdout)
            return False
    except Exception as e:
        print(f"❌ Error verificando backend: {e}")
        return False

def start_frontend():
    """Inicia el frontend Electron."""
    print("🖥️  Iniciando aplicación Electron...")
    try:
        frontend_dir = Path("frontend")
        if not frontend_dir.exists():
            print("❌ Directorio frontend no encontrado")
            return None
        
        # Cambiar al directorio frontend y ejecutar npm start
        frontend_process = subprocess.Popen(
            ["npm", "start"],
            cwd=frontend_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        return frontend_process
    except Exception as e:
        print(f"❌ Error iniciando frontend: {e}")
        return None

def monitor_process(process, name):
    """Monitorea un proceso y muestra su output."""
    def monitor():
        try:
            for line in iter(process.stdout.readline, ''):
                if line:
                    print(f"[{name}] {line.strip()}")
        except:
            pass
    
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    return thread

def main():
    """Función principal que replica el comportamiento del .bat"""
    print("🧠 AMNESIA CERO - SISTEMA COMPLETO (COMO .BAT)")
    print("="*50)
    
    try:
        # 1. Verificar sistema (como hace el .bat)
        if not run_verification():
            print("\n❌ Verificación falló. Ejecuta 'python scripts/deploy.py' primero.")
            return False
        
        print("\n🚀 Iniciando sistema completo...")
        
        # 2. Iniciar backend (puerto 8000, como el .bat)
        backend_process = start_backend()
        if not backend_process:
            return False
        
        # Monitorear backend
        backend_monitor = monitor_process(backend_process, "BACKEND")
        
        # 3. Esperar que el backend inicie (como el .bat)
        print("⏳ Esperando que el backend inicie...")
        time.sleep(5)
        
        # 4. Verificar backend (como el .bat)
        if not check_backend():
            print("\n❌ El backend no se pudo iniciar correctamente.")
            print("💡 Verifica que no haya otro proceso usando el puerto 8000.")
            backend_process.terminate()
            return False
        
        # 5. Iniciar frontend Electron (como el .bat)
        frontend_process = start_frontend()
        if frontend_process:
            frontend_monitor = monitor_process(frontend_process, "FRONTEND")
        
        print("\n✅ Sistema iniciado correctamente!")
        print("\n📱 Aplicación Electron: Se abrirá automáticamente")
        print("🌐 Interfaz web: http://localhost:8000")
        print("📚 API Docs: http://localhost:8000/docs")
        print("\n⏹️  Para detener el sistema:")
        print("   - Presiona Ctrl+C")
        print("   - O cierra esta ventana")
        print("\n🎉 ¡Disfruta de tu asistente de IA con memoria perfecta!")
        
        # Mantener procesos corriendo
        try:
            while True:
                time.sleep(1)
                
                # Verificar si los procesos siguen corriendo
                if backend_process.poll() is not None:
                    print("\n⚠️  Backend se detuvo")
                    break
                
                if frontend_process and frontend_process.poll() is not None:
                    print("\n⚠️  Frontend se detuvo")
                    # No salir si solo el frontend se detiene
        
        except KeyboardInterrupt:
            print("\n⏹️  Deteniendo sistema...")
        
        # Limpiar procesos
        try:
            if backend_process:
                backend_process.terminate()
                backend_process.wait(timeout=5)
        except:
            try:
                backend_process.kill()
            except:
                pass
        
        try:
            if frontend_process:
                frontend_process.terminate()
                frontend_process.wait(timeout=5)
        except:
            try:
                frontend_process.kill()
            except:
                pass
        
        print("✅ Sistema detenido completamente")
        return True
        
    except Exception as e:
        print(f"\n💥 Error crítico: {e}")
        return False

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️  Interrumpido por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        sys.exit(1)
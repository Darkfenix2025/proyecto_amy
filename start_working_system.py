#!/usr/bin/env python3
"""
Script que inicia el sistema exactamente como el .bat pero sin problemas de Unicode.
"""

import subprocess
import sys
import time
import os
import threading
import requests
from pathlib import Path

# Fix encoding for Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"

def check_backend_simple():
    """Verificación simple del backend."""
    try:
        response = requests.get("http://localhost:8000/", timeout=5)
        return response.status_code == 200
    except:
        return False

def start_backend_module():
    """Inicia el backend usando el módulo directo como el .bat"""
    print("📡 Iniciando servidor backend...")
    try:
        # Usar exactamente el mismo comando que el .bat
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        
        backend_process = subprocess.Popen(
            [sys.executable, "-m", "amnesia_cero.api.server"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            env=env,
            cwd=Path.cwd()
        )
        
        print("🔧 Backend Server")
        print("Servidor disponible en: http://localhost:8000")
        print("Documentación API: http://localhost:8000/docs")
        
        return backend_process
    except Exception as e:
        print(f"❌ Error iniciando backend: {e}")
        return None

def monitor_backend_output(process):
    """Monitorea la salida del backend."""
    def monitor():
        try:
            while True:
                line = process.stdout.readline()
                if not line:
                    break
                line = line.strip()
                if line:
                    # Filtrar solo mensajes importantes
                    if any(keyword in line.lower() for keyword in 
                          ["error", "warning", "started", "running", "failed", "success"]):
                        print(f"[BACKEND] {line}")
        except:
            pass
    
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    return thread

def main():
    """Función principal."""
    print("🧠 AMNESIA CERO - INICIO COMO .BAT")
    print("="*45)
    
    backend_process = None
    
    try:
        print("🚀 Iniciando sistema completo...")
        
        # 1. Iniciar backend (puerto 8000, como el .bat)
        backend_process = start_backend_module()
        if not backend_process:
            return False
        
        # Monitorear salida del backend
        monitor_thread = monitor_backend_output(backend_process)
        
        # 2. Esperar que el backend inicie
        print("⏳ Esperando que el backend inicie...")
        time.sleep(8)  # Más tiempo para inicialización
        
        # 3. Verificar backend múltiples veces
        backend_ready = False
        for attempt in range(10):
            if check_backend_simple():
                print("✅ Backend funcionando correctamente")
                backend_ready = True
                break
            else:
                print(f"⏳ Intento {attempt + 1}/10...")
                time.sleep(3)
        
        if not backend_ready:
            print("❌ El backend no se pudo iniciar correctamente.")
            print("💡 Verifica que no haya otro proceso usando el puerto 8000.")
            return False
        
        # 4. Mostrar información del sistema
        print("\n✅ Sistema iniciado correctamente!")
        print("\n🌐 Interfaz web: http://localhost:8000")
        print("📚 API Docs: http://localhost:8000/docs")
        print("🔧 Backend: Funcionando en puerto 8000")
        print("\n⏹️  Para detener el sistema: Ctrl+C")
        print("\n🎉 ¡Sistema listo para usar!")
        print("="*45)
        
        # 5. Mantener el sistema corriendo
        try:
            while True:
                time.sleep(1)
                
                # Verificar si el backend sigue corriendo
                if backend_process.poll() is not None:
                    print("\n⚠️  Backend se detuvo inesperadamente")
                    break
        
        except KeyboardInterrupt:
            print("\n⏹️  Deteniendo sistema...")
        
        return True
        
    except Exception as e:
        print(f"\n💥 Error crítico: {e}")
        return False
    
    finally:
        # Limpiar procesos
        if backend_process:
            try:
                print("🧹 Deteniendo backend...")
                backend_process.terminate()
                backend_process.wait(timeout=10)
                print("✅ Backend detenido")
            except:
                try:
                    backend_process.kill()
                    print("✅ Backend forzado a detenerse")
                except:
                    pass

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("✅ Sistema ejecutado correctamente")
        else:
            print("❌ Error ejecutando el sistema")
            print("\n💡 ALTERNATIVA:")
            print("   Usa: .\\start_complete_system.bat")
            print("   (El archivo .bat funciona correctamente)")
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️  Interrumpido por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        sys.exit(1)
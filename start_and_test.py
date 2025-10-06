#!/usr/bin/env python3
"""
Script que inicia el sistema y ejecuta una prueba automática.
"""

import subprocess
import threading
import time
import sys
import signal
import os
from pathlib import Path

class SystemTester:
    """Clase para iniciar el sistema y probarlo."""
    
    def __init__(self):
        self.server_process = None
        self.running = False
    
    def start_server(self):
        """Inicia el servidor en un proceso separado."""
        try:
            print("🚀 Iniciando servidor...")
            self.server_process = subprocess.Popen(
                [sys.executable, "start_system_robust.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Monitor server output
            def monitor_output():
                for line in iter(self.server_process.stdout.readline, ''):
                    if line:
                        print(f"[SERVER] {line.strip()}")
                        if "Uvicorn running" in line:
                            print("✅ Servidor iniciado correctamente")
            
            monitor_thread = threading.Thread(target=monitor_output, daemon=True)
            monitor_thread.start()
            
            return True
            
        except Exception as e:
            print(f"❌ Error iniciando servidor: {e}")
            return False
    
    def wait_for_server(self, max_wait=60):
        """Espera a que el servidor esté listo."""
        import requests
        
        print("⏳ Esperando que el servidor esté listo...")
        
        for i in range(max_wait):
            try:
                response = requests.get("http://localhost:8001/health", timeout=2)
                if response.status_code == 200:
                    print("✅ Servidor listo para recibir consultas")
                    return True
            except:
                pass
            
            time.sleep(1)
            if i % 10 == 0 and i > 0:
                print(f"   Esperando... ({i}/{max_wait}s)")
        
        print("❌ Servidor no respondió en el tiempo esperado")
        return False
    
    def run_test(self):
        """Ejecuta la prueba de funcionalidad."""
        try:
            print("\n🧪 Ejecutando prueba de funcionalidad...")
            result = subprocess.run(
                [sys.executable, "test_chat_functionality.py"],
                capture_output=True,
                text=True,
                timeout=300  # 5 minutos timeout
            )
            
            print(result.stdout)
            if result.stderr:
                print("STDERR:", result.stderr)
            
            return result.returncode == 0
            
        except subprocess.TimeoutExpired:
            print("⏰ Prueba tardó demasiado (>5 minutos)")
            return False
        except Exception as e:
            print(f"❌ Error ejecutando prueba: {e}")
            return False
    
    def stop_server(self):
        """Detiene el servidor."""
        if self.server_process:
            try:
                print("🛑 Deteniendo servidor...")
                self.server_process.terminate()
                self.server_process.wait(timeout=10)
                print("✅ Servidor detenido")
            except:
                try:
                    self.server_process.kill()
                    print("✅ Servidor forzado a detenerse")
                except:
                    pass
    
    def run_full_test(self):
        """Ejecuta la prueba completa."""
        print("🧠 AMNESIA CERO - INICIO Y PRUEBA AUTOMÁTICA")
        print("="*60)
        
        try:
            # 1. Iniciar servidor
            if not self.start_server():
                return False
            
            # 2. Esperar que esté listo
            if not self.wait_for_server():
                return False
            
            # 3. Ejecutar prueba
            test_success = self.run_test()
            
            # 4. Mostrar resultado
            print("\n" + "="*60)
            print("📊 RESULTADO FINAL")
            print("="*60)
            
            if test_success:
                print("🎉 ¡SISTEMA FUNCIONANDO PERFECTAMENTE!")
                print("✅ Servidor iniciado correctamente")
                print("✅ Funcionalidad de chat verificada")
                print("✅ Memoria persistente funcionando")
                print("\n🌐 Sistema disponible en: http://localhost:8001")
                print("⏹️  Para detener: Ctrl+C")
                
                # Mantener servidor corriendo
                try:
                    print("\n⏳ Manteniendo servidor activo...")
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n⏹️  Deteniendo por solicitud del usuario...")
                
            else:
                print("❌ PROBLEMAS DETECTADOS")
                print("🔧 Revisa los logs para más detalles")
            
            return test_success
            
        except KeyboardInterrupt:
            print("\n⏹️  Proceso interrumpido por el usuario")
            return True
        except Exception as e:
            print(f"\n💥 Error crítico: {e}")
            return False
        finally:
            self.stop_server()


def main():
    """Función principal."""
    tester = SystemTester()
    
    # Manejar Ctrl+C
    def signal_handler(sig, frame):
        print("\n⏹️  Deteniendo sistema...")
        tester.stop_server()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        success = tester.run_full_test()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"💥 Error fatal: {e}")
        tester.stop_server()
        sys.exit(1)


if __name__ == "__main__":
    main()
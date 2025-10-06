#!/usr/bin/env python3
"""
Script para diagnosticar problemas de conexión del sistema.
"""

import requests
import socket
import subprocess
import sys
import time
from pathlib import Path

def check_port(host, port):
    """Verifica si un puerto está abierto."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False

def check_process_on_port(port):
    """Verifica qué proceso está usando un puerto."""
    try:
        result = subprocess.run(
            ["netstat", "-ano"], 
            capture_output=True, 
            text=True, 
            shell=True
        )
        
        for line in result.stdout.split('\n'):
            if f":{port}" in line and "LISTENING" in line:
                return line.strip()
        return None
    except:
        return None

def test_api_endpoints():
    """Prueba los endpoints principales."""
    base_url = "http://localhost:8001"
    endpoints = [
        "/",
        "/health", 
        "/sessions",
        "/docs"
    ]
    
    results = {}
    
    for endpoint in endpoints:
        try:
            url = f"{base_url}{endpoint}"
            response = requests.get(url, timeout=5)
            results[endpoint] = {
                "status": response.status_code,
                "success": response.status_code < 400,
                "response_time": response.elapsed.total_seconds()
            }
        except requests.exceptions.ConnectionError:
            results[endpoint] = {"error": "Connection refused"}
        except requests.exceptions.Timeout:
            results[endpoint] = {"error": "Timeout"}
        except Exception as e:
            results[endpoint] = {"error": str(e)}
    
    return results

def main():
    """Diagnóstico principal."""
    print("🔍 DIAGNÓSTICO DE CONEXIÓN - AMNESIA CERO")
    print("="*50)
    
    # 1. Verificar puerto
    print("\n1. 🔌 VERIFICANDO PUERTO 8001")
    port_open = check_port("localhost", 8001)
    print(f"   Puerto 8001 abierto: {'✅ SÍ' if port_open else '❌ NO'}")
    
    if not port_open:
        print("   💡 El servidor no está ejecutándose en el puerto 8001")
        
        # Verificar otros puertos comunes
        common_ports = [8000, 8002, 3000, 5000]
        print("   🔍 Verificando otros puertos...")
        for port in common_ports:
            if check_port("localhost", port):
                print(f"   ✅ Puerto {port} está abierto")
        
        # Verificar qué proceso usa el puerto
        process_info = check_process_on_port(8001)
        if process_info:
            print(f"   📋 Proceso en puerto 8001: {process_info}")
        
        print("\n   🚀 SOLUCIÓN:")
        print("   1. Ejecuta: python start_system_web.py")
        print("   2. O ejecuta: python start_system_port8001.py")
        print("   3. Espera a ver: 'Uvicorn running on http://0.0.0.0:8001'")
        return False
    
    # 2. Probar endpoints
    print("\n2. 🌐 PROBANDO ENDPOINTS")
    results = test_api_endpoints()
    
    all_working = True
    for endpoint, result in results.items():
        if "error" in result:
            print(f"   ❌ {endpoint}: {result['error']}")
            all_working = False
        elif result["success"]:
            print(f"   ✅ {endpoint}: {result['status']} ({result['response_time']:.2f}s)")
        else:
            print(f"   ⚠️  {endpoint}: {result['status']}")
            all_working = False
    
    # 3. Verificar archivos necesarios
    print("\n3. 📁 VERIFICANDO ARCHIVOS")
    required_files = [
        "static/index.html",
        "src/amnesia_cero/api/server.py",
        "start_system_web.py"
    ]
    
    files_ok = True
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"   ✅ {file_path}")
        else:
            print(f"   ❌ {file_path} - FALTANTE")
            files_ok = False
    
    if not files_ok:
        print("\n   🔧 SOLUCIÓN PARA ARCHIVOS FALTANTES:")
        print("   1. Ejecuta: python create_web_frontend.py")
        print("   2. Verifica que todos los archivos estén presentes")
    
    # 4. Resumen
    print("\n" + "="*50)
    print("📊 RESUMEN DEL DIAGNÓSTICO")
    print("="*50)
    
    if port_open and all_working and files_ok:
        print("✅ SISTEMA FUNCIONANDO CORRECTAMENTE")
        print("🌐 Accede a: http://localhost:8001")
    elif not port_open:
        print("❌ SERVIDOR NO ESTÁ EJECUTÁNDOSE")
        print("🚀 Ejecuta: python start_system_web.py")
    elif not all_working:
        print("⚠️  SERVIDOR EJECUTÁNDOSE PERO CON ERRORES")
        print("🔧 Revisa los logs del servidor")
    elif not files_ok:
        print("❌ ARCHIVOS FALTANTES")
        print("🔧 Ejecuta: python create_web_frontend.py")
    
    return port_open and all_working and files_ok

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️  Diagnóstico interrumpido")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Error en diagnóstico: {e}")
        sys.exit(1)
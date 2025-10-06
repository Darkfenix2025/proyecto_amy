#!/usr/bin/env python3
"""
Script para iniciar el sistema completo Amnesia Cero (Backend + Frontend).
"""

import os
import sys
import time
import subprocess
import threading
from pathlib import Path

def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)

def print_info(message: str):
    """Print an info message."""
    print(f"ℹ️  {message}")

def print_success(message: str):
    """Print a success message."""
    print(f"✅ {message}")

def print_error(message: str):
    """Print an error message."""
    print(f"❌ {message}")

def check_node_installed():
    """Check if Node.js is installed."""
    try:
        result = subprocess.run(['node', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print_success(f"Node.js instalado: {result.stdout.strip()}")
            return True
        else:
            print_error("Node.js no está instalado")
            return False
    except FileNotFoundError:
        print_error("Node.js no está instalado")
        return False

def check_npm_installed():
    """Check if npm is installed."""
    try:
        result = subprocess.run(['npm', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print_success(f"npm instalado: {result.stdout.strip()}")
            return True
        else:
            print_error("npm no está instalado")
            return False
    except FileNotFoundError:
        print_error("npm no está instalado")
        return False

def install_frontend_dependencies():
    """Install frontend dependencies."""
    print_info("Instalando dependencias del frontend...")
    
    frontend_dir = Path("frontend")
    if not frontend_dir.exists():
        print_error("Directorio frontend no encontrado")
        return False
    
    try:
        # Change to frontend directory and install dependencies
        result = subprocess.run(
            ['npm', 'install'], 
            cwd=frontend_dir, 
            capture_output=True, 
            text=True
        )
        
        if result.returncode == 0:
            print_success("Dependencias del frontend instaladas")
            return True
        else:
            print_error(f"Error instalando dependencias: {result.stderr}")
            return False
    except Exception as e:
        print_error(f"Error instalando dependencias: {e}")
        return False

def install_python_dependencies():
    """Install Python dependencies."""
    print_info("Verificando dependencias de Python...")
    
    requirements_file = Path("requirements.txt")
    if not requirements_file.exists():
        print_error("requirements.txt no encontrado")
        return False
    
    try:
        result = subprocess.run([
            sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print_success("Dependencias de Python verificadas")
            return True
        else:
            print_error(f"Error instalando dependencias Python: {result.stderr}")
            return False
    except Exception as e:
        print_error(f"Error instalando dependencias Python: {e}")
        return False

def start_backend():
    """Start the backend server."""
    print_info("Iniciando servidor backend...")
    
    try:
        # Start the backend server
        process = subprocess.Popen([
            sys.executable, '-m', 'amnesia_cero', 
            '--host', 'localhost', 
            '--port', '8000'
        ])
        
        print_success("Servidor backend iniciado en http://localhost:8000")
        return process
    except Exception as e:
        print_error(f"Error iniciando backend: {e}")
        return None

def start_frontend():
    """Start the frontend application."""
    print_info("Iniciando aplicación frontend...")
    
    frontend_dir = Path("frontend")
    if not frontend_dir.exists():
        print_error("Directorio frontend no encontrado")
        return None
    
    try:
        # Start the frontend application
        process = subprocess.Popen([
            'npm', 'start'
        ], cwd=frontend_dir)
        
        print_success("Aplicación frontend iniciada")
        return process
    except Exception as e:
        print_error(f"Error iniciando frontend: {e}")
        return None

def wait_for_backend():
    """Wait for backend to be ready."""
    import requests
    
    print_info("Esperando que el backend esté listo...")
    
    for i in range(30):  # Wait up to 30 seconds
        try:
            response = requests.get("http://localhost:8000/system/health", timeout=2)
            if response.status_code == 200:
                print_success("Backend está listo")
                return True
        except:
            pass
        
        time.sleep(1)
        print(f"⏳ Esperando... ({i+1}/30)")
    
    print_error("Backend no respondió en 30 segundos")
    return False

def main():
    """Main function to start the complete system."""
    print_header("INICIANDO SISTEMA COMPLETO AMNESIA CERO")
    
    # Check prerequisites
    print_info("Verificando prerequisitos...")
    
    if not check_node_installed():
        print_error("Por favor instala Node.js desde https://nodejs.org/")
        return False
    
    if not check_npm_installed():
        print_error("npm debería venir con Node.js")
        return False
    
    # Install dependencies
    if not install_python_dependencies():
        return False
    
    if not install_frontend_dependencies():
        return False
    
    print_header("INICIANDO SERVICIOS")
    
    # Start backend
    backend_process = start_backend()
    if not backend_process:
        return False
    
    # Wait for backend to be ready
    if not wait_for_backend():
        backend_process.terminate()
        return False
    
    # Start frontend
    frontend_process = start_frontend()
    if not frontend_process:
        backend_process.terminate()
        return False
    
    print_header("SISTEMA INICIADO EXITOSAMENTE")
    print_success("Backend: http://localhost:8000")
    print_success("Frontend: Aplicación Electron abierta")
    print_info("Documentación API: http://localhost:8000/docs")
    print_info("Health Check: http://localhost:8000/system/health")
    
    print("\n🎉 ¡Sistema Amnesia Cero iniciado completamente!")
    print("📝 Puedes:")
    print("   • Usar la aplicación Electron para chatear")
    print("   • Subir documentos PDF, TXT, DOCX")
    print("   • Hacer análisis de documentos con IA")
    print("   • Ver la API en http://localhost:8000/docs")
    
    print("\n⚠️  Para detener el sistema, presiona Ctrl+C")
    
    try:
        # Wait for user to stop
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Deteniendo sistema...")
        
        if frontend_process:
            frontend_process.terminate()
            print_info("Frontend detenido")
        
        if backend_process:
            backend_process.terminate()
            print_info("Backend detenido")
        
        print_success("Sistema detenido completamente")
        return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
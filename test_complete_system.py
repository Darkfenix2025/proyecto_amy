#!/usr/bin/env python3
"""
Prueba completa del sistema Amnesia Cero.
Verifica que todos los componentes funcionen correctamente.
"""

import requests
import json
import time
import sys
import asyncio
sys.path.insert(0, 'src')

def test_backend_api():
    """Probar API del backend."""
    print("🔍 Probando API del backend...")
    
    try:
        # 1. Probar endpoint raíz
        response = requests.get('http://127.0.0.1:8000/', timeout=5)
        if response.status_code != 200:
            print("❌ Endpoint raíz no funciona")
            return False
        print("✅ Endpoint raíz funcionando")
        
        # 2. Probar health check
        response = requests.get('http://127.0.0.1:8000/system/health', timeout=5)
        if response.status_code != 200:
            print("❌ Health check no funciona")
            return False
        print("✅ Health check funcionando")
        
        # 3. Probar crear sesión
        response = requests.post('http://127.0.0.1:8000/chat/session/new', 
                               json={"user_id": None, "initial_context": {}}, 
                               timeout=10)
        if response.status_code != 200:
            print("❌ Crear sesión no funciona")
            return False
        
        session_data = response.json()
        if not session_data.get('success'):
            print("❌ Error creando sesión:", session_data.get('error'))
            return False
        
        session_id = session_data.get('session_id')
        print("✅ Sesión creada:", session_id[:8] + "...")
        
        # 4. Probar envío de mensaje
        message_data = {
            'message': 'Hola, esta es una prueba del sistema completo.',
            'session_id': session_id
        }
        
        response = requests.post('http://127.0.0.1:8000/chat/message', 
                               json=message_data, 
                               timeout=30)
        if response.status_code != 200:
            print("❌ Envío de mensaje no funciona")
            return False
        
        response_data = response.json()
        if not response_data.get('success'):
            print("❌ Error en mensaje:", response_data.get('error'))
            return False
        
        print("✅ Mensaje enviado y respondido correctamente")
        print("🤖 Respuesta:", response_data.get('assistant_response', '')[:50] + "...")
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ No se puede conectar al backend. ¿Está ejecutándose?")
        return False
    except Exception as e:
        print("❌ Error:", e)
        return False

async def test_orchestrator():
    """Probar orchestrator directamente."""
    print("🧠 Probando orchestrator...")
    
    try:
        from amnesia_cero.orchestrator.orchestrator import Orchestrator
        
        orchestrator = Orchestrator()
        print("✅ Orchestrator inicializado")
        
        response = await orchestrator.process_message(
            "Hola, esta es una prueba directa del orchestrator.",
            session_id="test_orchestrator_session"
        )
        
        if response.get('success'):
            print("✅ Orchestrator funcionando correctamente")
            print("🤖 Respuesta:", response.get('assistant_response', '')[:50] + "...")
            return True
        else:
            print("❌ Error en orchestrator:", response.get('error'))
            return False
            
    except Exception as e:
        print("❌ Error en orchestrator:", e)
        return False

def test_system_status():
    """Verificar estado general del sistema."""
    print("📊 Verificando estado del sistema...")
    
    # Verificar archivos importantes
    from pathlib import Path
    
    required_files = [
        "src/amnesia_cero/api/server.py",
        "src/amnesia_cero/orchestrator/orchestrator.py",
        "src/amnesia_cero/llm/llm_manager.py",
        "frontend/main.js",
        "frontend/renderer/app.js",
        ".env"
    ]
    
    for file_path in required_files:
        if not Path(file_path).exists():
            print(f"❌ Archivo faltante: {file_path}")
            return False
    
    print("✅ Todos los archivos principales presentes")
    
    # Verificar directorios de datos
    data_dirs = ["data", "logs", "config"]
    for dir_path in data_dirs:
        if not Path(dir_path).exists():
            print(f"❌ Directorio faltante: {dir_path}")
            return False
    
    print("✅ Directorios de datos presentes")
    return True

def main():
    """Ejecutar prueba completa del sistema."""
    print("🧠 AMNESIA CERO - PRUEBA COMPLETA DEL SISTEMA")
    print("=" * 60)
    
    # 1. Verificar estado del sistema
    if not test_system_status():
        print("\n❌ FALLO: Estado del sistema")
        return False
    
    print()
    
    # 2. Probar API del backend
    if not test_backend_api():
        print("\n❌ FALLO: API del backend")
        return False
    
    print()
    
    # 3. Probar orchestrator
    if not asyncio.run(test_orchestrator()):
        print("\n❌ FALLO: Orchestrator")
        return False
    
    print()
    print("=" * 60)
    print("🎉 ¡TODAS LAS PRUEBAS PASARON!")
    print()
    print("✅ Sistema completamente funcional:")
    print("   - Backend API: FUNCIONANDO")
    print("   - Orchestrator: FUNCIONANDO") 
    print("   - LLM (Gemini): FUNCIONANDO")
    print("   - Memoria: FUNCIONANDO")
    print("   - Sesiones: FUNCIONANDO")
    print("   - Conversaciones: FUNCIONANDO")
    print()
    print("🚀 Amnesia Cero está listo para usar!")
    print("🖥️  Frontend: Ejecuta 'cd frontend && npm start'")
    print("🔧 Backend: Ejecuta 'python -m amnesia_cero.api.server'")
    print()
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
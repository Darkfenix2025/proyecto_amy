#!/usr/bin/env python3
"""
Script para probar la conexión completa entre frontend y backend.
"""

import requests
import json
import time

def test_backend_endpoints():
    """Probar todos los endpoints que usa el frontend."""
    base_url = "http://127.0.0.1:8000"
    
    print("🔍 Probando endpoints del backend...")
    print("=" * 50)
    
    # 1. Probar endpoint raíz
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        print(f"✅ Root endpoint: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   API: {data.get('name')} v{data.get('version')}")
    except Exception as e:
        print(f"❌ Root endpoint error: {e}")
    
    # 2. Probar health check
    try:
        response = requests.get(f"{base_url}/system/health", timeout=5)
        print(f"✅ Health check: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Status: {data.get('status')}")
    except Exception as e:
        print(f"❌ Health check error: {e}")
    
    # 3. Probar crear sesión
    try:
        response = requests.post(f"{base_url}/chat/session/new", json={}, timeout=5)
        print(f"✅ Create session: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Success: {data.get('success')}")
            if data.get('session_id'):
                print(f"   Session ID: {data.get('session_id')}")
                return data.get('session_id')
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"❌ Create session error: {e}")
    
    return None

def test_chat_message(session_id):
    """Probar envío de mensaje."""
    if not session_id:
        print("⚠️  No hay session_id, creando una nueva...")
        session_id = "test_session_" + str(int(time.time()))
    
    base_url = "http://127.0.0.1:8000"
    
    try:
        message_data = {
            "message": "Hola, este es un mensaje de prueba",
            "session_id": session_id
        }
        
        response = requests.post(f"{base_url}/chat/message", json=message_data, timeout=30)
        print(f"✅ Send message: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Success: {data.get('success', False)}")
            if data.get('assistant_response'):
                print(f"   Response: {data.get('assistant_response')[:100]}...")
            else:
                print(f"   Error: {data.get('error', 'No response')}")
        else:
            print(f"   Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Send message error: {e}")

def main():
    print("🧠 Amnesia Cero - Test Frontend-Backend Connection")
    print("=" * 60)
    
    # Probar endpoints básicos
    session_id = test_backend_endpoints()
    
    print()
    print("💬 Probando envío de mensaje...")
    print("=" * 50)
    
    # Probar envío de mensaje
    test_chat_message(session_id)
    
    print()
    print("✅ Prueba completada!")
    print()
    print("💡 Si todo funciona aquí, el problema puede estar en:")
    print("   - Configuración de CORS")
    print("   - Formato de datos del frontend")
    print("   - Configuración de Electron")

if __name__ == "__main__":
    main()
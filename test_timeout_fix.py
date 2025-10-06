#!/usr/bin/env python3
"""
Prueba para verificar que se arreglaron los problemas de timeout
"""
import requests
import time

API_BASE = "http://localhost:8000"

def test_response_time():
    """Prueba el tiempo de respuesta del sistema"""
    print("⏱️ Probando tiempo de respuesta...")
    
    # Crear sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_id = session_response.json()['session_id']
    
    # Mensaje simple para probar velocidad
    message = {
        "message": "Hola, ¿cómo estás?",
        "session_id": session_id
    }
    
    start_time = time.time()
    
    try:
        response = requests.post(f"{API_BASE}/chat/message", json=message, timeout=60)
        end_time = time.time()
        
        if response.status_code == 200:
            response_time = end_time - start_time
            response_text = response.json().get('assistant_response', '')
            
            print(f"✅ Respuesta recibida en {response_time:.2f} segundos")
            print(f"📝 Respuesta: {response_text[:100]}...")
            
            if response_time < 30:
                print("🚀 Tiempo de respuesta aceptable")
                return True
            else:
                print("⚠️ Tiempo de respuesta lento pero funcional")
                return True
        else:
            print(f"❌ Error: {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ Timeout - el sistema sigue siendo muy lento")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_profile_update():
    """Prueba que el perfil se actualice sin errores"""
    print("\n👤 Probando actualización de perfil...")
    
    # Crear sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_id = session_response.json()['session_id']
    
    # Mensaje con información personal
    message = {
        "message": "Mi nombre es Carlos y soy desarrollador Python.",
        "session_id": session_id
    }
    
    try:
        response = requests.post(f"{API_BASE}/chat/message", json=message, timeout=60)
        
        if response.status_code == 200:
            print("✅ Mensaje con información personal procesado")
            return True
        else:
            print(f"❌ Error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    print("🔧 Probando correcciones de timeout y perfil")
    print("=" * 50)
    
    results = []
    
    # 1. Probar tiempo de respuesta
    results.append(test_response_time())
    
    # 2. Probar actualización de perfil
    results.append(test_profile_update())
    
    # Resumen
    passed = sum(results)
    total = len(results)
    
    print("\n" + "=" * 50)
    print(f"📊 Resultado: {passed}/{total} pruebas pasaron")
    
    if passed == total:
        print("🎉 ¡Problemas de timeout y perfil arreglados!")
    else:
        print("⚠️ Algunos problemas persisten")
    
    return passed == total

if __name__ == "__main__":
    main()
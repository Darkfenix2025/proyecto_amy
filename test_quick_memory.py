#!/usr/bin/env python3
"""
Prueba rápida del sistema de memoria persistente
"""
import requests
import time

API_BASE = "http://localhost:8000"

def quick_test():
    print("🧠 Prueba rápida de memoria persistente...")
    
    # Sesión 1: Dar información
    session1_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session1_id = session1_response.json()['session_id']
    
    message1 = {
        "message": "Hola, soy Pedro, tengo 30 años y soy ingeniero de software en Madrid.",
        "session_id": session1_id
    }
    
    response1 = requests.post(f"{API_BASE}/chat/message", json=message1)
    print("✅ Información compartida en sesión 1")
    print(f"📝 Respuesta: {response1.json().get('assistant_response', '')[:100]}...")
    
    time.sleep(3)  # Esperar procesamiento
    
    # Sesión 2: Preguntar por la información
    session2_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session2_id = session2_response.json()['session_id']
    
    message2 = {
        "message": "¿Recuerdas mi nombre y edad?",
        "session_id": session2_id
    }
    
    response2 = requests.post(f"{API_BASE}/chat/message", json=message2)
    response_text = response2.json().get('assistant_response', '').lower()
    
    print("✅ Pregunta en sesión 2")
    print(f"📝 Respuesta completa: {response2.json().get('assistant_response', '')}")
    
    # Verificar memoria
    remembers_name = 'pedro' in response_text
    remembers_age = '30' in response_text
    
    print(f"\n🔍 Análisis:")
    print(f"   - Recuerda nombre: {'✅' if remembers_name else '❌'}")
    print(f"   - Recuerda edad: {'✅' if remembers_age else '❌'}")
    
    return remembers_name and remembers_age

if __name__ == "__main__":
    success = quick_test()
    print(f"\n{'🎉 ¡Memoria funcionando!' if success else '❌ Memoria no funciona'}")
#!/usr/bin/env python3
"""
Script de prueba específico para la inyección de contexto
"""
import requests
import json
import time

API_BASE = "http://localhost:8000"

def test_context_injection_detailed():
    """Prueba detallada de la inyección de contexto"""
    print("🔍 Probando inyección de contexto detallada...")
    
    # Crear nueva sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_data = session_response.json()
    session_id = session_data['session_id']
    print(f"📝 Sesión creada: {session_id}")
    
    # Enviar primer mensaje con información muy específica
    message1 = {
        "message": "Mi nombre es Carlos Rodriguez y trabajo como ingeniero de software en Madrid. Mi número de teléfono es 123-456-789 y mi color favorito es el azul marino.",
        "session_id": session_id
    }
    
    print("📤 Enviando primer mensaje con información específica...")
    response1 = requests.post(f"{API_BASE}/chat/message", json=message1)
    if response1.status_code == 200:
        data1 = response1.json()
        print(f"✅ Primer mensaje procesado")
        print(f"📝 Respuesta: {data1.get('assistant_response', '')[:150]}...")
    else:
        print(f"❌ Error en primer mensaje: {response1.status_code}")
        return False
    
    # Esperar para que se procese la memoria
    print("⏳ Esperando procesamiento de memoria...")
    time.sleep(3)
    
    # Enviar segundo mensaje pidiendo información específica
    message2 = {
        "message": "¿Cuál es mi nombre completo y dónde trabajo?",
        "session_id": session_id
    }
    
    print("📤 Enviando segundo mensaje pidiendo información específica...")
    response2 = requests.post(f"{API_BASE}/chat/message", json=message2)
    if response2.status_code == 200:
        data2 = response2.json()
        response_text = data2.get('assistant_response', '').lower()
        print(f"✅ Segundo mensaje procesado")
        print(f"📝 Respuesta completa: {data2.get('assistant_response', '')}")
        
        # Verificar información específica
        has_name = 'carlos' in response_text and 'rodriguez' in response_text
        has_job = 'ingeniero' in response_text or 'software' in response_text
        has_location = 'madrid' in response_text
        
        print(f"🔍 Análisis de memoria:")
        print(f"   - Nombre: {'✅' if has_name else '❌'} Carlos Rodriguez")
        print(f"   - Trabajo: {'✅' if has_job else '❌'} Ingeniero de software")
        print(f"   - Ubicación: {'✅' if has_location else '❌'} Madrid")
        
        if has_name and has_job:
            print("✅ El sistema RECUERDA la información específica!")
            return True
        else:
            print("❌ El sistema NO recuerda la información específica")
            return False
    else:
        print(f"❌ Error en segundo mensaje: {response2.status_code}")
        return False

def test_cross_session_memory():
    """Prueba la memoria entre sesiones diferentes"""
    print("🔄 Probando memoria entre sesiones...")
    
    # Primera sesión
    session1_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session1_data = session1_response.json()
    session1_id = session1_data['session_id']
    
    # Mensaje en primera sesión
    message1 = {
        "message": "Soy un experto en inteligencia artificial y trabajo específicamente con modelos de lenguaje grandes como GPT y Gemini.",
        "session_id": session1_id
    }
    
    response1 = requests.post(f"{API_BASE}/chat/message", json=message1)
    if response1.status_code != 200:
        print(f"❌ Error en primera sesión: {response1.status_code}")
        return False
    
    print("✅ Información almacenada en primera sesión")
    time.sleep(2)
    
    # Segunda sesión
    session2_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session2_data = session2_response.json()
    session2_id = session2_data['session_id']
    
    # Mensaje relacionado en segunda sesión
    message2 = {
        "message": "¿Qué sabes sobre modelos de lenguaje grandes?",
        "session_id": session2_id
    }
    
    response2 = requests.post(f"{API_BASE}/chat/message", json=message2)
    if response2.status_code == 200:
        data2 = response2.json()
        response_text = data2.get('assistant_response', '')
        print(f"✅ Respuesta en segunda sesión: {response_text[:200]}...")
        
        # Si usa memoria vectorial, debería dar una respuesta más informada
        if len(response_text) > 200 and ('gpt' in response_text.lower() or 'gemini' in response_text.lower()):
            print("✅ La memoria vectorial está funcionando entre sesiones!")
            return True
        else:
            print("⚠️ La respuesta parece genérica, memoria vectorial limitada")
            return False
    else:
        print(f"❌ Error en segunda sesión: {response2.status_code}")
        return False

def main():
    print("🧠 Probando Inyección de Contexto de Amnesia Cero")
    print("=" * 60)
    
    results = []
    
    # 1. Probar contexto dentro de sesión
    print("1. Probando contexto dentro de sesión...")
    results.append(test_context_injection_detailed())
    print()
    
    # 2. Probar memoria entre sesiones
    print("2. Probando memoria entre sesiones...")
    results.append(test_cross_session_memory())
    print()
    
    # Resumen
    passed = sum(results)
    total = len(results)
    
    print("=" * 60)
    print(f"📊 Resumen: {passed}/{total} pruebas pasaron")
    
    if passed == total:
        print("🎉 ¡El sistema de contexto funciona correctamente!")
    else:
        print("⚠️ Hay problemas con el sistema de contexto")
    
    return passed == total

if __name__ == "__main__":
    main()
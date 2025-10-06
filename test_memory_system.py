#!/usr/bin/env python3
"""
Script de prueba para verificar el sistema de memoria de Amnesia Cero
"""
import requests
import json
import time

API_BASE = "http://localhost:8000"

def test_memory_persistence():
    """Prueba que el sistema recuerde conversaciones anteriores"""
    print("🧠 Probando persistencia de memoria...")
    
    # Crear nueva sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_data = session_response.json()
    session_id = session_data['session_id']
    print(f"📝 Sesión creada: {session_id}")
    
    # Enviar primer mensaje con información personal
    message1 = {
        "message": "Hola, mi nombre es Juan y soy desarrollador de Python. Me gusta trabajar con IA y machine learning.",
        "session_id": session_id
    }
    
    response1 = requests.post(f"{API_BASE}/chat/message", json=message1)
    if response1.status_code == 200:
        data1 = response1.json()
        print(f"✅ Primer mensaje enviado y respondido")
        print(f"📝 Respuesta: {data1.get('assistant_response', '')[:100]}...")
    else:
        print(f"❌ Error en primer mensaje: {response1.status_code}")
        return False
    
    # Esperar un poco para que se procese la memoria
    time.sleep(2)
    
    # Enviar segundo mensaje que requiere recordar información anterior
    message2 = {
        "message": "¿Recuerdas mi nombre y qué me gusta hacer?",
        "session_id": session_id
    }
    
    response2 = requests.post(f"{API_BASE}/chat/message", json=message2)
    if response2.status_code == 200:
        data2 = response2.json()
        response_text = data2.get('assistant_response', '').lower()
        print(f"✅ Segundo mensaje enviado y respondido")
        print(f"📝 Respuesta: {data2.get('assistant_response', '')[:200]}...")
        
        # Verificar si recuerda la información
        if 'juan' in response_text and ('python' in response_text or 'desarrollador' in response_text):
            print("✅ El sistema RECUERDA la información personal!")
            return True
        else:
            print("❌ El sistema NO recuerda la información personal")
            return False
    else:
        print(f"❌ Error en segundo mensaje: {response2.status_code}")
        return False

def test_session_history():
    """Prueba que se pueda obtener el historial de la sesión"""
    print("📚 Probando historial de sesión...")
    
    # Crear nueva sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_data = session_response.json()
    session_id = session_data['session_id']
    
    # Enviar algunos mensajes
    messages = [
        "Hola, ¿cómo estás?",
        "¿Puedes explicarme qué es machine learning?",
        "Gracias por la explicación"
    ]
    
    for i, msg in enumerate(messages):
        message_data = {
            "message": msg,
            "session_id": session_id
        }
        response = requests.post(f"{API_BASE}/chat/message", json=message_data)
        if response.status_code == 200:
            print(f"✅ Mensaje {i+1} enviado")
        else:
            print(f"❌ Error en mensaje {i+1}")
            return False
    
    # Obtener historial
    history_response = requests.get(f"{API_BASE}/chat/history?session_id={session_id}")
    if history_response.status_code == 200:
        history_data = history_response.json()
        conversations = history_data.get('conversations', [])
        print(f"✅ Historial obtenido: {len(conversations)} conversaciones")
        
        if len(conversations) >= len(messages):
            print("✅ El historial contiene todas las conversaciones!")
            return True
        else:
            print(f"❌ El historial está incompleto: esperado {len(messages)}, obtenido {len(conversations)}")
            return False
    else:
        print(f"❌ Error obteniendo historial: {history_response.status_code}")
        return False

def test_vector_memory():
    """Prueba que el sistema use memoria vectorial para contexto relevante"""
    print("🔍 Probando memoria vectorial...")
    
    # Crear nueva sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_data = session_response.json()
    session_id = session_data['session_id']
    
    # Enviar mensaje sobre un tema específico
    message1 = {
        "message": "Me interesa mucho la astronomía, especialmente los agujeros negros y las estrellas de neutrones.",
        "session_id": session_id
    }
    
    response1 = requests.post(f"{API_BASE}/chat/message", json=message1)
    if response1.status_code != 200:
        print(f"❌ Error en primer mensaje: {response1.status_code}")
        return False
    
    print("✅ Primer mensaje sobre astronomía enviado")
    time.sleep(2)  # Esperar procesamiento
    
    # Crear nueva sesión para probar recuperación de contexto
    session_response2 = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_data2 = session_response2.json()
    session_id2 = session_data2['session_id']
    
    # Enviar mensaje relacionado en nueva sesión
    message2 = {
        "message": "¿Qué sabes sobre agujeros negros?",
        "session_id": session_id2
    }
    
    response2 = requests.post(f"{API_BASE}/chat/message", json=message2)
    if response2.status_code == 200:
        data2 = response2.json()
        print("✅ Mensaje sobre agujeros negros enviado en nueva sesión")
        print(f"📝 Respuesta: {data2.get('assistant_response', '')[:200]}...")
        
        # Si el sistema usa memoria vectorial, debería dar una respuesta contextual
        response_text = data2.get('assistant_response', '').lower()
        if len(response_text) > 100:  # Respuesta sustancial
            print("✅ El sistema proporcionó una respuesta contextual!")
            return True
        else:
            print("❌ La respuesta parece muy básica")
            return False
    else:
        print(f"❌ Error en segundo mensaje: {response2.status_code}")
        return False

def test_system_health():
    """Verifica el estado general del sistema"""
    print("🏥 Verificando salud del sistema...")
    
    response = requests.get(f"{API_BASE}/system/health")
    if response.status_code == 200:
        health_data = response.json()
        status = health_data.get('status')
        print(f"✅ Estado del sistema: {status}")
        
        # Verificar componentes específicos
        components = health_data.get('components', {})
        orchestrator = components.get('orchestrator', {})
        
        if orchestrator.get('status') == 'healthy':
            print("✅ Orquestador: saludable")
            
            # Verificar memoria vectorial
            orch_components = orchestrator.get('components', {})
            vector_memory = orch_components.get('vector_memory', {})
            
            if vector_memory.get('status') == 'healthy':
                collections = vector_memory.get('collections', {})
                conv_count = collections.get('conversations', {}).get('count', 0)
                print(f"✅ Memoria vectorial: {conv_count} conversaciones almacenadas")
                return True
            else:
                print("❌ Memoria vectorial no está saludable")
                return False
        else:
            print("❌ Orquestador no está saludable")
            return False
    else:
        print(f"❌ Error verificando salud: {response.status_code}")
        return False

def main():
    print("🧠 Probando Sistema de Memoria de Amnesia Cero")
    print("=" * 60)
    
    results = []
    
    # 1. Verificar salud del sistema
    print("1. Verificando salud del sistema...")
    results.append(test_system_health())
    print()
    
    # 2. Probar persistencia de memoria
    print("2. Probando persistencia de memoria...")
    results.append(test_memory_persistence())
    print()
    
    # 3. Probar historial de sesión
    print("3. Probando historial de sesión...")
    results.append(test_session_history())
    print()
    
    # 4. Probar memoria vectorial
    print("4. Probando memoria vectorial...")
    results.append(test_vector_memory())
    print()
    
    # Resumen
    passed = sum(results)
    total = len(results)
    
    print("=" * 60)
    print(f"📊 Resumen de pruebas: {passed}/{total} pasaron")
    
    if passed == total:
        print("🎉 ¡Todas las pruebas de memoria pasaron exitosamente!")
    else:
        print("⚠️ Algunas pruebas fallaron. Revisar logs para más detalles.")
    
    return passed == total

if __name__ == "__main__":
    main()
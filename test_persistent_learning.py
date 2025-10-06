#!/usr/bin/env python3
"""
Script de prueba para el aprendizaje persistente del usuario
"""
import requests
import json
import time

API_BASE = "http://localhost:8000"

def test_progressive_learning():
    """Prueba que el sistema aprenda progresivamente sobre el usuario"""
    print("🧠 Probando aprendizaje progresivo del usuario...")
    
    # Sesión 1: Información básica
    print("\n📝 SESIÓN 1: Información básica")
    session1_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session1_data = session1_response.json()
    session1_id = session1_data['session_id']
    
    message1 = {
        "message": "Hola, mi nombre es María y soy doctora en medicina. Trabajo en un hospital en Valencia.",
        "session_id": session1_id
    }
    
    response1 = requests.post(f"{API_BASE}/chat/message", json=message1)
    if response1.status_code == 200:
        print("✅ Información básica compartida")
        print(f"📝 Respuesta: {response1.json().get('assistant_response', '')[:100]}...")
    else:
        print(f"❌ Error: {response1.status_code}")
        return False
    
    time.sleep(2)
    
    # Sesión 2: Más detalles personales
    print("\n📝 SESIÓN 2: Detalles personales (nueva sesión)")
    session2_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session2_data = session2_response.json()
    session2_id = session2_data['session_id']
    
    message2 = {
        "message": "Me especializo en cardiología y tengo 35 años. Me gusta mucho la investigación médica y leer papers científicos.",
        "session_id": session2_id
    }
    
    response2 = requests.post(f"{API_BASE}/chat/message", json=message2)
    if response2.status_code == 200:
        print("✅ Detalles personales compartidos")
        print(f"📝 Respuesta: {response2.json().get('assistant_response', '')[:100]}...")
    else:
        print(f"❌ Error: {response2.status_code}")
        return False
    
    time.sleep(2)
    
    # Sesión 3: Intereses y hobbies
    print("\n📝 SESIÓN 3: Intereses y hobbies (nueva sesión)")
    session3_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session3_data = session3_response.json()
    session3_id = session3_data['session_id']
    
    message3 = {
        "message": "En mi tiempo libre me gusta correr maratones y cocinar comida mediterránea. También toco el piano desde pequeña.",
        "session_id": session3_id
    }
    
    response3 = requests.post(f"{API_BASE}/chat/message", json=message3)
    if response3.status_code == 200:
        print("✅ Intereses compartidos")
        print(f"📝 Respuesta: {response3.json().get('assistant_response', '')[:100]}...")
    else:
        print(f"❌ Error: {response3.status_code}")
        return False
    
    time.sleep(3)  # Dar tiempo para que se procesen los embeddings
    
    # Sesión 4: Prueba de memoria completa
    print("\n📝 SESIÓN 4: Prueba de memoria completa (nueva sesión)")
    session4_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session4_data = session4_response.json()
    session4_id = session4_data['session_id']
    
    message4 = {
        "message": "¿Puedes contarme todo lo que sabes sobre mí? Incluye mi nombre, profesión, edad, especialidad, ubicación y hobbies.",
        "session_id": session4_id
    }
    
    response4 = requests.post(f"{API_BASE}/chat/message", json=message4)
    if response4.status_code == 200:
        response_text = response4.json().get('assistant_response', '').lower()
        print("✅ Prueba de memoria completa")
        print(f"📝 Respuesta completa:\n{response4.json().get('assistant_response', '')}")
        
        # Verificar que recuerde información de todas las sesiones
        checks = {
            "nombre": 'maría' in response_text,
            "profesión": 'doctora' in response_text or 'medicina' in response_text,
            "especialidad": 'cardiología' in response_text or 'cardiólog' in response_text,
            "edad": '35' in response_text,
            "ubicación": 'valencia' in response_text,
            "investigación": 'investigación' in response_text or 'papers' in response_text,
            "deporte": 'correr' in response_text or 'maratón' in response_text,
            "cocina": 'cocinar' in response_text or 'mediterránea' in response_text,
            "música": 'piano' in response_text
        }
        
        print(f"\n🔍 Análisis de memoria persistente:")
        for item, found in checks.items():
            print(f"   - {item.title()}: {'✅' if found else '❌'}")
        
        success_rate = sum(checks.values()) / len(checks)
        print(f"📊 Tasa de memoria persistente: {success_rate:.1%}")
        
        return success_rate >= 0.7  # Al menos 70% de la información recordada
    else:
        print(f"❌ Error en prueba de memoria: {response4.status_code}")
        return False

def test_adaptive_responses():
    """Prueba que el sistema se adapte al estilo de comunicación del usuario"""
    print("\n🎭 Probando adaptación al estilo de comunicación...")
    
    # Sesión 1: Establecer estilo formal
    session1_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session1_data = session1_response.json()
    session1_id = session1_data['session_id']
    
    formal_messages = [
        "Buenos días. Me dirijo a usted para solicitar información sobre inteligencia artificial.",
        "Agradecería mucho si pudiera proporcionarme detalles técnicos sobre machine learning.",
        "Por favor, ¿podría explicarme los fundamentos de las redes neuronales?"
    ]
    
    print("📤 Estableciendo estilo formal...")
    for msg in formal_messages:
        message_data = {"message": msg, "session_id": session1_id}
        response = requests.post(f"{API_BASE}/chat/message", json=message_data)
        if response.status_code == 200:
            print("✅ Mensaje formal procesado")
        time.sleep(1)
    
    time.sleep(2)
    
    # Sesión 2: Probar adaptación
    session2_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session2_data = session2_response.json()
    session2_id = session2_data['session_id']
    
    test_message = {
        "message": "¿Qué opinas sobre el futuro de la IA?",
        "session_id": session2_id
    }
    
    response = requests.post(f"{API_BASE}/chat/message", json=test_message)
    if response.status_code == 200:
        response_text = response.json().get('assistant_response', '')
        print("✅ Respuesta adaptativa recibida")
        print(f"📝 Respuesta: {response_text[:200]}...")
        
        # Verificar si mantiene un tono más formal
        formal_indicators = ['usted', 'considero', 'perspectiva', 'análisis', 'estimado', 'cordialmente']
        formal_score = sum(1 for indicator in formal_indicators if indicator in response_text.lower())
        
        print(f"🎯 Indicadores de formalidad encontrados: {formal_score}")
        return formal_score > 0
    else:
        print(f"❌ Error: {response.status_code}")
        return False

def test_contextual_memory():
    """Prueba que el sistema use memoria contextual relevante"""
    print("\n🔍 Probando memoria contextual relevante...")
    
    # Establecer contexto sobre programación
    session1_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session1_data = session1_response.json()
    session1_id = session1_data['session_id']
    
    programming_context = {
        "message": "Soy desarrollador senior de Python con 8 años de experiencia. He trabajado con Django, Flask, FastAPI y me especializo en APIs REST y microservicios.",
        "session_id": session1_id
    }
    
    response1 = requests.post(f"{API_BASE}/chat/message", json=programming_context)
    if response1.status_code != 200:
        print(f"❌ Error estableciendo contexto: {response1.status_code}")
        return False
    
    print("✅ Contexto de programación establecido")
    time.sleep(2)
    
    # Nueva sesión - pregunta relacionada
    session2_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session2_data = session2_response.json()
    session2_id = session2_data['session_id']
    
    related_question = {
        "message": "¿Qué framework de Python recomendarías para una API?",
        "session_id": session2_id
    }
    
    response2 = requests.post(f"{API_BASE}/chat/message", json=related_question)
    if response2.status_code == 200:
        response_text = response2.json().get('assistant_response', '').lower()
        print("✅ Pregunta relacionada procesada")
        print(f"📝 Respuesta: {response2.json().get('assistant_response', '')[:200]}...")
        
        # Verificar si usa el contexto previo
        context_indicators = ['fastapi', 'django', 'flask', 'experiencia', 'microservicios', 'rest']
        context_score = sum(1 for indicator in context_indicators if indicator in response_text)
        
        print(f"🎯 Indicadores de contexto encontrados: {context_score}")
        return context_score >= 2
    else:
        print(f"❌ Error: {response2.status_code}")
        return False

def main():
    print("🧠 Probando Sistema de Aprendizaje Persistente de Amnesia Cero")
    print("=" * 80)
    
    results = []
    
    # 1. Probar aprendizaje progresivo
    print("1. Probando aprendizaje progresivo...")
    results.append(test_progressive_learning())
    print()
    
    # 2. Probar adaptación de estilo
    print("2. Probando adaptación de estilo...")
    results.append(test_adaptive_responses())
    print()
    
    # 3. Probar memoria contextual
    print("3. Probando memoria contextual...")
    results.append(test_contextual_memory())
    print()
    
    # Resumen
    passed = sum(results)
    total = len(results)
    
    print("=" * 80)
    print(f"📊 Resumen de pruebas: {passed}/{total} pasaron")
    
    if passed == total:
        print("🎉 ¡El sistema de aprendizaje persistente funciona perfectamente!")
        print("✨ El sistema ahora conoce al usuario y se adapta a él")
    elif passed >= total // 2:
        print("⚠️ El sistema funciona parcialmente, algunas mejoras necesarias")
    else:
        print("❌ El sistema necesita ajustes importantes en el aprendizaje persistente")
    
    return passed >= total // 2

if __name__ == "__main__":
    main()
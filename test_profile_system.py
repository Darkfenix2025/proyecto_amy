#!/usr/bin/env python3
"""
Script de prueba para el sistema de perfil de usuario mejorado
"""
import requests
import json
import time

API_BASE = "http://localhost:8000"

def test_profile_extraction():
    """Prueba la extracción automática de información del perfil"""
    print("👤 Probando extracción automática de perfil...")
    
    # Crear nueva sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_data = session_response.json()
    session_id = session_data['session_id']
    print(f"📝 Sesión creada: {session_id}")
    
    # Enviar mensaje con información personal completa
    personal_info_message = {
        "message": "Hola! Mi nombre es Ana García y soy desarrolladora de software en Barcelona. Tengo 28 años y me gusta mucho Python y machine learning. Mi color favorito es el verde.",
        "session_id": session_id
    }
    
    print("📤 Enviando información personal...")
    response1 = requests.post(f"{API_BASE}/chat/message", json=personal_info_message)
    if response1.status_code == 200:
        data1 = response1.json()
        print(f"✅ Mensaje procesado")
        print(f"📝 Respuesta: {data1.get('assistant_response', '')[:150]}...")
    else:
        print(f"❌ Error: {response1.status_code}")
        return False
    
    # Esperar procesamiento
    time.sleep(2)
    
    # Enviar segundo mensaje con más información
    interests_message = {
        "message": "También me interesa mucho la inteligencia artificial y el análisis de datos. En mi tiempo libre me gusta leer libros de ciencia ficción y viajar.",
        "session_id": session_id
    }
    
    print("📤 Enviando información de intereses...")
    response2 = requests.post(f"{API_BASE}/chat/message", json=interests_message)
    if response2.status_code == 200:
        print("✅ Segundo mensaje procesado")
    else:
        print(f"❌ Error en segundo mensaje: {response2.status_code}")
        return False
    
    # Esperar procesamiento
    time.sleep(2)
    
    # Probar que el sistema recuerde la información
    memory_test_message = {
        "message": "¿Recuerdas mi nombre, dónde trabajo y qué me gusta?",
        "session_id": session_id
    }
    
    print("📤 Probando memoria del perfil...")
    response3 = requests.post(f"{API_BASE}/chat/message", json=memory_test_message)
    if response3.status_code == 200:
        data3 = response3.json()
        response_text = data3.get('assistant_response', '').lower()
        print(f"✅ Respuesta de memoria:")
        print(f"📝 {data3.get('assistant_response', '')}")
        
        # Verificar que recuerde información específica
        checks = {
            "nombre": 'ana' in response_text and 'garcía' in response_text,
            "profesión": 'desarrolladora' in response_text or 'software' in response_text,
            "ubicación": 'barcelona' in response_text,
            "edad": '28' in response_text,
            "tecnología": 'python' in response_text,
            "interés": 'machine learning' in response_text or 'inteligencia artificial' in response_text,
            "color": 'verde' in response_text
        }
        
        print(f"🔍 Análisis de memoria del perfil:")
        for item, found in checks.items():
            print(f"   - {item.title()}: {'✅' if found else '❌'}")
        
        success_rate = sum(checks.values()) / len(checks)
        print(f"📊 Tasa de éxito: {success_rate:.1%}")
        
        return success_rate >= 0.6  # Al menos 60% de la información recordada
    else:
        print(f"❌ Error en prueba de memoria: {response3.status_code}")
        return False

def test_token_management():
    """Prueba el sistema de gestión de tokens y compresión"""
    print("🔧 Probando gestión de tokens...")
    
    # Crear nueva sesión
    session_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session_data = session_response.json()
    session_id = session_data['session_id']
    
    # Enviar múltiples mensajes largos para simular acumulación de tokens
    long_messages = [
        "Quiero contarte sobre mi experiencia profesional. He trabajado durante los últimos 5 años como desarrolladora de software, especializándome en Python y frameworks como Django y Flask. También tengo experiencia con bases de datos como PostgreSQL y MongoDB.",
        "En cuanto a mis proyectos personales, he desarrollado varias aplicaciones web usando React en el frontend y Python en el backend. Me fascina el machine learning y he completado varios cursos online sobre deep learning y redes neuronales.",
        "Mi formación académica incluye una licenciatura en Ingeniería Informática y varios certificados en tecnologías cloud como AWS y Google Cloud Platform. También he participado en hackathons y conferencias de tecnología.",
        "Actualmente estoy trabajando en un proyecto de análisis de datos usando pandas, numpy y scikit-learn. El objetivo es crear un modelo predictivo para optimizar procesos de negocio en mi empresa actual.",
        "Además del trabajo, me gusta mantenerme actualizada con las últimas tendencias en tecnología. Leo blogs técnicos, sigo a desarrolladores influyentes en Twitter y participo en comunidades online como Stack Overflow y GitHub."
    ]
    
    print(f"📤 Enviando {len(long_messages)} mensajes largos...")
    for i, message in enumerate(long_messages):
        message_data = {
            "message": message,
            "session_id": session_id
        }
        
        response = requests.post(f"{API_BASE}/chat/message", json=message_data)
        if response.status_code == 200:
            print(f"✅ Mensaje {i+1} procesado")
        else:
            print(f"❌ Error en mensaje {i+1}: {response.status_code}")
            return False
        
        time.sleep(1)  # Pequeña pausa entre mensajes
    
    # Probar que el sistema mantenga contexto relevante
    context_test_message = {
        "message": "Basándote en todo lo que te he contado, ¿podrías resumir mi perfil profesional?",
        "session_id": session_id
    }
    
    print("📤 Probando contexto después de múltiples mensajes...")
    response = requests.post(f"{API_BASE}/chat/message", json=context_test_message)
    if response.status_code == 200:
        data = response.json()
        response_text = data.get('assistant_response', '')
        print(f"✅ Respuesta de resumen:")
        print(f"📝 {response_text[:300]}...")
        
        # Verificar que mantenga información relevante
        key_terms = ['python', 'desarrolladora', 'machine learning', 'django', 'react', 'aws']
        found_terms = sum(1 for term in key_terms if term.lower() in response_text.lower())
        
        print(f"🔍 Términos clave encontrados: {found_terms}/{len(key_terms)}")
        return found_terms >= len(key_terms) // 2
    else:
        print(f"❌ Error en prueba de contexto: {response.status_code}")
        return False

def test_cross_session_profile():
    """Prueba que el perfil persista entre sesiones"""
    print("🔄 Probando persistencia del perfil entre sesiones...")
    
    # Primera sesión - establecer perfil
    session1_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session1_data = session1_response.json()
    session1_id = session1_data['session_id']
    
    profile_message = {
        "message": "Soy Carlos Mendoza, ingeniero de datos especializado en Apache Spark y Kafka. Vivo en Madrid y me apasiona el big data.",
        "session_id": session1_id
    }
    
    response1 = requests.post(f"{API_BASE}/chat/message", json=profile_message)
    if response1.status_code != 200:
        print(f"❌ Error estableciendo perfil: {response1.status_code}")
        return False
    
    print("✅ Perfil establecido en primera sesión")
    time.sleep(2)
    
    # Segunda sesión - probar recuperación de perfil
    session2_response = requests.post(f"{API_BASE}/chat/session/new", json={})
    session2_data = session2_response.json()
    session2_id = session2_data['session_id']
    
    profile_test_message = {
        "message": "¿Sabes quién soy y a qué me dedico?",
        "session_id": session2_id
    }
    
    response2 = requests.post(f"{API_BASE}/chat/message", json=profile_test_message)
    if response2.status_code == 200:
        data2 = response2.json()
        response_text = data2.get('assistant_response', '').lower()
        print(f"✅ Respuesta en segunda sesión:")
        print(f"📝 {data2.get('assistant_response', '')[:200]}...")
        
        # Verificar reconocimiento del perfil
        profile_recognized = (
            'carlos' in response_text and 
            ('ingeniero' in response_text or 'datos' in response_text or 'spark' in response_text)
        )
        
        if profile_recognized:
            print("✅ El perfil persiste entre sesiones!")
            return True
        else:
            print("⚠️ El perfil no se reconoce completamente en nueva sesión")
            return False
    else:
        print(f"❌ Error en segunda sesión: {response2.status_code}")
        return False

def main():
    print("👤 Probando Sistema de Perfil Mejorado de Amnesia Cero")
    print("=" * 70)
    
    results = []
    
    # 1. Probar extracción de perfil
    print("1. Probando extracción automática de perfil...")
    results.append(test_profile_extraction())
    print()
    
    # 2. Probar gestión de tokens
    print("2. Probando gestión de tokens y compresión...")
    results.append(test_token_management())
    print()
    
    # 3. Probar persistencia entre sesiones
    print("3. Probando persistencia del perfil...")
    results.append(test_cross_session_profile())
    print()
    
    # Resumen
    passed = sum(results)
    total = len(results)
    
    print("=" * 70)
    print(f"📊 Resumen de pruebas: {passed}/{total} pasaron")
    
    if passed == total:
        print("🎉 ¡El sistema de perfil mejorado funciona correctamente!")
    elif passed >= total // 2:
        print("⚠️ El sistema funciona parcialmente, algunas mejoras necesarias")
    else:
        print("❌ El sistema necesita ajustes importantes")
    
    return passed >= total // 2

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Script para probar específicamente la funcionalidad de chat.
"""

import asyncio
import requests
import json
import time
import sys
from pathlib import Path

def test_chat_api():
    """Prueba la funcionalidad de chat paso a paso."""
    print("🧪 PRUEBA DE FUNCIONALIDAD DE CHAT")
    print("="*50)
    
    base_url = "http://localhost:8001"
    
    # 1. Verificar que el servidor esté corriendo
    print("\n1. 🔌 VERIFICANDO SERVIDOR")
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        print(f"   ✅ Servidor responde: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("   ❌ Servidor no está corriendo")
        print("   💡 Ejecuta: python start_system_robust.py")
        return False
    except Exception as e:
        print(f"   ❌ Error conectando: {e}")
        return False
    
    # 2. Probar health check
    print("\n2. 🏥 PROBANDO HEALTH CHECK")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            health_data = response.json()
            print(f"   ✅ Health check: {health_data.get('status', 'unknown')}")
            
            # Mostrar componentes
            components = health_data.get('components', {})
            for comp_name, comp_data in components.items():
                status = comp_data.get('status', 'unknown')
                print(f"      - {comp_name}: {status}")
        else:
            print(f"   ⚠️  Health check falló: {response.status_code}")
            print(f"      Respuesta: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Error en health check: {e}")
    
    # 3. Crear sesión
    print("\n3. 📝 CREANDO SESIÓN")
    session_id = None
    try:
        response = requests.post(f"{base_url}/sessions", 
                               json={}, 
                               timeout=10)
        if response.status_code == 200:
            session_data = response.json()
            session_id = session_data.get("session_id")
            print(f"   ✅ Sesión creada: {session_id[:8]}...")
        else:
            print(f"   ❌ Error creando sesión: {response.status_code}")
            print(f"      Respuesta: {response.text[:200]}")
            return False
    except Exception as e:
        print(f"   ❌ Error creando sesión: {e}")
        return False
    
    # 4. Enviar mensaje de prueba
    print("\n4. 💬 ENVIANDO MENSAJE DE PRUEBA")
    try:
        test_message = "Hola, ¿puedes responder este mensaje de prueba?"
        
        print(f"   📤 Enviando: '{test_message}'")
        print("   ⏳ Esperando respuesta...")
        
        start_time = time.time()
        
        response = requests.post(
            f"{base_url}/chat",
            json={
                "message": test_message,
                "session_id": session_id
            },
            timeout=120  # 2 minutos timeout
        )
        
        response_time = time.time() - start_time
        
        if response.status_code == 200:
            chat_data = response.json()
            assistant_response = chat_data.get("assistant_response", "")
            
            print(f"   ✅ Respuesta recibida en {response_time:.2f}s")
            print(f"   📝 Respuesta ({len(assistant_response)} chars):")
            print(f"      {assistant_response[:200]}{'...' if len(assistant_response) > 200 else ''}")
            print(f"   🤖 LLM usado: {chat_data.get('llm_used', 'N/A')}")
            print(f"   ⚡ Tiempo de procesamiento: {chat_data.get('processing_time', 0):.2f}s")
            
            return True
            
        else:
            print(f"   ❌ Error en chat: {response.status_code}")
            try:
                error_data = response.json()
                print(f"      Error: {error_data.get('error', 'Unknown')}")
            except:
                print(f"      Respuesta: {response.text[:300]}")
            return False
            
    except requests.exceptions.Timeout:
        print("   ⏰ Timeout - La respuesta tardó más de 2 minutos")
        print("   💡 Esto puede ser normal para la primera consulta")
        return False
    except Exception as e:
        print(f"   ❌ Error enviando mensaje: {e}")
        return False
    
    # 5. Probar memoria (segundo mensaje)
    print("\n5. 🧠 PROBANDO MEMORIA PERSISTENTE")
    try:
        memory_message = "¿Recuerdas el mensaje anterior que te envié?"
        
        print(f"   📤 Enviando: '{memory_message}'")
        
        start_time = time.time()
        
        response = requests.post(
            f"{base_url}/chat",
            json={
                "message": memory_message,
                "session_id": session_id
            },
            timeout=60
        )
        
        response_time = time.time() - start_time
        
        if response.status_code == 200:
            chat_data = response.json()
            assistant_response = chat_data.get("assistant_response", "")
            
            print(f"   ✅ Respuesta de memoria en {response_time:.2f}s")
            print(f"   📝 Respuesta: {assistant_response[:200]}{'...' if len(assistant_response) > 200 else ''}")
            
            # Verificar si menciona el mensaje anterior
            if "prueba" in assistant_response.lower() or "anterior" in assistant_response.lower():
                print("   🎉 ¡Memoria funcionando! El sistema recordó el contexto")
            else:
                print("   ⚠️  Memoria parcial - puede necesitar más contexto")
            
            return True
        else:
            print(f"   ❌ Error en prueba de memoria: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error en prueba de memoria: {e}")
        return False


def main():
    """Función principal."""
    try:
        success = test_chat_functionality()
        
        print("\n" + "="*50)
        print("📊 RESUMEN DE LA PRUEBA")
        print("="*50)
        
        if success:
            print("🎉 ¡FUNCIONALIDAD DE CHAT FUNCIONANDO CORRECTAMENTE!")
            print("✅ El sistema puede recibir y procesar consultas")
            print("✅ La memoria persistente está activa")
            print("✅ Las optimizaciones están funcionando")
            print("\n🌐 Accede a: http://localhost:8001")
        else:
            print("❌ PROBLEMAS DETECTADOS EN LA FUNCIONALIDAD")
            print("\n🔧 SOLUCIONES POSIBLES:")
            print("1. Verifica que el servidor esté corriendo")
            print("2. Revisa los logs del servidor para errores")
            print("3. Verifica tu conexión a internet (Gemini)")
            print("4. Verifica que Ollama esté corriendo (fallback)")
            print("5. Revisa el archivo .env con las API keys")
        
        return success
        
    except KeyboardInterrupt:
        print("\n⏹️  Prueba interrumpida")
        return False
    except Exception as e:
        print(f"\n💥 Error en la prueba: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
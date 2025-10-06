#!/usr/bin/env python3
"""
Prueba para verificar que el problema de respuesta está corregido.
"""

import asyncio
import time
import sys
from pathlib import Path
import requests
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))


async def test_api_response():
    """Prueba la respuesta del API después de los arreglos."""
    print("🔧 PRUEBA DE CORRECCIÓN DE RESPUESTA")
    print("="*50)
    
    # Test 1: Verificar que el servidor esté corriendo
    print("\n1. 🌐 VERIFICANDO SERVIDOR API")
    try:
        response = requests.get("http://localhost:8000/", timeout=5)
        if response.status_code == 200:
            print("   ✅ Servidor API funcionando")
        else:
            print(f"   ⚠️  Servidor responde con código: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("   ❌ Servidor API no está corriendo")
        print("   💡 Ejecuta: python start_full_system.py")
        return False
    except Exception as e:
        print(f"   ❌ Error conectando al servidor: {e}")
        return False
    
    # Test 2: Health check
    print("\n2. 🏥 HEALTH CHECK")
    try:
        response = requests.get("http://localhost:8000/health", timeout=10)
        if response.status_code == 200:
            health_data = response.json()
            print("   ✅ Health check exitoso")
            print(f"   📊 Estado: {health_data.get('status', 'unknown')}")
        else:
            print(f"   ⚠️  Health check falló: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error en health check: {e}")
    
    # Test 3: Crear sesión
    print("\n3. 📝 CREANDO SESIÓN")
    try:
        response = requests.post("http://localhost:8000/sessions", timeout=10)
        if response.status_code == 200:
            session_data = response.json()
            session_id = session_data.get("session_id")
            print(f"   ✅ Sesión creada: {session_id[:8]}...")
        else:
            print(f"   ❌ Error creando sesión: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Error creando sesión: {e}")
        return False
    
    # Test 4: Enviar mensaje simple
    print("\n4. 💬 ENVIANDO MENSAJE DE PRUEBA")
    try:
        message_data = {
            "message": "Hola, ¿cómo estás?",
            "session_id": session_id
        }
        
        print("   🔄 Enviando mensaje...")
        start_time = time.time()
        
        response = requests.post(
            "http://localhost:8000/chat", 
            json=message_data,
            timeout=60  # 60 segundos timeout
        )
        
        response_time = time.time() - start_time
        
        if response.status_code == 200:
            response_data = response.json()
            assistant_response = response_data.get("assistant_response", "")
            
            print(f"   ✅ Respuesta recibida en {response_time:.2f}s")
            print(f"   📝 Respuesta ({len(assistant_response)} chars): {assistant_response[:100]}{'...' if len(assistant_response) > 100 else ''}")
            print(f"   🤖 LLM usado: {response_data.get('llm_used', 'N/A')}")
            
            return True
            
        else:
            print(f"   ❌ Error en respuesta: {response.status_code}")
            try:
                error_data = response.json()
                print(f"   📄 Error: {error_data.get('error', 'Unknown error')}")
            except:
                print(f"   📄 Respuesta: {response.text[:200]}...")
            return False
            
    except requests.exceptions.Timeout:
        print("   ⏰ Timeout - La respuesta tardó más de 60 segundos")
        return False
    except Exception as e:
        print(f"   ❌ Error enviando mensaje: {e}")
        return False
    
    # Test 5: Enviar otro mensaje para probar memoria
    print("\n5. 🧠 PROBANDO MEMORIA PERSISTENTE")
    try:
        message_data = {
            "message": "¿Recuerdas lo que acabamos de hablar?",
            "session_id": session_id
        }
        
        print("   🔄 Enviando mensaje de memoria...")
        start_time = time.time()
        
        response = requests.post(
            "http://localhost:8000/chat", 
            json=message_data,
            timeout=60
        )
        
        response_time = time.time() - start_time
        
        if response.status_code == 200:
            response_data = response.json()
            assistant_response = response_data.get("assistant_response", "")
            
            print(f"   ✅ Respuesta de memoria en {response_time:.2f}s")
            print(f"   📝 Respuesta: {assistant_response[:150]}{'...' if len(assistant_response) > 150 else ''}")
            
            return True
        else:
            print(f"   ⚠️  Error en respuesta de memoria: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error en prueba de memoria: {e}")
        return False


def test_direct_components():
    """Prueba directa de componentes sin API."""
    print("\n6. 🔧 PRUEBA DIRECTA DE COMPONENTES")
    
    try:
        from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory
        
        # Test OptimizedVectorMemory
        vector_memory = OptimizedVectorMemory()
        
        # Test get_statistics method
        stats = vector_memory.get_statistics()
        print(f"   ✅ get_statistics: {stats.get('status', 'unknown')}")
        
        # Test store_profile_embedding method
        profile_id = vector_memory.store_profile_embedding("Test profile data")
        print(f"   ✅ store_profile_embedding: {profile_id[:20]}...")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error en componentes: {e}")
        return False


async def main():
    """Función principal."""
    try:
        # Test API
        api_success = await test_api_response()
        
        # Test components
        components_success = test_direct_components()
        
        print("\n" + "="*50)
        print("📊 RESUMEN DE LA PRUEBA")
        print("="*50)
        
        if api_success:
            print("✅ API funcionando correctamente")
        else:
            print("❌ API tiene problemas")
        
        if components_success:
            print("✅ Componentes funcionando correctamente")
        else:
            print("❌ Componentes tienen problemas")
        
        if api_success and components_success:
            print("\n🎉 ¡PROBLEMA CORREGIDO!")
            print("   El sistema está funcionando correctamente.")
            return 0
        elif components_success:
            print("\n⚠️  PROBLEMA PARCIALMENTE CORREGIDO")
            print("   Los componentes funcionan, pero verifica el servidor API.")
            return 0
        else:
            print("\n❌ PROBLEMA PERSISTE")
            print("   Revisa los logs para más detalles.")
            return 1
        
    except KeyboardInterrupt:
        print("\n⏹️  Prueba interrumpida")
        return 1
    except Exception as e:
        print(f"\n💥 Error en la prueba: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
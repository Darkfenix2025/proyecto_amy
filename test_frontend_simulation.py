#!/usr/bin/env python3
"""
Simulación exacta del comportamiento del frontend para diagnosticar problemas.
"""

import requests
import json
import time

def simulate_frontend_startup():
    """Simular lo que hace el frontend al iniciar."""
    print("🖥️  Simulando inicio del frontend...")
    
    # 1. Health check (lo que hace el frontend al iniciar)
    print("🔍 Verificando health check...")
    try:
        response = requests.get('http://127.0.0.1:8000/system/health', timeout=10)
        if response.status_code == 200:
            print("✅ Health check OK")
        else:
            print("❌ Health check failed:", response.status_code)
            return False
    except Exception as e:
        print("❌ Health check error:", e)
        return False
    
    # 2. Crear sesión automáticamente
    print("📝 Creando sesión inicial...")
    try:
        session_data = {"user_id": None, "initial_context": {}}
        response = requests.post('http://127.0.0.1:8000/chat/session/new', 
                               json=session_data, timeout=10)
        if response.status_code == 200:
            session_result = response.json()
            if session_result.get('success'):
                session_id = session_result.get('session_id')
                print("✅ Sesión creada:", session_id[:8] + "...")
                return session_id
            else:
                print("❌ Error en sesión:", session_result.get('error'))
                return False
        else:
            print("❌ Error HTTP creando sesión:", response.status_code)
            return False
    except Exception as e:
        print("❌ Error creando sesión:", e)
        return False

def simulate_send_message(session_id, message):
    """Simular envío de mensaje desde el frontend."""
    print(f"💬 Enviando mensaje: '{message}'...")
    
    try:
        message_data = {
            "message": message,
            "session_id": session_id
        }
        
        response = requests.post('http://127.0.0.1:8000/chat/message',
                               json=message_data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            
            # Simular exactamente lo que hace el frontend
            if result.get('success'):
                assistant_response = result.get('assistant_response')
                
                if assistant_response is None:
                    print("❌ Campo 'assistant_response' faltante")
                    print("Respuesta completa:", json.dumps(result, indent=2))
                    return False
                
                # Simular addMessageToChat
                safe_content = assistant_response or 'Sin respuesta'
                try:
                    processed_content = safe_content.replace('\\n', '<br>')
                    print("✅ Mensaje procesado correctamente")
                    print("🤖 Respuesta:", processed_content[:100] + "...")
                    return True
                except Exception as e:
                    print("❌ Error procesando contenido:", e)
                    print("Tipo de contenido:", type(safe_content))
                    print("Contenido:", repr(safe_content))
                    return False
            else:
                print("❌ Mensaje no exitoso:", result.get('error'))
                return False
        else:
            print("❌ Error HTTP enviando mensaje:", response.status_code)
            print("Respuesta:", response.text)
            return False
            
    except Exception as e:
        print("❌ Error enviando mensaje:", e)
        return False

def main():
    print("🧪 SIMULACIÓN COMPLETA DEL FRONTEND")
    print("=" * 50)
    
    # 1. Simular inicio
    session_id = simulate_frontend_startup()
    if not session_id:
        print("\n❌ FALLO EN INICIO DEL FRONTEND")
        return False
    
    print()
    
    # 2. Simular varios mensajes
    test_messages = [
        "Hola, ¿cómo estás?",
        "¿Puedes ayudarme con una pregunta?",
        "Explícame qué es la inteligencia artificial"
    ]
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n--- Prueba {i} ---")
        if not simulate_send_message(session_id, message):
            print(f"\n❌ FALLO EN MENSAJE {i}")
            return False
        time.sleep(1)  # Pausa entre mensajes
    
    print("\n" + "=" * 50)
    print("🎉 ¡SIMULACIÓN COMPLETA EXITOSA!")
    print("✅ El frontend debería funcionar perfectamente")
    print("🚀 Puedes usar la aplicación Electron sin problemas")
    
    return True

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
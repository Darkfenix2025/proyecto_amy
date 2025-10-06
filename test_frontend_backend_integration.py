#!/usr/bin/env python3
"""
Prueba de integración frontend-backend para verificar el formato de respuestas.
"""

import requests
import json

def test_message_flow():
    """Simular el flujo completo de mensajes como lo hace el frontend."""
    print("🧪 Simulando flujo completo de mensajes...")
    
    try:
        # 1. Crear sesión (como hace el frontend)
        print("📝 Creando sesión...")
        session_data = {
            "user_id": None,
            "initial_context": {}
        }
        
        session_response = requests.post(
            'http://127.0.0.1:8000/chat/session/new', 
            json=session_data,
            timeout=10
        )
        
        if session_response.status_code != 200:
            print("❌ Error creando sesión:", session_response.status_code)
            return False
        
        session_result = session_response.json()
        print("✅ Respuesta de sesión:", json.dumps(session_result, indent=2))
        
        if not session_result.get('success'):
            print("❌ Error en sesión:", session_result.get('error'))
            return False
        
        session_id = session_result.get('session_id')
        print("✅ Sesión creada:", session_id[:8] + "...")
        
        # 2. Enviar mensaje (como hace el frontend)
        print("\n💬 Enviando mensaje...")
        message_data = {
            "message": "Hola, esta es una prueba del frontend",
            "session_id": session_id
        }
        
        message_response = requests.post(
            'http://127.0.0.1:8000/chat/message',
            json=message_data,
            timeout=30
        )
        
        if message_response.status_code != 200:
            print("❌ Error enviando mensaje:", message_response.status_code)
            print("Response:", message_response.text)
            return False
        
        message_result = message_response.json()
        print("✅ Respuesta de mensaje:")
        print(json.dumps(message_result, indent=2))
        
        # 3. Verificar formato de respuesta (como espera el frontend)
        print("\n🔍 Verificando formato de respuesta...")
        
        if not message_result.get('success'):
            print("❌ Mensaje no exitoso:", message_result.get('error'))
            return False
        
        assistant_response = message_result.get('assistant_response')
        if assistant_response is None:
            print("❌ Campo 'assistant_response' faltante")
            print("Campos disponibles:", list(message_result.keys()))
            return False
        
        if not isinstance(assistant_response, str):
            print("❌ 'assistant_response' no es string:", type(assistant_response))
            return False
        
        print("✅ Campo 'assistant_response' correcto:", assistant_response[:50] + "...")
        
        # 4. Simular procesamiento del frontend
        print("\n🖥️  Simulando procesamiento del frontend...")
        
        # Esto es lo que hace el frontend:
        # result.data.assistant_response
        frontend_data = message_result  # En el frontend sería result.data
        frontend_response = frontend_data.get('assistant_response')
        
        if frontend_response is None:
            print("❌ Frontend no puede acceder a assistant_response")
            return False
        
        # Simular la función addMessageToChat
        safe_content = frontend_response or 'Sin respuesta'
        processed_content = safe_content.replace('\\n', '<br>')  # Simular .replace()
        
        print("✅ Contenido procesado correctamente:", processed_content[:50] + "...")
        
        print("\n🎉 ¡Flujo completo exitoso!")
        return True
        
    except Exception as e:
        print("❌ Error en prueba:", e)
        return False

def main():
    print("🧪 PRUEBA DE INTEGRACIÓN FRONTEND-BACKEND")
    print("=" * 50)
    
    success = test_message_flow()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ INTEGRACIÓN FUNCIONANDO CORRECTAMENTE")
        print("🚀 El frontend debería funcionar sin errores")
    else:
        print("❌ PROBLEMAS EN LA INTEGRACIÓN")
        print("🔧 Revisar configuración del backend")
    
    return success

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
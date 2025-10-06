#!/usr/bin/env python3
"""
Prueba específica para el problema con mensajes de ~2000 caracteres.
"""

import requests
import json

def test_message_lengths():
    """Probar diferentes longitudes de mensaje para encontrar el problema."""
    print("🧪 Probando diferentes longitudes de mensaje...")
    
    # Crear sesión
    session_response = requests.post('http://127.0.0.1:8000/chat/session/new', 
                                    json={'user_id': None, 'initial_context': {}})
    if session_response.status_code != 200:
        print("❌ Error creando sesión")
        return False
    
    session_data = session_response.json()
    session_id = session_data.get('session_id')
    print("✅ Sesión creada:", session_id[:8] + "...")
    
    # Probar diferentes longitudes
    test_lengths = [100, 500, 1000, 1500, 1900, 1950, 1990, 1999, 2000]
    
    for length in test_lengths:
        print(f"\n--- Probando mensaje de {length} caracteres ---")
        
        # Crear mensaje de longitud específica
        base_text = "Este es un mensaje de prueba para verificar el manejo de textos largos. "
        repeat_count = length // len(base_text) + 1
        long_message = (base_text * repeat_count)[:length]
        
        print(f"Longitud real: {len(long_message)} caracteres")
        
        message_data = {
            'message': long_message,
            'session_id': session_id
        }
        
        try:
            response = requests.post('http://127.0.0.1:8000/chat/message',
                                   json=message_data, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('success'):
                    assistant_response = result.get('assistant_response')
                    
                    # Verificar que la respuesta sea válida
                    if assistant_response is None:
                        print("❌ assistant_response es None")
                        return False
                    
                    if not isinstance(assistant_response, str):
                        print(f"❌ assistant_response no es string: {type(assistant_response)}")
                        return False
                    
                    # Simular el procesamiento del frontend
                    try:
                        safe_content = assistant_response or 'Sin respuesta'
                        processed = safe_content.replace('\\n', '<br>')
                        print(f"✅ Longitud {length}: OK")
                        print(f"   Respuesta: {len(assistant_response)} chars")
                    except Exception as e:
                        print(f"❌ Error procesando respuesta: {e}")
                        print(f"   Tipo: {type(assistant_response)}")
                        print(f"   Valor: {repr(assistant_response)}")
                        return False
                else:
                    print(f"❌ Error en respuesta: {result.get('error')}")
                    return False
            else:
                print(f"❌ Error HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Error en request: {e}")
            return False
    
    return True

def test_special_characters():
    """Probar mensajes con caracteres especiales cerca del límite."""
    print("\n🧪 Probando mensajes con caracteres especiales...")
    
    # Crear sesión
    session_response = requests.post('http://127.0.0.1:8000/chat/session/new', 
                                    json={'user_id': None, 'initial_context': {}})
    session_data = session_response.json()
    session_id = session_data.get('session_id')
    
    # Mensajes con caracteres especiales
    special_messages = [
        "Mensaje con saltos de línea\\n\\n y caracteres especiales áéíóú ñ" * 30,
        "Message with quotes 'single' and \"double\" and symbols @#$%^&*()" * 25,
        "Texto con emojis 😀😃😄😁😆😅😂🤣 y unicode ñáéíóú" * 20
    ]
    
    for i, message in enumerate(special_messages, 1):
        # Ajustar a ~2000 caracteres
        message = message[:1990]
        print(f"\n--- Prueba especial {i}: {len(message)} caracteres ---")
        
        message_data = {
            'message': message,
            'session_id': session_id
        }
        
        try:
            response = requests.post('http://127.0.0.1:8000/chat/message',
                                   json=message_data, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('success'):
                    assistant_response = result.get('assistant_response')
                    
                    # Verificar procesamiento
                    try:
                        safe_content = assistant_response or 'Sin respuesta'
                        processed = safe_content.replace('\\n', '<br>')
                        print(f"✅ Caracteres especiales {i}: OK")
                    except Exception as e:
                        print(f"❌ Error con caracteres especiales: {e}")
                        return False
                else:
                    print(f"❌ Error: {result.get('error')}")
                    return False
            else:
                print(f"❌ Error HTTP: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    return True

def main():
    print("🔍 DIAGNÓSTICO DE PROBLEMA CON MENSAJES LARGOS")
    print("=" * 60)
    
    # Verificar que el backend esté funcionando
    try:
        response = requests.get('http://127.0.0.1:8000/', timeout=5)
        if response.status_code != 200:
            print("❌ Backend no está funcionando")
            return False
        print("✅ Backend funcionando")
    except:
        print("❌ No se puede conectar al backend")
        return False
    
    # Probar longitudes
    if not test_message_lengths():
        print("\n❌ FALLO EN PRUEBA DE LONGITUDES")
        return False
    
    # Probar caracteres especiales
    if not test_special_characters():
        print("\n❌ FALLO EN PRUEBA DE CARACTERES ESPECIALES")
        return False
    
    print("\n" + "=" * 60)
    print("✅ TODAS LAS PRUEBAS PASARON")
    print("🤔 El problema puede estar en:")
    print("   1. Validación del frontend antes de enviar")
    print("   2. Procesamiento de la respuesta en el frontend")
    print("   3. Caracteres especiales en la interfaz")
    print("   4. Límites de memoria en Electron")
    
    return True

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
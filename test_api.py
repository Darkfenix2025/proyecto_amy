#!/usr/bin/env python3
"""
Script de prueba para la API de Amnesia Cero
"""
import requests
import json

API_BASE = "http://localhost:8000"

def test_session_creation():
    """Prueba la creación de sesión"""
    print("🔄 Creando nueva sesión...")
    response = requests.post(f"{API_BASE}/chat/session/new", json={})
    
    if response.status_code == 200:
        data = response.json()
        session_id = data.get('session_id')
        print(f"✅ Sesión creada: {session_id}")
        return session_id
    else:
        print(f"❌ Error creando sesión: {response.status_code} - {response.text}")
        return None

def test_message_sending(session_id):
    """Prueba el envío de mensajes"""
    print("🔄 Enviando mensaje de prueba...")
    
    message_data = {
        "message": "Hola, soy un desarrollador probando Amnesia Cero. ¿Puedes explicarme qué hace este sistema?",
        "session_id": session_id
    }
    
    response = requests.post(f"{API_BASE}/chat/message", json=message_data)
    
    if response.status_code == 200:
        data = response.json()
        assistant_response = data.get('assistant_response', 'Sin respuesta')
        print(f"✅ Respuesta recibida:")
        print(f"📝 {assistant_response[:200]}...")
        return True
    else:
        print(f"❌ Error enviando mensaje: {response.status_code} - {response.text}")
        return False

def test_document_upload():
    """Prueba la subida de documentos"""
    print("🔄 Probando subida de documentos...")
    
    # Crear un archivo de prueba
    test_content = """Este es un documento de prueba para Amnesia Cero.

El sistema debería poder:
1. Subir este archivo
2. Extraer su contenido
3. Procesarlo para análisis
4. Almacenarlo en la memoria vectorial

Contenido adicional para pruebas de embeddings con el modelo google/embeddinggemma-300m."""
    
    files = {'file': ('test_document.txt', test_content, 'text/plain')}
    
    try:
        response = requests.post(f"{API_BASE}/documents/upload", files=files)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Documento subido exitosamente:")
            print(f"📄 ID: {data.get('document_id')}")
            print(f"📊 Tamaño: {data.get('file_size')} bytes")
            return data.get('document_id')
        else:
            print(f"❌ Error subiendo documento: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ Excepción subiendo documento: {e}")
        return None

def test_document_list():
    """Prueba la lista de documentos"""
    print("🔄 Obteniendo lista de documentos...")
    
    response = requests.get(f"{API_BASE}/documents/list")
    
    if response.status_code == 200:
        data = response.json()
        documents = data.get('documents', [])
        print(f"✅ Documentos encontrados: {len(documents)}")
        for doc in documents:
            print(f"📄 {doc.get('original_filename')} - {doc.get('file_size')} bytes")
        return True
    else:
        print(f"❌ Error obteniendo lista: {response.status_code} - {response.text}")
        return False

def main():
    print("🧠 Probando Amnesia Cero API")
    print("=" * 50)
    
    # Probar creación de sesión
    session_id = test_session_creation()
    if not session_id:
        return
    
    print()
    
    # Probar envío de mensaje
    test_message_sending(session_id)
    
    print()
    
    # Probar subida de documento
    doc_id = test_document_upload()
    
    print()
    
    # Probar lista de documentos
    test_document_list()
    
    print()
    print("🎉 Pruebas completadas!")

if __name__ == "__main__":
    main()
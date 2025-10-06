#!/usr/bin/env python3
"""
Script de prueba específico para la subida de documentos
"""
import requests
import json
import tempfile
import os

API_BASE = "http://localhost:8000"

def test_document_service_health():
    """Prueba el health check del servicio de documentos"""
    print("🔄 Verificando salud del servicio de documentos...")
    
    try:
        response = requests.get(f"{API_BASE}/documents/health")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Servicio de documentos: {data.get('status')}")
            print(f"📁 Directorio de subida: {data.get('upload_directory')}")
            return True
        else:
            print(f"❌ Error en health check: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Excepción en health check: {e}")
        return False

def test_document_upload_with_multipart():
    """Prueba la subida usando multipart/form-data correctamente"""
    print("🔄 Probando subida con multipart/form-data...")
    
    # Crear un archivo de prueba
    test_content = """Este es un documento de prueba para Amnesia Cero.

El sistema debería poder:
1. Subir este archivo correctamente
2. Extraer su contenido usando el DocumentProcessor
3. Procesarlo para análisis con el LLM
4. Almacenarlo en la memoria vectorial usando google/embeddinggemma-300m

Contenido adicional para pruebas:
- Información técnica sobre el sistema
- Datos de prueba para embeddings
- Texto para análisis semántico

Este archivo debe ser procesado sin errores de conexión."""
    
    try:
        # Crear archivo temporal
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(test_content)
            temp_file_path = f.name
        
        # Subir usando requests con files
        with open(temp_file_path, 'rb') as f:
            files = {
                'file': ('test_document.txt', f, 'text/plain')
            }
            data = {
                'user_id': 'test_user'
            }
            
            print(f"📤 Subiendo archivo: {temp_file_path}")
            response = requests.post(f"{API_BASE}/documents/upload", files=files, data=data, timeout=60)
        
        # Limpiar archivo temporal
        os.unlink(temp_file_path)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Documento subido exitosamente:")
            print(f"📄 ID: {data.get('document_id')}")
            print(f"📊 Tamaño: {data.get('file_size')} bytes")
            print(f"📝 Contenido: {data.get('content_length')} caracteres")
            print(f"⏱️ Tiempo de procesamiento: {data.get('processing_time'):.2f}s")
            return data.get('document_id')
        else:
            print(f"❌ Error subiendo documento: {response.status_code}")
            print(f"📄 Respuesta: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Excepción subiendo documento: {e}")
        return None

def test_document_list_after_upload():
    """Prueba la lista de documentos después de la subida"""
    print("🔄 Verificando lista de documentos...")
    
    try:
        response = requests.get(f"{API_BASE}/documents/list")
        
        if response.status_code == 200:
            data = response.json()
            documents = data.get('documents', [])
            print(f"✅ Documentos en el sistema: {len(documents)}")
            
            for doc in documents:
                print(f"📄 {doc.get('original_filename')} - {doc.get('file_size')} bytes - {doc.get('document_type')}")
            
            return len(documents) > 0
        else:
            print(f"❌ Error obteniendo lista: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Excepción obteniendo lista: {e}")
        return False

def test_document_analysis(document_id):
    """Prueba el análisis de documentos"""
    if not document_id:
        print("⏭️ Saltando análisis - no hay documento")
        return False
        
    print(f"🔄 Analizando documento {document_id}...")
    
    try:
        analysis_data = {
            'analysis_type': 'summary'
        }
        
        response = requests.post(f"{API_BASE}/documents/analyze/{document_id}", json=analysis_data, timeout=60)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Análisis completado:")
            print(f"📝 Resultado: {data.get('result', 'Sin resultado')[:200]}...")
            return True
        else:
            print(f"❌ Error en análisis: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Excepción en análisis: {e}")
        return False

def main():
    print("🧠 Probando Sistema de Documentos de Amnesia Cero")
    print("=" * 60)
    
    # 1. Verificar salud del servicio
    if not test_document_service_health():
        print("❌ El servicio de documentos no está disponible")
        return
    
    print()
    
    # 2. Probar subida de documento
    document_id = test_document_upload_with_multipart()
    
    print()
    
    # 3. Verificar lista de documentos
    test_document_list_after_upload()
    
    print()
    
    # 4. Probar análisis de documento
    test_document_analysis(document_id)
    
    print()
    print("🎉 Pruebas de documentos completadas!")

if __name__ == "__main__":
    main()
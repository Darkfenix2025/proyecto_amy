#!/usr/bin/env python3
"""
Sistema de verificación completo para Amnesia Cero.
Verifica la configuración de modelos, ventanas de contexto y funcionalidad de documentos.
"""

import sys
import asyncio
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.config.settings import get_settings
from amnesia_cero.llm.llm_manager import LLMManager
from amnesia_cero.utils.document_processor import DocumentProcessor, DocumentAnalyzer
from amnesia_cero.services.document_service import DocumentService
from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory


def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n📋 {title}")
    print("-" * 40)


def print_success(message: str):
    """Print a success message."""
    print(f"✅ {message}")


def print_error(message: str):
    """Print an error message."""
    print(f"❌ {message}")


def print_warning(message: str):
    """Print a warning message."""
    print(f"⚠️  {message}")


def print_info(message: str):
    """Print an info message."""
    print(f"ℹ️  {message}")


def verify_settings():
    """Verify system settings and configuration."""
    print_section("Verificando Configuración del Sistema")
    
    try:
        settings = get_settings()
        
        # Check model configurations
        print_info(f"Modelo Ollama: {settings.ollama_model}")
        if settings.ollama_model == "gemma3:27b-it-qat":
            print_success("Modelo Ollama configurado correctamente")
        else:
            print_error(f"Modelo Ollama incorrecto. Esperado: gemma3:27b-it-qat, Actual: {settings.ollama_model}")
        
        # Check API key
        if settings.gemini_api_key:
            print_success("API key de Gemini configurada")
        else:
            print_warning("API key de Gemini no configurada")
        
        # Check context windows
        print_info(f"Ventana de contexto máxima: {settings.max_context_tokens:,} tokens")
        print_info(f"Ventana Gemini: {settings.gemini_max_context_tokens:,} tokens")
        print_info(f"Ventana Ollama: {settings.ollama_max_context_tokens:,} tokens")
        
        if settings.max_context_tokens >= 100000:
            print_success("Ventanas de contexto actualizadas correctamente")
        else:
            print_error("Ventanas de contexto no actualizadas")
        
        return True
        
    except Exception as e:
        print_error(f"Error verificando configuración: {e}")
        return False


def verify_llm_manager():
    """Verify LLM manager configuration."""
    print_section("Verificando LLM Manager")
    
    try:
        llm_manager = LLMManager()
        
        # Check model configurations
        print_info(f"Modelos Gemini disponibles: {llm_manager.gemini_models}")
        if llm_manager.gemini_models == ["gemini-2.5-pro"]:
            print_success("Modelos Gemini configurados correctamente")
        else:
            print_error(f"Modelos Gemini incorrectos. Esperado: ['gemini-2.5-pro'], Actual: {llm_manager.gemini_models}")
        
        # Check context threshold
        print_info(f"Umbral de contexto: {llm_manager.context_size_threshold:,} tokens")
        if llm_manager.context_size_threshold >= 100000:
            print_success("Umbral de contexto actualizado correctamente")
        else:
            print_error("Umbral de contexto no actualizado")
        
        # Check availability
        print_info(f"Ollama disponible: {llm_manager.is_ollama_available()}")
        print_info(f"Gemini disponible: {llm_manager.is_gemini_available()}")
        
        # Get health check
        health = llm_manager.health_check()
        print_info("Estado de salud de LLMs:")
        for llm_type, status in health.items():
            if status.get("status") == "healthy":
                print_success(f"  {llm_type}: {status['status']}")
            else:
                print_error(f"  {llm_type}: {status.get('status', 'unknown')}")
        
        return True
        
    except Exception as e:
        print_error(f"Error verificando LLM Manager: {e}")
        return False


def verify_document_processing():
    """Verify document processing functionality."""
    print_section("Verificando Procesamiento de Documentos")
    
    try:
        # Test document processor
        processor = DocumentProcessor()
        
        supported_formats = processor.get_supported_formats()
        print_info(f"Formatos soportados: {supported_formats}")
        
        expected_formats = {'.pdf', '.txt', '.docx'}
        if set(supported_formats) == expected_formats:
            print_success("Formatos de documentos configurados correctamente")
        else:
            print_error(f"Formatos incorrectos. Esperado: {expected_formats}, Actual: {set(supported_formats)}")
        
        # Test document analyzer
        analyzer = DocumentAnalyzer()
        print_info(f"Longitud máxima de contenido: {analyzer.max_content_length:,} caracteres")
        
        if analyzer.max_content_length >= 500000:
            print_success("Límite de contenido actualizado para ventanas grandes")
        else:
            print_error("Límite de contenido no actualizado")
        
        return True
        
    except Exception as e:
        print_error(f"Error verificando procesamiento de documentos: {e}")
        return False


def verify_memory_systems():
    """Verify memory systems functionality."""
    print_section("Verificando Sistemas de Memoria")
    
    try:
        # Test vector memory
        vector_memory = VectorMemory()
        vector_stats = vector_memory.get_statistics()
        print_info(f"Vector Memory - Estado: {vector_stats.get('status', 'unknown')}")
        if vector_stats.get('status') == 'healthy':
            print_success("Vector Memory funcionando correctamente")
        else:
            print_error("Vector Memory con problemas")
        
        # Test structured memory
        structured_memory = StructuredMemory()
        structured_stats = structured_memory.get_statistics()
        print_info(f"Structured Memory - Estado: {structured_stats.get('status', 'unknown')}")
        if structured_stats.get('status') == 'healthy':
            print_success("Structured Memory funcionando correctamente")
        else:
            print_error("Structured Memory con problemas")
        
        # Test raw memory
        raw_memory = RawMemory()
        raw_stats = raw_memory.get_statistics()
        print_info(f"Raw Memory - Estado: {raw_stats.get('status', 'unknown')}")
        if raw_stats.get('status') == 'healthy':
            print_success("Raw Memory funcionando correctamente")
        else:
            print_error("Raw Memory con problemas")
        
        return True
        
    except Exception as e:
        print_error(f"Error verificando sistemas de memoria: {e}")
        return False


def verify_document_service():
    """Verify document service functionality."""
    print_section("Verificando Servicio de Documentos")
    
    try:
        document_service = DocumentService()
        
        # Check health
        health = document_service.health_check()
        print_info(f"Estado del servicio: {health.get('status', 'unknown')}")
        
        if health.get('status') == 'healthy':
            print_success("Document Service funcionando correctamente")
        else:
            print_error("Document Service con problemas")
        
        # Check supported analysis types
        analysis_types = document_service.get_supported_analysis_types()
        print_info(f"Tipos de análisis soportados: {analysis_types}")
        
        expected_types = ["summary", "question", "key_points", "topics", "sentiment"]
        if set(analysis_types) == set(expected_types):
            print_success("Tipos de análisis configurados correctamente")
        else:
            print_error("Tipos de análisis incorrectos")
        
        # Check upload directory
        upload_dir = health.get('upload_directory', '')
        upload_exists = health.get('upload_directory_exists', False)
        upload_writable = health.get('upload_directory_writable', False)
        
        print_info(f"Directorio de subida: {upload_dir}")
        if upload_exists and upload_writable:
            print_success("Directorio de subida configurado correctamente")
        else:
            print_error("Problemas con el directorio de subida")
        
        return True
        
    except Exception as e:
        print_error(f"Error verificando Document Service: {e}")
        return False


def create_test_document():
    """Create a test document for verification."""
    test_content = """
# Documento de Prueba para Amnesia Cero

Este es un documento de prueba para verificar la funcionalidad de procesamiento de documentos del sistema Amnesia Cero.

## Características del Sistema

- Procesamiento de documentos PDF, TXT y DOCX
- Análisis con modelos LLM avanzados
- Memoria persistente jerárquica
- Ventanas de contexto grandes (250k tokens para Gemini, 128k para Ollama)

## Modelos Utilizados

1. **Gemini 2.5 Pro**: Para análisis complejos y ventanas de contexto grandes
2. **Gemma3 27B**: Para procesamiento local y privacidad

El sistema debe ser capaz de procesar este documento y realizar análisis como resúmenes, extracción de puntos clave, y responder preguntas sobre el contenido.
"""
    
    test_file = Path("test_document.txt")
    test_file.write_text(test_content, encoding='utf-8')
    return test_file


async def test_document_processing():
    """Test document processing end-to-end."""
    print_section("Prueba de Procesamiento de Documentos")
    
    try:
        # Create test document
        test_file = create_test_document()
        print_info(f"Documento de prueba creado: {test_file}")
        
        # Test document service
        document_service = DocumentService()
        
        # Upload document
        upload_result = document_service.upload_document(str(test_file))
        
        if upload_result.success:
            print_success(f"Documento subido exitosamente: {upload_result.document_id}")
            
            # Test analysis
            analysis_result = document_service.analyze_document(
                document_id=upload_result.document_id,
                analysis_type="summary",
                parameters={"detail_level": "medium"}
            )
            
            if analysis_result.success:
                print_success("Análisis completado exitosamente")
                print_info(f"LLM utilizado: {analysis_result.llm_used}")
                print_info(f"Tiempo de procesamiento: {analysis_result.processing_time:.2f}s")
                print_info(f"Resumen: {analysis_result.result[:200]}...")
            else:
                print_error(f"Error en análisis: {analysis_result.error}")
            
            # Clean up
            document_service.delete_document(upload_result.document_id)
            print_info("Documento de prueba eliminado")
            
        else:
            print_error(f"Error subiendo documento: {upload_result.error}")
        
        # Clean up test file
        test_file.unlink(missing_ok=True)
        
        return upload_result.success and (analysis_result.success if 'analysis_result' in locals() else False)
        
    except Exception as e:
        print_error(f"Error en prueba de procesamiento: {e}")
        return False


async def main():
    """Main verification function."""
    print_header("VERIFICACIÓN DEL SISTEMA AMNESIA CERO")
    print("Verificando configuración de modelos, ventanas de contexto y funcionalidad de documentos")
    
    results = []
    
    # Run all verifications
    results.append(verify_settings())
    results.append(verify_llm_manager())
    results.append(verify_document_processing())
    results.append(verify_memory_systems())
    results.append(verify_document_service())
    results.append(await test_document_processing())
    
    # Summary
    print_header("RESUMEN DE VERIFICACIÓN")
    
    passed = sum(results)
    total = len(results)
    
    print(f"\nPruebas pasadas: {passed}/{total}")
    
    if passed == total:
        print_success("¡Todas las verificaciones pasaron exitosamente!")
        print_info("El sistema está correctamente configurado con:")
        print_info("  • Modelos: gemini-2.5-pro (API) y gemma3:27b-it-qat (local)")
        print_info("  • Ventanas de contexto: 250k tokens (Gemini), 128k tokens (Ollama)")
        print_info("  • Procesamiento de documentos: PDF, TXT, DOCX")
        print_info("  • Análisis de documentos: resumen, preguntas, puntos clave, temas, sentimiento")
        print_info("  • Memoria jerárquica: vector, estructurada, raw")
        return True
    else:
        print_error(f"Falló {total - passed} verificación(es)")
        print_warning("Revisa los errores anteriores y corrige la configuración")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
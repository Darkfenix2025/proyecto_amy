#!/usr/bin/env python3
"""
Script de prueba rápida para verificar optimizaciones.
"""

import asyncio
import time
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory
from amnesia_cero.context.context_injector_optimized import OptimizedContextInjector
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory


async def quick_performance_test():
    """Prueba rápida de performance."""
    print("🧪 Ejecutando prueba rápida de performance...")
    
    # Test 1: Vector Memory initialization
    print("\n1. Probando inicialización de Vector Memory...")
    start_time = time.time()
    vector_memory = OptimizedVectorMemory()
    init_time = time.time() - start_time
    print(f"   ✅ Inicialización: {init_time:.2f}s")
    
    # Test 2: Context injection
    print("\n2. Probando inyección de contexto...")
    structured_memory = StructuredMemory()
    raw_memory = RawMemory()
    context_injector = OptimizedContextInjector(vector_memory, structured_memory, raw_memory)
    
    start_time = time.time()
    prompt = await context_injector.build_augmented_prompt_fast(
        user_message="Hola, ¿cómo estás?",
        session_id="test_session"
    )
    context_time = time.time() - start_time
    print(f"   ✅ Context injection: {context_time:.2f}s")
    print(f"   📝 Prompt length: {len(prompt)} chars")
    
    # Test 3: Vector search
    print("\n3. Probando búsqueda vectorial...")
    start_time = time.time()
    results = await vector_memory.retrieve_relevant_conversations(
        query="test query", top_k=3
    )
    search_time = time.time() - start_time
    print(f"   ✅ Vector search: {search_time:.2f}s")
    print(f"   📊 Results: {len(results)} conversations")
    
    # Summary
    total_time = init_time + context_time + search_time
    print(f"\n📈 RESUMEN:")
    print(f"   Tiempo total: {total_time:.2f}s")
    print(f"   Inicialización: {init_time:.2f}s ({init_time/total_time*100:.1f}%)")
    print(f"   Context injection: {context_time:.2f}s ({context_time/total_time*100:.1f}%)")
    print(f"   Vector search: {search_time:.2f}s ({search_time/total_time*100:.1f}%)")
    
    if total_time < 2.0:
        print("\n🎉 ¡EXCELENTE! Sistema optimizado funcionando correctamente")
    elif total_time < 5.0:
        print("\n✅ BUENO: Mejora significativa en performance")
    else:
        print("\n⚠️  ADVERTENCIA: Aún hay margen de mejora")


if __name__ == "__main__":
    asyncio.run(quick_performance_test())

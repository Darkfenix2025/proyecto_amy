#!/usr/bin/env python3
"""
Prueba final de performance comparando antes y después de las optimizaciones.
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
from amnesia_cero.llm.llm_manager import LLMManager
from amnesia_cero.orchestrator.conversation_graph import ConversationGraph
from langchain_core.messages import HumanMessage


async def comprehensive_performance_test():
    """Prueba comprehensiva de performance."""
    print("🚀 PRUEBA FINAL DE PERFORMANCE - AMNESIA CERO OPTIMIZADO")
    print("="*60)
    
    total_start = time.time()
    
    # Test 1: Component initialization
    print("\\n1. 🔧 INICIALIZACIÓN DE COMPONENTES")
    init_start = time.time()
    
    vector_memory = OptimizedVectorMemory()
    structured_memory = StructuredMemory()
    raw_memory = RawMemory()
    context_injector = OptimizedContextInjector(vector_memory, structured_memory, raw_memory)
    llm_manager = LLMManager()
    
    init_time = time.time() - init_start
    print(f"   ✅ Inicialización total: {init_time:.2f}s")
    
    # Test 2: Context injection performance
    print("\\n2. 🔗 INYECCIÓN DE CONTEXTO")
    context_tests = [
        "Hola, ¿cómo estás?",
        "¿Puedes ayudarme con programación en Python?",
        "Cuéntame sobre mis preferencias anteriores",
        "¿Qué hemos hablado antes sobre machine learning?"
    ]
    
    context_times = []
    for i, message in enumerate(context_tests, 1):
        start_time = time.time()
        prompt = await context_injector.build_augmented_prompt_fast(
            user_message=message,
            session_id=f"test_session_{i}",
            user_profile_id="global_user"
        )
        context_time = time.time() - start_time
        context_times.append(context_time)
        print(f"   Test {i}: {context_time:.3f}s (prompt: {len(prompt)} chars)")
    
    avg_context_time = sum(context_times) / len(context_times)
    print(f"   📊 Promedio context injection: {avg_context_time:.3f}s")
    
    # Test 3: Vector search performance
    print("\\n3. 🔍 BÚSQUEDA VECTORIAL")
    search_queries = [
        "programación Python",
        "machine learning",
        "preferencias usuario",
        "conversación anterior"
    ]
    
    search_times = []
    for i, query in enumerate(search_queries, 1):
        start_time = time.time()
        results = await vector_memory.retrieve_relevant_conversations(
            query=query, top_k=3
        )
        search_time = time.time() - start_time
        search_times.append(search_time)
        print(f"   Query {i}: {search_time:.3f}s ({len(results)} resultados)")
    
    avg_search_time = sum(search_times) / len(search_times)
    print(f"   📊 Promedio vector search: {avg_search_time:.3f}s")
    
    # Test 4: Complete conversation flow (simplified)
    print("\\n4. 💬 FLUJO DE CONVERSACIÓN COMPLETO")
    conversation_graph = ConversationGraph(
        vector_memory=vector_memory,
        structured_memory=structured_memory,
        raw_memory=raw_memory,
        context_injector=context_injector,
        llm_manager=llm_manager
    )
    
    # Test with a simple message that won't trigger LLM
    test_message = "Test de performance"
    initial_state = {
        "messages": [HumanMessage(content=test_message)],
        "session_id": "performance_test_session",
        "user_id": "global_user"
    }
    
    conversation_start = time.time()
    try:
        # Only test up to context retrieval to avoid LLM delays
        state = conversation_graph._initialize_conversation(initial_state)
        state = conversation_graph._retrieve_context(state)
        state = conversation_graph._analyze_query_complexity(state)
        
        conversation_time = time.time() - conversation_start
        print(f"   ✅ Flujo hasta análisis: {conversation_time:.3f}s")
        
    except Exception as e:
        conversation_time = time.time() - conversation_start
        print(f"   ⚠️  Flujo parcial: {conversation_time:.3f}s (error: {str(e)[:50]}...)")
    
    # Summary
    total_time = time.time() - total_start
    
    print("\\n" + "="*60)
    print("📈 RESUMEN DE PERFORMANCE")
    print("="*60)
    print(f"Tiempo total de pruebas: {total_time:.2f}s")
    print(f"Inicialización componentes: {init_time:.3f}s")
    print(f"Context injection promedio: {avg_context_time:.3f}s")
    print(f"Vector search promedio: {avg_search_time:.3f}s")
    print(f"Flujo conversación (parcial): {conversation_time:.3f}s")
    
    # Performance evaluation
    print("\\n🎯 EVALUACIÓN:")
    
    if avg_context_time < 0.1:
        print("✅ Context injection: EXCELENTE (<0.1s)")
    elif avg_context_time < 0.5:
        print("✅ Context injection: BUENO (<0.5s)")
    else:
        print("⚠️  Context injection: MEJORABLE (>0.5s)")
    
    if avg_search_time < 0.2:
        print("✅ Vector search: EXCELENTE (<0.2s)")
    elif avg_search_time < 1.0:
        print("✅ Vector search: BUENO (<1.0s)")
    else:
        print("⚠️  Vector search: MEJORABLE (>1.0s)")
    
    if conversation_time < 0.5:
        print("✅ Flujo conversación: EXCELENTE (<0.5s)")
    elif conversation_time < 2.0:
        print("✅ Flujo conversación: BUENO (<2.0s)")
    else:
        print("⚠️  Flujo conversación: MEJORABLE (>2.0s)")
    
    # Recommendations
    print("\\n💡 RECOMENDACIONES:")
    
    if avg_context_time > 0.1:
        print("- Considerar cache más agresivo para context injection")
    
    if avg_search_time > 0.5:
        print("- Optimizar índices vectoriales o reducir dimensiones")
    
    if init_time > 2.0:
        print("- Implementar más lazy loading para inicialización")
    
    if total_time < 5.0:
        print("🎉 ¡SISTEMA OPTIMIZADO EXITOSAMENTE!")
    else:
        print("🔧 Aún hay oportunidades de optimización")
    
    print("="*60)


if __name__ == "__main__":
    asyncio.run(comprehensive_performance_test())
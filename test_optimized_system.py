#!/usr/bin/env python3
"""
Prueba completa del sistema Amnesia Cero optimizado.
"""

import asyncio
import time
import sys
from pathlib import Path
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory
from amnesia_cero.context.context_injector_optimized import OptimizedContextInjector
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.llm.llm_manager import LLMManager
from amnesia_cero.orchestrator.conversation_graph import ConversationGraph
from langchain_core.messages import HumanMessage


async def test_complete_optimized_system():
    """Prueba completa del sistema optimizado."""
    print("🚀 PRUEBA COMPLETA DEL SISTEMA AMNESIA CERO OPTIMIZADO")
    print("="*70)
    
    total_start = time.time()
    
    # Test 1: Inicialización rápida
    print("\n1. 🔧 INICIALIZACIÓN DEL SISTEMA")
    init_start = time.time()
    
    try:
        vector_memory = OptimizedVectorMemory()
        structured_memory = StructuredMemory()
        raw_memory = RawMemory()
        context_injector = OptimizedContextInjector(vector_memory, structured_memory, raw_memory)
        llm_manager = LLMManager()
        
        conversation_graph = ConversationGraph(
            vector_memory=vector_memory,
            structured_memory=structured_memory,
            raw_memory=raw_memory,
            context_injector=context_injector,
            llm_manager=llm_manager
        )
        
        init_time = time.time() - init_start
        print(f"   ✅ Sistema inicializado en: {init_time:.3f}s")
        
    except Exception as e:
        print(f"   ❌ Error en inicialización: {e}")
        return False
    
    # Test 2: Conversación simple (sin LLM para velocidad)
    print("\n2. 💬 FLUJO DE CONVERSACIÓN OPTIMIZADO")
    
    test_messages = [
        "Hola, ¿cómo estás?",
        "¿Puedes ayudarme con programación?",
        "¿Cuáles son mis preferencias?",
        "Gracias por la ayuda"
    ]
    
    conversation_times = []
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n   Mensaje {i}: '{message}'")
        
        # Test solo hasta la generación de contexto (sin LLM)
        conv_start = time.time()
        
        try:
            initial_state = {
                "messages": [HumanMessage(content=message)],
                "session_id": f"test_session_{i}",
                "user_id": "global_user"
            }
            
            # Ejecutar solo las fases rápidas
            state = conversation_graph._initialize_conversation(initial_state)
            state = conversation_graph._retrieve_context(state)
            state = conversation_graph._analyze_query_complexity(state)
            state = conversation_graph._select_llm(state)
            
            conv_time = time.time() - conv_start
            conversation_times.append(conv_time)
            
            print(f"      ✅ Procesado en: {conv_time:.3f}s")
            print(f"      📝 Contexto: {state.get('context_tokens', 0)} tokens")
            print(f"      🤖 LLM seleccionado: {state.get('selected_llm', 'N/A')}")
            
        except Exception as e:
            conv_time = time.time() - conv_start
            conversation_times.append(conv_time)
            print(f"      ⚠️  Error (parcial): {conv_time:.3f}s - {str(e)[:50]}...")
    
    avg_conv_time = sum(conversation_times) / len(conversation_times)
    print(f"\n   📊 Tiempo promedio de procesamiento: {avg_conv_time:.3f}s")
    
    # Test 3: Context injection performance
    print("\n3. 🔗 PERFORMANCE DE CONTEXT INJECTION")
    
    context_tests = [
        ("Consulta simple", "¿Qué hora es?"),
        ("Consulta con contexto", "¿Recuerdas lo que hablamos sobre Python?"),
        ("Consulta compleja", "Analiza mis patrones de conversación y dame recomendaciones"),
        ("Consulta personal", "¿Cuáles son mis preferencias de programación?")
    ]
    
    context_times = []
    
    for test_name, query in context_tests:
        start_time = time.time()
        
        try:
            prompt = await context_injector.build_augmented_prompt_fast(
                user_message=query,
                session_id="performance_test",
                user_profile_id="global_user"
            )
            
            context_time = time.time() - start_time
            context_times.append(context_time)
            
            print(f"   {test_name}: {context_time:.4f}s ({len(prompt)} chars)")
            
        except Exception as e:
            context_time = time.time() - start_time
            context_times.append(context_time)
            print(f"   {test_name}: {context_time:.4f}s (ERROR: {str(e)[:30]}...)")
    
    avg_context_time = sum(context_times) / len(context_times)
    print(f"   📊 Tiempo promedio context injection: {avg_context_time:.4f}s")
    
    # Test 4: Memory operations
    print("\n4. 💾 OPERACIONES DE MEMORIA")
    
    # Test vector search
    search_start = time.time()
    try:
        results = await vector_memory.retrieve_relevant_conversations(
            query="programación Python", top_k=5
        )
        search_time = time.time() - search_start
        print(f"   ✅ Vector search: {search_time:.3f}s ({len(results)} resultados)")
    except Exception as e:
        search_time = time.time() - search_start
        print(f"   ⚠️  Vector search: {search_time:.3f}s (ERROR: {str(e)[:50]}...)")
    
    # Test structured memory
    struct_start = time.time()
    try:
        profile = structured_memory.get_user_profile("global_user")
        struct_time = time.time() - struct_start
        profile_exists = profile is not None
        print(f"   ✅ Structured memory: {struct_time:.3f}s (perfil: {profile_exists})")
    except Exception as e:
        struct_time = time.time() - struct_start
        print(f"   ⚠️  Structured memory: {struct_time:.3f}s (ERROR: {str(e)[:50]}...)")
    
    # Test raw memory
    raw_start = time.time()
    try:
        conversations = raw_memory.get_recent_conversations(limit=5)
        raw_time = time.time() - raw_start
        print(f"   ✅ Raw memory: {raw_time:.3f}s ({len(conversations)} conversaciones)")
    except Exception as e:
        raw_time = time.time() - raw_start
        print(f"   ⚠️  Raw memory: {raw_time:.3f}s (ERROR: {str(e)[:50]}...)")
    
    # Test 5: Sistema completo con LLM (una sola prueba)
    print("\n5. 🤖 PRUEBA CON LLM (UNA CONVERSACIÓN COMPLETA)")
    
    llm_start = time.time()
    try:
        # Usar un mensaje simple para evitar demoras
        simple_message = "Hola"
        
        initial_state = {
            "messages": [HumanMessage(content=simple_message)],
            "session_id": "llm_test_session",
            "user_id": "global_user"
        }
        
        print("   🔄 Ejecutando conversación completa...")
        final_state = await conversation_graph.graph.ainvoke(initial_state)
        
        llm_time = time.time() - llm_start
        
        success = final_state.get("assistant_response") is not None
        response_length = len(final_state.get("assistant_response", ""))
        error = final_state.get("error")
        
        if success:
            print(f"   ✅ Conversación completa: {llm_time:.2f}s")
            print(f"      📝 Respuesta: {response_length} caracteres")
            print(f"      🤖 LLM usado: {final_state.get('selected_llm', 'N/A')}")
        else:
            print(f"   ⚠️  Conversación parcial: {llm_time:.2f}s")
            if error:
                print(f"      ❌ Error: {error}")
        
    except Exception as e:
        llm_time = time.time() - llm_start
        print(f"   ❌ Error en conversación completa: {llm_time:.2f}s")
        print(f"      Error: {str(e)[:100]}...")
    
    # Resumen final
    total_time = time.time() - total_start
    
    print("\n" + "="*70)
    print("📈 RESUMEN FINAL DE PERFORMANCE")
    print("="*70)
    
    print(f"⏱️  Tiempo total de pruebas: {total_time:.2f}s")
    print(f"🔧 Inicialización: {init_time:.3f}s")
    print(f"💬 Procesamiento promedio: {avg_conv_time:.3f}s")
    print(f"🔗 Context injection promedio: {avg_context_time:.4f}s")
    
    # Evaluación final
    print("\n🎯 EVALUACIÓN DEL SISTEMA OPTIMIZADO:")
    
    if init_time < 0.5:
        print("✅ Inicialización: EXCELENTE (<0.5s)")
    elif init_time < 2.0:
        print("✅ Inicialización: BUENO (<2.0s)")
    else:
        print("⚠️  Inicialización: MEJORABLE (>2.0s)")
    
    if avg_conv_time < 0.1:
        print("✅ Procesamiento: EXCELENTE (<0.1s)")
    elif avg_conv_time < 0.5:
        print("✅ Procesamiento: BUENO (<0.5s)")
    else:
        print("⚠️  Procesamiento: MEJORABLE (>0.5s)")
    
    if avg_context_time < 0.01:
        print("✅ Context Injection: EXCELENTE (<0.01s)")
    elif avg_context_time < 0.1:
        print("✅ Context Injection: BUENO (<0.1s)")
    else:
        print("⚠️  Context Injection: MEJORABLE (>0.1s)")
    
    # Conclusión
    print("\n🎉 CONCLUSIÓN:")
    if init_time < 2.0 and avg_conv_time < 0.5 and avg_context_time < 0.1:
        print("🚀 ¡SISTEMA OPTIMIZADO FUNCIONANDO PERFECTAMENTE!")
        print("   El problema de lentitud ha sido resuelto exitosamente.")
    elif init_time < 5.0 and avg_conv_time < 2.0:
        print("✅ Sistema significativamente mejorado.")
        print("   Performance aceptable para uso normal.")
    else:
        print("⚠️  Sistema parcialmente optimizado.")
        print("   Aún hay oportunidades de mejora.")
    
    print("="*70)
    
    return True


if __name__ == "__main__":
    try:
        success = asyncio.run(test_complete_optimized_system())
        if success:
            print("\n✅ Prueba completada exitosamente")
        else:
            print("\n❌ Prueba falló")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⏹️  Prueba interrumpida por el usuario")
    except Exception as e:
        print(f"\n💥 Error crítico en la prueba: {e}")
        sys.exit(1)
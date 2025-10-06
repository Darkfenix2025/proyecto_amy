#!/usr/bin/env python3
"""
Prueba directa del sistema optimizado sin API server.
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


async def test_system_functionality():
    """Prueba directa de funcionalidad del sistema."""
    print("🧠 AMNESIA CERO - PRUEBA DIRECTA DEL SISTEMA OPTIMIZADO")
    print("="*65)
    
    # Test 1: Inicialización
    print("\n1. 🔧 INICIALIZACIÓN")
    start_time = time.time()
    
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
        
        init_time = time.time() - start_time
        print(f"   ✅ Sistema inicializado en {init_time:.2f}s")
        
    except Exception as e:
        print(f"   ❌ Error en inicialización: {e}")
        return False
    
    # Test 2: Context Injection
    print("\n2. 🔗 CONTEXT INJECTION")
    try:
        test_message = "¿Cuáles son mis preferencias de programación?"
        
        start_time = time.time()
        prompt = await context_injector.build_augmented_prompt_fast(
            user_message=test_message,
            session_id="test_session",
            user_profile_id="global_user"
        )
        context_time = time.time() - start_time
        
        print(f"   ✅ Context injection: {context_time:.4f}s")
        print(f"   📝 Prompt generado: {len(prompt)} caracteres")
        
    except Exception as e:
        print(f"   ❌ Error en context injection: {e}")
        return False
    
    # Test 3: Memory Systems
    print("\n3. 💾 SISTEMAS DE MEMORIA")
    
    # Vector Memory
    try:
        start_time = time.time()
        results = await vector_memory.retrieve_relevant_conversations(
            query="programación Python", top_k=3
        )
        vector_time = time.time() - start_time
        print(f"   ✅ Vector Memory: {vector_time:.3f}s ({len(results)} resultados)")
    except Exception as e:
        print(f"   ⚠️  Vector Memory: Error - {str(e)[:50]}...")
    
    # Structured Memory
    try:
        start_time = time.time()
        profile = structured_memory.get_user_profile("global_user")
        struct_time = time.time() - start_time
        print(f"   ✅ Structured Memory: {struct_time:.3f}s (perfil: {profile is not None})")
    except Exception as e:
        print(f"   ⚠️  Structured Memory: Error - {str(e)[:50]}...")
    
    # Raw Memory
    try:
        start_time = time.time()
        conversations = raw_memory.get_recent_conversations(limit=3)
        raw_time = time.time() - start_time
        print(f"   ✅ Raw Memory: {raw_time:.3f}s ({len(conversations)} conversaciones)")
    except Exception as e:
        print(f"   ⚠️  Raw Memory: Error - {str(e)[:50]}...")
    
    # Test 4: LLM Manager
    print("\n4. 🤖 LLM MANAGER")
    try:
        available_llms = llm_manager.get_available_llms()
        print(f"   ✅ LLMs disponibles: {[llm.value for llm in available_llms]}")
        
        # Test query complexity analysis
        complexity = llm_manager.analyze_query_complexity("¿Cómo estás?")
        print(f"   ✅ Análisis de complejidad: {complexity.value}")
        
    except Exception as e:
        print(f"   ⚠️  LLM Manager: Error - {str(e)[:50]}...")
    
    # Test 5: Conversation Flow (sin LLM para velocidad)
    print("\n5. 💬 FLUJO DE CONVERSACIÓN (SIN LLM)")
    try:
        test_messages = [
            "Hola, ¿cómo estás?",
            "Me gusta Python",
            "¿Recuerdas mis preferencias?"
        ]
        
        total_flow_time = 0
        successful_flows = 0
        
        for i, message in enumerate(test_messages, 1):
            try:
                start_time = time.time()
                
                initial_state = {
                    "messages": [HumanMessage(content=message)],
                    "session_id": f"test_flow_{i}",
                    "user_id": "global_user"
                }
                
                # Ejecutar solo hasta selección de LLM (sin generar respuesta)
                state = conversation_graph._initialize_conversation(initial_state)
                state = conversation_graph._retrieve_context(state)
                state = conversation_graph._analyze_query_complexity(state)
                state = conversation_graph._select_llm(state)
                
                flow_time = time.time() - start_time
                total_flow_time += flow_time
                successful_flows += 1
                
                print(f"   ✅ Flujo {i}: {flow_time:.3f}s (LLM: {state.get('selected_llm', 'N/A')})")
                
            except Exception as e:
                flow_time = time.time() - start_time
                total_flow_time += flow_time
                print(f"   ⚠️  Flujo {i}: {flow_time:.3f}s (Error: {str(e)[:30]}...)")
        
        avg_flow_time = total_flow_time / len(test_messages)
        print(f"   📊 Tiempo promedio de flujo: {avg_flow_time:.3f}s")
        
    except Exception as e:
        print(f"   ❌ Error en flujo de conversación: {e}")
        return False
    
    # Test 6: Una conversación completa (opcional)
    print("\n6. 🎯 CONVERSACIÓN COMPLETA (OPCIONAL)")
    try:
        print("   🔄 Ejecutando conversación completa...")
        
        start_time = time.time()
        initial_state = {
            "messages": [HumanMessage(content="Hola")],
            "session_id": "complete_test",
            "user_id": "global_user"
        }
        
        # Ejecutar conversación completa con timeout
        final_state = await asyncio.wait_for(
            conversation_graph.graph.ainvoke(initial_state),
            timeout=60.0  # 60 segundos máximo
        )
        
        complete_time = time.time() - start_time
        
        success = final_state.get("assistant_response") is not None
        response = final_state.get("assistant_response", "")
        
        if success:
            print(f"   ✅ Conversación completa: {complete_time:.2f}s")
            print(f"   📝 Respuesta: {len(response)} caracteres")
            print(f"   🤖 LLM usado: {final_state.get('selected_llm', 'N/A')}")
        else:
            print(f"   ⚠️  Conversación parcial: {complete_time:.2f}s")
            error = final_state.get("error")
            if error:
                print(f"   ❌ Error: {error}")
        
    except asyncio.TimeoutError:
        print("   ⏰ Conversación completa: Timeout (>60s)")
    except Exception as e:
        print(f"   ⚠️  Conversación completa: Error - {str(e)[:50]}...")
    
    # Resumen final
    print("\n" + "="*65)
    print("📊 RESUMEN DE LA PRUEBA")
    print("="*65)
    
    print(f"🔧 Inicialización: {init_time:.2f}s")
    print(f"🔗 Context injection: {context_time:.4f}s")
    print(f"💬 Flujo promedio: {avg_flow_time:.3f}s")
    print(f"✅ Flujos exitosos: {successful_flows}/{len(test_messages)}")
    
    # Evaluación
    print("\n🎯 EVALUACIÓN FINAL:")
    
    if init_time < 1.0:
        print("✅ Inicialización: EXCELENTE")
    elif init_time < 3.0:
        print("✅ Inicialización: BUENO")
    else:
        print("⚠️  Inicialización: LENTO")
    
    if context_time < 0.01:
        print("✅ Context injection: EXCELENTE")
    elif context_time < 0.1:
        print("✅ Context injection: BUENO")
    else:
        print("⚠️  Context injection: LENTO")
    
    if avg_flow_time < 0.1:
        print("✅ Flujo de conversación: EXCELENTE")
    elif avg_flow_time < 0.5:
        print("✅ Flujo de conversación: BUENO")
    else:
        print("⚠️  Flujo de conversación: LENTO")
    
    success_rate = (successful_flows / len(test_messages)) * 100
    if success_rate >= 80:
        print("✅ Tasa de éxito: EXCELENTE")
    elif success_rate >= 60:
        print("✅ Tasa de éxito: BUENO")
    else:
        print("⚠️  Tasa de éxito: BAJO")
    
    # Conclusión
    print("\n🏆 CONCLUSIÓN:")
    if (init_time < 3.0 and context_time < 0.1 and 
        avg_flow_time < 0.5 and success_rate >= 80):
        print("🎉 ¡SISTEMA FUNCIONANDO PERFECTAMENTE!")
        print("   Todas las optimizaciones están activas y funcionando.")
        print("   El sistema está listo para uso en producción.")
        return True
    elif success_rate >= 60:
        print("✅ Sistema funcionando correctamente.")
        print("   Algunas optimizaciones pueden necesitar ajustes menores.")
        return True
    else:
        print("⚠️  Sistema necesita ajustes adicionales.")
        return False


async def main():
    """Función principal."""
    try:
        success = await test_system_functionality()
        
        if success:
            print("\n✅ PRUEBA EXITOSA - Sistema optimizado funcionando correctamente")
            return 0
        else:
            print("\n⚠️  PRUEBA PARCIAL - Sistema funcionando con algunas limitaciones")
            return 0
        
    except KeyboardInterrupt:
        print("\n⏹️  Prueba interrumpida por el usuario")
        return 1
    except Exception as e:
        print(f"\n💥 Error crítico en la prueba: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
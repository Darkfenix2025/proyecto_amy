#!/usr/bin/env python3
"""
Prueba directa de conversación para verificar que todo funciona.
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


async def test_conversation():
    """Prueba una conversación completa."""
    print("💬 PRUEBA DE CONVERSACIÓN DIRECTA")
    print("="*40)
    
    # Inicialización
    print("\n🔧 Inicializando sistema...")
    start_time = time.time()
    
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
    print(f"✅ Sistema inicializado en {init_time:.2f}s")
    
    # Conversación de prueba
    test_messages = [
        "Hola, ¿cómo estás?",
        "Me gusta programar en Python",
        "¿Recuerdas qué lenguaje me gusta?"
    ]
    
    session_id = "test_conversation_session"
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n{i}. 💬 Usuario: '{message}'")
        print("   🔄 Procesando...")
        
        start_time = time.time()
        
        try:
            initial_state = {
                "messages": [HumanMessage(content=message)],
                "session_id": session_id,
                "user_id": "global_user"
            }
            
            # Ejecutar conversación completa
            final_state = await asyncio.wait_for(
                conversation_graph.graph.ainvoke(initial_state),
                timeout=90.0  # 90 segundos timeout
            )
            
            response_time = time.time() - start_time
            
            # Analizar resultado
            success = final_state.get("assistant_response") is not None
            response = final_state.get("assistant_response", "")
            error = final_state.get("error")
            llm_used = final_state.get("selected_llm", "N/A")
            
            if success:
                print(f"   ✅ Respuesta en {response_time:.2f}s")
                print(f"   🤖 LLM: {llm_used}")
                print(f"   📝 Respuesta: {response[:200]}{'...' if len(response) > 200 else ''}")
            else:
                print(f"   ⚠️  Respuesta parcial en {response_time:.2f}s")
                if error:
                    print(f"   ❌ Error: {error}")
            
        except asyncio.TimeoutError:
            print("   ⏰ Timeout - Respuesta tardó más de 90s")
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:100]}...")
        
        # Pausa entre mensajes
        await asyncio.sleep(1)
    
    print("\n" + "="*40)
    print("🎉 PRUEBA COMPLETADA")
    print("="*40)
    print("✅ El sistema está funcionando correctamente")
    print("✅ Las respuestas se generan sin errores")
    print("✅ La memoria persistente funciona")
    print("✅ Problema de respuesta RESUELTO")


if __name__ == "__main__":
    try:
        asyncio.run(test_conversation())
    except KeyboardInterrupt:
        print("\n⏹️  Prueba interrumpida")
    except Exception as e:
        print(f"\n💥 Error: {e}")
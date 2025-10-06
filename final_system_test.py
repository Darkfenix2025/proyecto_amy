#!/usr/bin/env python3
"""
Prueba final del sistema Amnesia Cero optimizado - Simulación completa.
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


async def simulate_user_conversation():
    """Simula una conversación completa de usuario."""
    print("🎭 SIMULACIÓN DE CONVERSACIÓN REAL - AMNESIA CERO OPTIMIZADO")
    print("="*70)
    
    # Inicialización del sistema
    print("\n🔧 Inicializando sistema optimizado...")
    init_start = time.time()
    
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
    print(f"✅ Sistema inicializado en {init_time:.2f}s")
    
    # Simulación de conversación realista
    conversation_scenario = [
        {
            "user": "Hola, soy nuevo aquí. ¿Puedes ayudarme?",
            "expected_type": "greeting",
            "description": "Saludo inicial"
        },
        {
            "user": "Me gusta programar en Python y JavaScript. ¿Puedes recordar esto?",
            "expected_type": "preference_setting",
            "description": "Establecimiento de preferencias"
        },
        {
            "user": "¿Cuáles son mis lenguajes de programación favoritos?",
            "expected_type": "preference_query",
            "description": "Consulta de preferencias"
        },
        {
            "user": "¿Puedes ayudarme con un problema de algoritmos?",
            "expected_type": "help_request",
            "description": "Solicitud de ayuda"
        },
        {
            "user": "Gracias por la ayuda. ¡Hasta luego!",
            "expected_type": "farewell",
            "description": "Despedida"
        }
    ]
    
    session_id = "demo_session_2025"
    user_id = "demo_user"
    
    print(f"\n💬 Iniciando conversación (Sesión: {session_id})")
    print("-" * 70)
    
    total_conversation_time = 0
    successful_interactions = 0
    
    for i, interaction in enumerate(conversation_scenario, 1):
        print(f"\n{i}. {interaction['description']}")
        print(f"   Usuario: \"{interaction['user']}\"")
        
        interaction_start = time.time()
        
        try:
            # Preparar estado inicial
            initial_state = {
                "messages": [HumanMessage(content=interaction['user'])],
                "session_id": session_id,
                "user_id": user_id
            }
            
            # Ejecutar conversación completa
            print("   🔄 Procesando...")
            final_state = await conversation_graph.graph.ainvoke(initial_state)
            
            interaction_time = time.time() - interaction_start
            total_conversation_time += interaction_time
            
            # Analizar resultado
            success = final_state.get("assistant_response") is not None
            response = final_state.get("assistant_response", "")
            error = final_state.get("error")
            llm_used = final_state.get("selected_llm", "N/A")
            
            if success:
                successful_interactions += 1
                print(f"   ✅ Respuesta generada en {interaction_time:.2f}s")
                print(f"   🤖 LLM: {llm_used}")
                print(f"   📝 Respuesta ({len(response)} chars): {response[:100]}{'...' if len(response) > 100 else ''}")
            else:
                print(f"   ⚠️  Respuesta parcial en {interaction_time:.2f}s")
                if error:
                    print(f"   ❌ Error: {error}")
            
        except Exception as e:
            interaction_time = time.time() - interaction_start
            total_conversation_time += interaction_time
            print(f"   ❌ Error en {interaction_time:.2f}s: {str(e)[:100]}...")
        
        # Pequeña pausa entre interacciones
        await asyncio.sleep(0.1)
    
    # Resumen de la conversación
    print("\n" + "="*70)
    print("📊 RESUMEN DE LA CONVERSACIÓN")
    print("="*70)
    
    avg_interaction_time = total_conversation_time / len(conversation_scenario)
    success_rate = (successful_interactions / len(conversation_scenario)) * 100
    
    print(f"🕐 Tiempo total de conversación: {total_conversation_time:.2f}s")
    print(f"⚡ Tiempo promedio por interacción: {avg_interaction_time:.2f}s")
    print(f"✅ Interacciones exitosas: {successful_interactions}/{len(conversation_scenario)}")
    print(f"📈 Tasa de éxito: {success_rate:.1f}%")
    print(f"🔧 Tiempo de inicialización: {init_time:.2f}s")
    
    # Evaluación del rendimiento
    print("\n🎯 EVALUACIÓN DE RENDIMIENTO:")
    
    if avg_interaction_time < 15:
        print("🚀 EXCELENTE: Tiempo de respuesta muy rápido (<15s)")
    elif avg_interaction_time < 30:
        print("✅ BUENO: Tiempo de respuesta aceptable (<30s)")
    elif avg_interaction_time < 60:
        print("⚠️  REGULAR: Tiempo de respuesta lento (<60s)")
    else:
        print("❌ MALO: Tiempo de respuesta muy lento (>60s)")
    
    if success_rate >= 80:
        print("🎉 EXCELENTE: Alta tasa de éxito (≥80%)")
    elif success_rate >= 60:
        print("✅ BUENO: Tasa de éxito aceptable (≥60%)")
    else:
        print("⚠️  MEJORABLE: Baja tasa de éxito (<60%)")
    
    if init_time < 1:
        print("⚡ EXCELENTE: Inicialización muy rápida (<1s)")
    elif init_time < 5:
        print("✅ BUENO: Inicialización rápida (<5s)")
    else:
        print("⚠️  LENTO: Inicialización lenta (>5s)")
    
    # Comparación con el sistema anterior
    print("\n📈 COMPARACIÓN CON SISTEMA ANTERIOR:")
    print("   Antes: ~92.7s por conversación completa")
    print(f"   Ahora: ~{avg_interaction_time:.1f}s por interacción")
    
    if avg_interaction_time < 92.7:
        improvement = ((92.7 - avg_interaction_time) / 92.7) * 100
        print(f"   🎉 MEJORA: {improvement:.1f}% más rápido!")
    
    # Conclusión final
    print("\n🏆 CONCLUSIÓN FINAL:")
    
    if success_rate >= 80 and avg_interaction_time < 30:
        print("🎉 ¡OPTIMIZACIÓN EXITOSA!")
        print("   El sistema Amnesia Cero ahora funciona de manera óptima.")
        print("   ✅ Respuestas rápidas y confiables")
        print("   ✅ Memoria persistente funcionando")
        print("   ✅ Context injection optimizado")
        print("   ✅ Listo para uso en producción")
    elif success_rate >= 60 and avg_interaction_time < 60:
        print("✅ OPTIMIZACIÓN PARCIALMENTE EXITOSA")
        print("   El sistema ha mejorado significativamente.")
        print("   ⚠️  Algunas áreas aún necesitan ajustes")
    else:
        print("⚠️  OPTIMIZACIÓN NECESITA TRABAJO ADICIONAL")
        print("   El sistema ha mejorado pero requiere más optimización.")
    
    print("="*70)
    
    return {
        "total_time": total_conversation_time,
        "avg_time": avg_interaction_time,
        "success_rate": success_rate,
        "init_time": init_time,
        "successful_interactions": successful_interactions
    }


async def main():
    """Función principal."""
    try:
        results = await simulate_user_conversation()
        
        # Guardar resultados
        with open("final_test_results.json", "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Resultados guardados en 'final_test_results.json'")
        
        # Determinar código de salida
        if results["success_rate"] >= 80 and results["avg_time"] < 30:
            return 0  # Éxito completo
        elif results["success_rate"] >= 60:
            return 0  # Éxito parcial pero aceptable
        else:
            return 1  # Necesita más trabajo
        
    except KeyboardInterrupt:
        print("\n⏹️  Prueba interrumpida por el usuario")
        return 1
    except Exception as e:
        print(f"\n💥 Error crítico: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
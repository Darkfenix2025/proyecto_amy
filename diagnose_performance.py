#!/usr/bin/env python3
"""
Script de diagnóstico de performance para identificar cuellos de botella
en el sistema Amnesia Cero.
"""

import asyncio
import time
import psutil
import json
import sys
from pathlib import Path
from typing import Dict, Any, List
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.orchestrator.conversation_graph import ConversationGraph
from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.context.context_injector import ContextInjector
from amnesia_cero.llm.llm_manager import LLMManager
from amnesia_cero.utils.performance_profiler import profiler
from amnesia_cero.utils.cache_manager import cache_manager
from amnesia_cero.config.settings import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerformanceDiagnostic:
    """Diagnóstico completo de performance del sistema."""
    
    def __init__(self):
        self.settings = get_settings()
        self.results = {}
        
    async def run_full_diagnostic(self) -> Dict[str, Any]:
        """Ejecuta diagnóstico completo de performance."""
        logger.info("Iniciando diagnóstico de performance...")
        
        # 1. Diagnóstico de sistema
        self.results["system"] = await self._diagnose_system()
        
        # 2. Diagnóstico de memoria
        self.results["memory"] = await self._diagnose_memory_systems()
        
        # 3. Diagnóstico de LLM
        self.results["llm"] = await self._diagnose_llm_performance()
        
        # 4. Diagnóstico de contexto
        self.results["context"] = await self._diagnose_context_injection()
        
        # 5. Diagnóstico de conversación completa
        self.results["conversation"] = await self._diagnose_conversation_flow()
        
        # 6. Análisis de caches
        self.results["cache"] = await self._diagnose_cache_performance()
        
        # 7. Recomendaciones
        self.results["recommendations"] = self._generate_recommendations()
        
        return self.results
    
    async def _diagnose_system(self) -> Dict[str, Any]:
        """Diagnóstico del sistema operativo y recursos."""
        logger.info("Diagnosticando sistema...")
        
        process = psutil.Process()
        
        return {
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": psutil.virtual_memory().total / (1024**3),
            "memory_available_gb": psutil.virtual_memory().available / (1024**3),
            "memory_percent": psutil.virtual_memory().percent,
            "process_memory_mb": process.memory_info().rss / (1024**2),
            "process_memory_percent": process.memory_percent(),
            "process_cpu_percent": process.cpu_percent(interval=1),
            "thread_count": process.num_threads(),
            "disk_usage": {
                "total_gb": psutil.disk_usage('.').total / (1024**3),
                "free_gb": psutil.disk_usage('.').free / (1024**3),
                "percent": (psutil.disk_usage('.').used / psutil.disk_usage('.').total) * 100
            }
        }
    
    async def _diagnose_memory_systems(self) -> Dict[str, Any]:
        """Diagnóstico de los sistemas de memoria."""
        logger.info("Diagnosticando sistemas de memoria...")
        
        results = {}
        
        try:
            # Vector Memory
            start_time = time.time()
            vector_memory = VectorMemory()
            vector_init_time = time.time() - start_time
            
            # Test vector search
            start_time = time.time()
            test_results = await vector_memory.retrieve_relevant_conversations(
                query="test query", top_k=5
            )
            vector_search_time = time.time() - start_time
            
            results["vector_memory"] = {
                "init_time": vector_init_time,
                "search_time": vector_search_time,
                "stats": vector_memory.get_conversation_stats(),
                "collection_count": vector_memory.conversation_collection.count()
            }
            
        except Exception as e:
            results["vector_memory"] = {"error": str(e)}
        
        try:
            # Structured Memory
            start_time = time.time()
            structured_memory = StructuredMemory()
            structured_init_time = time.time() - start_time
            
            # Test profile retrieval
            start_time = time.time()
            profile = structured_memory.get_user_profile("global_user")
            profile_retrieval_time = time.time() - start_time
            
            results["structured_memory"] = {
                "init_time": structured_init_time,
                "profile_retrieval_time": profile_retrieval_time,
                "profile_exists": profile is not None,
                "profile_size": len(str(profile)) if profile else 0
            }
            
        except Exception as e:
            results["structured_memory"] = {"error": str(e)}
        
        try:
            # Raw Memory
            start_time = time.time()
            raw_memory = RawMemory()
            raw_init_time = time.time() - start_time
            
            # Test conversation retrieval
            start_time = time.time()
            conversations = raw_memory.get_recent_conversations(limit=10)
            conversation_retrieval_time = time.time() - start_time
            
            results["raw_memory"] = {
                "init_time": raw_init_time,
                "conversation_retrieval_time": conversation_retrieval_time,
                "conversation_count": len(conversations),
                "stats": raw_memory.get_conversation_stats()
            }
            
        except Exception as e:
            results["raw_memory"] = {"error": str(e)}
        
        return results
    
    async def _diagnose_llm_performance(self) -> Dict[str, Any]:
        """Diagnóstico de performance del LLM."""
        logger.info("Diagnosticando LLM...")
        
        results = {}
        
        try:
            llm_manager = LLMManager()
            
            # Test LLM initialization
            start_time = time.time()
            available_llms = llm_manager.get_available_llms()
            llm_discovery_time = time.time() - start_time
            
            results["llm_discovery"] = {
                "time": llm_discovery_time,
                "available_llms": [llm.value for llm in available_llms],
                "count": len(available_llms)
            }
            
            # Test simple query
            test_message = "Hola, ¿cómo estás?"
            
            for llm_type in available_llms[:2]:  # Test first 2 available LLMs
                try:
                    start_time = time.time()
                    response = await llm_manager.generate_response(
                        prompt=test_message,
                        llm_type=llm_type,
                        max_tokens=50
                    )
                    response_time = time.time() - start_time
                    
                    results[f"llm_{llm_type.value}"] = {
                        "response_time": response_time,
                        "response_length": len(response),
                        "tokens_per_second": len(response.split()) / response_time if response_time > 0 else 0,
                        "success": True
                    }
                    
                except Exception as e:
                    results[f"llm_{llm_type.value}"] = {
                        "error": str(e),
                        "success": False
                    }
            
        except Exception as e:
            results["error"] = str(e)
        
        return results
    
    async def _diagnose_context_injection(self) -> Dict[str, Any]:
        """Diagnóstico del sistema de inyección de contexto."""
        logger.info("Diagnosticando inyección de contexto...")
        
        results = {}
        
        try:
            # Initialize components
            vector_memory = VectorMemory()
            structured_memory = StructuredMemory()
            raw_memory = RawMemory()
            context_injector = ContextInjector(vector_memory, structured_memory, raw_memory)
            
            test_message = "¿Cuáles son mis preferencias de programación?"
            
            # Test context retrieval
            start_time = time.time()
            context_bundle = await context_injector.retrieve_context(
                user_message=test_message,
                session_id="test_session",
                user_profile_id="global_user"
            )
            context_retrieval_time = time.time() - start_time
            
            # Test prompt building
            start_time = time.time()
            augmented_prompt = await context_injector.build_augmented_prompt(
                user_message=test_message,
                session_id="test_session",
                user_profile_id="global_user"
            )
            prompt_building_time = time.time() - start_time
            
            results = {
                "context_retrieval_time": context_retrieval_time,
                "prompt_building_time": prompt_building_time,
                "total_context_time": context_retrieval_time + prompt_building_time,
                "context_tokens": context_bundle.total_tokens,
                "vector_conversations_count": len(context_bundle.vector_conversations),
                "vector_profile_count": len(context_bundle.vector_profile),
                "has_structured_session": context_bundle.structured_session is not None,
                "has_structured_profile": context_bundle.structured_profile is not None,
                "final_prompt_length": len(augmented_prompt),
                "estimated_final_tokens": context_injector.estimate_token_count(augmented_prompt)
            }
            
        except Exception as e:
            results["error"] = str(e)
        
        return results
    
    async def _diagnose_conversation_flow(self) -> Dict[str, Any]:
        """Diagnóstico del flujo completo de conversación."""
        logger.info("Diagnosticando flujo de conversación completo...")
        
        results = {}
        
        try:
            # Initialize all components
            vector_memory = VectorMemory()
            structured_memory = StructuredMemory()
            raw_memory = RawMemory()
            context_injector = ContextInjector(vector_memory, structured_memory, raw_memory)
            llm_manager = LLMManager()
            
            conversation_graph = ConversationGraph(
                vector_memory=vector_memory,
                structured_memory=structured_memory,
                raw_memory=raw_memory,
                context_injector=context_injector,
                llm_manager=llm_manager
            )
            
            # Test complete conversation flow
            test_message = "¿Puedes ayudarme con un problema de programación en Python?"
            
            from langchain_core.messages import HumanMessage
            
            initial_state = {
                "messages": [HumanMessage(content=test_message)],
                "session_id": "diagnostic_session",
                "user_id": "global_user"
            }
            
            # Time the complete flow
            start_time = time.time()
            
            # Start profiling
            profiler.start_monitoring()
            
            try:
                final_state = await conversation_graph.graph.ainvoke(initial_state)
                total_time = time.time() - start_time
                
                results = {
                    "total_conversation_time": total_time,
                    "success": True,
                    "response_generated": bool(final_state.get("assistant_response")),
                    "response_length": len(final_state.get("assistant_response", "")),
                    "context_tokens": final_state.get("context_tokens", 0),
                    "selected_llm": final_state.get("selected_llm", "unknown"),
                    "error": final_state.get("error")
                }
                
                # Get profiling results
                profiles = profiler.get_all_profiles()
                if profiles:
                    results["function_profiles"] = [
                        {
                            "name": p.function_name,
                            "total_time": p.execution_time,
                            "call_count": p.call_count,
                            "avg_time": p.average_time
                        }
                        for p in profiles[:10]  # Top 10 slowest functions
                    ]
                
            finally:
                profiler.stop_monitoring()
            
        except Exception as e:
            results = {
                "error": str(e),
                "success": False,
                "total_conversation_time": time.time() - start_time if 'start_time' in locals() else 0
            }
        
        return results
    
    async def _diagnose_cache_performance(self) -> Dict[str, Any]:
        """Diagnóstico de performance de caches."""
        logger.info("Diagnosticando caches...")
        
        return {
            "cache_stats": cache_manager.get_all_stats(),
            "cache_count": len(cache_manager.caches),
            "total_cache_size": sum(cache.size() for cache in cache_manager.caches.values())
        }
    
    def _generate_recommendations(self) -> List[str]:
        """Genera recomendaciones basadas en el diagnóstico."""
        recommendations = []
        
        # System recommendations
        system = self.results.get("system", {})
        if system.get("memory_percent", 0) > 80:
            recommendations.append("CRÍTICO: Uso de memoria del sistema > 80%. Considerar aumentar RAM o optimizar uso de memoria.")
        
        if system.get("process_memory_percent", 0) > 50:
            recommendations.append("ADVERTENCIA: El proceso usa > 50% de la memoria del sistema. Optimizar gestión de memoria.")
        
        # Memory system recommendations
        memory = self.results.get("memory", {})
        
        vector_memory = memory.get("vector_memory", {})
        if vector_memory.get("init_time", 0) > 2:
            recommendations.append("Vector Memory tarda mucho en inicializar (>2s). Revisar configuración de ChromaDB.")
        
        if vector_memory.get("search_time", 0) > 1:
            recommendations.append("Búsqueda vectorial lenta (>1s). Considerar reducir dimensiones o usar índices más eficientes.")
        
        # Context injection recommendations
        context = self.results.get("context", {})
        if context.get("total_context_time", 0) > 2:
            recommendations.append("Inyección de contexto lenta (>2s). Principal cuello de botella identificado.")
        
        if context.get("context_tokens", 0) > 8000:
            recommendations.append("Contexto muy grande (>8k tokens). Implementar compresión de contexto.")
        
        # LLM recommendations
        llm = self.results.get("llm", {})
        for key, value in llm.items():
            if key.startswith("llm_") and isinstance(value, dict):
                if value.get("response_time", 0) > 5:
                    recommendations.append(f"LLM {key} muy lento (>5s). Considerar usar modelo más rápido o local.")
        
        # Conversation flow recommendations
        conversation = self.results.get("conversation", {})
        if conversation.get("total_conversation_time", 0) > 10:
            recommendations.append("CRÍTICO: Conversación completa tarda >10s. Optimización urgente necesaria.")
        
        # Cache recommendations
        cache = self.results.get("cache", {})
        cache_stats = cache.get("cache_stats", {})
        for cache_name, stats in cache_stats.items():
            if stats.get("hit_rate", 0) < 0.5:
                recommendations.append(f"Cache '{cache_name}' tiene baja tasa de aciertos (<50%). Revisar estrategia de cache.")
        
        if not recommendations:
            recommendations.append("Sistema funcionando dentro de parámetros normales.")
        
        return recommendations
    
    def save_results(self, filename: str = "performance_diagnostic.json"):
        """Guarda los resultados del diagnóstico."""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Resultados guardados en {filename}")
    
    def print_summary(self):
        """Imprime un resumen del diagnóstico."""
        print("\n" + "="*60)
        print("DIAGNÓSTICO DE PERFORMANCE - AMNESIA CERO")
        print("="*60)
        
        # System summary
        system = self.results.get("system", {})
        print(f"\n🖥️  SISTEMA:")
        print(f"   CPU: {system.get('cpu_count', 'N/A')} cores")
        print(f"   RAM Total: {system.get('memory_total_gb', 0):.1f} GB")
        print(f"   RAM Disponible: {system.get('memory_available_gb', 0):.1f} GB")
        print(f"   Uso RAM Sistema: {system.get('memory_percent', 0):.1f}%")
        print(f"   Uso RAM Proceso: {system.get('process_memory_mb', 0):.1f} MB ({system.get('process_memory_percent', 0):.1f}%)")
        
        # Memory systems summary
        memory = self.results.get("memory", {})
        print(f"\n💾 SISTEMAS DE MEMORIA:")
        
        vector_memory = memory.get("vector_memory", {})
        if "error" not in vector_memory:
            print(f"   Vector Memory: ✅ Init: {vector_memory.get('init_time', 0):.2f}s, Búsqueda: {vector_memory.get('search_time', 0):.2f}s")
        else:
            print(f"   Vector Memory: ❌ Error: {vector_memory.get('error', 'Unknown')}")
        
        structured_memory = memory.get("structured_memory", {})
        if "error" not in structured_memory:
            print(f"   Structured Memory: ✅ Init: {structured_memory.get('init_time', 0):.2f}s")
        else:
            print(f"   Structured Memory: ❌ Error: {structured_memory.get('error', 'Unknown')}")
        
        # Context injection summary
        context = self.results.get("context", {})
        print(f"\n🔗 INYECCIÓN DE CONTEXTO:")
        if "error" not in context:
            print(f"   Tiempo Total: {context.get('total_context_time', 0):.2f}s")
            print(f"   Tokens de Contexto: {context.get('context_tokens', 0)}")
            print(f"   Conversaciones Vectoriales: {context.get('vector_conversations_count', 0)}")
        else:
            print(f"   ❌ Error: {context.get('error', 'Unknown')}")
        
        # Conversation flow summary
        conversation = self.results.get("conversation", {})
        print(f"\n💬 FLUJO DE CONVERSACIÓN:")
        if conversation.get("success"):
            print(f"   ✅ Tiempo Total: {conversation.get('total_conversation_time', 0):.2f}s")
            print(f"   LLM Seleccionado: {conversation.get('selected_llm', 'Unknown')}")
        else:
            print(f"   ❌ Error: {conversation.get('error', 'Unknown')}")
        
        # Recommendations
        recommendations = self.results.get("recommendations", [])
        print(f"\n🔧 RECOMENDACIONES:")
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec}")
        
        print("\n" + "="*60)


async def main():
    """Función principal."""
    diagnostic = PerformanceDiagnostic()
    
    print("Iniciando diagnóstico completo de performance...")
    print("Esto puede tomar varios minutos...")
    
    try:
        results = await diagnostic.run_full_diagnostic()
        
        # Print summary
        diagnostic.print_summary()
        
        # Save detailed results
        diagnostic.save_results()
        
        print(f"\nDiagnóstico completado. Resultados detallados guardados en 'performance_diagnostic.json'")
        
    except Exception as e:
        logger.error(f"Error durante el diagnóstico: {e}")
        print(f"❌ Error durante el diagnóstico: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
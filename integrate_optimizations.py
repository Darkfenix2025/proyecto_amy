#!/usr/bin/env python3
"""
Script para integrar las optimizaciones en el sistema principal.
"""

import sys
from pathlib import Path
import shutil
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def integrate_optimizations():
    """Integra las optimizaciones en el sistema principal."""
    logger.info("Integrando optimizaciones en el sistema principal...")
    
    integrations = []
    
    # 1. Update conversation_graph to use optimized components
    logger.info("Actualizando conversation_graph...")
    
    with open("src/amnesia_cero/orchestrator/conversation_graph.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Replace imports
    content = content.replace(
        "from amnesia_cero.memory.vector_memory import VectorMemory",
        "from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory as VectorMemory"
    )
    
    content = content.replace(
        "from amnesia_cero.context.context_injector import ContextInjector",
        "from amnesia_cero.context.context_injector_optimized import OptimizedContextInjector as ContextInjector"
    )
    
    # Update context retrieval to use fast method
    content = content.replace(
        "augmented_prompt = self.context_injector.build_augmented_prompt(",
        "augmented_prompt = await self.context_injector.build_augmented_prompt_fast("
    )
    
    with open("src/amnesia_cero/orchestrator/conversation_graph.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    integrations.append("ConversationGraph actualizado para usar componentes optimizados")
    
    # 2. Update API server to use optimized components
    logger.info("Actualizando API server...")
    
    with open("src/amnesia_cero/api/server.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Replace imports
    content = content.replace(
        "from amnesia_cero.memory.vector_memory import VectorMemory",
        "from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory as VectorMemory"
    )
    
    content = content.replace(
        "from amnesia_cero.context.context_injector import ContextInjector",
        "from amnesia_cero.context.context_injector_optimized import OptimizedContextInjector as ContextInjector"
    )
    
    with open("src/amnesia_cero/api/server.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    integrations.append("API Server actualizado para usar componentes optimizados")
    
    # 3. Create optimized orchestrator
    logger.info("Creando orchestrator optimizado...")
    
    with open("src/amnesia_cero/orchestrator/orchestrator.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Replace imports
    content = content.replace(
        "from amnesia_cero.memory.vector_memory import VectorMemory",
        "from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory as VectorMemory"
    )
    
    content = content.replace(
        "from amnesia_cero.context.context_injector import ContextInjector",
        "from amnesia_cero.context.context_injector_optimized import OptimizedContextInjector as ContextInjector"
    )
    
    with open("src/amnesia_cero/orchestrator/orchestrator.py", "w", encoding="utf-8") as f:
        f.write(content)
    
    integrations.append("Orchestrator actualizado para usar componentes optimizados")
    
    # 4. Create performance-optimized startup script
    logger.info("Creando script de inicio optimizado...")
    
    startup_script = '''#!/usr/bin/env python3
"""
Script de inicio optimizado para Amnesia Cero.
Incluye todas las optimizaciones de performance.
"""

import asyncio
import sys
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.api.server import app
from amnesia_cero.utils.performance_optimizer import performance_optimizer
from amnesia_cero.utils.cache_manager import cache_manager
import uvicorn

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def start_optimized_system():
    """Inicia el sistema con todas las optimizaciones."""
    logger.info("🚀 Iniciando Amnesia Cero - Modo Optimizado")
    
    try:
        # 1. Start performance optimization services
        logger.info("Iniciando servicios de optimización...")
        await performance_optimizer.start_optimization()
        
        # 2. Start cache cleanup
        logger.info("Iniciando gestión de cache...")
        cache_manager.start_cleanup_task()
        
        # 3. Optimize for low latency workload
        logger.info("Optimizando para baja latencia...")
        await performance_optimizer.optimize_for_workload("low_latency")
        
        logger.info("✅ Sistema optimizado iniciado correctamente")
        
        # 4. Start the API server
        logger.info("Iniciando servidor API...")
        config = uvicorn.Config(
            app, 
            host="0.0.0.0", 
            port=8000,
            log_level="info",
            # Performance optimizations
            workers=1,  # Single worker for better memory management
            loop="asyncio",
            http="httptools",
            lifespan="on"
        )
        server = uvicorn.Server(config)
        await server.serve()
        
    except Exception as e:
        logger.error(f"Error iniciando sistema optimizado: {e}")
        sys.exit(1)
    finally:
        # Cleanup
        await performance_optimizer.stop_optimization()
        cache_manager.stop_cleanup_task()


def main():
    """Función principal."""
    try:
        asyncio.run(start_optimized_system())
    except KeyboardInterrupt:
        logger.info("Sistema detenido por el usuario")
    except Exception as e:
        logger.error(f"Error crítico: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
'''
    
    with open("start_optimized_system.py", "w", encoding="utf-8") as f:
        f.write(startup_script)
    
    integrations.append("Script de inicio optimizado creado")
    
    # 5. Create quick test script
    logger.info("Creando script de prueba rápida...")
    
    test_script = '''#!/usr/bin/env python3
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
    print("\\n1. Probando inicialización de Vector Memory...")
    start_time = time.time()
    vector_memory = OptimizedVectorMemory()
    init_time = time.time() - start_time
    print(f"   ✅ Inicialización: {init_time:.2f}s")
    
    # Test 2: Context injection
    print("\\n2. Probando inyección de contexto...")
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
    print("\\n3. Probando búsqueda vectorial...")
    start_time = time.time()
    results = await vector_memory.retrieve_relevant_conversations(
        query="test query", top_k=3
    )
    search_time = time.time() - start_time
    print(f"   ✅ Vector search: {search_time:.2f}s")
    print(f"   📊 Results: {len(results)} conversations")
    
    # Summary
    total_time = init_time + context_time + search_time
    print(f"\\n📈 RESUMEN:")
    print(f"   Tiempo total: {total_time:.2f}s")
    print(f"   Inicialización: {init_time:.2f}s ({init_time/total_time*100:.1f}%)")
    print(f"   Context injection: {context_time:.2f}s ({context_time/total_time*100:.1f}%)")
    print(f"   Vector search: {search_time:.2f}s ({search_time/total_time*100:.1f}%)")
    
    if total_time < 2.0:
        print("\\n🎉 ¡EXCELENTE! Sistema optimizado funcionando correctamente")
    elif total_time < 5.0:
        print("\\n✅ BUENO: Mejora significativa en performance")
    else:
        print("\\n⚠️  ADVERTENCIA: Aún hay margen de mejora")


if __name__ == "__main__":
    asyncio.run(quick_performance_test())
'''
    
    with open("quick_performance_test.py", "w", encoding="utf-8") as f:
        f.write(test_script)
    
    integrations.append("Script de prueba rápida creado")
    
    # Print summary
    print("\\n" + "="*60)
    print("INTEGRACIÓN DE OPTIMIZACIONES COMPLETADA")
    print("="*60)
    
    for i, integration in enumerate(integrations, 1):
        print(f"{i}. {integration}")
    
    print("\\n🚀 PRÓXIMOS PASOS:")
    print("1. Ejecutar: python quick_performance_test.py")
    print("2. Si todo funciona bien, usar: python start_optimized_system.py")
    print("3. Ejecutar diagnóstico nuevamente para verificar mejoras")
    print("="*60)


if __name__ == "__main__":
    integrate_optimizations()
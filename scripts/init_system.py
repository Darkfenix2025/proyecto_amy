#!/usr/bin/env python3
"""
Amnesia Cero System Initialization Script
Handles first-time setup and system initialization.
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.models.conversation import Conversation
from amnesia_cero.models.user_profile import UserProfile


class SystemInitializer:
    """Handles system initialization and first-time setup."""
    
    def __init__(self):
        self.root_dir = Path(__file__).parent.parent
        self.data_dir = self.root_dir / "data"
        self.config_dir = self.root_dir / "config"
        self.logs_dir = self.root_dir / "logs"
        
    def create_directory_structure(self) -> bool:
        """Create all necessary directories."""
        print("📁 Creating directory structure...")
        
        directories = [
            self.data_dir,
            self.data_dir / "chroma",
            self.data_dir / "fallback",
            self.logs_dir,
            self.root_dir / "backups",
            self.config_dir
        ]
        
        for directory in directories:
            try:
                directory.mkdir(parents=True, exist_ok=True)
                print(f"  ✓ {directory.relative_to(self.root_dir)}")
            except Exception as e:
                print(f"  ✗ Failed to create {directory}: {e}")
                return False
        
        return True
    
    def initialize_memory_systems(self) -> bool:
        """Initialize all memory systems."""
        print("\n🧠 Initializing memory systems...")
        
        try:
            # Initialize raw memory
            print("  Initializing raw memory...")
            raw_memory = RawMemory()
            
            # Test raw memory with a sample conversation
            test_conversation = Conversation(
                id="init_test",
                timestamp="2024-01-01T00:00:00Z",
                user_message="System initialization test",
                assistant_response="Memory system initialized successfully",
                context_used=[],
                llm_used="system",
                session_id="init_session"
            )
            
            raw_memory.store_conversation_log(test_conversation, "init_session")
            print("  ✓ Raw memory initialized")
            
            # Initialize structured memory
            print("  Initializing structured memory...")
            structured_memory = StructuredMemory()
            
            # Create initial session summary
            initial_summary = {
                "session_id": "init_session",
                "start_time": "2024-01-01T00:00:00Z",
                "summary": "System initialization session",
                "key_topics": ["initialization", "setup"],
                "conversation_count": 1
            }
            
            structured_memory.update_session_summary("init_session", initial_summary)
            print("  ✓ Structured memory initialized")
            
            # Initialize vector memory
            print("  Initializing vector memory...")
            vector_memory = VectorMemory()
            
            # Test vector memory initialization
            vector_memory.store_conversation_embedding(
                "System initialization test",
                {"session_id": "init_session", "type": "initialization"}
            )
            print("  ✓ Vector memory initialized")
            
            return True
            
        except Exception as e:
            print(f"  ✗ Memory initialization failed: {e}")
            return False
    
    def create_default_user_profile(self) -> bool:
        """Create a default user profile."""
        print("\n👤 Creating default user profile...")
        
        try:
            structured_memory = StructuredMemory()
            
            default_profile = UserProfile(
                name=None,
                preferences={
                    "language": "es",
                    "response_style": "conversational",
                    "technical_level": "intermediate"
                },
                conversation_patterns=[
                    "Prefers detailed explanations",
                    "Asks follow-up questions"
                ],
                topics_of_interest=[
                    "artificial intelligence",
                    "software development",
                    "technology"
                ],
                communication_style="friendly and informative",
                last_updated="2024-01-01T00:00:00Z"
            )
            
            structured_memory.update_user_profile(default_profile.to_dict())
            print("  ✓ Default user profile created")
            
            return True
            
        except Exception as e:
            print(f"  ✗ User profile creation failed: {e}")
            return False
    
    def validate_configuration(self) -> bool:
        """Validate system configuration."""
        print("\n⚙️  Validating configuration...")
        
        # Check .env file
        env_file = self.root_dir / ".env"
        if not env_file.exists():
            print("  ⚠️  .env file not found - using defaults")
        else:
            print("  ✓ .env file found")
        
        # Check config files
        config_files = {
            "performance_config.json": {
                "max_context_tokens": 4000,
                "vector_search_limit": 10,
                "cache_size": 1000,
                "batch_size": 32,
                "embedding_model": "all-MiniLM-L6-v2"
            },
            "alert_rules.json": {
                "error_threshold": 5,
                "response_time_threshold": 30.0,
                "memory_usage_threshold": 0.8,
                "disk_usage_threshold": 0.9
            }
        }
        
        for config_file, default_config in config_files.items():
            config_path = self.config_dir / config_file
            if not config_path.exists():
                print(f"  Creating default {config_file}...")
                with open(config_path, 'w') as f:
                    json.dump(default_config, f, indent=2)
                print(f"  ✓ {config_file} created")
            else:
                print(f"  ✓ {config_file} exists")
        
        return True
    
    def run_system_health_check(self) -> bool:
        """Run a comprehensive system health check."""
        print("\n🏥 Running system health check...")
        
        checks = []
        
        # Check memory systems
        try:
            from amnesia_cero.memory.raw_memory import RawMemory
            from amnesia_cero.memory.structured_memory import StructuredMemory
            from amnesia_cero.memory.vector_memory import VectorMemory
            
            RawMemory()
            StructuredMemory()
            VectorMemory()
            checks.append(("Memory systems", True))
        except Exception as e:
            checks.append(("Memory systems", False, str(e)))
        
        # Check models
        try:
            from amnesia_cero.models.conversation import Conversation
            from amnesia_cero.models.user_profile import UserProfile
            
            # Test model creation
            Conversation(
                id="test", timestamp="2024-01-01T00:00:00Z",
                user_message="test", assistant_response="test",
                context_used=[], llm_used="test", session_id="test"
            )
            UserProfile()
            checks.append(("Data models", True))
        except Exception as e:
            checks.append(("Data models", False, str(e)))
        
        # Check context injection
        try:
            from amnesia_cero.context.context_injector import ContextInjector
            ContextInjector()
            checks.append(("Context injection", True))
        except Exception as e:
            checks.append(("Context injection", False, str(e)))
        
        # Check LLM manager
        try:
            from amnesia_cero.llm.llm_manager import LLMManager
            LLMManager()
            checks.append(("LLM manager", True))
        except Exception as e:
            checks.append(("LLM manager", False, str(e)))
        
        # Check orchestrator
        try:
            from amnesia_cero.orchestrator.orchestrator import Orchestrator
            Orchestrator()
            checks.append(("Orchestrator", True))
        except Exception as e:
            checks.append(("Orchestrator", False, str(e)))
        
        # Print results
        all_passed = True
        for check in checks:
            if len(check) == 2:
                name, status = check
                icon = "✓" if status else "✗"
                print(f"  {icon} {name}")
                if not status:
                    all_passed = False
            else:
                name, status, error = check
                icon = "✓" if status else "✗"
                print(f"  {icon} {name}")
                if not status:
                    print(f"    Error: {error}")
                    all_passed = False
        
        return all_passed
    
    def create_welcome_message(self) -> None:
        """Create a welcome message for first-time users."""
        welcome_file = self.root_dir / "WELCOME.md"
        
        welcome_content = """# ¡Bienvenido a Amnesia Cero! 🎉

## Sistema Inicializado Correctamente

Tu sistema de IA conversacional con memoria persistente está listo para usar.

### Próximos Pasos

1. **Configuración Personalizada**
   - Edita el archivo `.env` con tus claves de API
   - Ajusta la configuración en `config/performance_config.json`

2. **Iniciar el Sistema**
   - Windows: Ejecuta `scripts/start.bat`
   - Linux/Mac: Ejecuta `scripts/start.sh`

3. **Usar la Aplicación**
   - El backend se ejecutará en http://localhost:8000
   - El frontend Electron se abrirá automáticamente

### Características Principales

- **Memoria Jerárquica**: Tres niveles de memoria para contexto ilimitado
- **LLM Local**: Privacidad garantizada con Ollama
- **Perfil Automático**: El sistema aprende tus preferencias
- **Interfaz Intuitiva**: Chat de escritorio con Electron

### Soporte

- Documentación: `docs/`
- Logs del sistema: `logs/`
- Configuración: `config/`

¡Disfruta conversando con tu IA personal! 🤖
"""
        
        with open(welcome_file, 'w', encoding='utf-8') as f:
            f.write(welcome_content)
        
        print(f"\n📝 Welcome message created: {welcome_file}")
    
    def initialize(self) -> bool:
        """Run complete system initialization."""
        print("🚀 Initializing Amnesia Cero system...\n")
        
        steps = [
            ("Directory Structure", self.create_directory_structure),
            ("Memory Systems", self.initialize_memory_systems),
            ("Default User Profile", self.create_default_user_profile),
            ("Configuration", self.validate_configuration),
            ("System Health Check", self.run_system_health_check),
        ]
        
        for step_name, step_func in steps:
            if not step_func():
                print(f"\n❌ Initialization failed at step: {step_name}")
                return False
        
        # Create welcome message
        self.create_welcome_message()
        
        print("\n🎉 System initialization completed successfully!")
        print("\nThe system is ready to use. Check WELCOME.md for next steps.")
        
        return True


def main():
    """Main initialization function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Amnesia Cero System Initialization")
    parser.add_argument("--force", action="store_true",
                       help="Force initialization even if system is already initialized")
    
    args = parser.parse_args()
    
    initializer = SystemInitializer()
    
    # Check if system is already initialized
    if not args.force:
        data_dir = initializer.root_dir / "data"
        if data_dir.exists() and any(data_dir.iterdir()):
            print("⚠️  System appears to be already initialized.")
            print("Use --force to reinitialize or run verification instead.")
            return
    
    success = initializer.initialize()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
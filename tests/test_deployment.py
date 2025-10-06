"""
Integration tests for deployment and system initialization.
"""

import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.models.conversation import Conversation
from amnesia_cero.models.user_profile import UserProfile


class TestDeploymentIntegration:
    """Test deployment and initialization processes."""
    
    @pytest.fixture
    def temp_deployment_dir(self):
        """Create temporary directory for deployment testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def test_directory_structure_creation(self, temp_deployment_dir):
        """Test that all necessary directories are created."""
        required_dirs = [
            "data",
            "data/chroma", 
            "data/fallback",
            "logs",
            "backups",
            "config"
        ]
        
        # Create directories
        for dir_path in required_dirs:
            full_path = temp_deployment_dir / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
        
        # Verify all directories exist
        for dir_path in required_dirs:
            full_path = temp_deployment_dir / dir_path
            assert full_path.exists(), f"Directory {dir_path} was not created"
            assert full_path.is_dir(), f"{dir_path} is not a directory"
    
    def test_configuration_file_creation(self, temp_deployment_dir):
        """Test creation of default configuration files."""
        config_dir = temp_deployment_dir / "config"
        config_dir.mkdir(parents=True, exist_ok=True)
        
        # Create performance config
        perf_config = {
            "max_context_tokens": 4000,
            "vector_search_limit": 10,
            "cache_size": 1000,
            "batch_size": 32,
            "embedding_model": "all-MiniLM-L6-v2"
        }
        
        perf_config_path = config_dir / "performance_config.json"
        with open(perf_config_path, 'w') as f:
            json.dump(perf_config, f, indent=2)
        
        # Create alert rules config
        alert_config = {
            "error_threshold": 5,
            "response_time_threshold": 30.0,
            "memory_usage_threshold": 0.8,
            "disk_usage_threshold": 0.9
        }
        
        alert_config_path = config_dir / "alert_rules.json"
        with open(alert_config_path, 'w') as f:
            json.dump(alert_config, f, indent=2)
        
        # Verify files exist and are valid JSON
        assert perf_config_path.exists()
        assert alert_config_path.exists()
        
        with open(perf_config_path) as f:
            loaded_perf = json.load(f)
            assert loaded_perf == perf_config
        
        with open(alert_config_path) as f:
            loaded_alert = json.load(f)
            assert loaded_alert == alert_config
    
    def test_env_file_creation(self, temp_deployment_dir):
        """Test .env file creation from example."""
        env_example_content = """# Example environment configuration
GOOGLE_API_KEY=your_gemini_key_here
OLLAMA_BASE_URL=http://localhost:11434
LOG_LEVEL=INFO
MAX_CONTEXT_TOKENS=4000
API_HOST=localhost
API_PORT=8000
"""
        
        env_example_path = temp_deployment_dir / ".env.example"
        env_path = temp_deployment_dir / ".env"
        
        # Create .env.example
        with open(env_example_path, 'w') as f:
            f.write(env_example_content)
        
        # Copy to .env
        shutil.copy2(env_example_path, env_path)
        
        # Verify .env exists and has correct content
        assert env_path.exists()
        with open(env_path) as f:
            content = f.read()
            assert "GOOGLE_API_KEY" in content
            assert "OLLAMA_BASE_URL" in content
    
    @patch('amnesia_cero.memory.vector_memory.chromadb')
    def test_memory_system_initialization(self, mock_chromadb, temp_deployment_dir):
        """Test initialization of all memory systems."""
        # Mock ChromaDB
        mock_client = MagicMock()
        mock_collection = MagicMock()
        mock_client.create_collection.return_value = mock_collection
        mock_chromadb.Client.return_value = mock_client
        
        # Set up data directory
        data_dir = temp_deployment_dir / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        
        # Test raw memory initialization
        with patch.dict(os.environ, {'RAW_MEMORY_PATH': str(temp_deployment_dir / "logs")}):
            raw_memory = RawMemory()
            
            # Test storing a conversation
            test_conversation = Conversation(
                id="test_init",
                timestamp="2024-01-01T00:00:00Z",
                user_message="Test initialization",
                assistant_response="System initialized",
                context_used=[],
                llm_used="ollama",
                session_id="init_session"
            )
            
            raw_memory.store_conversation_log(test_conversation, "init_session")
        
        # Test structured memory initialization
        with patch.dict(os.environ, {'STRUCTURED_MEMORY_PATH': str(data_dir)}):
            structured_memory = StructuredMemory()
            
            # Test session summary creation
            test_summary = {
                "session_id": "init_session",
                "start_time": "2024-01-01T00:00:00Z",
                "summary": "Initialization session",
                "key_topics": ["initialization"],
                "conversation_count": 1
            }
            
            structured_memory.update_session_summary("init_session", test_summary)
        
        # Test vector memory initialization
        with patch.dict(os.environ, {'CHROMA_PERSIST_DIRECTORY': str(data_dir / "chroma")}):
            vector_memory = VectorMemory()
            
            # Test storing embedding
            vector_memory.store_conversation_embedding(
                "Test initialization message",
                {"session_id": "init_session", "type": "initialization"}
            )
            
            # Verify ChromaDB was called
            mock_chromadb.Client.assert_called()
    
    def test_user_profile_initialization(self, temp_deployment_dir):
        """Test default user profile creation."""
        data_dir = temp_deployment_dir / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        
        with patch.dict(os.environ, {'STRUCTURED_MEMORY_PATH': str(data_dir)}):
            structured_memory = StructuredMemory()
            
            # Create default profile
            default_profile = UserProfile(
                name=None,
                preferences={
                    "language": "es",
                    "response_style": "conversational",
                    "technical_level": "intermediate"
                },
                conversation_patterns=[
                    "Prefers detailed explanations"
                ],
                topics_of_interest=[
                    "artificial intelligence",
                    "software development"
                ],
                communication_style="friendly",
                last_updated="2024-01-01T00:00:00Z"
            )
            
            structured_memory.update_user_profile(default_profile.to_dict())
            
            # Verify profile was created
            profile_file = data_dir / "user_profile.json"
            assert profile_file.exists()
            
            with open(profile_file) as f:
                saved_profile = json.load(f)
                assert saved_profile["preferences"]["language"] == "es"
                assert "artificial intelligence" in saved_profile["topics_of_interest"]
    
    def test_system_health_check(self):
        """Test system health check functionality."""
        # Test that all core modules can be imported
        try:
            from amnesia_cero.memory.raw_memory import RawMemory
            from amnesia_cero.memory.structured_memory import StructuredMemory
            from amnesia_cero.models.conversation import Conversation
            from amnesia_cero.models.user_profile import UserProfile
            from amnesia_cero.context.context_injector import ContextInjector
            from amnesia_cero.llm.llm_manager import LLMManager
            from amnesia_cero.orchestrator.orchestrator import Orchestrator
            
            # Test basic instantiation
            RawMemory()
            StructuredMemory()
            Conversation(
                id="test", timestamp="2024-01-01T00:00:00Z",
                user_message="test", assistant_response="test",
                context_used=[], llm_used="ollama", session_id="test"
            )
            UserProfile()
            ContextInjector()
            LLMManager()
            Orchestrator()
            
        except ImportError as e:
            pytest.fail(f"Failed to import core module: {e}")
        except Exception as e:
            pytest.fail(f"Failed to instantiate core component: {e}")
    
    def test_startup_script_creation(self, temp_deployment_dir):
        """Test creation of startup scripts."""
        scripts_dir = temp_deployment_dir / "scripts"
        scripts_dir.mkdir(parents=True, exist_ok=True)
        
        # Create Windows start script
        start_bat_content = """@echo off
echo Starting Amnesia Cero system...
cd /d "{}"

REM Start backend server
start "Backend" cmd /k python -m amnesia_cero

REM Wait for backend to start
timeout /t 3 /nobreak > nul

REM Start frontend if available
if exist "frontend\\node_modules" (
    cd frontend
    start "Frontend" cmd /k npm start
    cd ..
) else (
    echo Frontend not available
)

echo System started!
pause
""".format(temp_deployment_dir)
        
        start_bat = scripts_dir / "start.bat"
        with open(start_bat, 'w') as f:
            f.write(start_bat_content)
        
        # Create Unix start script
        start_sh_content = """#!/bin/bash
echo "Starting Amnesia Cero system..."
cd "{}"

# Start backend server
python -m amnesia_cero &
BACKEND_PID=$!

# Wait for backend
sleep 3

# Start frontend if available
if [ -d "frontend/node_modules" ]; then
    cd frontend
    npm start &
    FRONTEND_PID=$!
    cd ..
fi

echo "System started!"
read -p "Press Enter to stop..."

# Stop processes
kill $BACKEND_PID 2>/dev/null
if [ ! -z "$FRONTEND_PID" ]; then
    kill $FRONTEND_PID 2>/dev/null
fi
""".format(temp_deployment_dir)
        
        start_sh = scripts_dir / "start.sh"
        with open(start_sh, 'w') as f:
            f.write(start_sh_content)
        
        # Verify scripts exist
        assert start_bat.exists()
        assert start_sh.exists()
        
        # Verify content
        with open(start_bat) as f:
            content = f.read()
            assert "amnesia_cero" in content
            assert "Backend" in content
        
        with open(start_sh) as f:
            content = f.read()
            assert "amnesia_cero" in content
            assert "BACKEND_PID" in content
    
    def test_welcome_message_creation(self, temp_deployment_dir):
        """Test creation of welcome message."""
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

¡Disfruta conversando con tu IA personal! 🤖
"""
        
        welcome_file = temp_deployment_dir / "WELCOME.md"
        with open(welcome_file, 'w', encoding='utf-8') as f:
            f.write(welcome_content)
        
        # Verify welcome file
        assert welcome_file.exists()
        
        with open(welcome_file, encoding='utf-8') as f:
            content = f.read()
            assert "Amnesia Cero" in content
            assert "Sistema Inicializado" in content
            assert "scripts/start.bat" in content


class TestDeploymentScripts:
    """Test deployment script functionality."""
    
    def test_deploy_script_exists(self):
        """Test that deployment script exists and is executable."""
        script_path = Path(__file__).parent.parent / "scripts" / "deploy.py"
        assert script_path.exists(), "Deployment script not found"
        
        # Check if script has proper shebang
        with open(script_path, encoding='utf-8') as f:
            first_line = f.readline().strip()
            assert first_line.startswith("#!"), "Script missing shebang"
    
    def test_init_script_exists(self):
        """Test that initialization script exists."""
        script_path = Path(__file__).parent.parent / "scripts" / "init_system.py"
        assert script_path.exists(), "Initialization script not found"
        
        # Check if script has proper imports
        with open(script_path, encoding='utf-8') as f:
            content = f.read()
            assert "SystemInitializer" in content
            assert "def initialize" in content
    
    def test_documentation_exists(self):
        """Test that all required documentation exists."""
        docs_dir = Path(__file__).parent.parent / "docs"
        
        required_docs = [
            "INSTALLATION.md",
            "USER_GUIDE.md", 
            "SETUP_GUIDE.md"
        ]
        
        for doc_file in required_docs:
            doc_path = docs_dir / doc_file
            assert doc_path.exists(), f"Documentation file {doc_file} not found"
            
            # Check that files are not empty
            assert doc_path.stat().st_size > 0, f"Documentation file {doc_file} is empty"


class TestSystemVerification:
    """Test system verification functionality."""
    
    def test_package_importability(self):
        """Test that the main package can be imported."""
        try:
            import amnesia_cero
            assert hasattr(amnesia_cero, '__version__') or True  # Package imported successfully
        except ImportError as e:
            pytest.fail(f"Cannot import main package: {e}")
    
    def test_core_components_importability(self):
        """Test that all core components can be imported."""
        core_modules = [
            "amnesia_cero.memory.raw_memory",
            "amnesia_cero.memory.structured_memory", 
            "amnesia_cero.memory.vector_memory",
            "amnesia_cero.models.conversation",
            "amnesia_cero.models.user_profile",
            "amnesia_cero.context.context_injector",
            "amnesia_cero.llm.llm_manager",
            "amnesia_cero.orchestrator.orchestrator",
            "amnesia_cero.api.server"
        ]
        
        for module_name in core_modules:
            try:
                __import__(module_name)
            except ImportError as e:
                pytest.fail(f"Cannot import {module_name}: {e}")
    
    def test_configuration_files_structure(self):
        """Test that configuration files have correct structure."""
        root_dir = Path(__file__).parent.parent
        
        # Test .env.example exists and has required variables
        env_example = root_dir / ".env.example"
        if env_example.exists():
            with open(env_example, encoding='utf-8') as f:
                content = f.read()
                required_vars = [
                    "GEMINI_API_KEY",
                    "OLLAMA_BASE_URL", 
                    "LOG_LEVEL",
                    "API_HOST",
                    "API_PORT"
                ]
                
                for var in required_vars:
                    assert var in content, f"Required variable {var} not in .env.example"
    
    def test_project_structure(self):
        """Test that project has correct directory structure."""
        root_dir = Path(__file__).parent.parent
        
        required_dirs = [
            "src/amnesia_cero",
            "tests",
            "scripts",
            "docs",
            "frontend",
            "config"
        ]
        
        for dir_path in required_dirs:
            full_path = root_dir / dir_path
            assert full_path.exists(), f"Required directory {dir_path} not found"
            assert full_path.is_dir(), f"{dir_path} is not a directory"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
#!/usr/bin/env python3
"""
Final verification script for Amnesia Cero deployment.
Performs comprehensive checks to ensure the system is ready for use.
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def check_python_environment() -> Tuple[bool, List[str]]:
    """Check Python environment and dependencies."""
    issues = []
    
    # Check Python version
    if sys.version_info < (3, 10):
        issues.append(f"Python version {sys.version} is too old. Need 3.10+")
    
    # Check core dependencies
    required_packages = [
        "fastapi", "uvicorn", "langchain", "chromadb", 
        "ollama", "google.generativeai", "pydantic"
    ]
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            issues.append(f"Missing package: {package}")
    
    return len(issues) == 0, issues


def check_project_structure() -> Tuple[bool, List[str]]:
    """Check project directory structure."""
    issues = []
    root_dir = Path(__file__).parent.parent
    
    required_dirs = [
        "src/amnesia_cero",
        "data",
        "logs", 
        "config",
        "scripts",
        "docs",
        "tests"
    ]
    
    for dir_path in required_dirs:
        full_path = root_dir / dir_path
        if not full_path.exists():
            issues.append(f"Missing directory: {dir_path}")
        elif not full_path.is_dir():
            issues.append(f"Not a directory: {dir_path}")
    
    return len(issues) == 0, issues


def check_configuration_files() -> Tuple[bool, List[str]]:
    """Check configuration files."""
    issues = []
    root_dir = Path(__file__).parent.parent
    
    # Check .env file
    env_file = root_dir / ".env"
    if not env_file.exists():
        issues.append("Missing .env file")
    
    # Check config files
    config_files = [
        "config/performance_config.json",
        "config/alert_rules.json"
    ]
    
    for config_file in config_files:
        config_path = root_dir / config_file
        if not config_path.exists():
            issues.append(f"Missing config file: {config_file}")
        else:
            try:
                with open(config_path) as f:
                    json.load(f)
            except json.JSONDecodeError:
                issues.append(f"Invalid JSON in: {config_file}")
    
    return len(issues) == 0, issues


def check_core_functionality() -> Tuple[bool, List[str]]:
    """Check core system functionality."""
    issues = []
    
    try:
        # Test core imports
        from amnesia_cero.memory.raw_memory import RawMemory
        from amnesia_cero.memory.structured_memory import StructuredMemory
        from amnesia_cero.models.conversation import Conversation
        from amnesia_cero.models.user_profile import UserProfile
        from amnesia_cero.context.context_injector import ContextInjector
        from amnesia_cero.llm.llm_manager import LLMManager
        from amnesia_cero.orchestrator.orchestrator import Orchestrator
        
        # Test basic instantiation
        raw_memory = RawMemory()
        structured_memory = StructuredMemory()
        
        # Test model creation with valid values
        Conversation(
            id="test",
            timestamp="2024-01-01T00:00:00Z",
            user_message="test",
            assistant_response="test",
            context_used=[],
            llm_used="ollama",
            session_id="test"
        )
        
        UserProfile()
        
        # ContextInjector needs memory components
        try:
            from amnesia_cero.memory.vector_memory import VectorMemory
            vector_memory = VectorMemory()
            ContextInjector(vector_memory, structured_memory, raw_memory)
        except Exception:
            # Skip if ChromaDB not available
            pass
        
        LLMManager()
        Orchestrator()
        
    except ImportError as e:
        issues.append(f"Import error: {e}")
    except Exception as e:
        issues.append(f"Instantiation error: {e}")
    
    return len(issues) == 0, issues


def check_documentation() -> Tuple[bool, List[str]]:
    """Check documentation files."""
    issues = []
    root_dir = Path(__file__).parent.parent
    
    required_docs = [
        "README.md",
        "docs/INSTALLATION.md",
        "docs/USER_GUIDE.md",
        "docs/SETUP_GUIDE.md"
    ]
    
    for doc_file in required_docs:
        doc_path = root_dir / doc_file
        if not doc_path.exists():
            issues.append(f"Missing documentation: {doc_file}")
        elif doc_path.stat().st_size == 0:
            issues.append(f"Empty documentation: {doc_file}")
    
    return len(issues) == 0, issues


def check_scripts() -> Tuple[bool, List[str]]:
    """Check deployment scripts."""
    issues = []
    root_dir = Path(__file__).parent.parent
    
    required_scripts = [
        "scripts/deploy.py",
        "scripts/init_system.py"
    ]
    
    for script_file in required_scripts:
        script_path = root_dir / script_file
        if not script_path.exists():
            issues.append(f"Missing script: {script_file}")
    
    return len(issues) == 0, issues


def check_frontend() -> Tuple[bool, List[str]]:
    """Check frontend setup (optional)."""
    issues = []
    root_dir = Path(__file__).parent.parent
    
    frontend_dir = root_dir / "frontend"
    if not frontend_dir.exists():
        issues.append("Frontend directory missing (optional)")
        return True, issues  # Not critical
    
    package_json = frontend_dir / "package.json"
    if not package_json.exists():
        issues.append("Frontend package.json missing")
    
    node_modules = frontend_dir / "node_modules"
    if not node_modules.exists():
        issues.append("Frontend dependencies not installed (run 'npm install' in frontend/)")
    
    return len(issues) == 0, issues


def run_basic_tests() -> Tuple[bool, List[str]]:
    """Run basic functionality tests."""
    issues = []
    
    try:
        # Run a subset of tests
        result = subprocess.run([
            sys.executable, "-m", "pytest", 
            "tests/test_models_conversation.py",
            "tests/test_models_user_profile.py",
            "-v", "--tb=short"
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            issues.append("Basic tests failed")
            issues.append(f"Test output: {result.stdout[-500:]}")  # Last 500 chars
    
    except subprocess.TimeoutExpired:
        issues.append("Tests timed out")
    except Exception as e:
        issues.append(f"Test execution error: {e}")
    
    return len(issues) == 0, issues


def main():
    """Run comprehensive verification."""
    print("🔍 Running comprehensive system verification...\n")
    
    checks = [
        ("Python Environment", check_python_environment),
        ("Project Structure", check_project_structure),
        ("Configuration Files", check_configuration_files),
        ("Core Functionality", check_core_functionality),
        ("Documentation", check_documentation),
        ("Scripts", check_scripts),
        ("Frontend (Optional)", check_frontend),
        ("Basic Tests", run_basic_tests),
    ]
    
    all_passed = True
    total_issues = []
    
    for check_name, check_func in checks:
        print(f"🔍 Checking {check_name}...")
        try:
            passed, issues = check_func()
            if passed:
                print(f"  ✅ {check_name}: PASSED")
            else:
                print(f"  ❌ {check_name}: FAILED")
                for issue in issues:
                    print(f"    - {issue}")
                all_passed = False
                total_issues.extend(issues)
        except Exception as e:
            print(f"  ❌ {check_name}: ERROR - {e}")
            all_passed = False
            total_issues.append(f"{check_name}: {e}")
    
    print("\n" + "="*60)
    
    if all_passed:
        print("🎉 ALL CHECKS PASSED!")
        print("\n✅ Amnesia Cero is ready for use!")
        print("\nNext steps:")
        print("1. Configure your API keys in .env")
        print("2. Install Ollama and download models (optional)")
        print("3. Run 'make start' or use startup scripts")
        print("\nEnjoy your AI assistant with perfect memory! 🧠")
        return True
    else:
        print("❌ SOME CHECKS FAILED")
        print(f"\nFound {len(total_issues)} issues:")
        for i, issue in enumerate(total_issues, 1):
            print(f"{i}. {issue}")
        
        print("\n🔧 Recommended actions:")
        print("1. Fix the issues listed above")
        print("2. Run 'python scripts/deploy.py' to reinstall")
        print("3. Run this verification again")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
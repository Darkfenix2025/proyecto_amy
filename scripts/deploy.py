#!/usr/bin/env python3
"""
Amnesia Cero Deployment Script
Handles local installation and setup of the complete system.
"""

import os
import sys
import subprocess
import shutil
import json
import platform
from pathlib import Path
from typing import Dict, List, Optional


class AmnesiaDeployer:
    """Main deployment class for Amnesia Cero system."""
    
    def __init__(self):
        self.root_dir = Path(__file__).parent.parent
        self.system = platform.system().lower()
        self.python_executable = sys.executable
        self.node_available = self._check_node()
        
    def _check_node(self) -> bool:
        """Check if Node.js is available."""
        try:
            subprocess.run(["node", "--version"], 
                         capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def _run_command(self, command: List[str], cwd: Optional[Path] = None) -> bool:
        """Run a command and return success status."""
        try:
            result = subprocess.run(
                command, 
                cwd=cwd or self.root_dir,
                capture_output=True,
                text=True,
                check=True
            )
            print(f"✓ Command succeeded: {' '.join(command)}")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ Command failed: {' '.join(command)}")
            print(f"  Error: {e.stderr}")
            return False
    
    def check_prerequisites(self) -> Dict[str, bool]:
        """Check system prerequisites."""
        print("🔍 Checking prerequisites...")
        
        checks = {
            "python": sys.version_info >= (3, 10),
            "pip": True,
            "node": self.node_available,
            "git": True
        }
        
        # Check pip
        try:
            subprocess.run([self.python_executable, "-m", "pip", "--version"], 
                         capture_output=True, check=True)
        except subprocess.CalledProcessError:
            checks["pip"] = False
        
        # Check git
        try:
            subprocess.run(["git", "--version"], 
                         capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            checks["git"] = False
        
        # Print results
        for check, status in checks.items():
            status_icon = "✓" if status else "✗"
            print(f"  {status_icon} {check}")
        
        return checks
    
    def setup_python_environment(self) -> bool:
        """Set up Python virtual environment and install dependencies."""
        print("\n🐍 Setting up Python environment...")
        
        # Install package in development mode
        if not self._run_command([
            self.python_executable, "-m", "pip", "install", "-e", "."
        ]):
            return False
        
        # Install development dependencies
        if not self._run_command([
            self.python_executable, "-m", "pip", "install", "-e", ".[dev]"
        ]):
            return False
        
        return True
    
    def setup_frontend(self) -> bool:
        """Set up Electron frontend."""
        print("\n🖥️  Setting up frontend...")
        
        if not self.node_available:
            print("⚠️  Node.js not available, skipping frontend setup")
            return True
        
        frontend_dir = self.root_dir / "frontend"
        
        # Install npm dependencies
        if not self._run_command(["npm", "install"], cwd=frontend_dir):
            return False
        
        # Run frontend setup script
        if not self._run_command(["npm", "run", "install:setup"], cwd=frontend_dir):
            return False
        
        return True
    
    def create_data_directories(self) -> bool:
        """Create necessary data directories."""
        print("\n📁 Creating data directories...")
        
        directories = [
            "data",
            "data/chroma",
            "data/fallback",
            "logs",
            "backups",
            "config"
        ]
        
        for dir_path in directories:
            full_path = self.root_dir / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
            print(f"  ✓ Created {dir_path}")
        
        return True
    
    def setup_configuration(self) -> bool:
        """Set up configuration files."""
        print("\n⚙️  Setting up configuration...")
        
        # Copy .env.example to .env if it doesn't exist
        env_file = self.root_dir / ".env"
        env_example = self.root_dir / ".env.example"
        
        if not env_file.exists() and env_example.exists():
            shutil.copy2(env_example, env_file)
            print("  ✓ Created .env from .env.example")
        
        # Create default config files if they don't exist
        config_dir = self.root_dir / "config"
        
        # Performance config
        perf_config = config_dir / "performance_config.json"
        if not perf_config.exists():
            default_perf = {
                "max_context_tokens": 4000,
                "vector_search_limit": 10,
                "cache_size": 1000,
                "batch_size": 32,
                "embedding_model": "all-MiniLM-L6-v2"
            }
            with open(perf_config, 'w') as f:
                json.dump(default_perf, f, indent=2)
            print("  ✓ Created performance_config.json")
        
        # Alert rules config
        alert_config = config_dir / "alert_rules.json"
        if not alert_config.exists():
            default_alerts = {
                "error_threshold": 5,
                "response_time_threshold": 30.0,
                "memory_usage_threshold": 0.8,
                "disk_usage_threshold": 0.9
            }
            with open(alert_config, 'w') as f:
                json.dump(default_alerts, f, indent=2)
            print("  ✓ Created alert_rules.json")
        
        return True
    
    def run_tests(self) -> bool:
        """Run comprehensive test suite."""
        print("\n🧪 Running test suite...")
        
        # Run Python tests
        if not self._run_command([
            self.python_executable, "-m", "pytest", 
            "--cov=src/amnesia_cero", 
            "--cov-report=term-missing",
            "-v"
        ]):
            print("⚠️  Some Python tests failed")
            return False
        
        # Run frontend tests if Node.js is available
        if self.node_available:
            frontend_dir = self.root_dir / "frontend"
            if not self._run_command(["npm", "test"], cwd=frontend_dir):
                print("⚠️  Some frontend tests failed")
                return False
        
        return True
    
    def create_startup_scripts(self) -> bool:
        """Create startup scripts for different platforms."""
        print("\n📜 Creating startup scripts...")
        
        scripts_dir = self.root_dir / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        
        # Create start script for the system
        if self.system == "windows":
            start_script = scripts_dir / "start.bat"
            script_content = f"""@echo off
echo Starting Amnesia Cero system...
cd /d "{self.root_dir}"

REM Start backend server
start "Backend" cmd /k "{self.python_executable}" -m amnesia_cero

REM Wait a moment for backend to start
timeout /t 3 /nobreak > nul

REM Start frontend if Node.js is available
if exist "frontend\\node_modules" (
    cd frontend
    start "Frontend" cmd /k npm start
    cd ..
) else (
    echo Frontend not available - Node.js not installed
)

echo System started! Check the opened windows.
pause
"""
        else:
            start_script = scripts_dir / "start.sh"
            script_content = f"""#!/bin/bash
echo "Starting Amnesia Cero system..."
cd "{self.root_dir}"

# Start backend server in background
echo "Starting backend server..."
{self.python_executable} -m amnesia_cero &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Start frontend if available
if [ -d "frontend/node_modules" ]; then
    echo "Starting frontend..."
    cd frontend
    npm start &
    FRONTEND_PID=$!
    cd ..
else
    echo "Frontend not available - Node.js not installed"
fi

echo "System started!"
echo "Backend PID: $BACKEND_PID"
if [ ! -z "$FRONTEND_PID" ]; then
    echo "Frontend PID: $FRONTEND_PID"
fi

# Wait for user input to stop
read -p "Press Enter to stop the system..."

# Stop processes
kill $BACKEND_PID 2>/dev/null
if [ ! -z "$FRONTEND_PID" ]; then
    kill $FRONTEND_PID 2>/dev/null
fi

echo "System stopped."
"""
        
        with open(start_script, 'w') as f:
            f.write(script_content)
        
        # Make executable on Unix systems
        if self.system != "windows":
            os.chmod(start_script, 0o755)
        
        print(f"  ✓ Created {start_script.name}")
        return True
    
    def deploy(self) -> bool:
        """Run complete deployment process."""
        print("🚀 Starting Amnesia Cero deployment...\n")
        
        # Check prerequisites
        prereqs = self.check_prerequisites()
        if not all(prereqs.values()):
            print("\n❌ Prerequisites not met. Please install missing components.")
            return False
        
        # Run deployment steps
        steps = [
            ("Python Environment", self.setup_python_environment),
            ("Frontend", self.setup_frontend),
            ("Data Directories", self.create_data_directories),
            ("Configuration", self.setup_configuration),
            ("Startup Scripts", self.create_startup_scripts),
            ("Tests", self.run_tests),
        ]
        
        for step_name, step_func in steps:
            if not step_func():
                print(f"\n❌ Deployment failed at step: {step_name}")
                return False
        
        print("\n🎉 Deployment completed successfully!")
        print("\nNext steps:")
        print("1. Edit .env file with your API keys and configuration")
        print("2. Run 'python scripts/deploy.py --verify' to verify installation")
        if self.system == "windows":
            print("3. Run 'scripts/start.bat' to start the system")
        else:
            print("3. Run 'scripts/start.sh' to start the system")
        
        return True
    
    def verify_installation(self) -> bool:
        """Verify that the installation is working correctly."""
        print("🔍 Verifying installation...\n")
        
        # Check Python package
        try:
            import amnesia_cero
            print("✓ Python package importable")
        except ImportError as e:
            print(f"✗ Python package import failed: {e}")
            return False
        
        # Check data directories
        required_dirs = ["data", "logs", "backups", "config"]
        for dir_name in required_dirs:
            dir_path = self.root_dir / dir_name
            if dir_path.exists():
                print(f"✓ Directory exists: {dir_name}")
            else:
                print(f"✗ Directory missing: {dir_name}")
                return False
        
        # Check configuration files
        config_files = [".env", "config/performance_config.json", "config/alert_rules.json"]
        for config_file in config_files:
            file_path = self.root_dir / config_file
            if file_path.exists():
                print(f"✓ Config file exists: {config_file}")
            else:
                print(f"✗ Config file missing: {config_file}")
                return False
        
        # Test basic functionality
        try:
            from amnesia_cero.models.conversation import Conversation
            from amnesia_cero.memory.raw_memory import RawMemory
            
            # Test model creation
            conv = Conversation(
                id="test",
                timestamp="2024-01-01T00:00:00",
                user_message="test",
                assistant_response="test",
                context_used=[],
                llm_used="ollama",
                session_id="test"
            )
            print("✓ Data models working")
            
            # Test memory initialization
            raw_memory = RawMemory()
            print("✓ Memory system initializable")
            
        except Exception as e:
            print(f"✗ Basic functionality test failed: {e}")
            return False
        
        print("\n🎉 Installation verification completed successfully!")
        return True


def main():
    """Main deployment function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Amnesia Cero Deployment Script")
    parser.add_argument("--verify", action="store_true", 
                       help="Verify existing installation")
    parser.add_argument("--force", action="store_true",
                       help="Force deployment even if prerequisites fail")
    
    args = parser.parse_args()
    
    deployer = AmnesiaDeployer()
    
    if args.verify:
        success = deployer.verify_installation()
    else:
        success = deployer.deploy()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
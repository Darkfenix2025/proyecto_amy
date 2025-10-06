# Makefile for Amnesia Cero development and deployment

.PHONY: help install install-dev test test-cov lint format type-check clean run setup deploy verify init start

# Default target
help:
	@echo "Available commands:"
	@echo ""
	@echo "Development:"
	@echo "  setup       - Initial project setup"
	@echo "  install     - Install package in development mode"
	@echo "  install-dev - Install with development dependencies"
	@echo "  test        - Run tests"
	@echo "  test-cov    - Run tests with coverage"
	@echo "  lint        - Run linting (flake8)"
	@echo "  format      - Format code (black + isort)"
	@echo "  type-check  - Run type checking (mypy)"
	@echo "  clean       - Clean build artifacts"
	@echo ""
	@echo "Deployment:"
	@echo "  deploy      - Full system deployment"
	@echo "  verify      - Verify installation"
	@echo "  init        - Initialize system"
	@echo "  start       - Start the system"
	@echo "  package     - Create distribution package"
	@echo ""
	@echo "Application:"
	@echo "  run         - Run the application"
	@echo "  dev         - Run in development mode"

# Initial setup
setup:
	@echo "Setting up Amnesia Cero development environment..."
	python -m pip install --upgrade pip
	pip install -e ".[dev]"
	cp .env.example .env
	@echo "Setup complete! Edit .env file with your configuration."

# Installation
install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"

# Testing
test:
	pytest

test-cov:
	pytest --cov=src/amnesia_cero --cov-report=term-missing --cov-report=html

# Code quality
lint:
	flake8 src/ tests/

format:
	black src/ tests/
	isort src/ tests/

type-check:
	mypy src/

# Cleanup
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf htmlcov/
	find . -type d -name __pycache__ -delete
	find . -type f -name "*.pyc" -delete

# Run application
run:
	python -m amnesia_cero

# Development server with auto-reload
dev:
	python -m amnesia_cero --log-level DEBUG

# Check all (for CI/CD)
check-all: lint type-check test

# Install pre-commit hooks
pre-commit:
	pre-commit install

# ===========================================
# DEPLOYMENT COMMANDS
# ===========================================

# Full system deployment
deploy:
	@echo "🚀 Starting Amnesia Cero deployment..."
	python scripts/deploy.py

# Verify installation
verify:
	@echo "🔍 Verifying installation..."
	python scripts/deploy.py --verify

# Initialize system
init:
	@echo "🧠 Initializing system..."
	python scripts/init_system.py

# Force reinitialize system
init-force:
	@echo "🔄 Force reinitializing system..."
	python scripts/init_system.py --force

# Start the system
start:
	@echo "▶️  Starting Amnesia Cero system..."
ifeq ($(OS),Windows_NT)
	scripts\start.bat
else
	./scripts/start.sh
endif

# Create distribution package
package:
	@echo "📦 Creating distribution package..."
	python -m build
	@echo "Package created in dist/"

# Full deployment with verification
deploy-full: clean deploy init verify
	@echo "✅ Full deployment completed!"

# Quick deployment (skip tests)
deploy-quick:
	@echo "⚡ Quick deployment..."
	python scripts/deploy.py --skip-tests

# Development deployment
deploy-dev: install-dev init
	@echo "🔧 Development deployment completed!"

# ===========================================
# MAINTENANCE COMMANDS
# ===========================================

# Backup system data
backup:
	@echo "💾 Creating system backup..."
	python scripts/backup.py

# Clean all generated files and data
clean-all: clean
	@echo "🧹 Cleaning all data..."
	rm -rf data/ logs/ backups/
	rm -rf frontend/node_modules/
	rm -rf frontend/dist/

# Reset system (WARNING: Deletes all data)
reset:
	@echo "⚠️  WARNING: This will delete all data!"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ]
	python scripts/reset_system.py --confirm

# Update system
update:
	@echo "🔄 Updating system..."
	git pull origin main
	pip install -e . --upgrade
	python scripts/migrate.py

# ===========================================
# TESTING COMMANDS
# ===========================================

# Run deployment tests
test-deploy:
	@echo "🧪 Running deployment tests..."
	pytest tests/test_deployment.py -v

# Run integration tests
test-integration:
	@echo "🔗 Running integration tests..."
	pytest tests/test_integration_e2e.py -v

# Run performance tests
test-performance:
	@echo "⚡ Running performance tests..."
	python tests/run_performance_tests.py

# Run all tests including deployment
test-all: test test-deploy test-integration
	@echo "✅ All tests completed!"

# ===========================================
# DOCUMENTATION COMMANDS
# ===========================================

# Generate documentation
docs:
	@echo "📚 Generating documentation..."
	@echo "Documentation available in docs/"

# Serve documentation locally
docs-serve:
	@echo "🌐 Serving documentation..."
	python -m http.server 8080 --directory docs

# ===========================================
# UTILITY COMMANDS
# ===========================================

# Show system status
status:
	@echo "📊 System Status:"
	@python -c "
import os
from pathlib import Path
print(f'📁 Data directory: {\"✅\" if Path(\"data\").exists() else \"❌\"} data/')
print(f'📝 Logs directory: {\"✅\" if Path(\"logs\").exists() else \"❌\"} logs/')
print(f'⚙️  Config directory: {\"✅\" if Path(\"config\").exists() else \"❌\"} config/')
print(f'🔧 .env file: {\"✅\" if Path(\".env\").exists() else \"❌\"} .env')
"

# Show disk usage
disk-usage:
	@echo "💽 Disk Usage:"
	@du -sh data/ logs/ backups/ 2>/dev/null || echo "No data directories found"

# Health check
health:
	@echo "🏥 Health Check:"
	@python -c "
try:
    import amnesia_cero
    print('✅ Package importable')
except ImportError:
    print('❌ Package import failed')

try:
    from amnesia_cero.memory.vector_memory import VectorMemory
    VectorMemory()
    print('✅ Vector memory working')
except Exception as e:
    print(f'❌ Vector memory failed: {e}')
"
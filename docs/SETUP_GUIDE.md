# Guía de Configuración - Amnesia Cero

## Configuración Inicial Paso a Paso

### 1. Preparación del Entorno

#### Verificar Requisitos del Sistema
```bash
# Verificar versión de Python
python --version  # Debe ser 3.10+

# Verificar pip
pip --version

# Verificar Node.js (opcional)
node --version  # Debe ser 18+
npm --version
```

#### Clonar y Configurar Proyecto
```bash
# Clonar repositorio
git clone <repository-url>
cd amnesia-cero

# Crear entorno virtual (recomendado)
python -m venv venv

# Activar entorno virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 2. Instalación Automática
```bash
# Ejecutar script de despliegue
python scripts/deploy.py

# Verificar instalación
python scripts/deploy.py --verify
```

### 3. Configuración Manual (Si es Necesaria)

#### Instalar Dependencias Python
```bash
pip install -e .
pip install -e ".[dev]"
```

#### Configurar Frontend Electron
```bash
cd frontend
npm install
npm run install:setup
cd ..
```

#### Inicializar Sistema
```bash
python scripts/init_system.py
```

## Configuración de Variables de Entorno

### Archivo .env Principal
Copia `.env.example` a `.env` y configura:

```env
# ===========================================
# CONFIGURACIÓN DE APIs
# ===========================================

# Google Gemini API (para funciones avanzadas)
GOOGLE_API_KEY=tu_clave_de_gemini_aqui

# Ollama (LLM Local)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2:7b

# ===========================================
# CONFIGURACIÓN DEL SISTEMA
# ===========================================

# Nivel de logging
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR

# Configuración de memoria
MAX_CONTEXT_TOKENS=4000
VECTOR_SEARCH_LIMIT=10
CACHE_SIZE=1000

# Configuración de rendimiento
BATCH_SIZE=32
EMBEDDING_MODEL=all-MiniLM-L6-v2
LLM_TIMEOUT=30

# ===========================================
# CONFIGURACIÓN DEL SERVIDOR
# ===========================================

# API Backend
API_HOST=localhost
API_PORT=8000

# Frontend
FRONTEND_PORT=3000
ENABLE_CORS=true
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# ===========================================
# CONFIGURACIÓN DE ALMACENAMIENTO
# ===========================================

# Directorios de datos
CHROMA_PERSIST_DIRECTORY=data/chroma
STRUCTURED_MEMORY_PATH=data
RAW_MEMORY_PATH=logs
BACKUP_PATH=backups

# Configuración de base de datos
CHROMA_COLLECTION_CONVERSATIONS=conversations
CHROMA_COLLECTION_PROFILES=user_profiles

# ===========================================
# CONFIGURACIÓN DE SEGURIDAD
# ===========================================

# Encriptación (opcional)
ENCRYPT_STORAGE=false
ENCRYPTION_KEY=

# Configuración de sesiones
SESSION_TIMEOUT=3600  # 1 hora en segundos
MAX_SESSIONS=10

# ===========================================
# CONFIGURACIÓN DE DESARROLLO
# ===========================================

# Modo de desarrollo
DEBUG_MODE=false
TEST_MODE=false

# Configuración de pruebas
TEST_DATABASE_PATH=test_data
MOCK_EXTERNAL_APIS=false
```

## Configuración de LLM Local (Ollama)

### 1. Instalar Ollama

#### Linux/Mac
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

#### Windows
1. Descargar desde https://ollama.ai/download
2. Ejecutar el instalador
3. Reiniciar terminal

### 2. Configurar Modelos

#### Modelos Recomendados por Uso
```bash
# Para uso general (ligero, rápido)
ollama pull llama2:7b

# Para tareas complejas (más potente)
ollama pull llama2:13b

# Para código (especializado)
ollama pull codellama:7b

# Para español (si está disponible)
ollama pull llama2:7b-spanish
```

#### Configurar Modelo por Defecto
```env
# En .env
OLLAMA_MODEL=llama2:7b  # Cambiar según tu preferencia
```

### 3. Verificar Configuración
```bash
# Verificar que Ollama esté ejecutándose
ollama serve

# En otra terminal, probar
curl http://localhost:11434/api/tags

# Probar generación
ollama run llama2:7b "Hola, ¿cómo estás?"
```

## Configuración de Google Gemini (Opcional)

### 1. Obtener API Key
1. Ir a https://makersuite.google.com/app/apikey
2. Crear nueva API key
3. Copiar la clave

### 2. Configurar en .env
```env
GOOGLE_API_KEY=tu_clave_aqui
```

### 3. Probar Configuración
```bash
python -c "
import os
from google.generativeai import configure, GenerativeModel
configure(api_key=os.getenv('GOOGLE_API_KEY'))
model = GenerativeModel('gemini-pro')
print('✓ Gemini configurado correctamente')
"
```

## Configuración de Rendimiento

### Archivo config/performance_config.json
```json
{
  "memory": {
    "max_context_tokens": 4000,
    "vector_search_limit": 10,
    "cache_size": 1000,
    "compression_threshold": 10000
  },
  "processing": {
    "batch_size": 32,
    "max_concurrent_requests": 5,
    "timeout_seconds": 30,
    "retry_attempts": 3
  },
  "models": {
    "embedding_model": "all-MiniLM-L6-v2",
    "default_llm": "ollama",
    "fallback_llm": "gemini",
    "model_switching_threshold": 0.8
  },
  "optimization": {
    "enable_caching": true,
    "cache_ttl": 3600,
    "auto_cleanup": true,
    "cleanup_interval": 86400
  }
}
```

### Configuración por Tipo de Hardware

#### Hardware Básico (4GB RAM)
```json
{
  "max_context_tokens": 2000,
  "vector_search_limit": 5,
  "cache_size": 500,
  "batch_size": 16
}
```

#### Hardware Medio (8GB RAM)
```json
{
  "max_context_tokens": 4000,
  "vector_search_limit": 10,
  "cache_size": 1000,
  "batch_size": 32
}
```

#### Hardware Potente (16GB+ RAM)
```json
{
  "max_context_tokens": 8000,
  "vector_search_limit": 20,
  "cache_size": 2000,
  "batch_size": 64
}
```

## Configuración de Alertas y Monitoreo

### Archivo config/alert_rules.json
```json
{
  "system": {
    "error_threshold": 5,
    "warning_threshold": 10,
    "memory_usage_threshold": 0.8,
    "disk_usage_threshold": 0.9,
    "response_time_threshold": 30.0
  },
  "notifications": {
    "enabled": true,
    "email_notifications": false,
    "log_notifications": true,
    "console_notifications": true
  },
  "monitoring": {
    "check_interval": 60,
    "log_retention_days": 30,
    "metrics_retention_days": 7,
    "auto_recovery": true
  }
}
```

## Configuración de Seguridad

### 1. Configuración Básica de Seguridad
```env
# Habilitar CORS solo para orígenes específicos
ENABLE_CORS=true
ALLOWED_ORIGINS=http://localhost:3000

# Configurar timeouts de sesión
SESSION_TIMEOUT=3600

# Limitar sesiones concurrentes
MAX_SESSIONS=10
```

### 2. Encriptación de Datos (Opcional)
```env
# Habilitar encriptación
ENCRYPT_STORAGE=true

# Generar clave de encriptación
python -c "
import secrets
print('ENCRYPTION_KEY=' + secrets.token_urlsafe(32))
"
```

### 3. Configuración de Permisos
```bash
# Linux/Mac: Configurar permisos restrictivos
chmod 700 data/ logs/ backups/
chmod 600 .env config/*.json
```

## Configuración de Desarrollo

### 1. Herramientas de Desarrollo
```bash
# Instalar herramientas de desarrollo
pip install -e ".[dev]"

# Configurar pre-commit hooks
pre-commit install
```

### 2. Configuración de Testing
```env
# Variables para testing
TEST_MODE=true
TEST_DATABASE_PATH=test_data
MOCK_EXTERNAL_APIS=true
```

### 3. Configuración de Debugging
```env
# Habilitar modo debug
DEBUG_MODE=true
LOG_LEVEL=DEBUG

# Configurar logging detallado
DETAILED_LOGGING=true
LOG_SQL_QUERIES=true
```

## Configuración de Producción

### 1. Variables de Producción
```env
# Deshabilitar modo debug
DEBUG_MODE=false
LOG_LEVEL=INFO

# Configuración de rendimiento
MAX_CONTEXT_TOKENS=4000
CACHE_SIZE=2000

# Configuración de seguridad
ENCRYPT_STORAGE=true
SESSION_TIMEOUT=1800
```

### 2. Configuración de Respaldos
```bash
# Configurar respaldos automáticos
crontab -e

# Agregar línea para respaldo diario a las 2 AM
0 2 * * * /path/to/amnesia-cero/scripts/backup.py
```

### 3. Configuración de Logs
```json
{
  "logging": {
    "level": "INFO",
    "rotation": "daily",
    "retention": 30,
    "max_size": "100MB",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  }
}
```

## Verificación de Configuración

### 1. Script de Verificación Completa
```bash
python scripts/verify_config.py
```

### 2. Verificación Manual por Componentes

#### Verificar Python y Dependencias
```bash
python -c "
import amnesia_cero
print('✓ Paquete principal')

import chromadb
print('✓ ChromaDB')

import langchain
print('✓ LangChain')

import fastapi
print('✓ FastAPI')
"
```

#### Verificar Configuración de Memoria
```bash
python -c "
from amnesia_cero.memory.vector_memory import VectorMemory
vm = VectorMemory()
print('✓ Memoria vectorial')

from amnesia_cero.memory.structured_memory import StructuredMemory
sm = StructuredMemory()
print('✓ Memoria estructurada')
"
```

#### Verificar LLM
```bash
python -c "
from amnesia_cero.llm.llm_manager import LLMManager
llm = LLMManager()
print('✓ LLM Manager')
"
```

### 3. Prueba de Funcionalidad Completa
```bash
# Ejecutar suite de pruebas
pytest tests/ -v

# Prueba de integración end-to-end
python tests/test_integration_e2e.py
```

## Solución de Problemas de Configuración

### Problemas Comunes y Soluciones

#### Error: "ChromaDB not found"
```bash
# Reinstalar ChromaDB
pip uninstall chromadb
pip install chromadb>=0.4.18
```

#### Error: "Ollama connection refused"
```bash
# Verificar que Ollama esté ejecutándose
ollama serve

# Verificar puerto en .env
echo $OLLAMA_BASE_URL
```

#### Error: "Permission denied" en data/
```bash
# Corregir permisos
sudo chown -R $USER:$USER data/ logs/ backups/
chmod -R 755 data/ logs/ backups/
```

#### Error: "Module not found" después de instalación
```bash
# Reinstalar en modo desarrollo
pip uninstall amnesia-cero
pip install -e .
```

### Logs de Diagnóstico
```bash
# Ver logs de configuración
tail -f logs/config.log

# Ver logs de inicialización
tail -f logs/init.log

# Ver logs de errores
grep ERROR logs/amnesia_cero.log
```

## Configuración Avanzada

### 1. Configuración de Múltiples Modelos
```json
{
  "models": {
    "primary": {
      "type": "ollama",
      "model": "llama2:7b",
      "max_tokens": 2000
    },
    "fallback": {
      "type": "gemini",
      "model": "gemini-pro",
      "max_tokens": 4000
    },
    "specialized": {
      "code": "codellama:7b",
      "summary": "gemini-pro",
      "translation": "llama2:13b"
    }
  }
}
```

### 2. Configuración de Clustering (Futuro)
```json
{
  "cluster": {
    "enabled": false,
    "nodes": [
      "http://localhost:8000",
      "http://localhost:8001"
    ],
    "load_balancing": "round_robin"
  }
}
```

¡Tu sistema Amnesia Cero está listo para usar! 🚀
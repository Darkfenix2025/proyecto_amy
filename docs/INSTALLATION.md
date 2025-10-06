# Guía de Instalación - Amnesia Cero

## Requisitos del Sistema

### Requisitos Mínimos
- **Python**: 3.10 o superior
- **RAM**: 4GB mínimo, 8GB recomendado
- **Almacenamiento**: 2GB de espacio libre
- **Sistema Operativo**: Windows 10+, macOS 10.15+, o Linux (Ubuntu 20.04+)

### Requisitos Opcionales
- **Node.js**: 18+ (para la interfaz Electron)
- **GPU**: Compatible con CUDA (para aceleración de LLM local)
- **Ollama**: Para modelos LLM locales

## Instalación Automática (Recomendada)

### 1. Clonar el Repositorio
```bash
git clone <repository-url>
cd amnesia-cero
```

### 2. Ejecutar Script de Instalación
```bash
# Instalación completa
python scripts/deploy.py

# Solo verificar instalación existente
python scripts/deploy.py --verify
```

El script automáticamente:
- ✅ Verifica prerequisitos
- ✅ Instala dependencias de Python
- ✅ Configura el frontend Electron
- ✅ Crea directorios necesarios
- ✅ Configura archivos de configuración
- ✅ Ejecuta pruebas del sistema
- ✅ Crea scripts de inicio

## Instalación Manual

### 1. Configurar Entorno Python
```bash
# Crear entorno virtual (opcional pero recomendado)
python -m venv venv

# Activar entorno virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar el paquete
pip install -e .

# Instalar dependencias de desarrollo
pip install -e ".[dev]"
```

### 2. Configurar Frontend (Opcional)
```bash
cd frontend
npm install
npm run install:setup
cd ..
```

### 3. Configurar Directorios y Archivos
```bash
# Crear directorios necesarios
mkdir -p data/chroma data/fallback logs backups config

# Copiar configuración de ejemplo
cp .env.example .env
```

### 4. Inicializar Sistema
```bash
python scripts/init_system.py
```

## Configuración

### 1. Variables de Entorno (.env)
```env
# API Keys
GOOGLE_API_KEY=tu_clave_de_gemini_aqui
OLLAMA_BASE_URL=http://localhost:11434

# Configuración del Sistema
LOG_LEVEL=INFO
MAX_CONTEXT_TOKENS=4000
VECTOR_SEARCH_LIMIT=10

# Configuración del Servidor
API_HOST=localhost
API_PORT=8000
FRONTEND_PORT=3000

# Configuración de Memoria
CHROMA_PERSIST_DIRECTORY=data/chroma
STRUCTURED_MEMORY_PATH=data
RAW_MEMORY_PATH=logs

# Configuración de Seguridad
ENABLE_CORS=true
ALLOWED_ORIGINS=http://localhost:3000
```

### 2. Configuración de Rendimiento (config/performance_config.json)
```json
{
  "max_context_tokens": 4000,
  "vector_search_limit": 10,
  "cache_size": 1000,
  "batch_size": 32,
  "embedding_model": "all-MiniLM-L6-v2",
  "llm_timeout": 30,
  "max_memory_usage": 0.8
}
```

### 3. Reglas de Alerta (config/alert_rules.json)
```json
{
  "error_threshold": 5,
  "response_time_threshold": 30.0,
  "memory_usage_threshold": 0.8,
  "disk_usage_threshold": 0.9,
  "notification_enabled": true
}
```

## Configuración de LLM Local (Ollama)

### 1. Instalar Ollama
```bash
# Linux/Mac
curl -fsSL https://ollama.ai/install.sh | sh

# Windows: Descargar desde https://ollama.ai/download
```

### 2. Descargar Modelo Recomendado
```bash
# Modelo ligero (recomendado para inicio)
ollama pull llama2:7b

# Modelo más potente (requiere más RAM)
ollama pull llama2:13b

# Modelo en español (si está disponible)
ollama pull llama2:7b-spanish
```

### 3. Verificar Instalación
```bash
ollama list
curl http://localhost:11434/api/tags
```

## Verificación de Instalación

### 1. Verificación Automática
```bash
python scripts/deploy.py --verify
```

### 2. Verificación Manual
```bash
# Probar importación de módulos
python -c "import amnesia_cero; print('✓ Paquete importado correctamente')"

# Ejecutar pruebas
pytest tests/ -v

# Verificar frontend (si está instalado)
cd frontend && npm test
```

### 3. Prueba de Funcionalidad Básica
```bash
# Inicializar sistema
python scripts/init_system.py

# Ejecutar servidor de prueba
python -m amnesia_cero --test-mode
```

## Solución de Problemas Comunes

### Error: "ModuleNotFoundError: No module named 'amnesia_cero'"
```bash
# Reinstalar en modo desarrollo
pip install -e .
```

### Error: "ChromaDB connection failed"
```bash
# Verificar permisos de directorio
chmod -R 755 data/chroma

# Recrear base de datos
rm -rf data/chroma
python scripts/init_system.py --force
```

### Error: "Ollama not responding"
```bash
# Verificar que Ollama esté ejecutándose
ollama serve

# En otra terminal, probar conexión
curl http://localhost:11434/api/tags
```

### Error: "Frontend not starting"
```bash
# Reinstalar dependencias de Node.js
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Error: "Permission denied" en Linux/Mac
```bash
# Dar permisos de ejecución a scripts
chmod +x scripts/*.sh
chmod +x scripts/*.py
```

## Estructura de Directorios Post-Instalación

```
amnesia-cero/
├── src/amnesia_cero/          # Código fuente principal
├── frontend/                  # Aplicación Electron
├── data/                      # Datos persistentes
│   ├── chroma/               # Base de datos vectorial
│   └── fallback/             # Datos de respaldo
├── logs/                      # Logs del sistema
├── backups/                   # Respaldos automáticos
├── config/                    # Archivos de configuración
├── scripts/                   # Scripts de despliegue
├── docs/                      # Documentación
└── tests/                     # Pruebas del sistema
```

## Próximos Pasos

1. **Configurar API Keys**: Edita `.env` con tus claves de API
2. **Instalar Ollama**: Para LLM local (opcional pero recomendado)
3. **Iniciar Sistema**: Usa `scripts/start.sh` o `scripts/start.bat`
4. **Leer Documentación**: Revisa `docs/USER_GUIDE.md`

## Soporte

- **Logs**: Revisa `logs/amnesia_cero.log` para errores
- **Configuración**: Ajusta archivos en `config/`
- **Pruebas**: Ejecuta `pytest tests/` para diagnosticar problemas
- **Reinicialización**: Usa `python scripts/init_system.py --force`
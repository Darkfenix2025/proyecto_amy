# Amnesia Cero 🧠

**Sistema conversacional con memoria persistente y arquitectura jerárquica**

Un asistente de IA que nunca olvida - Mantiene contexto ilimitado a través de múltiples sesiones usando una arquitectura de memoria de tres niveles.

## 🚀 Inicio Rápido

### Instalación Automática (Recomendada)

```bash
# 1. Clonar repositorio
git clone <repository-url>
cd amnesia-cero

# 2. Desplegar sistema completo
make deploy

# 3. Inicializar sistema
make init

# 4. Iniciar aplicación
make start
```

### Verificar Instalación

```bash
make verify
```

## ✨ Características Principales

- 🧠 **Memoria Jerárquica**: Tres niveles de memoria para contexto ilimitado
- 🤖 **LLM Híbrido**: Ollama local + Google Gemini como respaldo
- 👤 **Perfil Automático**: Aprende tus preferencias sin configuración
- 🖥️ **Interfaz Intuitiva**: Aplicación de escritorio con Electron
- 🔒 **Privacidad Total**: Datos almacenados localmente
- ⚡ **Alto Rendimiento**: Optimizado para respuestas rápidas

## 📋 Requisitos del Sistema

- **Python**: 3.10 o superior
- **RAM**: 4GB mínimo, 8GB recomendado
- **Almacenamiento**: 2GB de espacio libre
- **Node.js**: 18+ (opcional, para interfaz Electron)
- **Ollama**: Para LLM local (recomendado)

## Arquitectura

```
Electron Frontend → FastAPI Server → LangChain Orchestrator → LangGraph StatefulGraph
                                                           ├── Ollama Local LLM
                                                           ├── Google Gemini API
                                                           └── Memory Manager
                                                               ├── ChromaDB (Vector)
                                                               ├── JSON Files (Structured)
                                                               └── Raw Logs (Backup)
```

## Instalación

### Requisitos

- Python 3.10+
- Node.js 18+ (para frontend Electron)
- Ollama instalado localmente

### Setup del Backend

1. Clonar el repositorio:
```bash
git clone <repository-url>
cd amnesia-cero
```

2. Crear entorno virtual:
```bash
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. Instalar dependencias:
```bash
pip install -e .
```

4. Configurar variables de entorno:
```bash
cp .env.example .env
# Editar .env con tus configuraciones
```

5. Instalar y configurar Ollama:
```bash
# Instalar Ollama desde https://ollama.ai
ollama pull gemma2:27b-instruct-q4_0  # Modelo principal
ollama pull gemma2:9b-instruct-q4_0   # Modelo pequeño/rápido
ollama pull google/embeddinggemma-300m-qat-q4_0-unquantized  # Para embeddings
```

### Configuración

Edita el archivo `.env` con tus configuraciones:

- `GEMINI_API_KEY`: Tu API key de Google Gemini (opcional, para fallback)
- `OLLAMA_MODEL`: Modelo local principal (ej: gemma2:27b-instruct-q4_0)
- `OLLAMA_EMBEDDING_MODEL`: Modelo para embeddings (google/embeddinggemma-300m-qat-q4_0-unquantized)
- `DATA_DIR`: Directorio para almacenar datos persistentes

## Uso

### Ejecutar el Backend

```bash
python -m amnesia_cero.api.server
```

El servidor estará disponible en `http://localhost:8000`

### API Endpoints

- `POST /chat/message` - Enviar mensaje y recibir respuesta
- `GET /chat/history` - Obtener historial de sesión
- `POST /chat/session/new` - Iniciar nueva sesión
- `GET /user/profile` - Obtener perfil de usuario
- `POST /system/health` - Health check del sistema

## Desarrollo

### Ejecutar Tests

```bash
pytest
```

### Formatear Código

```bash
black src/ tests/
isort src/ tests/
```

### Type Checking

```bash
mypy src/
```

## Fases de Desarrollo

- **Fase 1 (MVP)**: Pipeline básico con memoria de logs ✅
- **Fase 2**: Personalización completa con perfil automático
- **Fase 3**: Memoria vectorial completa con ChromaDB
- **Fase 4**: API para integración con sistemas futuros

## Contribuir

1. Fork el proyecto
2. Crear branch para feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push al branch (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## Licencia

MIT License - ver archivo LICENSE para detalles.
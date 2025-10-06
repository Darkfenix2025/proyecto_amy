# Design Document

## Overview

El Proyecto "Amnesia Cero" implementa un sistema conversacional con memoria persistente utilizando una arquitectura de microservicios con Python como backend principal. El sistema utiliza una arquitectura de memoria jerárquica de tres niveles tanto para conversaciones como para el perfil de usuario, garantizando escalabilidad sin saturación de contexto.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    UI[Electron Frontend] --> API[FastAPI Server]
    API --> ORCH[LangChain Orchestrator]
    ORCH --> LG[LangGraph StatefulGraph]
    LG --> LLM1[Ollama Local LLM]
    LG --> LLM2[Google Gemini API]
    LG --> MEM[Memory Manager]
    MEM --> CHROMA[ChromaDB Vector Store]
    MEM --> JSON[JSON Files]
    MEM --> LOGS[Raw Logs]
    
    subgraph "Memory Hierarchy"
        CHROMA
        JSON
        LOGS
    end
```

### Technology Stack

- **Backend Core**: Python 3.10+, FastAPI, LangChain
- **State Management**: LangGraph StatefulGraph para manejo de flujos conversacionales complejos
- **Vector Database**: ChromaDB para embeddings y búsqueda semántica
- **LLM Integration**: Ollama (modelo local) + Google Gemini SDK (fallback/resúmenes)
- **Frontend**: Electron (JavaScript/HTML/CSS)
- **Persistence**: Archivos JSON locales + logs de texto + ChromaDB

### LangGraph StatefulGraph Integration

LangGraph StatefulGraph será utilizado para:
- Gestionar el flujo de estados de la conversación
- Coordinar la inyección de contexto de múltiples fuentes de memoria
- Manejar decisiones de routing entre LLM local y Gemini API
- Mantener estado de sesión entre interacciones

## Components and Interfaces

### 1. FastAPI Server (`api_server.py`)

```python
# Endpoints principales
POST /chat/message          # Enviar mensaje y recibir respuesta
GET /chat/history          # Obtener historial de sesión
POST /chat/session/new     # Iniciar nueva sesión
GET /user/profile          # Obtener perfil de usuario
POST /system/health        # Health check del sistema
```

### 2. LangChain Orchestrator (`orchestrator.py`)

Componente central que coordina:
- Memory retrieval de los tres niveles
- Context injection protocol
- LLM selection (local vs API)
- Response generation y post-processing

### 3. LangGraph StatefulGraph (`conversation_graph.py`)

```python
# Estados del grafo conversacional
states = {
    "context_retrieval": retrieve_context_node,
    "llm_selection": select_llm_node, 
    "response_generation": generate_response_node,
    "memory_update": update_memory_node,
    "profile_update": update_profile_node
}

# Flujo condicional basado en tipo de consulta
conditional_edges = {
    "context_retrieval": {
        "simple_query": "llm_selection",
        "complex_query": "enhanced_context_retrieval"
    },
    "llm_selection": {
        "use_local": "local_llm_node",
        "use_api": "gemini_api_node"
    }
}
```

### 4. Memory Manager (`memory_manager.py`)

#### Nivel 1: Vector Memory
```python
class VectorMemory:
    def __init__(self):
        self.chroma_client = chromadb.Client()
        self.conversation_collection = self.chroma_client.create_collection("conversations")
        self.profile_collection = self.chroma_client.create_collection("user_profile")
    
    def store_conversation_embedding(self, text, metadata)
    def retrieve_relevant_conversations(self, query, top_k=5)
    def store_profile_embedding(self, profile_data, metadata)
    def retrieve_relevant_profile_info(self, query, top_k=3)
```

#### Nivel 2: Structured Memory
```python
class StructuredMemory:
    def __init__(self):
        self.session_summaries_path = "data/session_summaries.json"
        self.user_profile_path = "data/user_profile.json"
    
    def update_session_summary(self, session_data)
    def get_last_session_summary(self)
    def update_user_profile(self, profile_updates)
    def get_user_profile_summary(self)
    def compress_old_data_to_vectors(self)  # Cuando JSON crece mucho
```

#### Nivel 3: Raw Memory
```python
class RawMemory:
    def store_conversation_log(self, conversation, timestamp)
    def retrieve_conversation_log(self, session_id)
    def get_all_logs_for_reconstruction(self)
```

### 5. LLM Integration (`llm_manager.py`)

```python
class LLMManager:
    def __init__(self):
        self.ollama_client = OllamaClient()
        self.gemini_client = GoogleGenerativeAI()
    
    def select_llm(self, query_complexity, context_size):
        # Lógica para decidir entre local y API
        if query_complexity == "simple" and context_size < threshold:
            return "ollama"
        elif query_complexity == "summary" or context_size > threshold:
            return "gemini"
    
    def generate_response(self, prompt, llm_type="ollama")
```

### 6. Context Injection Protocol (`context_injector.py`)

```python
class ContextInjector:
    def __init__(self, memory_manager, max_context_tokens=4000):
        self.memory_manager = memory_manager
        self.max_context_tokens = max_context_tokens
    
    def build_augmented_prompt(self, user_message):
        # 1. Recuperar memoria vectorial relevante
        relevant_conversations = self.memory_manager.vector.retrieve_relevant_conversations(user_message)
        relevant_profile = self.memory_manager.vector.retrieve_relevant_profile_info(user_message)
        
        # 2. Obtener resúmenes estructurados
        last_session = self.memory_manager.structured.get_last_session_summary()
        user_profile = self.memory_manager.structured.get_user_profile_summary()
        
        # 3. Construir prompt priorizado por relevancia y tokens disponibles
        return self.construct_prioritized_prompt(user_message, relevant_conversations, 
                                               relevant_profile, last_session, user_profile)
```

## Data Models

### Conversation Model
```python
@dataclass
class Conversation:
    id: str
    timestamp: datetime
    user_message: str
    assistant_response: str
    context_used: List[str]
    llm_used: str
    session_id: str
    
class ConversationEmbedding:
    text: str
    embedding: List[float]
    metadata: Dict[str, Any]
    timestamp: datetime
```

### User Profile Model
```python
@dataclass
class UserProfile:
    name: Optional[str]
    preferences: Dict[str, Any]
    conversation_patterns: List[str]
    topics_of_interest: List[str]
    communication_style: str
    last_updated: datetime
    
class ProfileEmbedding:
    profile_aspect: str  # "preference", "pattern", "interest"
    embedding: List[float]
    metadata: Dict[str, Any]
    relevance_score: float
```

### Session Model
```python
@dataclass
class Session:
    id: str
    start_time: datetime
    end_time: Optional[datetime]
    conversation_count: int
    summary: str
    key_topics: List[str]
    profile_updates: List[str]
```

## Error Handling

### LLM Fallback Strategy
1. **Primary**: Ollama local model
2. **Fallback 1**: Retry Ollama con prompt simplificado
3. **Fallback 2**: Google Gemini API
4. **Fallback 3**: Respuesta predeterminada con logging del error

### Memory Recovery
1. **Vector DB corruption**: Reconstruir desde JSON summaries
2. **JSON corruption**: Reconstruir desde raw logs
3. **Complete data loss**: Graceful degradation con nuevo perfil

### Network and API Errors
```python
class ErrorHandler:
    def handle_ollama_error(self, error):
        # Retry logic, fallback to Gemini
        
    def handle_gemini_error(self, error):
        # Fallback to cached responses or default
        
    def handle_memory_error(self, error):
        # Recovery from backup levels
```

## Testing Strategy

### Unit Tests
- Memory Manager components (cada nivel por separado)
- Context Injection Protocol
- LLM Manager selection logic
- Data model validation

### Integration Tests
- End-to-end conversation flow
- Memory hierarchy coordination
- LangGraph state transitions
- API endpoint functionality

### Performance Tests
- Vector search response times
- Context injection under load
- Memory compression efficiency
- LLM response times (local vs API)

### Memory Tests
```python
def test_memory_hierarchy_consistency():
    # Verificar que los tres niveles mantienen coherencia
    
def test_context_window_management():
    # Verificar que nunca se excede el límite de tokens
    
def test_profile_scaling():
    # Verificar que el perfil escala correctamente con el tiempo
```

## Performance Considerations

### Vector Search Optimization
- Índices optimizados en ChromaDB
- Batch processing para embeddings
- Caching de búsquedas frecuentes

### Context Window Management
- Token counting preciso antes de enviar a LLM
- Priorización inteligente de contexto por relevancia
- Compresión automática de información antigua

### Local LLM Optimization
- Model quantization para reducir memoria
- GPU acceleration cuando esté disponible
- Batch processing para múltiples consultas

## Security Considerations

### Data Privacy
- Encriptación de archivos JSON sensibles
- Hashing de identificadores de usuario
- Opción de borrado completo de datos

### API Security
- Rate limiting en endpoints
- Input validation y sanitization
- Secure storage de API keys (Gemini)

### Local Storage Security
- Permisos restrictivos en archivos de datos
- Backup encryption
- Secure deletion de logs antiguos
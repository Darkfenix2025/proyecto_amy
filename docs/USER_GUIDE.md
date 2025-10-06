# Guía de Usuario - Amnesia Cero

## Introducción

Amnesia Cero es un sistema de IA conversacional que nunca olvida. Utiliza una arquitectura de memoria jerárquica para mantener contexto ilimitado a través de múltiples sesiones, aprendiendo continuamente sobre ti y tus preferencias.

## Características Principales

### 🧠 Memoria Jerárquica de Tres Niveles
- **Nivel 1 (Vectorial)**: Búsqueda semántica rápida de conversaciones relevantes
- **Nivel 2 (Estructurada)**: Resúmenes de sesiones y perfil de usuario en JSON
- **Nivel 3 (Bruta)**: Logs completos de todas las conversaciones

### 🤖 LLM Híbrido
- **Local**: Ollama para privacidad y velocidad
- **API**: Google Gemini como respaldo para tareas complejas
- **Selección Inteligente**: Elige automáticamente el mejor modelo

### 👤 Perfil de Usuario Automático
- Aprende tus preferencias sin configuración manual
- Adapta el estilo de respuesta a tu comunicación
- Recuerda temas de interés y patrones de conversación

## Inicio Rápido

### 1. Iniciar el Sistema

**Windows:**
```cmd
scripts\start.bat
```

**Linux/Mac:**
```bash
scripts/start.sh
```

### 2. Acceder a la Interfaz
- El sistema abrirá automáticamente la aplicación Electron
- También puedes acceder vía web en http://localhost:8000

### 3. Primera Conversación
1. Escribe tu primer mensaje en el chat
2. El sistema se presentará y comenzará a aprender sobre ti
3. Cada interacción mejora la personalización

## Uso de la Interfaz

### Chat Principal
- **Área de Mensajes**: Historial completo de la conversación
- **Campo de Entrada**: Escribe tus mensajes aquí
- **Botón Enviar**: O presiona Enter para enviar
- **Indicador de Estado**: Muestra si el sistema está procesando

### Funciones Avanzadas

#### Comandos Especiales
```
/nueva-sesion    # Inicia una nueva sesión de chat
/perfil          # Muestra tu perfil actual
/historial       # Busca en conversaciones pasadas
/configuracion   # Abre configuración del sistema
/ayuda           # Muestra esta ayuda
```

#### Búsqueda en Historial
```
/buscar [término]    # Busca conversaciones que contengan el término
/buscar --fecha 2024-01-01    # Busca por fecha específica
/buscar --tema tecnología     # Busca por tema
```

## Gestión de Memoria

### Cómo Funciona la Memoria

1. **Durante la Conversación**:
   - Cada mensaje se almacena inmediatamente
   - El contexto relevante se inyecta automáticamente
   - El perfil se actualiza en tiempo real

2. **Entre Sesiones**:
   - Las conversaciones se procesan en segundo plano
   - Se crean embeddings para búsqueda semántica
   - Los resúmenes se actualizan automáticamente

3. **Gestión de Espacio**:
   - Los datos antiguos se comprimen automáticamente
   - Los archivos JSON se optimizan periódicamente
   - Los logs se rotan para evitar crecimiento excesivo

### Niveles de Memoria Explicados

#### Nivel 1: Memoria Vectorial (ChromaDB)
- **Qué almacena**: Embeddings de fragmentos de conversación
- **Cuándo se usa**: Para encontrar contexto relevante rápidamente
- **Ventajas**: Búsqueda semántica muy rápida
- **Ejemplo**: "Hablamos de Python" encuentra conversaciones sobre programación

#### Nivel 2: Memoria Estructurada (JSON)
- **Qué almacena**: Resúmenes de sesiones y perfil de usuario
- **Cuándo se usa**: Para contexto de sesión y personalización
- **Ventajas**: Acceso rápido a información estructurada
- **Ejemplo**: Preferencias de estilo de respuesta, temas favoritos

#### Nivel 3: Memoria Bruta (Logs)
- **Qué almacena**: Conversaciones completas sin procesar
- **Cuándo se usa**: Como último recurso para información específica
- **Ventajas**: Preserva todos los detalles originales
- **Ejemplo**: Recuperar una cita exacta de una conversación antigua

## Personalización

### Configuración Automática
El sistema aprende automáticamente:
- **Estilo de Comunicación**: Formal, casual, técnico, etc.
- **Temas de Interés**: Basado en tus preguntas frecuentes
- **Nivel Técnico**: Adapta explicaciones a tu conocimiento
- **Preferencias de Respuesta**: Longitud, detalle, ejemplos

### Configuración Manual

#### Archivo .env
```env
# Personalizar comportamiento
MAX_CONTEXT_TOKENS=4000      # Más contexto = respuestas más informadas
VECTOR_SEARCH_LIMIT=10       # Más resultados = mejor contexto
LOG_LEVEL=INFO               # DEBUG para más información
```

#### Configuración de Rendimiento
```json
{
  "response_style": "detailed",     // "brief", "detailed", "conversational"
  "technical_level": "intermediate", // "beginner", "intermediate", "expert"
  "language_preference": "es",       // "es", "en", "auto"
  "context_priority": "recent"       // "recent", "relevant", "balanced"
}
```

## Casos de Uso

### 1. Asistente Personal de Programación
```
Usuario: "Estoy aprendiendo Python, ¿por dónde empiezo?"
Sistema: [Recuerda que eres principiante, adapta la respuesta]

Usuario: "¿Cómo hago una función recursiva?" (semanas después)
Sistema: [Recuerda tu nivel actual, da ejemplos apropiados]
```

### 2. Investigación y Aprendizaje
```
Usuario: "Explícame machine learning"
Sistema: [Guarda el tema de interés]

Usuario: "¿Qué es deep learning?" (días después)
Sistema: [Conecta con conocimiento previo de ML]
```

### 3. Brainstorming y Creatividad
```
Usuario: "Tengo una idea para una app"
Sistema: [Inicia sesión de brainstorming]

Usuario: "¿Cómo implemento la autenticación?" (misma sesión)
Sistema: [Mantiene contexto del proyecto]
```

## Gestión de Sesiones

### Sesiones Automáticas
- Se crean automáticamente al iniciar una conversación
- Se cierran después de inactividad prolongada
- Se resumen automáticamente al finalizar

### Sesiones Manuales
```
/nueva-sesion "Proyecto Web"    # Sesión con nombre específico
/sesion-actual                  # Ver información de sesión actual
/cerrar-sesion                  # Cerrar sesión manualmente
```

### Continuidad Entre Sesiones
- El contexto relevante se mantiene automáticamente
- Las preferencias persisten entre reinicios
- El historial está siempre disponible

## Privacidad y Seguridad

### Datos Locales
- **Todas las conversaciones se almacenan localmente**
- **No se envían datos a servidores externos** (excepto APIs configuradas)
- **Control total sobre tus datos**

### Configuración de Privacidad
```env
# Usar solo LLM local (máxima privacidad)
OLLAMA_ONLY=true
DISABLE_EXTERNAL_APIS=true

# Encriptar datos sensibles
ENCRYPT_STORAGE=true
ENCRYPTION_KEY=tu_clave_segura
```

### Gestión de Datos
```bash
# Exportar datos
python scripts/export_data.py --format json

# Limpiar datos antiguos
python scripts/cleanup.py --older-than 30days

# Borrar todo (irreversible)
python scripts/reset_system.py --confirm
```

## Monitoreo y Mantenimiento

### Logs del Sistema
```bash
# Ver logs en tiempo real
tail -f logs/amnesia_cero.log

# Buscar errores
grep ERROR logs/amnesia_cero.log

# Logs por componente
ls logs/components/
```

### Métricas de Rendimiento
- **Tiempo de Respuesta**: Visible en la interfaz
- **Uso de Memoria**: Monitoreado automáticamente
- **Calidad de Contexto**: Métricas internas de relevancia

### Mantenimiento Automático
- **Compresión de Datos**: Semanal
- **Limpieza de Logs**: Mensual
- **Optimización de Índices**: Automática
- **Respaldos**: Diarios

## Solución de Problemas

### Problemas Comunes

#### "El sistema no recuerda conversaciones anteriores"
1. Verificar que ChromaDB esté funcionando
2. Revisar logs de memoria vectorial
3. Reinicializar sistema si es necesario

#### "Las respuestas son muy lentas"
1. Verificar configuración de Ollama
2. Reducir MAX_CONTEXT_TOKENS
3. Limpiar caché del sistema

#### "El perfil no se actualiza"
1. Verificar permisos de escritura en data/
2. Revisar logs de memoria estructurada
3. Forzar actualización de perfil

### Comandos de Diagnóstico
```bash
# Estado general del sistema
python scripts/health_check.py

# Verificar memoria
python scripts/memory_status.py

# Probar conectividad LLM
python scripts/test_llm.py

# Verificar integridad de datos
python scripts/verify_data.py
```

## Actualizaciones

### Actualización del Sistema
```bash
# Respaldar datos
python scripts/backup.py

# Actualizar código
git pull origin main
pip install -e . --upgrade

# Migrar datos si es necesario
python scripts/migrate.py

# Verificar funcionamiento
python scripts/deploy.py --verify
```

### Actualización de Modelos
```bash
# Actualizar modelo Ollama
ollama pull llama2:latest

# Actualizar embeddings
python scripts/update_embeddings.py
```

## Consejos y Mejores Prácticas

### Para Mejores Resultados
1. **Sé específico**: Preguntas claras obtienen mejores respuestas
2. **Usa contexto**: Refiere a conversaciones anteriores
3. **Proporciona feedback**: El sistema aprende de tus correcciones
4. **Mantén sesiones temáticas**: Agrupa conversaciones relacionadas

### Optimización de Rendimiento
1. **Reinicia periódicamente**: Para limpiar memoria
2. **Limpia datos antiguos**: Mantén el sistema ágil
3. **Ajusta configuración**: Según tu hardware
4. **Usa LLM local**: Para mejor privacidad y velocidad

### Gestión de Datos
1. **Respaldos regulares**: Protege tu historial
2. **Exporta conversaciones importantes**: Como referencia
3. **Organiza por temas**: Usa sesiones nombradas
4. **Limpia datos irrelevantes**: Mantén calidad alta

¡Disfruta de tu asistente de IA con memoria perfecta! 🚀
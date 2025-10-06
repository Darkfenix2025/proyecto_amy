# Requirements Document

## Introduction

El Proyecto "Amnesia Cero" es un sistema de IA conversacional diseñado para superar la limitación fundamental de la ventana de contexto de los LLMs mediante la implementación de una memoria persistente y efectivamente ilimitada. El sistema permitirá mantener coherencia narrativa a largo plazo, recordar interacciones pasadas y conocer al usuario a través de múltiples sesiones de conversación.

## Requirements

### Requirement 1: Sistema de Memoria Jerárquica de Tres Niveles para Conversaciones y Perfil

**User Story:** Como usuario del sistema conversacional, quiero que el sistema recuerde nuestras conversaciones pasadas y mi perfil personal usando una arquitectura de memoria jerárquica, para que pueda mantener contexto y coherencia a través de múltiples sesiones sin saturar la ventana de contexto.

#### Acceptance Criteria

1. WHEN el sistema finaliza una sesión THEN SHALL guardar los intercambios clave como embeddings en ChromaDB (Nivel 1 - Memoria Vectorial)
2. WHEN el usuario inicia una nueva conversación THEN SHALL recuperar automáticamente los recuerdos más relevantes usando búsqueda vectorial
3. WHEN el sistema procesa una interacción THEN SHALL mantener archivos JSON con resúmenes (session_summaries.json y user_profile.json) (Nivel 2 - Memoria Estructurada)
4. WHEN los archivos JSON crecen demasiado THEN SHALL comprimir información antigua en embeddings vectoriales
5. WHEN los niveles 1 y 2 son insuficientes THEN SHALL consultar los logs de conversación completos como último recurso (Nivel 3 - Memoria Bruta)
6. WHEN se necesita información del perfil THEN SHALL aplicar la misma jerarquía: vectores de perfil → JSON de perfil → datos raw del perfil

### Requirement 2: Interfaz de Usuario de Escritorio

**User Story:** Como usuario, quiero una aplicación de escritorio intuitiva para chatear con el sistema, para que pueda tener una experiencia de conversación fluida y accesible.

#### Acceptance Criteria

1. WHEN el usuario abre la aplicación THEN SHALL mostrar una interfaz de chat limpia y funcional
2. WHEN el usuario envía un mensaje THEN SHALL mostrar el mensaje inmediatamente en la interfaz
3. WHEN el sistema genera una respuesta THEN SHALL mostrar la respuesta de manera clara y legible
4. WHEN ocurre un error de conexión THEN SHALL mostrar un mensaje de error apropiado al usuario
5. WHEN el usuario cierra la aplicación THEN SHALL guardar el estado de la sesión actual

### Requirement 3: Orquestación de Memoria y Contexto

**User Story:** Como desarrollador del sistema, quiero un orquestador que gestione la inyección de contexto de manera inteligente, para que el LLM reciba la información más relevante sin sobrecargar la ventana de contexto.

#### Acceptance Criteria

1. WHEN el usuario envía un mensaje THEN SHALL ejecutar el protocolo de inyección de contexto automáticamente
2. WHEN se consulta la memoria vectorial THEN SHALL recuperar los fragmentos más semánticamente relevantes
3. WHEN se construye el prompt THEN SHALL incluir el mensaje actual, recuerdos relevantes, resumen de sesión anterior y perfil de usuario
4. WHEN el prompt excede límites de contexto THEN SHALL priorizar información más reciente y relevante
5. WHEN se completa una interacción THEN SHALL actualizar las memorias en segundo plano

### Requirement 4: Integración con LLM Local

**User Story:** Como usuario, quiero que el sistema use un modelo de lenguaje local para garantizar privacidad y velocidad, para que mis conversaciones permanezcan privadas y las respuestas sean rápidas.

#### Acceptance Criteria

1. WHEN el sistema se inicia THEN SHALL cargar y configurar el modelo LLM local (hasta 31B parámetros)
2. WHEN se envía un prompt al LLM THEN SHALL generar una respuesta coherente y contextualmente apropiada
3. WHEN el modelo local falla THEN SHALL usar una API externa como fallback
4. WHEN se requiere un resumen complejo THEN SHALL poder usar API externa para tareas específicas
5. WHEN el modelo procesa una consulta THEN SHALL mantener tiempos de respuesta aceptables (< 30 segundos)

### Requirement 5: Arquitectura de Comunicación Backend-Frontend

**User Story:** Como desarrollador, quiero una arquitectura robusta de comunicación entre el frontend y backend, para que el sistema sea escalable y mantenible.

#### Acceptance Criteria

1. WHEN el frontend envía una solicitud THEN SHALL ser procesada por el servidor FastAPI
2. WHEN el servidor recibe un mensaje THEN SHALL pasarlo al orquestador LangChain
3. WHEN el orquestador completa el procesamiento THEN SHALL devolver la respuesta a través del servidor
4. WHEN ocurre un error en el backend THEN SHALL manejar la excepción y devolver un mensaje de error apropiado
5. WHEN múltiples usuarios usan el sistema THEN SHALL manejar sesiones concurrentes correctamente

### Requirement 6: Gestión de Perfil de Usuario Automática con Arquitectura de Tres Niveles

**User Story:** Como usuario, quiero que el sistema aprenda automáticamente sobre mis preferencias y patrones de conversación usando una arquitectura jerárquica de memoria, para que pueda personalizar las interacciones sin saturar la ventana de contexto.

#### Acceptance Criteria

1. WHEN el usuario menciona información personal THEN SHALL extraer y almacenar datos en los tres niveles del perfil (RAG vectorial, JSON resumen, datos raw)
2. WHEN se detectan patrones de habla THEN SHALL actualizar el perfil vectorial para búsqueda semántica de características del usuario
3. WHEN se identifican temas de interés THEN SHALL mantener un resumen JSON actualizado de preferencias principales
4. WHEN el perfil JSON crece demasiado THEN SHALL comprimir información antigua en embeddings vectoriales
5. WHEN se necesita información específica del usuario THEN SHALL buscar primero en vectores, luego en JSON, finalmente en datos raw
6. WHEN se actualiza el perfil THEN SHALL mantener coherencia entre los tres niveles de información del usuario

### Requirement 7: Persistencia y Recuperación de Datos

**User Story:** Como usuario, quiero que todas mis conversaciones y datos se guarden de manera segura, para que nunca pierda el contexto histórico de nuestras interacciones.

#### Acceptance Criteria

1. WHEN se completa una sesión THEN SHALL guardar todos los datos en archivos persistentes
2. WHEN el sistema se reinicia THEN SHALL recuperar automáticamente el estado anterior
3. WHEN se corrompen los datos THEN SHALL tener mecanismos de recuperación desde backups
4. WHEN se almacenan datos sensibles THEN SHALL usar encriptación apropiada
5. WHEN el usuario solicita exportar datos THEN SHALL proporcionar funcionalidad de exportación

### Requirement 8: Desarrollo por Fases (MVP a Sistema Completo)

**User Story:** Como stakeholder del proyecto, quiero un desarrollo incremental que entregue valor en cada fase, para que pueda validar el progreso y ajustar prioridades según sea necesario.

#### Acceptance Criteria

1. WHEN se completa la Fase 1 THEN SHALL tener un pipeline básico funcional con memoria de logs
2. WHEN se completa la Fase 2 THEN SHALL tener personalización completa con perfil de usuario automático
3. WHEN se completa la Fase 3 THEN SHALL tener memoria vectorial completa con ChromaDB
4. WHEN se completa la Fase 4 THEN SHALL tener API lista para integración con futuros sistemas
5. WHEN cada fase se completa THEN SHALL ser completamente funcional y desplegable independientemente
// Application state
let currentSessionId = null;
let isConnected = false;
let isLoading = false;
let sessionData = {
  sessionId: null,
  messages: [],
  createdAt: null,
  lastActivity: null
};
let retryCount = 0;
const MAX_RETRIES = 3;

// DOM elements
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const loadingIndicator = document.getElementById('loadingIndicator');
const statusIndicator = document.getElementById('statusIndicator');
const statusText = document.getElementById('statusText');
const charCount = document.getElementById('charCount');
const sessionInfo = document.getElementById('sessionInfo');
const errorModal = document.getElementById('errorModal');
const errorMessage = document.getElementById('errorMessage');
const modalClose = document.getElementById('modalClose');
const retryButton = document.getElementById('retryButton');
const dismissButton = document.getElementById('dismissButton');
const welcomeTime = document.getElementById('welcomeTime');
const newSessionBtn = document.getElementById('newSessionBtn');

// Document panel elements
const documentPanel = document.getElementById('documentPanel');
const closeDocumentsBtn = document.getElementById('closeDocumentsBtn');
const documentsBtn = document.getElementById('documentsBtn');
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const selectFileBtn = document.getElementById('selectFileBtn');
const uploadProgress = document.getElementById('uploadProgress');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const documentsList = document.getElementById('documentsList');
const noDocuments = document.getElementById('noDocuments');
const refreshDocumentsBtn = document.getElementById('refreshDocumentsBtn');
const analysisSection = document.getElementById('analysisSection');
const documentInfo = document.getElementById('documentInfo');
const analysisType = document.getElementById('analysisType');
const analysisOptions = document.getElementById('analysisOptions');
const analyzeBtn = document.getElementById('analyzeBtn');
const analysisResults = document.getElementById('analysisResults');
const resultsContent = document.getElementById('resultsContent');
const closeAnalysisBtn = document.getElementById('closeAnalysisBtn');

// Document state
let currentDocumentId = null;
let uploadedDocuments = [];

// Initialize the application
document.addEventListener('DOMContentLoaded', async () => {
    setupEventListeners();
    setWelcomeTime();
    await initializeApp();
});

function setupEventListeners() {
    // Message input events
    messageInput.addEventListener('input', handleInputChange);
    messageInput.addEventListener('keydown', handleKeyDown);

    // Send button
    sendButton.addEventListener('click', sendMessage);

    // New session button
    newSessionBtn.addEventListener('click', startNewSession);

    // Modal events
    modalClose.addEventListener('click', hideErrorModal);
    dismissButton.addEventListener('click', hideErrorModal);
    retryButton.addEventListener('click', handleRetry);

    // Auto-resize textarea
    messageInput.addEventListener('input', autoResizeTextarea);

    // Document panel events
    documentsBtn.addEventListener('click', showDocumentPanel);
    closeDocumentsBtn.addEventListener('click', hideDocumentPanel);

    // File upload events
    selectFileBtn.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileSelection);
    uploadArea.addEventListener('click', () => fileInput.click());
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleFileDrop);

    // Document management events
    refreshDocumentsBtn.addEventListener('click', loadDocumentsList);

    // Analysis events
    analysisType.addEventListener('change', updateAnalysisOptions);
    analyzeBtn.addEventListener('click', performDocumentAnalysis);
    closeAnalysisBtn.addEventListener('click', hideAnalysisResults);
}

function setWelcomeTime() {
    const now = new Date();
    welcomeTime.textContent = formatTime(now);
}

async function initializeApp() {
    try {
        updateConnectionStatus('connecting', 'Conectando...');
        
        // Try to load saved session first
        await loadSavedSession();
        
        // Check backend health with enhanced error handling
        const healthResult = await window.electronAPI.checkHealthEnhanced();
        
        if (healthResult.success) {
            updateConnectionStatus('connected', 'Conectado');
            retryCount = 0; // Reset retry count on successful connection
            
            // If no saved session or session is invalid, create new one
            if (!currentSessionId) {
                await createNewSession();
            } else {
                // Try to restore chat history
                await loadChatHistory();
            }
        } else {
            throw new Error(healthResult.error);
        }
    } catch (error) {
        console.error('Failed to initialize app:', error);
        updateConnectionStatus('disconnected', 'Desconectado');
        
        // Show different error messages based on retry count
        if (retryCount < MAX_RETRIES) {
            retryCount++;
            showErrorModal(`Intento ${retryCount}/${MAX_RETRIES}: No se pudo conectar con el servidor. ¿Reintentar?`);
        } else {
            showErrorModal('No se pudo conectar con el servidor después de varios intentos. Verifica que el backend esté ejecutándose en http://localhost:8000');
        }
    }
}

async function createNewSession() {
    try {
        const result = await window.electronAPI.createSessionEnhanced();
        
        if (result.success) {
            currentSessionId = result.data.session_id;
            sessionData = {
                sessionId: currentSessionId,
                messages: [],
                createdAt: new Date().toISOString(),
                lastActivity: new Date().toISOString()
            };
            
            updateSessionInfo(`Sesión: ${currentSessionId.substring(0, 8)}...`);
            await saveSessionData();
            console.log('New session created:', currentSessionId);
        } else {
            throw new Error(result.error);
        }
    } catch (error) {
        console.error('Failed to create session:', error);
        showErrorModal('Error al crear nueva sesión: ' + error.message);
    }
}

async function loadSavedSession() {
    try {
        const result = await window.electronAPI.loadSession();
        
        if (result.success && result.data) {
            const saved = result.data;
            
            // Check if session is not too old (24 hours)
            const sessionAge = Date.now() - new Date(saved.lastActivity).getTime();
            const maxAge = 24 * 60 * 60 * 1000; // 24 hours
            
            if (sessionAge < maxAge) {
                currentSessionId = saved.sessionId;
                sessionData = saved;
                updateSessionInfo(`Sesión: ${currentSessionId.substring(0, 8)}... (restaurada)`);
                console.log('Session restored:', currentSessionId);
                return true;
            } else {
                console.log('Saved session too old, will create new one');
                await window.electronAPI.clearSession();
            }
        }
    } catch (error) {
        console.log('No saved session found or error loading:', error.message);
    }
    return false;
}

async function loadChatHistory() {
    try {
        const result = await window.electronAPI.getChatHistoryEnhanced(currentSessionId);
        
        if (result.success && result.data.conversations) {
            // Clear existing messages except welcome message
            const welcomeMessage = chatMessages.querySelector('.welcome-message');
            chatMessages.innerHTML = '';
            if (welcomeMessage) {
                chatMessages.appendChild(welcomeMessage);
            }
            
            // Add historical messages
            result.data.conversations.forEach(conv => {
                addMessageToChat(conv.user_message, 'user', false, new Date(conv.timestamp));
                addMessageToChat(conv.assistant_response, 'assistant', false, new Date(conv.timestamp));
            });
            
            console.log('Chat history loaded:', result.data.conversations.length, 'conversations');
        }
    } catch (error) {
        console.error('Failed to load chat history:', error);
        // Don't show error modal for this - it's not critical
    }
}

async function saveSessionData() {
    try {
        sessionData.lastActivity = new Date().toISOString();
        await window.electronAPI.saveSession(sessionData);
    } catch (error) {
        console.error('Failed to save session:', error);
        // Don't show error modal - this is background operation
    }
}

function updateConnectionStatus(status, text) {
    isConnected = status === 'connected';
    statusIndicator.className = `status-indicator ${status}`;
    statusText.textContent = text;
    
    // Enable/disable input based on connection
    messageInput.disabled = !isConnected;
    updateSendButton();
}

function updateSessionInfo(info) {
    sessionInfo.textContent = info;
}

function handleInputChange() {
    const length = messageInput.value.length;
    charCount.textContent = `${length}/2000`;
    updateSendButton();
}

function updateSendButton() {
    const hasText = messageInput.value.trim().length > 0;
    sendButton.disabled = !hasText || !isConnected || isLoading;
    newSessionBtn.disabled = !isConnected || isLoading;
    documentsBtn.disabled = !isConnected || isLoading;
}

function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        if (!sendButton.disabled) {
            sendMessage();
        }
    }
}

function autoResizeTextarea() {
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
}

async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || !currentSessionId || isLoading) return;
    
    // Debug logging for long messages
    console.log('Sending message length:', message.length);
    if (message.length > 1900) {
        console.log('Long message detected, first 100 chars:', message.substring(0, 100));
    }
    
    const timestamp = new Date();
    
    // Add user message to chat
    addMessageToChat(message, 'user', false, timestamp);
    
    // Save user message to session data
    sessionData.messages.push({
        type: 'user',
        content: message,
        timestamp: timestamp.toISOString()
    });
    
    // Clear input and show loading
    messageInput.value = '';
    handleInputChange();
    autoResizeTextarea();
    setLoading(true);
    
    try {
        const result = await window.electronAPI.sendMessageEnhanced(message, currentSessionId);
        
        if (result.success) {
            const responseTimestamp = new Date();
            
            // Debug logging for response
            console.log('Response received:', {
                success: result.success,
                hasData: !!result.data,
                dataKeys: result.data ? Object.keys(result.data) : [],
                assistantResponseType: typeof result.data?.assistant_response,
                assistantResponseLength: result.data?.assistant_response?.length || 0
            });
            
            // Verify response format and extract assistant response
            const assistantResponse = result.data?.assistant_response || 
                                    result.data?.response || 
                                    'Respuesta recibida pero sin contenido';
            
            // Additional validation for assistant response
            if (typeof assistantResponse !== 'string') {
                console.error('Assistant response is not a string:', typeof assistantResponse, assistantResponse);
                throw new Error(`Respuesta inválida del servidor (tipo: ${typeof assistantResponse})`);
            }
            
            // Add assistant response to chat
            addMessageToChat(assistantResponse, 'assistant', false, responseTimestamp);
            
            // Save assistant response to session data
            sessionData.messages.push({
                type: 'assistant',
                content: assistantResponse,
                timestamp: responseTimestamp.toISOString()
            });
            
            await saveSessionData();
        } else {
            throw new Error(result.error);
        }
    } catch (error) {
        console.error('Failed to send message:', error);
        console.error('Error details:', {
            message: error.message,
            stack: error.stack,
            messageLength: message.length
        });
        
        const errorMsg = 'Lo siento, ha ocurrido un error al procesar tu mensaje. Por favor, inténtalo de nuevo.';
        addMessageToChat(errorMsg, 'assistant', true);
        
        // Check if it's a connection error
        if (error.message.includes('Network Error') || error.message.includes('ECONNREFUSED')) {
            updateConnectionStatus('disconnected', 'Desconectado');
            showErrorModal('Se perdió la conexión con el servidor. ¿Reintentar?');
        } else {
            // More detailed error message for debugging
            const detailedError = `Error al enviar mensaje: ${error.message}${message.length > 1900 ? ` (mensaje largo: ${message.length} chars)` : ''}`;
            showErrorModal(detailedError);
        }
    } finally {
        setLoading(false);
    }
}

function addMessageToChat(content, sender, isError = false, timestamp = new Date()) {
    try {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}-message`;
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content';
        if (isError) {
            messageContent.style.background = '#fef2f2';
            messageContent.style.borderColor = '#fecaca';
            messageContent.style.color = '#dc2626';
        }
        
        // Handle line breaks in content with better error handling
        let safeContent = 'Sin respuesta';
        
        if (content !== null && content !== undefined) {
            if (typeof content === 'string') {
                safeContent = content;
            } else {
                console.warn('Content is not a string:', typeof content, content);
                safeContent = String(content);
            }
        }
        
        // Debug logging for long messages
        if (safeContent.length > 1900) {
            console.log('Adding long message to chat:', safeContent.length, 'characters');
        }
        
        messageContent.innerHTML = safeContent.replace(/\n/g, '<br>');
        
        const messageTime = document.createElement('div');
        messageTime.className = 'message-time';
        messageTime.textContent = formatTime(timestamp);
        
        messageDiv.appendChild(messageContent);
        messageDiv.appendChild(messageTime);
        
        chatMessages.appendChild(messageDiv);
        scrollToBottom();
        
    } catch (error) {
        console.error('Error adding message to chat:', error);
        console.error('Content details:', {
            content: content,
            type: typeof content,
            length: content?.length || 0,
            sender: sender
        });
        
        // Fallback: add a simple error message
        const errorDiv = document.createElement('div');
        errorDiv.className = `message ${sender}-message`;
        errorDiv.innerHTML = '<div class="message-content" style="color: red;">Error mostrando mensaje</div>';
        chatMessages.appendChild(errorDiv);
        scrollToBottom();
    }
}

function setLoading(loading) {
    isLoading = loading;
    loadingIndicator.style.display = loading ? 'flex' : 'none';
    updateSendButton();
    
    if (loading) {
        scrollToBottom();
    }
}

function scrollToBottom() {
    setTimeout(() => {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }, 100);
}

function formatTime(date) {
    return date.toLocaleTimeString('es-ES', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

function showErrorModal(message) {
    errorMessage.textContent = message;
    errorModal.style.display = 'flex';
}

function hideErrorModal() {
    errorModal.style.display = 'none';
}

async function handleRetry() {
    hideErrorModal();
    
    // Reset retry count if user manually retries
    if (retryCount >= MAX_RETRIES) {
        retryCount = 0;
    }
    
    await initializeApp();
}

// Add session management functions
async function startNewSession() {
    try {
        // Clear current session
        currentSessionId = null;
        sessionData = {
            sessionId: null,
            messages: [],
            createdAt: null,
            lastActivity: null
        };
        
        // Clear chat (keep welcome message)
        const welcomeMessage = chatMessages.querySelector('.welcome-message');
        chatMessages.innerHTML = '';
        if (welcomeMessage) {
            chatMessages.appendChild(welcomeMessage);
        }
        
        // Create new session
        await createNewSession();
        
        console.log('Started new session');
    } catch (error) {
        console.error('Failed to start new session:', error);
        showErrorModal('Error al iniciar nueva sesión: ' + error.message);
    }
}

// Add keyboard shortcut for new session (Ctrl+N)
document.addEventListener('keydown', (event) => {
    if (event.ctrlKey && event.key === 'n') {
        event.preventDefault();
        startNewSession();
    }
});

// Enhanced connection monitoring
let connectionCheckInterval;

function startConnectionMonitoring() {
    // Check connection every 30 seconds
    connectionCheckInterval = setInterval(async () => {
        if (isConnected) {
            try {
                const result = await window.electronAPI.checkHealthEnhanced();
                if (!result.success) {
                    updateConnectionStatus('disconnected', 'Desconectado');
                    console.log('Connection lost during monitoring');
                }
            } catch (error) {
                updateConnectionStatus('disconnected', 'Desconectado');
                console.log('Connection check failed:', error.message);
            }
        }
    }, 30000);
}

function stopConnectionMonitoring() {
    if (connectionCheckInterval) {
        clearInterval(connectionCheckInterval);
        connectionCheckInterval = null;
    }
}

// Handle window focus to check connection
window.addEventListener('focus', async () => {
    if (!isConnected) {
        await initializeApp();
    }
});

// Start connection monitoring when app loads
document.addEventListener('DOMContentLoaded', () => {
    startConnectionMonitoring();
});

// Stop monitoring when app unloads
window.addEventListener('beforeunload', () => {
    stopConnectionMonitoring();
});

// Document Panel Functions
function showDocumentPanel() {
    documentPanel.style.display = 'flex';
    loadDocumentsList();
}

function hideDocumentPanel() {
    documentPanel.style.display = 'none';
    hideAnalysisResults();
}

// File Upload Functions
function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('drag-over');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('drag-over');
}

function handleFileDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('drag-over');

    const files = Array.from(e.dataTransfer.files);
    handleFiles(files);
}

function handleFileSelection(e) {
    const files = Array.from(e.target.files);
    handleFiles(files);
}

function handleFiles(files) {
    const validFiles = files.filter(file => {
        const extension = file.name.split('.').pop().toLowerCase();
        return ['pdf', 'txt', 'docx'].includes(extension);
    });

    if (validFiles.length === 0) {
        showErrorModal('Por favor selecciona archivos PDF, TXT o DOCX válidos.');
        return;
    }

    uploadFiles(validFiles);
}

async function uploadFiles(files) {
    for (const file of files) {
        await uploadSingleFile(file);
    }
}

async function uploadSingleFile(file) {
    try {
        showUploadProgress();

        // Convert file to array buffer for IPC
        const arrayBuffer = await file.arrayBuffer();
        const uint8Array = new Uint8Array(arrayBuffer);

        const result = await window.electronAPI.uploadDocument(uint8Array, file.name, file.type);

        if (result.success) {
            hideUploadProgress();
            await loadDocumentsList();
            showErrorModal(`Archivo "${file.name}" subido exitosamente.`);
        } else {
            throw new Error(result.error || 'Error al subir archivo');
        }
    } catch (error) {
        console.error('Error uploading file:', error);
        hideUploadProgress();
        showErrorModal(`Error al subir "${file.name}": ${error.message}`);
    }
}

function showUploadProgress() {
    uploadProgress.style.display = 'block';
    progressFill.style.width = '0%';
    progressText.textContent = 'Subiendo...';
}

function hideUploadProgress() {
    uploadProgress.style.display = 'none';
}

async function loadDocumentsList() {
    try {
        const result = await window.electronAPI.listDocuments();

        if (result.success !== false) { // API might not return success field
            uploadedDocuments = result.documents || [];
            displayDocumentsList();
        } else {
            throw new Error(result.error || 'Error al cargar documentos');
        }
    } catch (error) {
        console.error('Error loading documents:', error);
        showErrorModal('Error al cargar lista de documentos: ' + error.message);
    }
}

function displayDocumentsList() {
    if (uploadedDocuments.length === 0) {
        documentsList.innerHTML = '';
        noDocuments.style.display = 'block';
        return;
    }

    noDocuments.style.display = 'none';
    documentsList.innerHTML = '';

    uploadedDocuments.forEach(doc => {
        const documentItem = createDocumentItem(doc);
        documentsList.appendChild(documentItem);
    });
}

function createDocumentItem(doc) {
    const item = document.createElement('div');
    item.className = 'document-item';

    const icon = document.createElement('div');
    icon.className = `document-icon ${doc.document_type}`;
    icon.textContent = getFileIcon(doc.document_type);

    const info = document.createElement('div');
    info.className = 'document-info';

    const name = document.createElement('div');
    name.className = 'document-name';
    name.textContent = doc.original_filename;

    const meta = document.createElement('div');
    meta.className = 'document-meta';
    meta.innerHTML = `
        <span>${formatFileSize(doc.file_size)}</span>
        <span>${new Date(doc.upload_timestamp).toLocaleDateString()}</span>
        <span>${doc.content_length} caracteres</span>
    `;

    const actions = document.createElement('div');
    actions.className = 'document-actions';

    const analyzeBtn = document.createElement('button');
    analyzeBtn.className = 'btn-icon';
    analyzeBtn.title = 'Analizar documento';
    analyzeBtn.innerHTML = '🔍';
    analyzeBtn.onclick = () => showDocumentAnalysis(doc);

    const deleteBtn = document.createElement('button');
    deleteBtn.className = 'btn-icon';
    deleteBtn.title = 'Eliminar documento';
    deleteBtn.innerHTML = '🗑️';
    deleteBtn.onclick = () => deleteDocument(doc.document_id);

    info.appendChild(name);
    info.appendChild(meta);
    actions.appendChild(analyzeBtn);
    actions.appendChild(deleteBtn);

    item.appendChild(icon);
    item.appendChild(info);
    item.appendChild(actions);

    return item;
}

function getFileIcon(type) {
    const icons = {
        'pdf': '📄',
        'txt': '📝',
        'docx': '📄'
    };
    return icons[type] || '📄';
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function showDocumentAnalysis(doc) {
    currentDocumentId = doc.document_id;
    documentInfo.textContent = `Analizando: ${doc.original_filename}`;
    analysisSection.style.display = 'block';
    analysisResults.style.display = 'none';

    // Reset analysis type
    analysisType.value = 'summary';
    updateAnalysisOptions();
}

function updateAnalysisOptions() {
    const type = analysisType.value;
    analysisOptions.innerHTML = '';

    if (type === 'summary') {
        const select = document.createElement('select');
        select.id = 'summaryDetail';
        select.innerHTML = `
            <option value="brief">Breve</option>
            <option value="medium" selected>Medio</option>
            <option value="detailed">Detallado</option>
        `;
        analysisOptions.appendChild(select);
    } else if (type === 'question') {
        const input = document.createElement('input');
        input.type = 'text';
        input.id = 'questionInput';
        input.placeholder = 'Escribe tu pregunta...';
        input.style.flex = '1';
        analysisOptions.appendChild(input);
    } else if (type === 'key_points') {
        const input = document.createElement('input');
        input.type = 'number';
        input.id = 'maxPoints';
        input.placeholder = 'Máximo puntos';
        input.value = '10';
        input.min = '1';
        input.max = '20';
        input.style.width = '100px';
        analysisOptions.appendChild(input);
    } else if (type === 'topics') {
        const input = document.createElement('input');
        input.type = 'number';
        input.id = 'maxTopics';
        input.placeholder = 'Máximo temas';
        input.value = '5';
        input.min = '1';
        input.max = '10';
        input.style.width = '100px';
        analysisOptions.appendChild(input);
    }
    // sentiment doesn't need additional options
}

async function performDocumentAnalysis() {
    if (!currentDocumentId) return;

    const analysisTypeValue = analysisType.value;
    const parameters = {};

    // Get parameters based on analysis type
    if (analysisTypeValue === 'summary') {
        const detailSelect = document.getElementById('summaryDetail');
        parameters.detail_level = detailSelect ? detailSelect.value : 'medium';
    } else if (analysisTypeValue === 'question') {
        const questionInput = document.getElementById('questionInput');
        parameters.question = questionInput ? questionInput.value : '';
        if (!parameters.question.trim()) {
            showErrorModal('Por favor escribe una pregunta.');
            return;
        }
    } else if (analysisTypeValue === 'key_points') {
        const maxPointsInput = document.getElementById('maxPoints');
        parameters.max_points = maxPointsInput ? parseInt(maxPointsInput.value) : 10;
    } else if (analysisTypeValue === 'topics') {
        const maxTopicsInput = document.getElementById('maxTopics');
        parameters.max_topics = maxTopicsInput ? parseInt(maxTopicsInput.value) : 5;
    }

    try {
        analyzeBtn.disabled = true;
        analyzeBtn.textContent = 'Analizando...';

        const result = await window.electronAPI.analyzeDocument(currentDocumentId, analysisTypeValue);

        if (result.success !== false) {
            showAnalysisResults(result);
        } else {
            throw new Error(result.error || 'Error en el análisis');
        }
    } catch (error) {
        console.error('Error analyzing document:', error);
        showErrorModal('Error al analizar documento: ' + error.message);
    } finally {
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = 'Analizar';
    }
}

function showAnalysisResults(result) {
    resultsContent.innerHTML = formatAnalysisResult(result.result);
    analysisResults.style.display = 'block';
}

function hideAnalysisResults() {
    analysisResults.style.display = 'none';
    currentDocumentId = null;
}

function formatAnalysisResult(content) {
    // Simple formatting for different analysis types
    if (content.includes('\n')) {
        return content.replace(/\n/g, '<br>');
    }
    return content;
}

async function deleteDocument(documentId) {
    if (!confirm('¿Estás seguro de que quieres eliminar este documento?')) {
        return;
    }

    try {
        const result = await window.electronAPI.deleteDocument(documentId);

        if (result.success !== false) {
            await loadDocumentsList();

            // Hide analysis section if we're deleting the current document
            if (currentDocumentId === documentId) {
                hideAnalysisResults();
            }

            showErrorModal('Documento eliminado exitosamente.');
        } else {
            throw new Error(result.error || 'Error al eliminar documento');
        }
    } catch (error) {
        console.error('Error deleting document:', error);
        showErrorModal('Error al eliminar documento: ' + error.message);
    }
}

// Prevent drag and drop of files
document.addEventListener('dragover', (e) => {
    e.preventDefault();
});

document.addEventListener('drop', (e) => {
    e.preventDefault();
});
#!/usr/bin/env python3
"""
Script para crear un frontend web simple que se sirva desde el API.
"""

import os
from pathlib import Path


def create_web_frontend():
    """Crea un frontend web simple."""
    
    # Create static directory
    static_dir = Path("static")
    static_dir.mkdir(exist_ok=True)
    
    # Create index.html
    index_html = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Amnesia Cero - AI con Memoria Perfecta</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }
        
        .header {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            padding: 1rem 2rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .header h1 {
            color: white;
            font-size: 1.8rem;
            font-weight: 600;
        }
        
        .header p {
            color: rgba(255, 255, 255, 0.8);
            margin-top: 0.5rem;
        }
        
        .container {
            flex: 1;
            display: flex;
            max-width: 1200px;
            margin: 0 auto;
            padding: 2rem;
            gap: 2rem;
            width: 100%;
        }
        
        .chat-container {
            flex: 1;
            background: white;
            border-radius: 12px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .chat-header {
            background: #f8f9fa;
            padding: 1rem 1.5rem;
            border-bottom: 1px solid #e9ecef;
        }
        
        .chat-header h2 {
            color: #495057;
            font-size: 1.2rem;
            margin-bottom: 0.5rem;
        }
        
        .session-info {
            color: #6c757d;
            font-size: 0.9rem;
        }
        
        .chat-messages {
            flex: 1;
            padding: 1.5rem;
            overflow-y: auto;
            max-height: 500px;
        }
        
        .message {
            margin-bottom: 1.5rem;
            animation: fadeIn 0.3s ease-in;
        }
        
        .message.user {
            text-align: right;
        }
        
        .message.assistant {
            text-align: left;
        }
        
        .message-content {
            display: inline-block;
            max-width: 80%;
            padding: 0.75rem 1rem;
            border-radius: 18px;
            word-wrap: break-word;
        }
        
        .message.user .message-content {
            background: #007bff;
            color: white;
        }
        
        .message.assistant .message-content {
            background: #f8f9fa;
            color: #495057;
            border: 1px solid #e9ecef;
        }
        
        .chat-input {
            padding: 1.5rem;
            border-top: 1px solid #e9ecef;
            background: #f8f9fa;
        }
        
        .input-group {
            display: flex;
            gap: 0.5rem;
        }
        
        .input-group input {
            flex: 1;
            padding: 0.75rem 1rem;
            border: 1px solid #ced4da;
            border-radius: 25px;
            font-size: 1rem;
            outline: none;
            transition: border-color 0.2s;
        }
        
        .input-group input:focus {
            border-color: #007bff;
            box-shadow: 0 0 0 2px rgba(0, 123, 255, 0.25);
        }
        
        .input-group button {
            padding: 0.75rem 1.5rem;
            background: #007bff;
            color: white;
            border: none;
            border-radius: 25px;
            font-size: 1rem;
            cursor: pointer;
            transition: background-color 0.2s;
        }
        
        .input-group button:hover:not(:disabled) {
            background: #0056b3;
        }
        
        .input-group button:disabled {
            background: #6c757d;
            cursor: not-allowed;
        }
        
        .sidebar {
            width: 300px;
            background: white;
            border-radius: 12px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            padding: 1.5rem;
        }
        
        .sidebar h3 {
            color: #495057;
            margin-bottom: 1rem;
            font-size: 1.1rem;
        }
        
        .status-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.5rem 0;
            border-bottom: 1px solid #f8f9fa;
        }
        
        .status-item:last-child {
            border-bottom: none;
        }
        
        .status-label {
            color: #6c757d;
            font-size: 0.9rem;
        }
        
        .status-value {
            color: #495057;
            font-weight: 500;
            font-size: 0.9rem;
        }
        
        .status-indicator {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            margin-left: 0.5rem;
        }
        
        .status-indicator.online {
            background: #28a745;
        }
        
        .status-indicator.offline {
            background: #dc3545;
        }
        
        .loading {
            display: none;
            text-align: center;
            padding: 1rem;
            color: #6c757d;
        }
        
        .loading.show {
            display: block;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .thinking {
            animation: pulse 1.5s infinite;
        }
        
        @media (max-width: 768px) {
            .container {
                flex-direction: column;
                padding: 1rem;
            }
            
            .sidebar {
                width: 100%;
                order: -1;
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🧠 Amnesia Cero</h1>
        <p>Tu asistente de IA con memoria perfecta - Sistema Optimizado</p>
    </div>
    
    <div class="container">
        <div class="chat-container">
            <div class="chat-header">
                <h2>💬 Conversación</h2>
                <div class="session-info">
                    Sesión: <span id="session-id">Iniciando...</span>
                </div>
            </div>
            
            <div class="chat-messages" id="chat-messages">
                <div class="message assistant">
                    <div class="message-content">
                        ¡Hola! Soy Amnesia Cero, tu asistente de IA con memoria perfecta. 
                        Puedo recordar todo lo que hablamos y aprender de nuestras conversaciones. 
                        ¿En qué puedo ayudarte hoy?
                    </div>
                </div>
            </div>
            
            <div class="loading" id="loading">
                <div class="thinking">🤔 Pensando...</div>
            </div>
            
            <div class="chat-input">
                <div class="input-group">
                    <input 
                        type="text" 
                        id="message-input" 
                        placeholder="Escribe tu mensaje aquí..."
                        maxlength="1000"
                    >
                    <button id="send-button">Enviar</button>
                </div>
            </div>
        </div>
        
        <div class="sidebar">
            <h3>📊 Estado del Sistema</h3>
            
            <div class="status-item">
                <span class="status-label">Backend</span>
                <span class="status-value">
                    <span id="backend-status">Conectando...</span>
                    <span class="status-indicator" id="backend-indicator"></span>
                </span>
            </div>
            
            <div class="status-item">
                <span class="status-label">Memoria</span>
                <span class="status-value" id="memory-status">Cargando...</span>
            </div>
            
            <div class="status-item">
                <span class="status-label">LLM</span>
                <span class="status-value" id="llm-status">Inicializando...</span>
            </div>
            
            <div class="status-item">
                <span class="status-label">Optimizaciones</span>
                <span class="status-value">✅ Activas</span>
            </div>
            
            <h3 style="margin-top: 2rem;">🔗 Enlaces</h3>
            
            <div class="status-item">
                <span class="status-label">API Docs</span>
                <span class="status-value">
                    <a href="/docs" target="_blank" style="color: #007bff; text-decoration: none;">
                        📚 Abrir
                    </a>
                </span>
            </div>
            
            <div class="status-item">
                <span class="status-label">Health Check</span>
                <span class="status-value">
                    <a href="/health" target="_blank" style="color: #007bff; text-decoration: none;">
                        🏥 Ver
                    </a>
                </span>
            </div>
        </div>
    </div>
    
    <script>
        class AmnesiaZeroChat {
            constructor() {
                this.sessionId = null;
                this.isLoading = false;
                this.init();
            }
            
            async init() {
                await this.createSession();
                await this.checkHealth();
                this.setupEventListeners();
                this.startHealthMonitoring();
            }
            
            async createSession() {
                try {
                    const response = await fetch('/sessions', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' }
                    });
                    
                    if (response.ok) {
                        const data = await response.json();
                        this.sessionId = data.session_id;
                        document.getElementById('session-id').textContent = 
                            this.sessionId.substring(0, 8) + '...';
                    } else {
                        throw new Error('Failed to create session');
                    }
                } catch (error) {
                    console.error('Error creating session:', error);
                    document.getElementById('session-id').textContent = 'Error';
                }
            }
            
            async checkHealth() {
                try {
                    const response = await fetch('/health');
                    if (response.ok) {
                        const health = await response.json();
                        this.updateStatus('backend', 'Conectado', true);
                        this.updateStatus('memory', health.components?.memory?.status || 'OK');
                        this.updateStatus('llm', health.components?.llm?.status || 'OK');
                    } else {
                        this.updateStatus('backend', 'Error', false);
                    }
                } catch (error) {
                    this.updateStatus('backend', 'Desconectado', false);
                }
            }
            
            updateStatus(component, status, isOnline = true) {
                const statusElement = document.getElementById(`${component}-status`);
                const indicatorElement = document.getElementById(`${component}-indicator`);
                
                if (statusElement) {
                    statusElement.textContent = status;
                }
                
                if (indicatorElement) {
                    indicatorElement.className = `status-indicator ${isOnline ? 'online' : 'offline'}`;
                }
            }
            
            setupEventListeners() {
                const input = document.getElementById('message-input');
                const button = document.getElementById('send-button');
                
                button.addEventListener('click', () => this.sendMessage());
                input.addEventListener('keypress', (e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        this.sendMessage();
                    }
                });
            }
            
            async sendMessage() {
                const input = document.getElementById('message-input');
                const message = input.value.trim();
                
                if (!message || this.isLoading || !this.sessionId) return;
                
                // Add user message to chat
                this.addMessage(message, 'user');
                input.value = '';
                
                // Show loading
                this.setLoading(true);
                
                try {
                    const response = await fetch('/chat', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            message: message,
                            session_id: this.sessionId
                        })
                    });
                    
                    if (response.ok) {
                        const data = await response.json();
                        this.addMessage(data.assistant_response, 'assistant');
                    } else {
                        const error = await response.json();
                        this.addMessage(
                            `Error: ${error.error || 'No se pudo procesar el mensaje'}`, 
                            'assistant'
                        );
                    }
                } catch (error) {
                    console.error('Error sending message:', error);
                    this.addMessage(
                        'Error: No se pudo conectar con el servidor', 
                        'assistant'
                    );
                } finally {
                    this.setLoading(false);
                }
            }
            
            addMessage(content, sender) {
                const messagesContainer = document.getElementById('chat-messages');
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${sender}`;
                
                const contentDiv = document.createElement('div');
                contentDiv.className = 'message-content';
                contentDiv.textContent = content;
                
                messageDiv.appendChild(contentDiv);
                messagesContainer.appendChild(messageDiv);
                
                // Scroll to bottom
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
            
            setLoading(loading) {
                this.isLoading = loading;
                const loadingElement = document.getElementById('loading');
                const button = document.getElementById('send-button');
                
                if (loading) {
                    loadingElement.classList.add('show');
                    button.disabled = true;
                } else {
                    loadingElement.classList.remove('show');
                    button.disabled = false;
                }
            }
            
            startHealthMonitoring() {
                // Check health every 30 seconds
                setInterval(() => this.checkHealth(), 30000);
            }
        }
        
        // Initialize chat when page loads
        document.addEventListener('DOMContentLoaded', () => {
            new AmnesiaZeroChat();
        });
    </script>
</body>
</html>"""
    
    with open(static_dir / "index.html", "w", encoding="utf-8") as f:
        f.write(index_html)
    
    print("✅ Frontend web creado en static/index.html")
    return True


if __name__ == "__main__":
    create_web_frontend()
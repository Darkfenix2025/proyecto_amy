#!/usr/bin/env python3
"""
Crear una interfaz web simple para Amnesia Cero.
"""

import os
from pathlib import Path

def create_simple_web_interface():
    """Crea una interfaz web simple que funcione con la API."""
    
    # Crear directorio static si no existe
    static_dir = Path("static")
    static_dir.mkdir(exist_ok=True)
    
    # HTML principal
    html_content = '''<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Amnesia Cero - AI con Memoria</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }
        
        .header {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            padding: 1rem;
            text-align: center;
            color: white;
            border-bottom: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .header h1 {
            font-size: 2rem;
            margin-bottom: 0.5rem;
        }
        
        .header p {
            opacity: 0.9;
            font-size: 1.1rem;
        }
        
        .container {
            flex: 1;
            max-width: 800px;
            margin: 2rem auto;
            padding: 0 1rem;
            display: flex;
            flex-direction: column;
        }
        
        .chat-container {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 15px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .messages {
            flex: 1;
            padding: 1.5rem;
            overflow-y: auto;
            max-height: 500px;
        }
        
        .message {
            margin-bottom: 1rem;
            padding: 1rem;
            border-radius: 10px;
            max-width: 80%;
            word-wrap: break-word;
        }
        
        .user-message {
            background: #667eea;
            color: white;
            margin-left: auto;
            text-align: right;
        }
        
        .assistant-message {
            background: #f1f3f4;
            color: #333;
            border-left: 4px solid #667eea;
        }
        
        .input-container {
            padding: 1.5rem;
            border-top: 1px solid #e0e0e0;
            background: white;
        }
        
        .input-group {
            display: flex;
            gap: 1rem;
        }
        
        #messageInput {
            flex: 1;
            padding: 1rem;
            border: 2px solid #e0e0e0;
            border-radius: 25px;
            font-size: 1rem;
            outline: none;
            transition: border-color 0.3s;
        }
        
        #messageInput:focus {
            border-color: #667eea;
        }
        
        #sendButton {
            padding: 1rem 2rem;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 25px;
            font-size: 1rem;
            cursor: pointer;
            transition: background 0.3s;
        }
        
        #sendButton:hover {
            background: #5a6fd8;
        }
        
        #sendButton:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        
        .status {
            padding: 0.5rem 1.5rem;
            background: #f8f9fa;
            border-top: 1px solid #e0e0e0;
            font-size: 0.9rem;
            color: #666;
        }
        
        .loading {
            display: none;
            text-align: center;
            padding: 1rem;
            color: #667eea;
        }
        
        .error {
            background: #ffebee;
            color: #c62828;
            padding: 1rem;
            border-radius: 5px;
            margin: 1rem 0;
        }
        
        .success {
            background: #e8f5e8;
            color: #2e7d32;
            padding: 1rem;
            border-radius: 5px;
            margin: 1rem 0;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🧠 Amnesia Cero</h1>
        <p>Tu asistente de IA con memoria perfecta</p>
    </div>
    
    <div class="container">
        <div class="chat-container">
            <div class="messages" id="messages">
                <div class="assistant-message">
                    ¡Hola! Soy Amnesia Cero, tu asistente de IA con memoria perfecta. 
                    Puedo recordar nuestras conversaciones anteriores y aprender de ellas. 
                    ¿En qué puedo ayudarte hoy?
                </div>
            </div>
            
            <div class="loading" id="loading">
                <p>🤖 Procesando tu mensaje...</p>
            </div>
            
            <div class="input-container">
                <div class="input-group">
                    <input 
                        type="text" 
                        id="messageInput" 
                        placeholder="Escribe tu mensaje aquí..."
                        maxlength="1000"
                    >
                    <button id="sendButton">Enviar</button>
                </div>
            </div>
            
            <div class="status" id="status">
                Estado: Listo para conversar
            </div>
        </div>
    </div>

    <script>
        class AmnesiaZeroChat {
            constructor() {
                this.sessionId = null;
                this.apiBase = window.location.origin;
                this.messageInput = document.getElementById('messageInput');
                this.sendButton = document.getElementById('sendButton');
                this.messages = document.getElementById('messages');
                this.loading = document.getElementById('loading');
                this.status = document.getElementById('status');
                
                this.initializeEventListeners();
                this.createSession();
            }
            
            initializeEventListeners() {
                this.sendButton.addEventListener('click', () => this.sendMessage());
                this.messageInput.addEventListener('keypress', (e) => {
                    if (e.key === 'Enter') {
                        this.sendMessage();
                    }
                });
            }
            
            async createSession() {
                try {
                    this.updateStatus('Creando sesión...');
                    
                    const response = await fetch(`${this.apiBase}/sessions`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            user_id: 'web_user',
                            initial_context: {}
                        })
                    });
                    
                    if (response.ok) {
                        const data = await response.json();
                        this.sessionId = data.session_id;
                        this.updateStatus(`Sesión creada: ${this.sessionId.substring(0, 8)}...`);
                        this.showSuccess('¡Sesión iniciada correctamente!');
                    } else {
                        throw new Error(`Error ${response.status}: ${response.statusText}`);
                    }
                } catch (error) {
                    console.error('Error creating session:', error);
                    this.showError(`Error creando sesión: ${error.message}`);
                    this.updateStatus('Error - Sin sesión');
                }
            }
            
            async sendMessage() {
                const message = this.messageInput.value.trim();
                if (!message || !this.sessionId) return;
                
                // Disable input
                this.setInputEnabled(false);
                this.showLoading(true);
                
                // Add user message to chat
                this.addMessage(message, 'user');
                this.messageInput.value = '';
                
                try {
                    this.updateStatus('Enviando mensaje...');
                    
                    const response = await fetch(`${this.apiBase}/chat`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            message: message,
                            session_id: this.sessionId,
                            user_id: 'web_user'
                        })
                    });
                    
                    if (response.ok) {
                        const data = await response.json();
                        
                        if (data.success) {
                            this.addMessage(data.assistant_response, 'assistant');
                            this.updateStatus(`Respuesta en ${data.processing_time.toFixed(2)}s - LLM: ${data.llm_used || 'N/A'}`);
                        } else {
                            throw new Error(data.error || 'Error desconocido');
                        }
                    } else {
                        const errorData = await response.json().catch(() => ({}));
                        throw new Error(errorData.detail || `Error ${response.status}`);
                    }
                    
                } catch (error) {
                    console.error('Error sending message:', error);
                    this.showError(`Error: ${error.message}`);
                    this.updateStatus('Error en la comunicación');
                } finally {
                    this.setInputEnabled(true);
                    this.showLoading(false);
                    this.messageInput.focus();
                }
            }
            
            addMessage(text, type) {
                const messageDiv = document.createElement('div');
                messageDiv.className = `message ${type}-message`;
                messageDiv.textContent = text;
                
                this.messages.appendChild(messageDiv);
                this.messages.scrollTop = this.messages.scrollHeight;
            }
            
            showError(message) {
                const errorDiv = document.createElement('div');
                errorDiv.className = 'error';
                errorDiv.textContent = message;
                this.messages.appendChild(errorDiv);
                this.messages.scrollTop = this.messages.scrollHeight;
                
                setTimeout(() => errorDiv.remove(), 5000);
            }
            
            showSuccess(message) {
                const successDiv = document.createElement('div');
                successDiv.className = 'success';
                successDiv.textContent = message;
                this.messages.appendChild(successDiv);
                this.messages.scrollTop = this.messages.scrollHeight;
                
                setTimeout(() => successDiv.remove(), 3000);
            }
            
            setInputEnabled(enabled) {
                this.messageInput.disabled = !enabled;
                this.sendButton.disabled = !enabled;
            }
            
            showLoading(show) {
                this.loading.style.display = show ? 'block' : 'none';
            }
            
            updateStatus(message) {
                this.status.textContent = `Estado: ${message}`;
            }
        }
        
        // Initialize chat when page loads
        document.addEventListener('DOMContentLoaded', () => {
            new AmnesiaZeroChat();
        });
    </script>
</body>
</html>'''
    
    # Escribir el archivo HTML
    with open(static_dir / "index.html", "w", encoding="utf-8") as f:
        f.write(html_content)
    
    print("✅ Interfaz web creada en: static/index.html")
    return static_dir / "index.html"


if __name__ == "__main__":
    create_simple_web_interface()
    print("🌐 Para usar la interfaz web:")
    print("   1. Inicia el servidor: python start_system_port8001.py")
    print("   2. Abre: http://localhost:8001/static/")
    print("   3. ¡Disfruta conversando con Amnesia Cero!")
const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const fs = require('fs').promises;
const axios = require('axios');

// Keep a global reference of the window object
let mainWindow;

// Backend API configuration
const API_BASE_URL = 'http://127.0.0.1:8000';

// Session persistence - will be initialized when app is ready
let SESSION_FILE;

function createWindow() {
  // Initialize session file path now that app is ready
  SESSION_FILE = path.join(app.getPath('userData'), 'session.json');

  // Create the browser window
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 800,
    minHeight: 600,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      enableRemoteModule: false,
      preload: path.join(__dirname, 'preload.js')
    },
    icon: path.join(__dirname, 'assets/icon.png'), // Optional icon
    titleBarStyle: 'default',
    show: false // Don't show until ready
  });

  // Load the app
  mainWindow.loadFile('renderer/index.html');

  // Show window when ready to prevent visual flash
  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  // Open DevTools in development
  if (process.argv.includes('--dev')) {
    mainWindow.webContents.openDevTools();
  }

  // Emitted when the window is closed
  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// This method will be called when Electron has finished initialization
app.whenReady().then(createWindow);

// Quit when all windows are closed
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', () => {
  if (mainWindow === null) {
    createWindow();
  }
});

// IPC handlers for communication with renderer process
ipcMain.handle('send-message', async (event, message, sessionId) => {
  try {
    const response = await axios.post(`${API_BASE_URL}/chat/message`, {
      message: message,
      session_id: sessionId
    });
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Error sending message:', error);
    return { 
      success: false, 
      error: error.response?.data?.detail || error.message || 'Failed to send message'
    };
  }
});

ipcMain.handle('create-session', async (event) => {
  try {
    const response = await axios.post(`${API_BASE_URL}/chat/session/new`);
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Error creating session:', error);
    return { 
      success: false, 
      error: error.response?.data?.detail || error.message || 'Failed to create session'
    };
  }
});

ipcMain.handle('get-chat-history', async (event, sessionId) => {
  try {
    const response = await axios.get(`${API_BASE_URL}/chat/history?session_id=${sessionId}`);
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Error getting chat history:', error);
    return { 
      success: false, 
      error: error.response?.data?.detail || error.message || 'Failed to get chat history'
    };
  }
});

ipcMain.handle('check-health', async (event) => {
  try {
    const response = await axios.get(`${API_BASE_URL}/system/health`);
    return { success: true, data: response.data };
  } catch (error) {
    console.error('Health check failed:', error);
    return { 
      success: false, 
      error: error.response?.data?.detail || error.message || 'Backend not available'
    };
  }
});

// Session persistence handlers
ipcMain.handle('save-session', async (event, sessionData) => {
  try {
    await fs.writeFile(SESSION_FILE, JSON.stringify(sessionData, null, 2));
    return { success: true };
  } catch (error) {
    console.error('Error saving session:', error);
    return { success: false, error: error.message };
  }
});

ipcMain.handle('load-session', async (event) => {
  try {
    const data = await fs.readFile(SESSION_FILE, 'utf8');
    return { success: true, data: JSON.parse(data) };
  } catch (error) {
    // File doesn't exist or is corrupted - this is normal for first run
    return { success: false, error: 'No saved session found' };
  }
});

ipcMain.handle('clear-session', async (event) => {
  try {
    await fs.unlink(SESSION_FILE);
    return { success: true };
  } catch (error) {
    // File doesn't exist - that's fine
    return { success: true };
  }
});

// Enhanced error handling with retry logic
async function makeApiCall(url, options = {}, retries = 3) {
  for (let i = 0; i < retries; i++) {
    try {
      const response = await axios(url, {
        timeout: 60000, // 60 second timeout for LLM responses
        ...options
      });
      return { success: true, data: response.data };
    } catch (error) {
      console.error(`API call attempt ${i + 1} failed:`, error.message);
      
      if (i === retries - 1) {
        // Last attempt failed
        return {
          success: false,
          error: error.response?.data?.detail || error.message || 'Network error',
          code: error.response?.status || 'NETWORK_ERROR'
        };
      }
      
      // Wait before retry (exponential backoff)
      await new Promise(resolve => setTimeout(resolve, Math.pow(2, i) * 1000));
    }
  }
}

// Update existing handlers to use enhanced error handling
ipcMain.handle('send-message-enhanced', async (event, message, sessionId) => {
  return await makeApiCall(`${API_BASE_URL}/chat/message`, {
    method: 'POST',
    data: { message, session_id: sessionId }
  });
});

ipcMain.handle('create-session-enhanced', async (event) => {
  return await makeApiCall(`${API_BASE_URL}/chat/session/new`, {
    method: 'POST',
    data: {
      user_id: null,
      initial_context: {}
    }
  });
});

ipcMain.handle('get-chat-history-enhanced', async (event, sessionId) => {
  return await makeApiCall(`${API_BASE_URL}/chat/history?session_id=${sessionId}`);
});

ipcMain.handle('check-health-enhanced', async (event) => {
  return await makeApiCall(`${API_BASE_URL}/system/health`);
});

// Document handlers
ipcMain.handle('upload-document', async (event, fileData, fileName, fileType) => {
  try {
    const FormData = require('form-data');
    const form = new FormData();
    
    // Convert Uint8Array to Buffer if needed
    const buffer = fileData instanceof Uint8Array ? Buffer.from(fileData) : fileData;
    
    form.append('file', buffer, {
      filename: fileName,
      contentType: fileType
    });

    const response = await axios.post(`${API_BASE_URL}/documents/upload`, form, {
      headers: {
        ...form.getHeaders(),
      },
      timeout: 60000 // 60 seconds for file upload
    });

    return { success: true, data: response.data };
  } catch (error) {
    console.error('Document upload error:', error);
    return { 
      success: false, 
      error: error.response?.data?.detail || error.message || 'Upload failed' 
    };
  }
});

ipcMain.handle('list-documents', async (event, userId = null) => {
  const url = userId ? `${API_BASE_URL}/documents/list?user_id=${userId}` : `${API_BASE_URL}/documents/list`;
  return await makeApiCall(url);
});

ipcMain.handle('analyze-document', async (event, documentId, analysisType = 'summary') => {
  return await makeApiCall(`${API_BASE_URL}/documents/analyze/${documentId}`, {
    method: 'POST',
    data: { analysis_type: analysisType }
  });
});

ipcMain.handle('delete-document', async (event, documentId) => {
  return await makeApiCall(`${API_BASE_URL}/documents/delete/${documentId}`, {
    method: 'DELETE'
  });
});

ipcMain.handle('get-document-info', async (event, documentId) => {
  return await makeApiCall(`${API_BASE_URL}/documents/info/${documentId}`);
});
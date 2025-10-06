const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire object
contextBridge.exposeInMainWorld('electronAPI', {
  // Original API methods (for backward compatibility)
  sendMessage: (message, sessionId) => ipcRenderer.invoke('send-message', message, sessionId),
  createSession: () => ipcRenderer.invoke('create-session'),
  getChatHistory: (sessionId) => ipcRenderer.invoke('get-chat-history', sessionId),
  checkHealth: () => ipcRenderer.invoke('check-health'),
  
  // Enhanced API methods with better error handling
  sendMessageEnhanced: (message, sessionId) => ipcRenderer.invoke('send-message-enhanced', message, sessionId),
  createSessionEnhanced: () => ipcRenderer.invoke('create-session-enhanced'),
  getChatHistoryEnhanced: (sessionId) => ipcRenderer.invoke('get-chat-history-enhanced', sessionId),
  checkHealthEnhanced: () => ipcRenderer.invoke('check-health-enhanced'),
  
  // Session persistence
  saveSession: (sessionData) => ipcRenderer.invoke('save-session', sessionData),
  loadSession: () => ipcRenderer.invoke('load-session'),
  clearSession: () => ipcRenderer.invoke('clear-session'),
  
  // Document operations
  uploadDocument: (fileBuffer, fileName, fileType) => ipcRenderer.invoke('upload-document', fileBuffer, fileName, fileType),
  listDocuments: (userId) => ipcRenderer.invoke('list-documents', userId),
  analyzeDocument: (documentId, analysisType) => ipcRenderer.invoke('analyze-document', documentId, analysisType),
  deleteDocument: (documentId) => ipcRenderer.invoke('delete-document', documentId),
  getDocumentInfo: (documentId) => ipcRenderer.invoke('get-document-info', documentId)
});
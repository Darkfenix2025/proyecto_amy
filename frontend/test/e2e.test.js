// End-to-end tests for frontend-backend communication
// These tests verify the complete integration between the Electron frontend and FastAPI backend

const axios = require('axios');

// Test configuration
const API_BASE_URL = 'http://localhost:8000';
const TEST_TIMEOUT = 30000; // 30 seconds

describe('Frontend-Backend Integration Tests', () => {
  let testSessionId = null;

  beforeAll(async () => {
    // Wait for backend to be ready
    await waitForBackend();
  }, TEST_TIMEOUT);

  afterAll(async () => {
    // Cleanup test session if created
    if (testSessionId) {
      try {
        // Note: Add cleanup endpoint to backend if needed
        console.log('Test session cleanup:', testSessionId);
      } catch (error) {
        console.log('Cleanup error (expected):', error.message);
      }
    }
  });

  test('should connect to backend health endpoint', async () => {
    const response = await axios.get(`${API_BASE_URL}/system/health`);
    expect(response.status).toBe(200);
    expect(response.data).toHaveProperty('status');
  }, TEST_TIMEOUT);

  test('should create a new session', async () => {
    const response = await axios.post(`${API_BASE_URL}/chat/session/new`);
    expect(response.status).toBe(200);
    expect(response.data).toHaveProperty('session_id');
    expect(typeof response.data.session_id).toBe('string');
    
    testSessionId = response.data.session_id;
  }, TEST_TIMEOUT);

  test('should send a message and receive response', async () => {
    if (!testSessionId) {
      throw new Error('No test session available');
    }

    const testMessage = 'Hola, este es un mensaje de prueba';
    const response = await axios.post(`${API_BASE_URL}/chat/message`, {
      message: testMessage,
      session_id: testSessionId
    });

    expect(response.status).toBe(200);
    expect(response.data).toHaveProperty('response');
    expect(typeof response.data.response).toBe('string');
    expect(response.data.response.length).toBeGreaterThan(0);
  }, TEST_TIMEOUT);

  test('should retrieve chat history', async () => {
    if (!testSessionId) {
      throw new Error('No test session available');
    }

    const response = await axios.get(`${API_BASE_URL}/chat/history?session_id=${testSessionId}`);
    expect(response.status).toBe(200);
    expect(response.data).toHaveProperty('conversations');
    expect(Array.isArray(response.data.conversations)).toBe(true);
    expect(response.data.conversations.length).toBeGreaterThan(0);
  }, TEST_TIMEOUT);

  test('should handle invalid session ID gracefully', async () => {
    const invalidSessionId = 'invalid-session-id';
    
    try {
      await axios.post(`${API_BASE_URL}/chat/message`, {
        message: 'Test message',
        session_id: invalidSessionId
      });
      // Should not reach here
      expect(true).toBe(false);
    } catch (error) {
      expect(error.response.status).toBeGreaterThanOrEqual(400);
    }
  }, TEST_TIMEOUT);

  test('should handle empty message gracefully', async () => {
    if (!testSessionId) {
      throw new Error('No test session available');
    }

    try {
      await axios.post(`${API_BASE_URL}/chat/message`, {
        message: '',
        session_id: testSessionId
      });
      // Should not reach here
      expect(true).toBe(false);
    } catch (error) {
      expect(error.response.status).toBeGreaterThanOrEqual(400);
    }
  }, TEST_TIMEOUT);

  test('should handle concurrent requests', async () => {
    if (!testSessionId) {
      throw new Error('No test session available');
    }

    const promises = [];
    for (let i = 0; i < 3; i++) {
      promises.push(
        axios.post(`${API_BASE_URL}/chat/message`, {
          message: `Mensaje concurrente ${i + 1}`,
          session_id: testSessionId
        })
      );
    }

    const responses = await Promise.all(promises);
    responses.forEach(response => {
      expect(response.status).toBe(200);
      expect(response.data).toHaveProperty('response');
    });
  }, TEST_TIMEOUT);
});

describe('Error Handling Tests', () => {
  test('should handle network timeouts', async () => {
    // Create axios instance with very short timeout
    const shortTimeoutAxios = axios.create({
      timeout: 1 // 1ms timeout
    });

    try {
      await shortTimeoutAxios.get(`${API_BASE_URL}/system/health`);
      // Should not reach here
      expect(true).toBe(false);
    } catch (error) {
      expect(error.code).toBe('ECONNABORTED');
    }
  });

  test('should handle server unavailable', async () => {
    const wrongPortAxios = axios.create({
      baseURL: 'http://localhost:9999', // Wrong port
      timeout: 5000
    });

    try {
      await wrongPortAxios.get('/system/health');
      // Should not reach here
      expect(true).toBe(false);
    } catch (error) {
      expect(error.code).toBe('ECONNREFUSED');
    }
  });
});

describe('Session Persistence Tests', () => {
  test('should maintain session across multiple requests', async () => {
    // Create session
    const sessionResponse = await axios.post(`${API_BASE_URL}/chat/session/new`);
    const sessionId = sessionResponse.data.session_id;

    // Send multiple messages
    const messages = ['Primer mensaje', 'Segundo mensaje', 'Tercer mensaje'];
    
    for (const message of messages) {
      const response = await axios.post(`${API_BASE_URL}/chat/message`, {
        message,
        session_id: sessionId
      });
      expect(response.status).toBe(200);
    }

    // Check history
    const historyResponse = await axios.get(`${API_BASE_URL}/chat/history?session_id=${sessionId}`);
    expect(historyResponse.data.conversations.length).toBe(messages.length);
  }, TEST_TIMEOUT);
});

// Helper functions
async function waitForBackend(maxAttempts = 10, delay = 2000) {
  for (let i = 0; i < maxAttempts; i++) {
    try {
      await axios.get(`${API_BASE_URL}/system/health`, { timeout: 5000 });
      console.log('Backend is ready');
      return;
    } catch (error) {
      console.log(`Waiting for backend... attempt ${i + 1}/${maxAttempts}`);
      if (i === maxAttempts - 1) {
        throw new Error('Backend not available after maximum attempts');
      }
      await new Promise(resolve => setTimeout(resolve, delay));
    }
  }
}

// Performance tests
describe('Performance Tests', () => {
  test('should respond to health check within reasonable time', async () => {
    const startTime = Date.now();
    await axios.get(`${API_BASE_URL}/system/health`);
    const responseTime = Date.now() - startTime;
    
    expect(responseTime).toBeLessThan(5000); // Should respond within 5 seconds
  });

  test('should handle message processing within reasonable time', async () => {
    const sessionResponse = await axios.post(`${API_BASE_URL}/chat/session/new`);
    const sessionId = sessionResponse.data.session_id;

    const startTime = Date.now();
    await axios.post(`${API_BASE_URL}/chat/message`, {
      message: 'Mensaje de prueba de rendimiento',
      session_id: sessionId
    });
    const responseTime = Date.now() - startTime;
    
    expect(responseTime).toBeLessThan(30000); // Should respond within 30 seconds
  }, TEST_TIMEOUT);
});
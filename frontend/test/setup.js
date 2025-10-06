// Jest setup file for Amnesia Cero frontend tests

// Global test configuration
global.console = {
  ...console,
  // Suppress console.log in tests unless needed
  log: process.env.NODE_ENV === 'test' ? jest.fn() : console.log,
  error: console.error,
  warn: console.warn,
  info: console.info,
  debug: console.debug,
};

// Mock Electron APIs for unit tests
global.mockElectronAPI = {
  sendMessage: jest.fn(),
  createSession: jest.fn(),
  getChatHistory: jest.fn(),
  checkHealth: jest.fn(),
  sendMessageEnhanced: jest.fn(),
  createSessionEnhanced: jest.fn(),
  getChatHistoryEnhanced: jest.fn(),
  checkHealthEnhanced: jest.fn(),
  saveSession: jest.fn(),
  loadSession: jest.fn(),
  clearSession: jest.fn()
};

// Mock window.electronAPI for unit tests
Object.defineProperty(global, 'window', {
  value: {
    electronAPI: global.mockElectronAPI
  },
  writable: true
});

// Setup DOM environment for unit tests
const { JSDOM } = require('jsdom');

if (typeof document === 'undefined') {
  const dom = new JSDOM('<!DOCTYPE html><html><body></body></html>', {
    url: 'http://localhost',
    pretendToBeVisual: true,
    resources: 'usable'
  });

  global.document = dom.window.document;
  global.window = dom.window;
  global.navigator = dom.window.navigator;
}

// Test utilities
global.testUtils = {
  // Helper to create mock API responses
  createMockResponse: (success = true, data = {}, error = null) => ({
    success,
    data: success ? data : undefined,
    error: success ? undefined : error
  }),

  // Helper to wait for async operations
  waitFor: (ms) => new Promise(resolve => setTimeout(resolve, ms)),

  // Helper to create DOM elements for testing
  createElement: (tag, attributes = {}, textContent = '') => {
    const element = document.createElement(tag);
    Object.entries(attributes).forEach(([key, value]) => {
      element.setAttribute(key, value);
    });
    if (textContent) {
      element.textContent = textContent;
    }
    return element;
  }
};

// Cleanup after each test
afterEach(() => {
  // Reset all mocks
  jest.clearAllMocks();
  
  // Clear DOM
  if (document.body) {
    document.body.innerHTML = '';
  }
});
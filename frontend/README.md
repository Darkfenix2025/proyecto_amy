# Amnesia Cero Frontend

Electron-based desktop application for the Amnesia Cero conversational AI system.

## Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Make sure the backend server is running on `http://localhost:8000`

3. Run the application:
```bash
npm start
```

For development with DevTools:
```bash
npm run dev
```

## Features

- Clean, responsive chat interface
- Real-time connection status monitoring
- Session management
- Error handling with user-friendly messages
- Auto-resizing message input
- Message history display
- Loading indicators

## Architecture

- **main.js**: Main Electron process, handles window creation and IPC
- **preload.js**: Secure bridge between main and renderer processes
- **renderer/**: Frontend UI files
  - **index.html**: Main chat interface
  - **styles.css**: Responsive styling
  - **app.js**: Chat functionality and API communication

## API Integration

The frontend communicates with the FastAPI backend through:
- `POST /chat/message` - Send messages
- `POST /chat/session/new` - Create new sessions
- `GET /chat/history` - Get chat history
- `GET /system/health` - Health checks
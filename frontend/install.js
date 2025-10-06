#!/usr/bin/env node

// Installation script for Amnesia Cero Frontend
const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

console.log('🚀 Installing Amnesia Cero Frontend...\n');

// Check if Node.js version is compatible
const nodeVersion = process.version;
const majorVersion = parseInt(nodeVersion.slice(1).split('.')[0]);

if (majorVersion < 16) {
  console.error('❌ Error: Node.js version 16 or higher is required');
  console.error(`   Current version: ${nodeVersion}`);
  process.exit(1);
}

console.log(`✅ Node.js version: ${nodeVersion}`);

// Install dependencies
try {
  console.log('📦 Installing dependencies...');
  execSync('npm install', { stdio: 'inherit' });
  console.log('✅ Dependencies installed successfully\n');
} catch (error) {
  console.error('❌ Failed to install dependencies');
  console.error(error.message);
  process.exit(1);
}

// Check if backend is running
console.log('🔍 Checking backend connection...');
const axios = require('axios');

async function checkBackend() {
  try {
    const response = await axios.get('http://localhost:8000/system/health', {
      timeout: 5000
    });
    console.log('✅ Backend is running and accessible');
    return true;
  } catch (error) {
    console.log('⚠️  Backend not currently running');
    console.log('   Make sure to start the backend server before using the app');
    console.log('   Expected backend URL: http://localhost:8000');
    return false;
  }
}

// Create user data directory
const userDataPath = path.join(require('os').homedir(), '.amnesia-cero');
if (!fs.existsSync(userDataPath)) {
  fs.mkdirSync(userDataPath, { recursive: true });
  console.log(`✅ Created user data directory: ${userDataPath}`);
}

// Run setup
(async () => {
  await checkBackend();
  
  console.log('\n🎉 Installation completed!');
  console.log('\nNext steps:');
  console.log('1. Make sure the backend server is running on http://localhost:8000');
  console.log('2. Run the application with: npm start');
  console.log('3. For development mode: npm run dev');
  console.log('4. To run tests: npm test');
  console.log('\nFor more information, see README.md');
})();
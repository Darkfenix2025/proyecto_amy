@echo off
title Amnesia Cero - Frontend

echo ========================================
echo    🖥️  Amnesia Cero - Frontend
echo ========================================
echo.

echo 🔍 Verificando conexión al backend...
python scripts/check_backend.py

if %errorlevel% neq 0 (
    echo.
    echo 🔧 Para iniciar el backend, ejecuta:
    echo    python -m amnesia_cero.api.server
    echo.
    echo 🚀 O usa el script completo:
    echo    start_complete_system.bat
    pause
    exit /b 1
)

echo.
echo 🖥️  Iniciando aplicación Electron...
cd frontend
npm start
cd ..
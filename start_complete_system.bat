@echo off
title Amnesia Cero - Sistema Completo

echo ========================================
echo    🧠 Amnesia Cero - AI con Memoria
echo ========================================
echo.

echo 🔍 Verificando sistema...
python scripts/final_verification.py
if %errorlevel% neq 0 (
    echo.
    echo ❌ Verificación falló. Ejecuta 'python scripts/deploy.py' primero.
    pause
    exit /b 1
)

echo.
echo 🚀 Iniciando sistema completo...
echo.

REM Iniciar backend en una nueva ventana
echo 📡 Iniciando servidor backend...
start "Amnesia Cero Backend" cmd /k "echo 🔧 Backend Server && echo Servidor disponible en: http://localhost:8000 && echo Documentación API: http://localhost:8000/docs && echo. && python -m amnesia_cero.api.server"

REM Esperar un poco para que el backend inicie
echo ⏳ Esperando que el backend inicie...
timeout /t 5 /nobreak > nul

REM Verificar que el backend esté funcionando
python scripts/check_backend.py

if %errorlevel% neq 0 (
    echo.
    echo ❌ El backend no se pudo iniciar correctamente.
    echo 💡 Verifica que no haya otro proceso usando el puerto 8000.
    pause
    exit /b 1
)

REM Iniciar frontend
echo.
echo 🖥️  Iniciando aplicación Electron...
cd frontend
start "Amnesia Cero Frontend" npm start
cd ..

echo.
echo ✅ Sistema iniciado correctamente!
echo.
echo 📱 Aplicación Electron: Se abrirá automáticamente
echo 🌐 Interfaz web: http://localhost:8000
echo 📚 API Docs: http://localhost:8000/docs
echo.
echo ⏹️  Para detener el sistema:
echo    - Cierra la aplicación Electron
echo    - Presiona Ctrl+C en la ventana del backend
echo.
echo 🎉 ¡Disfruta de tu asistente de IA con memoria perfecta!
pause
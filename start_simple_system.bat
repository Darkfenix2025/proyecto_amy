@echo off
title Amnesia Cero - Sistema Simplificado

echo ========================================
echo    🧠 Amnesia Cero - Sistema Simplificado
echo ========================================
echo.

echo 🧹 Limpiando procesos anteriores...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im node.exe >nul 2>&1
timeout /t 2 /nobreak > nul

echo 📡 Iniciando servidor backend (solo Gemini)...
start "Amnesia Cero Backend" cmd /c "echo 🔧 Backend Simplificado && echo ⚡ Usando solo Gemini para máxima estabilidad && echo Servidor: http://localhost:8000 && echo. && python -m amnesia_cero.api.server && echo. && echo ❌ Backend terminado - presiona cualquier tecla && pause"

echo ⏳ Esperando que el backend inicie...
timeout /t 8 /nobreak > nul

echo 🔍 Verificando conexión...
python scripts/check_backend.py
if %errorlevel% neq 0 (
    echo ❌ Backend no disponible
    pause
    exit /b 1
)

echo ✅ Backend conectado correctamente

echo.
echo 🖥️  Iniciando aplicación Electron...
cd frontend
start "Amnesia Cero Frontend" cmd /c "npm start && echo. && echo ❌ Frontend terminado - presiona cualquier tecla && pause"
cd ..

echo.
echo ✅ Sistema simplificado iniciado!
echo.
echo 📱 Aplicación Electron: Se abrirá automáticamente
echo 🌐 Interfaz web: http://localhost:8000
echo 📚 API Docs: http://localhost:8000/docs
echo.
echo ⚡ CONFIGURACIÓN SIMPLIFICADA:
echo    - Solo Gemini (más rápido y estable)
echo    - Memoria persistente activada
echo    - Sin timeouts complejos
echo    - Optimizado para Windows
echo.
echo ⏹️  Para detener: Cierra todas las ventanas o ejecuta stop_system.bat
echo.
echo 🎉 ¡Sistema listo para usar!

echo.
echo Presiona cualquier tecla para detener el sistema completo...
pause

echo.
echo 🧹 Deteniendo todos los procesos...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im node.exe >nul 2>&1

echo ✅ Sistema detenido completamente.
timeout /t 2 /nobreak > nul
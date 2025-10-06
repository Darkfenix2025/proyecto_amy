@echo off
title Amnesia Cero - Sistema Optimizado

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
echo 🚀 Iniciando sistema optimizado...
echo.

REM Limpiar procesos anteriores
echo 🧹 Limpiando procesos anteriores...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im node.exe >nul 2>&1
timeout /t 2 /nobreak > nul

REM Crear archivo PID para tracking
echo %date% %time% > amnesia_cero.pid

REM Iniciar backend con timeout y mejor manejo de errores
echo 📡 Iniciando servidor backend optimizado...
start "Amnesia Cero Backend" cmd /c "echo 🔧 Backend Server Optimizado && echo Servidor: http://localhost:8000 && echo API Docs: http://localhost:8000/docs && echo. && echo ⚠️  IMPORTANTE: Usa Gemini por defecto para mejor rendimiento && echo. && python -m amnesia_cero.api.server && echo. && echo ❌ Backend terminado - presiona cualquier tecla && pause"

REM Esperar que el backend inicie
echo ⏳ Esperando que el backend inicie (optimizado)...
timeout /t 8 /nobreak > nul

REM Verificar backend con reintentos
echo 🔍 Verificando conexión al backend...
set /a attempts=0
:check_backend
set /a attempts+=1
echo ⏳ Intento %attempts%/10...

python scripts/check_backend.py >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Backend conectado correctamente
    goto backend_ready
)

if %attempts% lss 10 (
    timeout /t 3 /nobreak > nul
    goto check_backend
)

echo ❌ El backend no se pudo conectar después de 10 intentos.
echo 💡 Verifica que no haya conflictos de puerto o problemas de configuración.
pause
exit /b 1

:backend_ready

REM Iniciar frontend
echo.
echo 🖥️  Iniciando aplicación Electron...
cd frontend
start "Amnesia Cero Frontend" cmd /c "npm start && echo. && echo ❌ Frontend terminado - presiona cualquier tecla && pause"
cd ..

echo.
echo ✅ Sistema iniciado correctamente!
echo.
echo 📱 Aplicación Electron: Se abrirá automáticamente
echo 🌐 Interfaz web: http://localhost:8000
echo 📚 API Docs: http://localhost:8000/docs
echo.
echo ⚡ OPTIMIZACIONES APLICADAS:
echo    - Gemini por defecto (más rápido que Ollama)
echo    - Timeouts agresivos (15s máximo)
echo    - Compresión de memoria cada 10k tokens
echo    - Extracción inteligente de perfil
echo.
echo ⏹️  Para detener el sistema:
echo    - Cierra TODAS las ventanas de comando
echo    - O ejecuta: taskkill /f /im python.exe
echo    - O ejecuta: taskkill /f /im node.exe
echo.
echo 🎉 ¡Disfruta de tu asistente de IA optimizado!

REM Esperar a que el usuario termine
echo.
echo Presiona cualquier tecla para detener el sistema completo...
pause

REM Limpiar procesos al salir
echo.
echo 🧹 Deteniendo todos los procesos...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im node.exe >nul 2>&1
del amnesia_cero.pid >nul 2>&1

echo ✅ Sistema detenido completamente.
timeout /t 2 /nobreak > nul
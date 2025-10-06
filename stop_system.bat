@echo off
title Detener Amnesia Cero

echo ========================================
echo    🛑 Deteniendo Amnesia Cero
echo ========================================
echo.

echo 🧹 Terminando procesos de Python...
taskkill /f /im python.exe
echo.

echo 🧹 Terminando procesos de Node.js...
taskkill /f /im node.exe
echo.

echo 🧹 Liberando puerto 8000...
for /f "tokens=5" %%a in ('netstat -aon ^| find ":8000" ^| find "LISTENING"') do (
    echo Terminando proceso en puerto 8000 (PID: %%a)
    taskkill /f /pid %%a
)
echo.

echo 🧹 Limpiando archivos temporales...
del amnesia_cero.pid >nul 2>&1
echo.

echo ✅ Sistema detenido completamente.
echo.
pause
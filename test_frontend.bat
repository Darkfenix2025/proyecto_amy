@echo off
title Amnesia Cero - Test Frontend

echo ========================================
echo    🖥️  Probando Frontend Electron
echo ========================================
echo.

echo 🔍 Verificando frontend...
cd frontend

echo 📦 Verificando dependencias...
if not exist "node_modules" (
    echo ❌ Dependencias no instaladas
    echo 📥 Instalando dependencias...
    npm install
    if %errorlevel% neq 0 (
        echo ❌ Error instalando dependencias
        pause
        exit /b 1
    )
)

echo ✅ Dependencias verificadas

echo.
echo 🚀 Iniciando aplicación Electron...
echo 💡 La aplicación se abrirá en una nueva ventana
echo 🔗 Intentará conectar al backend en http://localhost:8000
echo.
echo ⚠️  Si el backend no está ejecutándose, verás errores de conexión
echo    (esto es normal para esta prueba)
echo.

npm start

cd ..
echo.
echo ✅ Prueba del frontend completada
pause
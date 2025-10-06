@echo off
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
echo 🚀 Iniciando servidor API...
echo 📡 El servidor estará disponible en: http://localhost:8000
echo 📚 Documentación API en: http://localhost:8000/docs
echo.
echo ⏹️  Presiona Ctrl+C para detener el servidor
echo.

python -m amnesia_cero.api.server

echo.
echo 👋 ¡Hasta luego!
pause
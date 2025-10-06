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
start "Amnesia Cero Backend" cmd /k "echo 🔧 Backend Server && echo Servidor disponible en: http://127.0.0.1:8000 && echo Documentación API: http://127.0.0.1:8000/docs && echo. && python -m amnesia_cero.api.server"

REM Esperar un poco para que el backend inicie
echo ⏳ Esperando que el backend inicie...
timeout /t 8 /nobreak > nul

REM Verificar que el backend esté funcionando
echo 🔍 Verificando conexión al backend...
python -c "
import requests
import time
import sys

print('Verificando backend...')
for i in range(5):
    try:
        response = requests.get('http://127.0.0.1:8000/', timeout=5)
        if response.status_code == 200:
            print('✅ Backend conectado correctamente')
            sys.exit(0)
    except:
        pass
    
    print(f'⏳ Intento {i+1}/5...')
    time.sleep(2)

print('❌ No se pudo conectar al backend')
sys.exit(1)
"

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
echo 🌐 Interfaz web: http://127.0.0.1:8000
echo 📚 API Docs: http://127.0.0.1:8000/docs
echo.
echo 🔧 Estado de conexión:
echo    - Backend: ✅ Funcionando
echo    - Frontend: ✅ Conectando al backend
echo    - API: ✅ Respondiendo
echo.
echo ⏹️  Para detener el sistema:
echo    - Cierra la aplicación Electron
echo    - Presiona Ctrl+C en la ventana del backend
echo.
echo 🎉 ¡Disfruta de tu asistente de IA con memoria perfecta!
echo.
echo 💡 Nota: Si ves errores de conexión iniciales en el frontend,
echo    es normal mientras el backend termina de inicializar.
pause
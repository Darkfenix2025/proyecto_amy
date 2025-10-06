# Diagnóstico del Problema con Mensajes Largos

## 🔍 Pasos para Diagnosticar el Error

### 1. Preparar el Sistema
```bash
# Asegúrate de que el backend esté ejecutándose
python -m amnesia_cero.api.server
```

### 2. Abrir el Frontend con DevTools
```bash
# En otra terminal
cd frontend
npm start
```

### 3. Abrir DevTools en Electron
- Una vez que se abra la aplicación Electron
- Presiona `F12` o `Ctrl+Shift+I` para abrir DevTools
- Ve a la pestaña "Console"

### 4. Probar Mensaje Largo
1. En la aplicación, escribe un mensaje de exactamente **1990-2000 caracteres**
2. Puedes usar este texto de prueba:

```
Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Voy a repetir este texto varias veces para alcanzar la longitud necesaria. Este es un mensaje de prueba muy largo para reproducir el error que ocurre cerca de los 2000 caracteres. Final.
```

### 5. Observar los Logs
Cuando envíes el mensaje, observa en la consola de DevTools:

#### Logs Esperados (Funcionamiento Correcto):
```
Sending message length: 1999
Response received: {success: true, hasData: true, ...}
Adding long message to chat: 150 characters
```

#### Logs de Error (Si hay problema):
```
Failed to send message: Error: Cannot read properties of undefined (reading 'replace')
Error details: {message: "...", messageLength: 1999}
```

### 6. Información a Reportar
Si ves el error, reporta:

1. **Longitud exacta del mensaje** que causa el error
2. **Mensaje de error completo** de la consola
3. **Logs de "Response received"** (si aparecen)
4. **Cualquier otro error** en la consola

### 7. Pruebas Adicionales
Si el error ocurre, prueba también:

- Mensaje de 1900 caracteres
- Mensaje de 1950 caracteres  
- Mensaje de 1999 caracteres
- Mensaje de exactamente 2000 caracteres

Anota en qué longitud exacta comienza el problema.

## 🛠️ Posibles Soluciones

### Si el error es "Cannot read properties of undefined (reading 'replace')":

1. **Problema en la respuesta del backend**:
   - El campo `assistant_response` llega como `undefined`
   - Solución: Verificar formato de respuesta del backend

2. **Problema en el procesamiento del frontend**:
   - Error en la función `addMessageToChat`
   - Solución: Mejorar validación de contenido

3. **Problema con caracteres especiales**:
   - Caracteres que rompen el procesamiento
   - Solución: Sanitizar contenido antes de procesar

### Si el error es de timeout o conexión:

1. **Mensaje demasiado largo para el servidor**:
   - Aumentar timeout en el frontend
   - Verificar límites del backend

2. **Problema de memoria en Electron**:
   - Optimizar procesamiento de mensajes largos
   - Implementar chunking para mensajes muy largos

## 📝 Notas Técnicas

- El límite de `maxlength="2000"` en el textarea puede estar causando problemas de validación
- El backend maneja correctamente mensajes de 2000+ caracteres
- El problema parece estar específicamente en el frontend
- Los logs mejorados deberían ayudar a identificar el punto exacto del fallo

## 🚀 Próximos Pasos

Una vez que identifiques el error exacto con los logs, podremos:

1. Implementar la solución específica
2. Agregar validación preventiva
3. Mejorar el manejo de mensajes largos
4. Optimizar el rendimiento para textos largos
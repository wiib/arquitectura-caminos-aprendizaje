# Intento abortado: clave del proveedor vencida (2026-11-30, 12:23)

- **Protocolo:** [`SERVER_REFORMULATION_PROTOCOL.md`](../../../../thesis/SERVER_REFORMULATION_PROTOCOL.md) v1.0.
- **Qué pasó:** la sesión con la semilla 42 corrió completa (45 casos) y las 45 llamadas devolvieron 503. La traza de
  cada una dice `CLOUD FAILED AuthenticationError` (BACK sin configurar). Una consulta sin costo al proveedor
  (`models.retrieve`) respondió 401 `expired_secret_key`: la clave de OpenAI del `.env` local había vencido. La
  configuración era la prevista: `openai:gpt-6-luna` en `https://api.openai.com/v1`.
- **Consecuencia:** el intento **no entra en la muestra** (desviación del 2026-11-30 en la §8 del protocolo). Mide una
  credencial vencida, no la ruta. La sesión se repite completa con una clave válida, y antes de cada sesión se
  comprueba la autenticación sin costo.
- **Sin costo:** el proveedor no cobra las llamadas rechazadas por autenticación.
- **Archivos:** `edge_reformulacion_servidor_sesion_prueba403_*.csv` (la comprobación del 403 del paso 3, fuera de la
  muestra: 118 ms y ninguna llamada al modelo), `edge_reformulacion_servidor_sesion_semilla42_*.csv` (el intento) y
  `servidor_uvicorn.log`.
- **Condiciones al inicio:** batería 69 %, USB conectado, Wi-Fi «CNT_ALMACEN_KRAFTTEX 5_g» con RSSI −74 dBm, modo avión
  y datos móviles apagados, pantalla encendida y desbloqueada, RTT HTTP al servidor de 29 a 47 ms (10 peticiones).
  Servidor en `192.168.100.40:8000`, código de clase de la corrida, rama `feature/reformulacion-servidor-telefono`
  sobre `cf4a5a4` con cambios sin confirmar. SHA-256 del APK: `8301ec6d…6d92b`; del APK de pruebas: `6ec0ce52…1de7`.

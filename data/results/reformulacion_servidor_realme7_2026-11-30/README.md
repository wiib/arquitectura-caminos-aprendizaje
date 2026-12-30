# Reformulación en el servidor desde el Realme 7 (2026-11-30)

- **Protocolo:** [`SERVER_REFORMULATION_PROTOCOL.md`](../../../thesis/SERVER_REFORMULATION_PROTOCOL.md) v1.0, congelado
  antes de recolectar; el compañero y el tutor lo aceptaron sin cambios (2026-11-30).
- **Plan:** `PLAN-reformulacion-servidor.md`,
  F5 (`RN-D10`, `RN-D11`).
- **Pregunta:** con Wi-Fi y sin modelo local cargado, ¿cuántas reformulaciones que la app pide al servidor llegan
  aceptadas por las salvaguardas, cuántas en 8 s y cuánto tardan?
- **Resultado (90 casos, dos sesiones):** se aceptaron 87 de 90 (96,7 %; IC 95 % 90,7–98,9 %), y 86 de 90 llegaron en
  8 s o menos (95,6 %; IC 95 % 89,1–98,3 %). Por sesión, 42 y 44 de 45 en 8 s, de modo que `RS-P2` llega a 0,90 en
  ambas. La latencia total tuvo una mediana de 3 178 ms, un p90 de 5 382 ms y un máximo de 10 026 ms; casi toda es del
  servidor (mediana 3 093 ms), y la red y la app suman una mediana de 119 ms. La plantilla estuvo lista en 13 ms como
  máximo. Costo informado por el servidor para las 87 aceptadas: USD 0,013918.
- **Alcance:** L2 descriptivo. Un teléfono, una red local, un modelo (GPT6 Luna) y un día. No evalúa la calidad de
  las reformulaciones: las salvaguardas solo comprueban reglas deterministas.

## 1. Entorno

| Elemento | Valor |
| :--- | :--- |
| Teléfono | Realme 7 (RMX2151, Android 12), USB conectado para `adb`. |
| Red | Teléfono y PC en la misma Wi-Fi, con RSSI −74 dBm; modo avión y datos móviles apagados. RTT HTTP al servidor: mediana de 53,5 ms y máximo de 207 ms en la sesión 1, y de 35 y 46 ms en la sesión 2 (10 peticiones `GET /health`). |
| Servidor | `uvicorn` en el PC (`192.168.100.40:8000`), almacenamiento temporal nuevo, un curso de la corrida. BACK sin configurar; NUBE `openai:gpt-6-luna`, prompt `feedback-reformulation-v1`, `REFORMULATION_TIMEOUT_SECONDS` = 30. |
| App | Instrumento `ServerReformulationDeviceTest`, con el modelo local sin cargar, modo inteligente forzado y cota de 70 s. Rama `feature/reformulacion-servidor-telefono` sobre `cf4a5a4`, con cambios sin confirmar; SHA-256 de los APK en `bitacora.csv`. |

## 2. Resultados

Tabla completa en [`analisis/resumen.md`](analisis/resumen.md) (`analizar_reformulacion_servidor.py`); detalle en
[`analisis/resumen.json`](analisis/resumen.json).

| Bloque | Aceptadas (`RS-P1`) | Aceptadas en 8 s (`RS-P2`) | Total: mediana / p90 / máx (ms) | Servidor: mediana / máx (ms) |
| :--- | :--- | :--- | :--- | :--- |
| Semilla 42 | 43/45 (95,6 %; 85,2–98,8 %) | 42/45 (93,3 %; 82,1–97,7 %) | 3 548 / 5 706 / 9 504 | 3 400 / 9 422 |
| Semilla 28617 | 44/45 (97,8 %; 88,4–99,6 %) | 44/45 (97,8 %; 88,4–99,6 %) | 2 948 / 4 808 / 10 026 | 2 824 / 7 508 |
| Total | 87/90 (96,7 %; 90,7–98,9 %) | 86/90 (95,6 %; 89,1–98,3 %) | 3 178 / 5 382 / 10 026 | 3 093 / 9 422 |
| Sin el primer caso | 85/88 (96,6 %; 90,5–98,8 %) | 84/88 (95,5 %; 88,9–98,2 %) | 3 178 / 5 690 / 10 026 | 3 093 / 9 422 |

**Casos no aceptados o fuera de los 8 s:**

- Semilla 42, casos 8 y 26: HTTP 503, porque las salvaguardas del servidor rechazaron el texto de NUBE por R-GD01
  (45 y 46 palabras > 40). No había otro nivel al que escalar.
- Semilla 28617, caso 19: el teléfono cortó la conexión a los 10 017 ms (`SocketTimeoutException`). OkHttp corta la
  lectura a los 10 s por defecto y la cota de 70 s de la llamada no reemplaza ese límite. Es un defecto de la
  implementación de `RN-D10`. El proveedor sí respondió: el registro del servidor muestra 90 llamadas al proveedor,
  todas con 200, así que esa llamada se pagó sin entregar el texto. Se corrigió después de la corrida (lectura y
  escritura sin límite propio en `ServerReformulationClient.defaultClient`); el caso cuenta como no aceptado.
- Semilla 42, caso 18: aceptado a los 9 504 ms (servidor 9 422 ms). Con `RN-D10`, en la app este texto habría
  reemplazado a la plantilla después de los 8 s.

Tokens por caso aceptado: mediana de 196 de entrada y 239 de salida. Textos de 18 a 39 palabras, todos del nivel
NUBE (`CLOUD_FALLBACK`).

## 3. Desviaciones y límites

- El primer intento de la sesión con la semilla 42 falló por la clave vencida y quedó fuera de la muestra
  ([`intento_clave_vencida_20261130_1223/`](intento_clave_vencida_20261130_1223/README.md)).
- El RTT se midió con HTTP y no con ping, porque el cortafuegos del PC bloquea ICMP.
- El instrumento sigue la secuencia de `AppViewModel.submit`, pero no pasa por la pantalla del estudiante. La
  comprobación en la pantalla de la §5 del protocolo no se hizo.
- El servidor estaba en la red local. Uno desplegado agregaría la latencia de internet entre el teléfono y el
  servidor, que aquí no se mide.
- El costo de las tres llamadas no aceptadas no se informa: el servidor no devuelve el uso en un 503, y en el caso 19
  el teléfono no recibió la respuesta.

## 4. Archivos

`edge_reformulacion_servidor_sesion_semilla42_20261130_123106.csv` y `…semilla28617_20261130_123415.csv` (CSV del
teléfono), `bitacora.csv`, `servidor_uvicorn.log`, `analisis/`, `intento_clave_vencida_20261130_1223/` y
`SHA256SUMS`.

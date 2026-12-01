# Protocolo de la reformulación en el servidor desde el teléfono

- **Versión:** 1.0, **congelada antes de recolectar** (2026-11-30).
- **Origen:** el autor pidió definir este protocolo y autorizó correrlo el mismo día, con llamadas reales al proveedor
  (2026-11-30). El compañero y el tutor lo **aceptaron** después de la corrida (informado por el autor el 2026-11-30), sin cambios.
- **Ámbito:** la regla 7 de la enmienda de
  [ADR-017](../docs/08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md): con internet, si el modelo local
  no está disponible, la app pide la reformulación de la plantilla a `POST /api/v1/feedback/reformulation`. Desde
  `RN-D10` (2026-11-30) la app no corta esa llamada a los 8 s
  (PLAN-reformulacion-servidor.md).
- **Relación con el [protocolo del teléfono](EDGE_VIABILITY_PROTOCOL.md):** lo complementa y no lo cambia. Ese
  protocolo corre en modo avión y mide el modelo local (`T2`) y la plantilla (`T0`). Este mide el camino por el
  servidor, que aquel deja fuera (§5.4).
- **Relacionados:** `C-11`, `D-33` y `E-27` del plan de evidencia;
  [ADR-005](../docs/08_adrs/ADR-005-edge-back-cloud-execution-hierarchy.md),
  ADR-016; contrato §3.9 de
  [`01_cloud_generation_contracts.md`](../docs/04_llm_contracts/01_cloud_generation_contracts.md); humo del
  2026-11-26 ([`reformulacion_servidor_humo_2026-11-26`](../data/results/reformulacion_servidor_humo_2026-11-26/README.md)).

## 1. Pregunta

Con Wi-Fi, en un teléfono sin modelo local cargado, ¿cuántas de las reformulaciones que la app pide al servidor
llegan aceptadas por las salvaguardas, cuántas de ellas dentro de los 8 s desde que se muestra la plantilla y
cuánto tardan?

**Fuera de alcance:** la calidad pedagógica de las reformulaciones, la comparación con el modelo local, el nivel
BACK, los datos móviles, un servidor desplegado fuera de la red local, otros teléfonos u otros modelos y el costo a
escala.

## 2. Diseño

| Elemento | Valor |
| :--- | :--- |
| Unidad de análisis | El caso (ejercicio × opción) en una sesión. |
| Teléfono | Realme 7 (RMX2151, Android 12, `MemTotal` 7 651 MB), la referencia de gama alta del protocolo del teléfono. Es el teléfono disponible. Sin modelo local cargado, el hardware solo interviene al preparar la plantilla y en la red. |
| Módulo local | Sin cargar: la reformulación local queda en `STATIC_TEMPLATE_OFFLINE` y todos los casos escalan. Es la situación de los teléfonos donde ningún modelo se activó (`C-11`). Modo inteligente forzado (`DecisionOverride.ALWAYS_INTELLIGENT`), como en `T2`. |
| Casos | Los 45 del flujo de la app (15 ejercicios × 3 opciones, `TestBanks.kt`), los mismos de `T0` y `T2`. Intento `1 + (i mod 3)` según la posición, dominio 0,74 o 0,39 y tono de `TargetTone.of`, como en `T2`. |
| Sesiones | Dos, con el orden aleatorio de las semillas 42 y 28617 (las de `T2`). En total, 90 llamadas. |
| Servidor | `uvicorn` en el PC del autor, con almacenamiento temporal nuevo y un curso creado para la corrida (código de clase). BACK sin configurar, así que la traza lo omite. NUBE con `openai:gpt-6-luna` (ADR-016), temperatura 0,2, prompt `feedback-reformulation-v1` (huella `277d3b66f44b…`), `LLM_MAX_TOKENS_FEEDBACK` vacío y `REFORMULATION_TIMEOUT_SECONDS` = 30 (cota de seguridad). |
| Red | Teléfono y PC en la misma Wi-Fi. El teléfono llega al servidor por la red local y el servidor llega al proveedor por internet. Modo avión apagado y datos móviles desactivados. |
| App | La cota de la llamada es de 70 s (`ServerEscalation.CALL_CEILING_MS`) y no hay corte a los 8 s (`RN-D10`). El teléfono vuelve a validar el texto con `ReformulationGuardrails`. |

### 2.1 Condiciones de cada sesión

1. Batería ≥ 50 % al inicio, pantalla encendida durante la sesión (`DeviceTestActivity`) y sin otras apps abiertas. El
   cable USB queda conectado para `adb`. Se anota que alimenta el teléfono; esta medición no usa la batería.
2. Antes de cada sesión se registran el RSSI de la Wi-Fi y 10 pings del teléfono al PC (mediana y máximo).
3. No hay calentamiento. El primer caso de cada sesión cuenta, porque el estudiante también lo vive. El análisis de
   sensibilidad lo excluye (§3).
4. No hay reintentos. Un error de red, un 503 o un rechazo de las salvaguardas cuentan como caso no aceptado.
5. Una sesión interrumpida por una causa externa documentada (corte de la Wi-Fi o del servidor ajeno a la app) se
   repite, y se informan ambas.
6. **Tope de gasto:** la corrida se detiene si el costo estimado acumulado supera USD 0,10. Según el humo del
   2026-11-26, se esperan unos USD 0,01.

## 3. Métricas

| ID | Métrica | Definición |
| :--- | :--- | :--- |
| `RS-P1` | Aceptadas | Casos con HTTP 200 y texto aceptado por las salvaguardas del servidor y del teléfono, sobre los casos de la sesión. Con IC 95 % de Wilson. |
| `RS-P2` | Aceptadas en 8 s | Casos aceptados cuya latencia total es ≤ 8 000 ms, sobre los casos de la sesión. Con IC 95 % de Wilson. Es la ventana de ADR-017. |
| `RS-P3` | Latencia total | Del inicio de la preparación de la plantilla (`PreparedFeedback.startMs`) al texto validado en el teléfono. Se informan la mediana, el percentil 90 y el máximo. |
| `RS-S1` | Latencia en el servidor | `latency_ms` de la respuesta, y la diferencia entre la total y la del servidor (red y app). |
| `RS-S2` | Conmutación a plantilla | `plantilla_ms`, cuyo máximo debe ser ≤ 200 ms (regla 6). |
| `RS-S3` | Fallos | Conteo por tipo: HTTP, regla de las salvaguardas y error de red. |
| `RS-S4` | Tokens y costo | Tokens de entrada y salida y costo estimado por el servidor, por caso y en total. |

Cada métrica se informa por sesión, con la semilla y el rango entre sesiones, y en el total de las 90 llamadas. El
análisis de sensibilidad repite `RS-P2` y `RS-P3` sin el primer caso de cada sesión.

## 4. Referencia y redacción permitida (fijadas antes de recolectar)

- **Referencia:** 0,90, el umbral de `EV-G3` y `EV-G5` para el modelo local (ADR-017). Aquí no es una puerta y no
  decide nada sobre la arquitectura: solo indica si el manuscrito puede decir que el servidor reformuló dentro de los
  8 s en al menos el 90 % de los casos. Para decirlo, `RS-P2` debe llegar a 0,90 en las dos sesiones.
- **Redacción permitida:** siempre con conteos, por ejemplo «Con Wi-Fi, en un teléfono sin modelo local, la app
  recibió del servidor X de 90 reformulaciones aceptadas por las salvaguardas; Y llegaron en 8 s o menos (mediana
  Z s)». Hay que decir que es un teléfono, una red local, un modelo y un día. Si hubo textos después de los 8 s, hay
  que decir que reemplazan a la plantilla cuando llegan (`RN-D10`).
- **Nivel de evidencia:** como máximo **L2**, descriptivo. No es confirmatorio ni se generaliza a datos móviles, a un
  servidor desplegado, a otros teléfonos o modelos ni a la calidad de las reformulaciones. Las salvaguardas solo
  comprueban reglas deterministas.

## 5. Instrumento y ejecución

- **Instrumento:** `ServerReformulationDeviceTest`
  ([`androidTest`](../prototypes/edge_feedback_prototype/android/app/src/androidTest/java/ec/edu/ucuenca/tesis/edge/ServerReformulationDeviceTest.kt)).
  Sigue la misma secuencia que `AppViewModel.submit`: prepara e interpola la plantilla, comprueba que el modelo local
  no está listo, llama a la ruta con `ServerReformulationClient` y la cota de `ServerEscalation`, y vuelve a validar el
  texto. No pasa por la pantalla del estudiante. Escribe un CSV por sesión en `files/exports/`.
- **Pasos:** (1) iniciar el servidor; (2) crear el curso y anotar el código; (3) comprobar desde el teléfono una
  respuesta 403 con un código inválido, sin llamar al modelo; (4) registrar las condiciones de la §2.1; (5) correr la
  sesión con la semilla 42 y luego la de la semilla 28617, con
  `adb shell am instrument -w -e class ec.edu.ucuenca.tesis.edge.ServerReformulationDeviceTest -e servidor <URL> -e codigo <código> -e semilla_base <semilla> ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner`;
  (6) copiar los CSV y el registro del servidor; (7) analizar.
- **Comprobación en la pantalla (fuera de la muestra):** si se puede configurar la app con el mismo servidor y código,
  se resuelven uno a tres ejercicios en la pantalla del estudiante para ver que el rótulo y el texto cambian. Solo se
  informa si se hizo y qué se vio.

## 6. Datos y análisis

- **Carpeta:** `data/results/reformulacion_servidor_realme7_2026-11-30/`, con los CSV de cada sesión,
  `bitacora.csv` (sesión, hora, batería, RSSI, ping, commit y estado del árbol, SHA-256 de los APK, modelo y
  configuración del servidor), el registro del servidor, el análisis, un `README.md` y `SHA256SUMS`.
- **Análisis:** un script fijado con este protocolo calcula `RS-P1`–`RS-S4`, los intervalos de Wilson y la
  sensibilidad sin el primer caso. No se eliminan valores atípicos.

## 7. Relación con el plan de evidencia

Alimenta `C-11` (solo la frase sobre la reformulación en la nube) y `D-33`, como nueva evidencia `E-28` en L2.
`E-27` (el humo) queda en L1. No cambia el nivel de ninguna otra afirmación ni el protocolo del teléfono.

## 8. Desviaciones

Todo cambio posterior al congelamiento se registra aquí, con fecha y antes de analizar los datos afectados.

| Fecha | Versión | Cambio | Motivo | ¿Antes de recolectar? |
| :--- | :--- | :--- | :--- | :--- |
| 2026-11-30 | 1.0 | Versión inicial congelada. | Pedido del autor; `RN-D10` decidido el mismo día. | Sí |
| 2026-11-30 | 1.0 (registro) | §2.1, punto 2: en lugar de 10 pings, 10 peticiones `GET /health` del teléfono al servidor, con el tiempo de ida y vuelta de cada una (`nc`, ms). | El cortafuegos del PC bloquea ICMP y el ping pierde el 100 % de los paquetes, aunque HTTP responde. | Sí (antes de la primera sesión; la comprobación del 403 no entra en la muestra) |
| 2026-11-30 | 1.0 (registro) | El primer intento de la sesión con la semilla 42 (12:23) queda fuera de la muestra y la sesión se repite completa. Desde entonces, antes de cada sesión se comprueba sin costo que la clave autentica (`models.retrieve`). | Las 45 llamadas devolvieron 503 por `AuthenticationError`: la clave de OpenAI del `.env` local había vencido (401 `expired_secret_key`). Según la §2.1, punto 4, un 503 cuenta como no aceptado, pero el intento mide una credencial vencida y no la ruta. La exclusión se decidió antes de obtener cualquier dato válido. El intento se conserva en `intento_clave_vencida_20261130_1223/`. | Sí (ningún caso del intento llegó al modelo) |
| 2026-11-30 | 1.0 (registro) | Defecto del instrumento y de la app detectado en la sesión 2: el caso 19 (semilla 28617) se cortó a los 10 017 ms, aunque la cota de la llamada era de 70 s (§2). Ninguna sesión se repite y el caso cuenta como no aceptado (§2.1, punto 4). Después de la corrida, `ServerReformulationClient.defaultClient` deja la lectura y la escritura sin límite propio. | OkHttp corta la lectura a los 10 s por defecto y `callTimeout` no reemplaza ese límite. La muestra no lo detectó antes porque ningún caso de la sesión 1 pasó de 10 s. | No (detectado al recolectar; no cambia métricas ni análisis) |
| 2026-11-30 | 1.0 (registro) | El compañero y el tutor aceptan el protocolo sin cambios. | Informado por el autor después de la corrida. | No (registro de la ratificación; no cambia nada del protocolo) |

## 9. Estado

**Corrida hecha (2026-11-30).** Resultados en
[`reformulacion_servidor_realme7_2026-11-30`](../data/results/reformulacion_servidor_realme7_2026-11-30/README.md):
87 de 90 aceptadas (96,7 %; IC 95 % 90,7–98,9 %) y 86 de 90 en 8 s (95,6 %; IC 95 % 89,1–98,3 %), con 42 y 44 de 45
en 8 s por sesión. Mediana de la latencia total: 3 178 ms.

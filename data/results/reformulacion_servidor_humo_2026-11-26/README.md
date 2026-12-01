# Humo de la reformulación de la plantilla en el servidor

- **Fecha:** 2026-11-26.
- **Plan:** `PLAN-reformulacion-servidor.md`,
  F4 (prueba manual autorizada por el autor: de 3 a 5 llamadas reales, `RN-D8`).
- **Pregunta:** ¿la ruta `POST /api/v1/feedback/reformulation` devuelve con un modelo real una reformulación que pasa
  los guardrails del modelo local, y cuánto tarda?
- **Resultado:** con GPT6 Luna, 4 de 4 llamadas devolvieron 200 con texto aceptado por los guardrails (22 a 26
  palabras). Latencia en el servidor: 5 784 ms la primera y de 2 002 a 2 312 ms las otras tres (mediana 2 226,5 ms).
  Costo estimado total: 0,000455 USD. Antes, con DeepSeek, que el `.env` local fijaba en lugar del modelo por defecto, las 4
  llamadas fallaron por `AuthenticationError` del proveedor y la ruta respondió 503 con la traza, como está previsto.
- **Alcance:** humo de la ruta con cuatro plantillas; no evalúa la calidad de las reformulaciones, no pasa por un
  teléfono y no mide la ventana de 8 s en la app.

## 1. Entorno

| Elemento | Valor |
| :--- | :--- |
| Código | Rama `feature/reformulacion-nube` sobre `d6ba5b0`, sin confirmar (cambios de la F1 a la F3 del plan). |
| Servidor | `uvicorn src.cloud_generation_service.main:app --port 8001` en Windows, con almacenamiento temporal (variables `*_STORAGE_DIR`, que tienen prioridad sobre el `.env`). |
| Niveles | BACK sin configurar (`BACK_LLM_BASE_URL` vacío): la traza lo omite (`SKIPPED_UNAVAILABLE`). NUBE: primero `deepseek:deepseek-chat`, que el `.env` local fija con `CLOUD_LLM_MODEL` en lugar del modelo por defecto; después `CLOUD_LLM_MODEL=openai:gpt-6-luna`, el modelo por defecto de ADR-016. |
| Configuración | `REFORMULATION_TIMEOUT_SECONDS=3.5` (valor por defecto), temperatura 0,2, `LLM_MAX_TOKENS_FEEDBACK` vacío (cota del proveedor). |
| Prompt | `cloud.feedback_reformulation`, `feedback-reformulation-v1` (huella `277d3b66f44b…`). |
| Script | [`humo_reformulacion.py`](humo_reformulacion.py): crea un curso, comprueba 403 y 422 sin llamar a ningún modelo y, con `--real`, envía las cuatro plantillas. |

## 2. Casos y resultado

| Caso | Plantilla | Intento, tono | HTTP | Latencia del servidor (ms) | Tokens entrada / salida | Palabras |
| :---: | :--- | :--- | :---: | ---: | ---: | ---: |
| — | Código de clase inexistente | — | 403 | — | — | — |
| — | Cuerpo con `client_id` | — | 422 | — | — | — |
| 1 | Fracción como división (incorrecta) | 1, ánimo | 200 | 5 784 | 178 / 192 | 26 |
| 2 | Signo de la desigualdad (incorrecta) | 2, socrático | 200 | 2 002 | 180 / 185 | 25 |
| 3 | Suma de fracciones (incorrecta) | 3, guía directa | 200 | 2 312 | 174 / 201 | 22 |
| 4 | Conversión a decimales (correcta) | 1, ánimo | 200 | 2 141 | 159 / 193 | 22 |

Textos y trazas en [`respuestas_luna.jsonl`](respuestas_luna.jsonl); los 503 de DeepSeek en
[`respuestas_deepseek_autenticacion.jsonl`](respuestas_deepseek_autenticacion.jsonl).

## 3. Observaciones

- **La primera llamada superó la espera por nivel.** Tardó 5 784 ms con `REFORMULATION_TIMEOUT_SECONDS=3.5`. El valor
  se pasa al cliente del proveedor, pero no acotó el tiempo total de esa llamada; la causa no se investigó (puede
  incluir el arranque en frío del cliente). En la app la ventana la corta el teléfono (`callTimeout` con lo que queda
  de los 8 s), así que una llamada así se pierde solo si queda menos tiempo que su duración.
- **Tokens de salida.** De 185 a 201 tokens para textos de 22 a 26 palabras: el uso que informa el proveedor incluye
  más que el texto visible.
- **Ninguna reformulación agregó cifras** ni la respuesta, y todas conservaron los términos de la regla.

## 4. Límites

Cuatro llamadas, un modelo y un día; no hay comparación con el modelo local ni evaluación de la calidad. Sirve como
humo de la ruta (L1), no como resultado de la tesis.

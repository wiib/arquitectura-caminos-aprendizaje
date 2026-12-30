# Primera corrida de los jueces sobre el conjunto de calibración (2026-10-27)

- **Protocolo:** [`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md) v0.7, §6.4.
- **Ítems:** [`../calibration_2026-10-26/privado/items.jsonl`](../calibration_2026-10-26/README.md) (24 nodos, 6
  caminos), 3 muestras por ítem, hasta 3 rondas.
- **Código:** commits `87fc844` y `caa1271`, árbol limpio al iniciar.
- **Ceguera:** los evaluadores humanos (los autores) no han terminado sus hojas. Hasta entonces nadie abre
  `raw.jsonl` ni `judgments.jsonl`; solo se leen motivos de cierre, tokens y gasto.

## `claude/` — Claude Haiku 5.5, esfuerzo `max`: **fallida**

- 255 de 263 respuestas cerraron con `max_tokens` sin respuesta: el modelo agotó la cota de 32 768 pensando.
- 6/90 juicios válidos, 84 sin resolver; 8 608 248 tokens de salida; gasto USD 2,152115 (tope USD 3).
- Esta corrida **no se usa** para la calibración. Se conserva como evidencia del fallo de configuración que motivó
  la v0.8 (esfuerzo `high`, ver `../judge_effort_pilot_2026-10-27/`).
  La calibración de Haiku se repite en un directorio nuevo.

## `openrouter/` — GLM-5.3 Flash (Z.AI), esfuerzo `max`: **válida**

- 90/90 juicios válidos, 0 sin resolver; 91 solicitudes (una respuesta inválida en la ronda 1, válida en la 2), todas
  con `stop` y ninguna cortada. Duración ≈ 3 h 45 min (17:04–20:52, hora local), una solicitud a la vez.
- Modelo y proveedor servidos: `z-ai/glm-5.3-flash` y `Z.AI` en las 91 respuestas (el pin `"z-ai"` funcionó).
- Tokens de salida por solicitud: mediana 6 474, p95 14 159, máximo 17 305 (53 % de la cota de 32 768), media 7 387.
- Gasto USD 0,38384 (tope USD 3).
- Esta es la corrida de calibración de GLM-5.3 Flash. La de Claude Haiku 5.5 está en
  `../judge_calibration_2026-10-27_r2/`.

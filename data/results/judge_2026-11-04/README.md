# Juicio de los finalistas de la selección de modelos (`OE1`) — 2026-11-04

Juicio de [`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md) v1.0 (§6) sobre el banco
[`model_selection_2026-11-03`](../model_selection_2026-11-03/README.md): una repetición por objetivo y modelo (36 caminos),
elegida con la semilla 20261025.

## Ítems

- `items.jsonl`: 152 ítems de nodo y 36 de camino (188), construidos sin llamadas con
  `scripts/build_judge_items.py --run-dir ../../data/results/model_selection_2026-11-03 --output
  ../../data/results/judge_2026-11-04/items.jsonl`. El texto visible para el juez no lleva modelo ni brazo; los bloques
  `VISUAL` van con sus datos (§6.2, v1.0). Iguales byte a byte a los de la simulación previa.

## Corridas (desde `prototypes/reference_implementation`)

| Juez | Comando | Solicitudes | Juicios válidos | Sin resolver | Gasto | Duración (UTC) |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| Claude Haiku 5.5, lotes, esfuerzo `high` | `run_judge.py --judge claude --execute --spend-cap-usd 3.5` | 566 (564 + 2 en la ronda 2) | 564 | 0 | USD 0,767020 | 12:37–12:51 |
| GLM-5.3 Flash, OpenRouter fijado a Z.AI, esfuerzo `max`, 6 en curso | `run_judge.py --judge openrouter --execute --spend-cap-usd 5` | 565 (564 + 1 en la ronda 2) | 564 | 0 | USD 2,452529 | 12:37–15:44 |

- 3 muestras por ítem; cota de 32 768 tokens por juicio (§6.1); ninguna respuesta cortada. Todas las respuestas las
  sirvieron `claude-haiku-5-5` y Z.AI (`z-ai/glm-5.3-flash`); la única fallida de GLM se reintentó en la ronda 2.
- Gasto total del juicio: USD 3,22 de un tope de USD 8,50 (`SM-D2`).
- Código: commit `1a7be72`; los manifiestos marcan `dirty: true` solo porque este directorio aún no estaba en git.
- Un intento previo, el mismo día, falló por credenciales vencidas en ambos proveedores (HTTP 401): ninguna solicitud se
  aceptó, no hubo gasto ni archivos de salida.

## Uso

La calibración (§6.4) dejó todas las dimensiones del juez como descriptivas, así que sus puntuaciones no entran en la
regla de decisión. Las marcas de error de cualquiera de los dos jueces, junto con la verificación determinista no
coincidente, eligen los casos de la revisión humana de la §6.3, que decide `SM-P6` y `SM-G2` (`SM-D9`).

Estos datos son evidencia: no se editan.

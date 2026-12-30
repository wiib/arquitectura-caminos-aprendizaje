# Banco de la selección de modelos en la nube (`OE1`) — 2026-11-03

Corrida confirmatoria de [`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md) v1.0,
congelado el 2026-11-03 (§11): 3 finalistas × 12 objetivos × 3 repeticiones = 108 caminos esqueleto-primero,
formato por bloques (`skeleton-v1`, `node-v3`, `regeneration-v2`).

## Corrida

- **Comando** (desde `prototypes/reference_implementation`), el de la §11 del protocolo:
  `SEND_SAMPLING_PARAMS=false LLM_MAX_TOKENS_SKELETON=40960 LLM_MAX_TOKENS_NODE=40960 ../../.venv/bin/python
  scripts/run_model_selection.py --execute --models deepseek:deepseek-flash openai:gpt-6-luna gemini:gemini-3.8-flash
  --spend-cap-usd 11.3 --output-dir ../../data/results/model_selection_2026-11-03`
- **Código:** commit `cba0de4` (`main`, integración del PR #2), árbol limpio (`dirty: false`).
- **Calendario:** semilla 20261025, 36 ternas balanceadas por posición (cada modelo 12 veces en cada posición).
- **Duración:** 03:22:18 a 07:18:38 UTC del 2026-11-04 (≈ 3 h 56 min); DeepSeek corrió parte en horario punta.
- **Gasto registrado:** USD 4,277791 de un tope de USD 11,30: DeepSeek 1,0657, Gemini 3,0317 y GPT6 Luna 0,1804.
- **Cota de salida (`SM-D3`):** 40 960 en todas las llamadas; ninguna respuesta cortada. La mayor salida de una
  llamada fue de 20 463 tokens (DeepSeek, `science-carbon-cycle-10mo`, repetición 1), el 50,0 % de la cota.
- **Fallos:** ninguno; 0 reintentos de transporte.

## Resultado descriptivo

Análisis en [`../model_selection_2026-11-03_analysis/`](../model_selection_2026-11-03_analysis/REPORT.md)
(`scripts/analyze_model_selection.py`, línea base DeepSeek, bootstrap de objetivos con 10 000 remuestreos).

| Modelo | Validez final (`SM-P2`) | Primera pasada (`SM-P1`) | `SM-G1` | Costo mediano por camino | Latencia mediana |
| :--- | ---: | ---: | :--- | ---: | ---: |
| `deepseek:deepseek-flash` | 36/36 | 13/36 | pasa | USD 0,024111 | 165,8 s |
| `gemini:gemini-3.8-flash` | 36/36 | 26/36 | pasa | USD 0,081296 | 159,0 s |
| `openai:gpt-6-luna` | 36/36 | 36/36 | pasa | USD 0,005007 | 62,4 s |

## Pendiente antes de aplicar la regla de decisión (§5)

1. `SM-G2` (corrección): juicio de una repetición por objetivo y modelo (36 caminos) y revisión de errores de la §6.3.
2. `SM-G3` y el margen de calidad: la §6.4 dejó todas las dimensiones del juez como descriptivas, así que no
   intervienen en la regla.
3. Volumen: GPT6 Luna genera una mediana de 1 385,5 palabras y 3 artefactos menos por camino que DeepSeek; esa
   diferencia se reporta junto a la corrección y no se interpreta como calidad sin el juicio.

Estos datos son evidencia: no se editan. Las corridas posteriores van a directorios nuevos.

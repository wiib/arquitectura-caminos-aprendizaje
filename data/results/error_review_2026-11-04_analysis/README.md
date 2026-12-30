# Puntuación de la revisión de errores (§6.3) — 2026-11-06

Resultado de `SM-P6` y `SM-G2` ([`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md) §5 y §6.3,
`SM-D9`) a partir de la [hoja completada](../error_review_2026-11-04/README.md), registrada en el commit `34f760f`
antes de abrir la clave. Generado sin llamadas, desde `prototypes/reference_implementation`:

`scripts/build_error_review.py score --items ../../data/results/judge_2026-11-04/items.jsonl --judge-dirs
../../data/results/judge_2026-11-04/claude ../../data/results/judge_2026-11-04/openrouter --review-dir
../../data/results/error_review_2026-11-04 --output ../../data/results/error_review_2026-11-04_analysis/sm_p6.json`

- `sm_p6.json`: `SM-P6` por camino y por modelo, casos por fuente y motivo de cada caso con su modelo.
- La decisión se registra en [`ADR-016`](../../../docs/08_adrs/ADR-016-cloud-text-model-selection.md).

## Resultado

| Modelo | Verificables | Errores confirmados | Revisados | Descartados | `SM-P6` | `SM-G2` (≥ 0,95) |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `deepseek:deepseek-flash` | 134 | 5 | 10 | 5 | 0,962687 | pasa |
| `gemini:gemini-3.8-flash` | 81 | 6 | 12 | 6 | 0,925926 | **no pasa** |
| `openai:gpt-6-luna` | 93 | 2 | 3 | 1 | 0,978495 | pasa |

| Fuente | Marcados | Confirmados | Descartados |
| :--- | ---: | ---: | ---: |
| `claude` | 22 | 13 | 9 |
| `openrouter` | 5 | 4 | 1 |
| `determinista` | 2 | 0 | 2 |

Los dos casos `no_coincide` (R003 y R024) fueron falsos positivos del verificador. Un caso puede tener más de una fuente.

## Costo (`SM-P3`)

Mediana de los 36 caminos de cada modelo, sin descuento de caché: `(prompt_tokens × entrada + completion_tokens ×
salida) / 10⁶`, con los tokens de `comparison.skeleton_first` de cada `results.json` del banco y las tarifas de la §7.1.
Difiere de `cost_usd` del [análisis del banco](../model_selection_2026-11-03_analysis/README.md), que incluye el
descuento de caché.

| Modelo | Tarifa de entrada / salida (USD por millón) | `SM-P3` mediano |
| :--- | :--- | ---: |
| `openai:gpt-6-luna` | 0,10 / 0,50 | 0,006027 |
| `deepseek:deepseek-flash` | valle 0,15 / 0,60 | 0,024074 |
| `deepseek:deepseek-flash` | punta 0,30 / 1,20 | 0,048149 |
| `gemini:gemini-3.8-flash` | 0,75 / 3,75 | 0,093500 |

## Datos descriptivos por extensión

No forman parte de la regla de decisión. Se calculan sobre los 12 caminos juzgados de cada modelo, con el `word_count`
de los ítems de camino.

| Modelo | Palabras por camino | Palabras por artefacto | Marcados por al menos una muestra | Revisados por 1 000 palabras | Errores por 1 000 palabras |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `openai:gpt-6-luna` | 738 | 93,2 | 10 | 0,339 | 0,226 |
| `deepseek:deepseek-flash` | 2 241 | 197,7 | 16 | 0,372 | 0,186 |
| `gemini:gemini-3.8-flash` | 1 235 | 183,0 | 16 | 0,810 | 0,405 |

Luna tuvo pocos casos sobre todo porque escribe menos. Por palabra, su tasa no se distingue de la de DeepSeek, así que la
diferencia de `SM-P6` entre ambas no muestra mayor exactitud. Los conteos son pequeños.

## Sensibilidad y límites

- **Umbral:** con 81 verificables, Gemini pasaría con 4 errores o menos (77/81 = 0,950617) y con 5 seguiría sin pasar
  (76/81 = 0,938272). El resultado cambiaría solo si se descartaran dos de sus seis errores.
- **Criterio:** se contó como error lo que el artefacto afirma como falso con voz propia. Las omisiones, las
  simplificaciones y las incoherencias sin afirmación falsa se descartaron. La §6.3 no fija este criterio: lo acordó el
  equipo durante la revisión, antes de abrir la clave.
- **Caso más débil:** R011 confirma un error por la recta numérica, aunque su texto dice que el conjunto es infinito; los
  casos R001, R022 y R023, con la misma limitación de la figura, se descartaron. No se modifica la decisión, tomada a
  ciegas, y descartar R011 no cambiaría `SM-G2`.
- **Denominadores distintos:** son verificables los artefactos que determina la verificación o la mayoría de un juez, de
  modo que cada modelo tiene un denominador diferente.
- **Cota superior:** un error que ningún juez marca y que la verificación determinista no cubre no se cuenta (§6.3).

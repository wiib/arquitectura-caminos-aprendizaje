# Evaluación A/B de Fase 4 — ejecución parcial (2026-10-22)

- **Estado:** parcial, **34/36 pares completos**. No es la muestra confirmatoria completa.
- **Commit:** `cec8273` (`main`), modelo `deepseek-flash`, temperatura `0.2`, `LLM_MAX_TOKENS` sin fijar.
- **Protocolo:** [`thesis/EVALUATION_PROTOCOL.md`](../../../thesis/EVALUATION_PROTOCOL.md) v1.0, congelado el
  2026-10-20; semilla del calendario `20261020`.
- **Corpus:** seeds curriculares oficiales de Matemática y Ciencias Naturales; sin contenido de libros de
  texto; material de referencia docente vacío en ambos brazos.
- **Salida:** `data/results/ab_2026-10-22/`; reintentos en `ab_2026-10-22_retry_1/` y
  `ab_2026-10-22_retry_2/`.

## 1. Ejecución

Se programaron 36 pares contrabalanceados (18 con `baseline_first`, 18 con `skeleton_first`). La primera
pasada completó 26 pares. Los 10 fallos restantes fueron errores de decodificación JSON del proveedor
(`JSONDecodeError`: JSON truncado, delimitador faltante o datos extra), no errores de validación semántica
ni límites de tasa.

| Intento | Pares ejecutados | Pares completos | Fallos |
| :--- | ---: | ---: | ---: |
| Pasada inicial | 36 | 26 | 10 |
| Reintento 1 | 10 | 5 | 5 |
| Reintento 2 | 5 | 3 | 2 |
| **Total** | **51** | **34** | **2** |

- **Pares faltantes:** `science-carbon-cycle-10mo` r1 y `science-climate-10mo` r1.
- **Causa:** el brazo `one_shot` devolvió JSON malformado en el primer par; el brazo
  `skeleton_first` falló en materialización en el segundo.
- **Política de reintentos:** se permitieron como máximo dos reintentos por par, solo para fallos de
  transporte/decodificación. Los resultados fallidos originales se conservan; no se reintentó hasta obtener
  éxito. Los dos pares restantes se reportan como faltantes.
- **Costo real de API:** **$0.72344** en los 51 intentos del A/B, más **$0.018605** del par de humo.
  Los 34 pares completos suman **$0.528536** y 2.470.473 tokens.
- **Integridad:** 51/51 esqueletos generados; 38/51 materializaciones completas; 46/51 baselines
  completos. Todos los pares analizados tienen ambos brazos válidos y `comparison.available=true`.

## 2. Análisis pareado

El script `analyze_paired_evaluation.py` procesa 34 pares, 12 objetivos y 2–3 repeticiones por objetivo.
Su guarda automática marca `confirmatory_ready=true` porque hay al menos 10 objetivos, pero **el protocolo
pre-registra 36 pares**; por eso este análisis se reporta como **preliminar**, no como muestra confirmatoria
completa.

| Métrica | Δ mediana (SF − one-shot) | IC 95 % bootstrap | ¿Excluye 0? |
| :--- | ---: | :--- | :---: |
| `path_first_pass` | 1.0 | [1.0, 1.0] | sí |
| `tokens` | +21.611,5 | [+15.925,5, +25.669,5] | sí |
| `cost_usd` | +$0,004504 | [+$0,003110, +$0,005273] | sí |
| `generation_ms` | +57.317 ms | [+52.194,25, +64.000] | sí |
| `wall_ms` | +57.401 ms | [+52.259, +64.100,5] | sí |
| `cost_per_1k_words` | −$0,005827 | [−$0,006777, −$0,003751] | sí |
| `cost_per_artifact` | +$0,000224 | [+$0,000086, +$0,000299] | sí |

### Medianas absolutas

| Métrica | Skeleton-first | One-shot | Razón |
| :--- | ---: | ---: | ---: |
| Tokens | 47.491 | 23.980 | 2,07× |
| Costo | $0,010 | $0,005 | 1,92× |
| Generación | 111.474 ms | 51.917,5 ms | 2,12× |
| Pared | 111.590 ms | 51.933 ms | 2,12× |
| Palabras | 2.067 | 494,5 | 4,44× |
| Artefactos | 11 | 8 | 1,52× |
| Nodos | 5 | 5 | 1,00× |
| Tokens de razonamiento | 12.541 | 5.382 | 2,53× |

### Calidad de primera pasada

- `skeleton_first`: **34/34** caminos válidos en la primera pasada.
- `one_shot`: **7/34** caminos válidos en la primera pasada.
- La diferencia pareada es 1,0 en 11 de 12 objetivos y 0,0 en `science-force-acceleration-9no`.
- No se observaron errores de esquema en los 34 baselines completos.

### Puertas G4 y G5

- **G4 (≤ 60 s):** falla. Ningún par skeleton-first quedó por debajo de 60 s; mediana 111,6 s.
- **G5 (≤ +20 % tokens):** falla. Solo 2/34 pares quedaron en ≤ +20 %; la razón mediana fue 2,07×.

### Sensibilidad

Al excluir los dos objetivos con pares faltantes (`science-carbon-cycle-10mo` y `science-climate-10mo`),
quedan 30 pares y 10 objetivos. Las direcciones no cambian:

| Métrica | Δ mediana | IC 95 % |
| :--- | ---: | :--- |
| `path_first_pass` | 1,0 | [1,0, 1,0] |
| `tokens` | +23.242,0 | [+18.305, +27.326] |
| `cost_usd` | +$0,004791 | [+$0,004053, +$0,005490] |
| `wall_ms` | +57.898 ms | [+53.605,5, +69.203] |

## 3. Desviaciones y notas

1. **Reintentos por JSON malformado.** El protocolo no fijaba una política de reintentos a nivel de par. Se
   aplicó un máximo de dos reintentos por par y se preservaron los fallos originales. Dos pares siguen
   incompletos.
2. **Caché del par de humo.** El humo usó el mismo texto de objetivo que `math-linear-equations-q-9no`
   (con un `objective_id` distinto), por lo que la primera corrida de ese objetivo pudo encontrar caché de
   prefijos ya caliente. El protocolo registra la caché como covariable descriptiva y no la controla; se
   documenta aquí para no interpretar `cold_expected` como caché fría garantizada.
3. **Sin textbook RAG.** No se añadió contenido de libros de texto; el corpus se mantuvo fijo. La decisión
   queda pendiente en `FINDINGS-textbook-rag.md`.
4. **Modo JSON y `max_tokens`.** El cliente envía `response_format={"type": "json_object"}` y los prompts
   incluyen la palabra `JSON` y ejemplos; por tanto, los fallos no son atribuibles a la ausencia de JSON
   Output. `LLM_MAX_TOKENS` quedó sin fijar, así que no se aplicó la recomendación de la documentación de
   fijar `max_tokens` para evitar truncamientos. No se cambió esta configuración durante la corrida.

## 4. Artefactos

- `manifest.json` — calendario, códigos de salida y colas de error de la pasada inicial.
- `run.log` — salida completa de la pasada inicial.
- `../ab_2026-10-22_retry_1/retry_manifest.json` — primer reintento.
- `../ab_2026-10-22_retry_2/retry_manifest.json` — segundo reintento.
- `../ab_2026-10-22_paired_selection.json` — selección de los 34 pares completos y pares faltantes.
- `../ab_2026-10-22_paired_analysis.json` — análisis pareado principal.
- `../ab_2026-10-22_paired_analysis_sensitivity.json` — sensibilidad sin los dos objetivos incompletos.
- `../ab_smoke_2026-10-22/results.json` — par de humo, fuera de la muestra.

## 5. Interpretación

Los datos son compatibles con el piloto: skeleton-first mejora marcadamente la validez de primera pasada y
produce más contenido, pero consume más tokens, cuesta más y tarda más. G4 y G5 fallan tal como están
escritos. Debido a que faltan 2/36 pares, **no se debe tratar esta ejecución como la muestra confirmatoria
completa ni actualizar niveles de evidencia del manuscrito todavía**. La siguiente decisión es aceptar el
análisis parcial como evidencia preliminar o corregir el manejo de JSON malformado y completar los dos pares
bajo una regla predefinida.

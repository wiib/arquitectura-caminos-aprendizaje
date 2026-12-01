# Corrección de la validez de primera pasada del A/B de Fase 4 (2026-10-26)

- **Fecha:** 2026-10-26.
- **Alcance:** la métrica primaria `P1` (validez de primera pasada a nivel de camino) del A/B de Fase 4
  ([`ab_2026-10-22/REPORT.md`](ab_2026-10-22/REPORT.md)). Los datos crudos y los archivos originales no se
  modifican; este documento y los dos análisis corregidos se agregan junto a ellos.
- **Qué no cambia:** tokens, costo, latencia, costo por 1 000 palabras y costo por artefacto. Los análisis
  corregidos reproducen esas métricas de forma idéntica a los originales.

## 1. Defecto

El arnés (`scripts/manual_skeleton_first_eval.py`) marcaba un camino esqueleto-primero como de primera pasada
si el esqueleto no necesitó reparación y cada nodo tenía `attempts == 1`. Ese `attempts` cuenta los
reintentos del **trabajo de materialización**, no las reparaciones del **bucle de validación**: un nodo
reparado dentro del bucle conserva `attempts == 1` y su `metrics.regeneration_attempts` vale 2 o más. El
brazo one-shot sí usaba `regeneration_attempts == 1`, así que los dos brazos se medían con reglas distintas
y la diferencia favorecía a esqueleto-primero.

`scripts/analyze_paired_evaluation.py` leía la marca guardada en `comparison.skeleton_first.path_first_pass`
y heredaba el defecto. Además calculaba la **mediana** de las repeticiones también para `P1`; con valores
0/1 eso es un voto de mayoría, mientras que el protocolo fija una **proporción por objetivo**
(`EVALUATION_PROTOCOL.md`, §3.1 y §4.2). Con las marcas originales (todas 1 en esqueleto-primero) las dos
reglas daban el mismo resultado; con las marcas corregidas, no.

El defecto se detectó en la corrida de humo `R5` de la selección de modelos
(`model_selection_smoke_2026-10-26_r2/`): dos nodos de DeepSeek se
repararon por JSON malformado y el camino quedó marcado como de primera pasada.

## 2. Definición corregida

- **Esqueleto-primero:** `regeneration_attempts == 1` en el esqueleto y en cada nodo, `attempts == 1` en
  cada nodo y materialización completa.
- **One-shot:** `regeneration_attempts == 1` y `validation_passed` (sin cambios).
- **Agregado:** proporción de repeticiones de primera pasada por brazo y objetivo, diferencia pareada por
  objetivo, mediana de las diferencias y bootstrap por conglomerados (10 000 remuestreos de objetivos,
  semilla `20261020`), como en el protocolo.

El análisis recalcula ahora `P1` desde los datos por llamada en lugar de leer la marca guardada y registra
la definición (`first_pass_definition`) y los conteos (`first_pass_counts`) en su salida.

## 3. Resultados

| Análisis | Original | Corregido |
| :--- | :--- | :--- |
| Caminos de primera pasada (34 pares) | esqueleto-primero 34/34; one-shot 7/34 | esqueleto-primero **22/34**; one-shot 7/34 |
| Pares discordantes (34 pares) | — | 17 solo esqueleto-primero; 2 solo one-shot; 5 ambos; 10 ninguno |
| `P1`, 34 pares, 12 objetivos: Δ mediana [IC 95 %] | 1,0 [1,0, 1,0] | **+0,333 [+0,167, +0,833]**; excluye 0 |
| `P1`, sensibilidad 30 pares, 10 objetivos: Δ mediana [IC 95 %] | 1,0 [1,0, 1,0] | **+0,333 [0,0, +0,667]**; no excluye 0 |
| Sensibilidad, caminos de primera pasada | — | esqueleto-primero 18/30; one-shot 7/30 |

Por objetivo (34 pares):

| Objetivo | Pares | Esqueleto-primero original | Esqueleto-primero corregido | One-shot |
| :--- | ---: | ---: | ---: | ---: |
| `math-algebraic-language-8no` | 3 | 3/3 | 0/3 | 0/3 |
| `math-inequalities-q-9no` | 3 | 3/3 | 3/3 | 1/3 |
| `math-linear-equations-q-9no` | 3 | 3/3 | 3/3 | 0/3 |
| `math-linear-equations-z-8no` | 3 | 3/3 | 1/3 | 1/3 |
| `math-systems-algebraic-10mo` | 3 | 3/3 | 2/3 | 1/3 |
| `math-systems-modeling-10mo` | 3 | 3/3 | 2/3 | 1/3 |
| `science-carbon-cycle-10mo` | 2 | 2/2 | 2/2 | 0/2 |
| `science-cells-8no` | 3 | 3/3 | 0/3 | 0/3 |
| `science-climate-10mo` | 2 | 2/2 | 2/2 | 0/2 |
| `science-density-8no` | 3 | 3/3 | 2/3 | 1/3 |
| `science-force-acceleration-9no` | 3 | 3/3 | 3/3 | 2/3 |
| `science-immune-9no` | 3 | 3/3 | 2/3 | 0/3 |

Todas las reparaciones de nodo de los 12 caminos reclasificados ocurrieron en un solo nodo por camino. El
esqueleto no necesitó reparación en ninguno de los 34 pares.

## 4. Lectura

- La dirección se mantiene: esqueleto-primero tiene más caminos de primera pasada que one-shot (22/34 frente
  a 7/34) y gana en 17 de los 19 pares discordantes.
- El tamaño del efecto es mucho menor que el reportado: Δ mediana +0,33 por objetivo, no +1,0.
- Con los 34 pares el IC 95 % excluye cero. En la sensibilidad sin los dos objetivos incompletos, el límite
  inferior es 0,0 y el IC **no** excluye cero; según la regla de redacción del protocolo (§4.6), ese análisis
  se describe como «no se observó una diferencia concluyente». Los dos objetivos incompletos
  (`science-carbon-cycle-10mo`, `science-climate-10mo`) tienen Δ = 1,0 con solo 2 pares cada uno, así que la
  conclusión del análisis principal depende de ellos.
- Un solo modelo (`deepseek-flash`), commit `cec8273` con el árbol sucio y `node-v1`, como en el informe
  original.
- El piloto (`skeleton_first_manual_2026-10-20_run3`) también tiene un nodo reparado en el bucle; ningún
  enunciado del plan de evidencia cita la primera pasada del piloto.

## 5. Archivos y reproducción

- [`ab_2026-10-22_paired_analysis_corrected.json`](ab_2026-10-22_paired_analysis_corrected.json): 34 pares,
  12 objetivos.
- [`ab_2026-10-22_paired_analysis_sensitivity_corrected.json`](ab_2026-10-22_paired_analysis_sensitivity_corrected.json):
  30 pares, 10 objetivos (sin `science-carbon-cycle-10mo` ni `science-climate-10mo`).
- Los originales ([`ab_2026-10-22_paired_analysis.json`](ab_2026-10-22_paired_analysis.json),
  [`ab_2026-10-22_paired_analysis_sensitivity.json`](ab_2026-10-22_paired_analysis_sensitivity.json)) se
  conservan sin cambios; el código anterior los reproduce de forma idéntica.

Comando (desde la raíz del repositorio), con los `results_path` de los 34 pares seleccionados en
[`ab_2026-10-22_paired_selection.json`](ab_2026-10-22_paired_selection.json) como `--runs` (para la
sensibilidad, sin los dos objetivos incompletos):

```bash
.venv/bin/python prototypes/reference_implementation/scripts/analyze_paired_evaluation.py \
    --runs <results.json de los pares seleccionados> \
    --output data/results/ab_2026-10-22_paired_analysis_corrected.json
```

La rama `fix/smoke-r5-parameters` contiene la corrección del arnés y del análisis, con pruebas en
`tests/unit/test_eval_analysis.py` y `tests/unit/test_model_selection.py`.

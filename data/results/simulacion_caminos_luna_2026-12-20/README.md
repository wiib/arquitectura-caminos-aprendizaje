# Conjunto de caminos para la simulación con perfiles sintéticos (2026-12-20)

Conjunto generado para la simulación del motor de adaptación de
`PLAN-simulacion-perfiles-sinteticos.md`
(decisión SP-D4, §Conjunto de caminos, Fase 1B). Solo contiene caminos esqueleto-primero completos; no hay brazo de una
sola llamada.

```bash
cd prototypes/reference_implementation
SEND_SAMPLING_PARAMS=false ../../.venv/bin/python scripts/run_ab_evaluation.py --execute --arms skeleton_first \
    --model openai:gpt-6-luna --seed 20261220 \
    --output-dir ../../data/results/simulacion_caminos_luna_2026-12-20
```

- **Configuración:** `openai:gpt-6-luna`, `skeleton-v2`, `node-v5`, `SEND_SAMPLING_PARAMS=false`, conjunto dorado
  `data/results/golden_set_2026-10-21.json` (12 objetivos: 6 de Matemática y 6 de Ciencias Naturales) × 3 repeticiones,
  semilla del calendario `20261220`; el resto en `manifest.json`. Código: `f7108c0d`. Los 36 pares registran
  `dirty: true`: había archivos sin seguimiento ajenos al prototipo y, durante la corrida, se editaron
  `src/adaptation_engine/` y sus pruebas (límite de un refuerzo por nodo, SP-D5). Ni el arnés ni el servicio de
  generación importan el motor de adaptación, así que esos cambios no afectan a los caminos.
- **Ejecución:** 2026-12-21, de 04:16 a 05:09 UTC (52,5 min). 36 de 36 caminos válidos y empaquetados, sin fallos ni
  reintentos. Tiempo mediano por camino: 84,5 s.
- **Gasto estimado:** USD 0,340422 (media de USD 0,0095 por camino; mínimo 0,005043 y máximo 0,015062).
- El calendario conserva los campos `arm_order` y `cache_state` del A/B; con `--arms skeleton_first` el orden de brazos
  no se usa.
- **Prueba de humo previa:** `../simulacion_caminos_luna_smoke_2026-12-20/` (no forma parte del conjunto).

## Elegibilidad

Regla fijada antes de generar (plan, §Conjunto de caminos): el camino se empaquetó y tiene al menos un nodo
`REMEDIATION` alcanzable por una arista `REMEDIATION_BRANCH`, o al menos una arista `ACCELERATION_SHORTCUT`.

- **36 de 36 caminos son elegibles**, todos por remediación. Ninguno tiene aceleración.
- Refuerzos por camino: media 2,64 (mínimo 1, máximo 4); 95 en total (47 en Matemática y 48 en Ciencias Naturales).
- Nodos por camino: media 5,75 (3 a 8). Nodos con pregunta: media 4,08 (2 a 6). 31 de 36 caminos tienen al menos un
  nodo de solo lectura.
- **Camino de la figura** (regla del plan: el primer elegible por `objective_id` y repetición con remediación y, si
  alguno la tuviera, aceleración): `math-algebraic-language-8no/run_1`.

| Objetivo | Repetición | Nodos | Refuerzos | Nodos con pregunta | SHA-256 del paquete (12 caracteres) | Costo (USD) |
| :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| `math-algebraic-language-8no` | 1 | 6 | 3 | 5 | `e51c47b5a733` | 0,009031 |
| `math-algebraic-language-8no` | 2 | 6 | 3 | 5 | `aade5ed7f9dc` | 0,009867 |
| `math-algebraic-language-8no` | 3 | 6 | 3 | 4 | `1cf964334aa1` | 0,009440 |
| `math-inequalities-q-9no` | 1 | 5 | 2 | 3 | `b224c5ff97f7` | 0,008567 |
| `math-inequalities-q-9no` | 2 | 6 | 3 | 6 | `eb52dbc64d63` | 0,010705 |
| `math-inequalities-q-9no` | 3 | 6 | 3 | 5 | `d4f2a1a354af` | 0,011469 |
| `math-linear-equations-q-9no` | 1 | 7 | 3 | 6 | `53904cb3027d` | 0,012427 |
| `math-linear-equations-q-9no` | 2 | 5 | 2 | 4 | `23770b1297db` | 0,009614 |
| `math-linear-equations-q-9no` | 3 | 6 | 3 | 5 | `5f563b70116d` | 0,013216 |
| `math-linear-equations-z-8no` | 1 | 3 | 1 | 2 | `ca1fa7c7c8a2` | 0,005043 |
| `math-linear-equations-z-8no` | 2 | 5 | 2 | 3 | `911e9c0624e0` | 0,008299 |
| `math-linear-equations-z-8no` | 3 | 5 | 2 | 3 | `c17d914c8fcd` | 0,009871 |
| `math-systems-algebraic-10mo` | 1 | 6 | 3 | 5 | `eb9ed529b325` | 0,012630 |
| `math-systems-algebraic-10mo` | 2 | 7 | 3 | 4 | `a5b604fe78e8` | 0,010021 |
| `math-systems-algebraic-10mo` | 3 | 6 | 3 | 5 | `1dd54cd06843` | 0,013019 |
| `math-systems-modeling-10mo` | 1 | 6 | 3 | 6 | `f48c898632f7` | 0,012074 |
| `math-systems-modeling-10mo` | 2 | 6 | 3 | 6 | `c627d5cdba4a` | 0,015062 |
| `math-systems-modeling-10mo` | 3 | 5 | 2 | 4 | `c330cc87ee5d` | 0,008507 |
| `science-carbon-cycle-10mo` | 1 | 5 | 2 | 2 | `987f716210b4` | 0,006933 |
| `science-carbon-cycle-10mo` | 2 | 6 | 3 | 2 | `e8257557a0aa` | 0,007829 |
| `science-carbon-cycle-10mo` | 3 | 8 | 4 | 4 | `e2027e5d6a0a` | 0,012469 |
| `science-cells-8no` | 1 | 5 | 2 | 2 | `aa784b076d2b` | 0,006100 |
| `science-cells-8no` | 2 | 6 | 2 | 6 | `175540d76c1e` | 0,009001 |
| `science-cells-8no` | 3 | 5 | 2 | 4 | `d218d68eb9ef` | 0,008197 |
| `science-climate-10mo` | 1 | 5 | 2 | 4 | `a995e606aed5` | 0,007744 |
| `science-climate-10mo` | 2 | 7 | 4 | 3 | `e02dabd4eb27` | 0,007928 |
| `science-climate-10mo` | 3 | 8 | 4 | 4 | `281f83ff426d` | 0,012944 |
| `science-density-8no` | 1 | 6 | 3 | 6 | `7eb21b1fb2ea` | 0,008783 |
| `science-density-8no` | 2 | 6 | 3 | 2 | `e5df9772c894` | 0,007221 |
| `science-density-8no` | 3 | 6 | 3 | 3 | `836d3024516c` | 0,008320 |
| `science-force-acceleration-9no` | 1 | 6 | 3 | 4 | `de6ea867df1f` | 0,009101 |
| `science-force-acceleration-9no` | 2 | 6 | 3 | 5 | `0f4c2ab13bca` | 0,009150 |
| `science-force-acceleration-9no` | 3 | 6 | 3 | 5 | `d0f477ff913a` | 0,009362 |
| `science-immune-9no` | 1 | 5 | 2 | 3 | `cca228edd5c4` | 0,007507 |
| `science-immune-9no` | 2 | 5 | 2 | 4 | `df5f7250b290` | 0,007150 |
| `science-immune-9no` | 3 | 4 | 1 | 3 | `9667ae739b56` | 0,005821 |

## Comprobación exploratoria

En memoria y sin guardar resultados, con el motor de la rama (`f7108c0d` más el límite de un refuerzo por nodo,
SP-D5): un estudiante que siempre acierta y otro que siempre falla recorren los 36 caminos. Todos los recorridos terminan.
El primero termina en 2 a 4 pasos sin remediación; el segundo recibe remediación y el ejemplo resuelto en los 36 caminos
y termina en 5 a 12 pasos. No es el resultado de la simulación con perfiles, que se registra en otro directorio.

## Archivos

`manifest.json` (calendario, configuración y resultado de cada par) y, por camino, `<objetivo>/run_<n>/`:
`results.json` (métricas y costo), `bundle_skeleton_first.json` (el paquete que recorre el motor) y `rag_context.json`.
`SHA256SUMS` cubre todos los archivos salvo este README.

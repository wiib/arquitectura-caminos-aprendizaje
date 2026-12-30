# Datos de las figuras de reformulación exploratoria en el teléfono (`F-12`)

Fecha: 2026-12-04. Figuras del capítulo 6 (`fig:f12a` y `fig:f12b`), que reemplazan a la tabla de las ejecuciones
exploratorias de reformulación (`tab:t11`, parte exploratoria de `T-11`).

| Archivo | Contenido |
| --- | --- |
| `datos_reformulacion.csv` | Una fila por teléfono, corrida y modelo: casos, aceptadas por las salvaguardas, terminadas en 8 s o menos, tiempo mediano por caso (s; vacío cuando el modelo no produjo texto) y RAM pico (MB). |

## Origen

Valores copiados sin recalcular de la tabla `tab:t11` del manuscrito (commit `54284d3`), cuyas fuentes están en el
comentario que la precedía en `thesis/manuscript/sections/06_resultados.tex`: `edge_t2_smoke_galaxy_a21s_2026-11-08/`,
`edge_t2_smoke_gemma_galaxy_a21s_2026-11-08/`, `edge_t2_v4_honor_x7b_2026-11-08/`, `edge_t2_v4_poco_x7_pro_2026-11-09/`,
`edge_t2_v4_realme7_semilla28617_2026-11-12/`, `edge_t2_v4_realme7_45casos_semilla28617_2026-11-13/` y
`edge_qwen3_1_7b_realme7_2026-11-15/`. Son ejecuciones exploratorias, previas a la muestra formal
(`edge_viability_2026-11-22/`).

## Figuras

Dibujadas en VectorCraft (`thesis/figures/f12a_reformulacion_exploratoria.vectorcraft` y
`f12b_tiempo_ram_exploratoria.vectorcraft`) a partir de un borrador SVG generado desde este CSV, y exportadas a
`thesis/manuscript/img/`. En naranja va lo que cumple el umbral: 90 % de casos a tiempo o aceptados, mediana de
8 s o menos y RAM pico de 1,2 GB (1 200 MB, RNF-03) o menos.

# Datos de la figura de validez de primera pasada por objetivo (`F-13`)

Fecha: 2026-12-04. Figura del capítulo 6 (`fig:f13`), que reemplaza a la tabla de conteos por objetivo (`tab:t14`, `T-14`).

| Archivo | Contenido |
| --- | --- |
| `datos_primera_pasada.csv` | Por objetivo: asignatura, pares completos y caminos válidos en la primera pasada de cada flujo con `deepseek-flash` (definición corregida, `D-16`). |

## Origen

Conteos copiados de la tabla `tab:t14` del manuscrito (commit `54284d3`) y cotejados con
[`ab_2026-10-22_paired_analysis_corrected.json`](../ab_2026-10-22_paired_analysis_corrected.json): la diferencia por
objetivo (esqueleto-primero menos *one-shot*, dividida por los pares) coincide con `metrics.path_first_pass.deltas_by_objective`
en los 12 objetivos, y los totales (22 y 7 de 34) con `first_pass_counts`.

## Figura

Dibujada en VectorCraft (`thesis/figures/f13_primera_pasada_objetivos.vectorcraft`) a partir de un borrador SVG
generado desde este CSV, y exportada a `thesis/manuscript/img/`. Gráfico de puntos: esqueleto-primero en naranja y
*one-shot* como rombo hueco, unidos por una línea cuando difieren; la pista llega hasta el número de pares del objetivo.

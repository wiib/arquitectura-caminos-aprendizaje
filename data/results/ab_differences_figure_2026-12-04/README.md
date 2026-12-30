# Datos de la figura de diferencias entre flujos (`F-09`)

Fecha: 2026-12-04. Figura del capítulo 6 (`fig:f09`), que deja de dibujarse en TikZ dentro del `.tex` y pasa a VectorCraft.

| Archivo | Contenido |
| --- | --- |
| `datos_diferencias.csv` | Por métrica y muestra: mediana de las diferencias por objetivo (esqueleto-primero menos *one-shot*) e IC 95 % por *bootstrap* por conglomerados, en la unidad de la figura (tokens en miles, latencia en s, costos en milésimas de USD). |

## Origen

`median_delta`, `ci95_low` y `ci95_high` de
[`ab_2026-10-22_paired_analysis_corrected.json`](../ab_2026-10-22_paired_analysis_corrected.json) (34 pares, 12 objetivos) y
[`ab_2026-10-22_paired_analysis_sensitivity_corrected.json`](../ab_2026-10-22_paired_analysis_sensitivity_corrected.json)
(30 pares, 10 objetivos), solo multiplicados por el factor de la unidad (tokens × 10⁻³, ms × 10⁻³, USD × 10³). Son los
mismos valores que dibujaba la versión TikZ.

## Figura

Dibujada en VectorCraft (`thesis/figures/f09_diferencias_flujos.vectorcraft`) a partir de un borrador SVG generado desde
este CSV, y exportada a `thesis/manuscript/img/f09_diferencias_flujos.pdf`.

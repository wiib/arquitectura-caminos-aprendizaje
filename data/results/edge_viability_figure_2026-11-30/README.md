# Datos de la figura de viabilidad en el teléfono (muestra formal, T-11)

Fecha: 2026-11-30. Figura del capítulo 6 (`fig:f11m`), que reemplaza a la tabla de la muestra formal (`tab:t11m`).

| Archivo | Contenido |
| --- | --- |
| `datos_viabilidad.csv` | Las doce celdas de `T2` (3 teléfonos × 3 modelos en CPU, más Gemma 4 E2B en GPU): casos terminados en 8 s o menos (`EV-P9`), aceptados (`EV-P6`) con su IC 95 % por *bootstrap* por conglomerados de ejercicios, y RAM pico máxima (`EV-P2`). |

## Origen

Extraído sin recalcular de
[`edge_viability_2026-11-22/analisis_consolidado_con_gpu/analisis.json`](../edge_viability_2026-11-22/analisis_consolidado_con_gpu/README.md)
(`celdas[].metricas.EV-P9.celda`, `EV-P6.celda`, `intervalos.EV-P6.ic.ic95` y `EV-P2.maximo_mb`), la fuente de `T-11`
en el plan de evidencia. Sus nueve celdas de CPU son iguales a las de `analisis_consolidado/`, que usaba la tabla. Se omite la celda de `T0` (plantillas, sin modelo). Los nombres de teléfono sustituyen a los
identificadores (`4581751f3ddfc5aa` = Galaxy A21s, `763ad71ebd74783d` = HONOR X7b, `64aeb65c411df2b3` = Galaxy Note 20
Ultra) y los de modelo se abrevian (`Ternary Bonsai 2 2B` = Bonsai 2 2B, `Qwen3-1.7B-Q4_0.gguf` = Qwen3 1.7B). El
convertidor fue de una sola vez y no se versionó.

**Celdas de GPU.** La tabla que reemplaza la figura solo tenía las celdas de CPU. Las tres celdas de GPU de Gemma 4
E2B ([`celdas_gpu/`](../edge_viability_2026-11-22/celdas_gpu/README.md)) se corrieron un día después, fuera del orden
aleatorizado, y se agregaron a la figura el 2026-11-30; ninguna activa el módulo.

## Figura

Dibujada en VectorCraft (`thesis/figures/f11_viabilidad_telefono.vectorcraft`) y exportada a
`thesis/manuscript/img/f11_viabilidad_telefono.pdf`. Tres paneles: en 8 s o menos y aceptadas (en %, con la línea del
90 % de la regla de activación) y RAM pico (con la línea de 1,2 GB de RNF-03). La duración mediana de la tabla anterior
no está: con el tope de 8 s, casi todas las medianas valen alrededor de 8 s.

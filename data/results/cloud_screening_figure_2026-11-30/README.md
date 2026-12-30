# Datos de la figura del cribado de modelos en la nube (F-10)

Fecha: 2026-11-30. Figura 6.1 del manuscrito (`fig:f10`), que reemplaza a la parte A de la tabla `T-10`.

| Archivo | Contenido |
| --- | --- |
| `datos_cribado.csv` | Siete modelos del cribado formativo (`E-10`): costo de los 30 artefactos (USD), latencia mediana por artefacto (s), artefactos sin regenerar y si el modelo pasó a la confirmación (`finalista`). |

## Origen

Los valores salen, sin recalcular a mano, de
[`recompute_cloud_screening.py`](../../../prototypes/reference_implementation/scripts/recompute_cloud_screening.py),
que lee en solo lectura las filas de detalle A001–A030 de la hoja «Métricas Técnicas» de cada libro en
[`drive_import_2026-10-23/`](../drive_import_2026-10-23/README.md). Son los mismos valores que tenía la parte A de la
tabla `T-10`. La columna `finalista` marca a DeepSeek V4.1 Flash y GPT6 Luna, los dos finalistas que salieron del cribado.

```bash
.venv/bin/python prototypes/reference_implementation/scripts/recompute_cloud_screening.py --json
```

El CSV se escribió desde esa salida JSON (`model`, `total_cost_usd`, `median_latency_s`,
`without_regeneration`/`n`) con un convertidor de una sola vez que no se versionó.

## Figura

Dibujada en VectorCraft (`thesis/figures/f10_cribado_modelos.vectorcraft`) y exportada a
`thesis/manuscript/img/f10_cribado_modelos.pdf`. Barras desde 0 ordenadas por costo; los finalistas en el color de
acento y en negrita. No incluye calidad: en el cribado no se comparó.

Los defectos conocidos del cribado (falta el JSONL completo de GPT6 Luna; dos corridas de Claude sin constancia de cuál
alimenta el libro; la fila A001 de DeepSeek con el costo de la fila de ejemplo) siguen el
[README del import](../drive_import_2026-10-23/README.md).

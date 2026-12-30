# Conciliación de los evaluadores de calibración (2026-10-28)

Hoja de la referencia de consenso de [`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md)
§6.4, v0.10. Se construyó con `scripts/build_consensus_sheet.py` a partir de las dos hojas independientes de
[`../calibration_2026-10-26/hojas/`](../calibration_2026-10-26/README.md), sin leer la clave ni los juicios.

- **Hojas de origen (SHA-256, registradas antes de abrir los juicios):** `evaluador_1.csv`
  `16292e79e8a4895da87e0f52faee5952612d7a73f2ca940e932672b50e8cd2c5`, `evaluador_2.csv`
  `7108c7a43568e54554d169e067f7e328d7ae7be158d727c24e8f0dbc7dbbad67`.
- **Contenido de `consenso.csv`:** 132 filas (ítem × dimensión) con las puntuaciones y comentarios de ambos.
  - 69 filas con acuerdo exacto quedan fijadas (`discutir = no`) y no se reabren.
  - 63 filas por discutir (`discutir = sí`): 7 de la dimensión 1, 4 de la 2, 14 de la 3, 11 de la 4, 17 de la 5,
    3 de la 6 y 7 de la 7.

## Procedimiento de la sesión

1. Ambos integrantes revisan juntos solo las filas con `discutir = sí`, con el cuadernillo
   (`../calibration_2026-10-26/hojas/evaluador_<n>.md`) y los comentarios de la hoja.
2. Para cada fila acuerdan un entero de 1 a 5 en `consenso` y escriben en `motivo` una línea que lo justifique con
   el contenido del ítem y las anclas de la rúbrica.
3. Si no llegan a un acuerdo, `consenso` es la media de ambas puntuaciones redondeada hacia abajo y `motivo`
   empieza con `sin acuerdo:`.
4. No se abren `../calibration_2026-10-26/privado/`, los directorios `judge_calibration_*` ni
   `../calibration_analysis_2026-10-28/`. El autor ya vio la clave y las puntuaciones del juez en las
   dimensiones 4 y 7 (2026-10-28) y no las menciona; esta exposición se declara en el reporte.
5. No se editan las filas fijadas ni las hojas de origen.

Al terminar, la hoja se revisa sin mostrar puntuaciones y la puerta se calcula para cada juez:

```bash
cd prototypes/reference_implementation
C=../../data/results/calibration_2026-10-26
../../.venv/bin/python scripts/analyze_judgments.py --items $C/privado/items.jsonl --check-ratings \
    --human-ratings $C/hojas/evaluador_1.csv $C/hojas/evaluador_2.csv \
    --consensus ../../data/results/calibration_consensus_2026-10-28/consenso.csv
```

Después, el mismo comando con `--judge-dir <directorio del juez> --output <nuevo directorio>/<juez>.json` y sin
`--check-ratings`.

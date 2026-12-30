# Revisión de errores de la selección de modelos (§6.3) — 2026-11-04

Casos para decidir `SM-P6` y `SM-G2` ([`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md) §6.3,
`SM-D9`), construidos sin llamadas a partir del [juicio](../judge_2026-11-04/README.md):

`scripts/build_error_review.py build --items ../../data/results/judge_2026-11-04/items.jsonl --judge-dirs
../../data/results/judge_2026-11-04/claude ../../data/results/judge_2026-11-04/openrouter --seed 20261025
--output-dir ../../data/results/error_review_2026-11-04` (desde `prototypes/reference_implementation`; la §6.3 no fija
semilla y se usa la del calendario del banco).

- **308** artefactos verificables; **25** casos a revisión: 18 marcados solo por Claude Haiku 5.5, 1 solo por
  GLM-5.3 Flash, 4 por ambos y 2 solo por la verificación determinista.
- `hoja_revision.csv`: una fila por caso (`R001`…); se completan `decision` (`error`, `sin_error` o `dudoso`),
  `motivo` (una línea) y `revisor`. Los dudosos los deciden ambos integrantes.
- `cuadernillo.md`: cada caso con el artefacto (incluidos los datos de sus figuras), el detalle de cada juez que lo
  marcó y el resultado determinista. Sin modelo, brazo ni ruta.
- `clave.json`: correspondencia de cada código con su camino y modelo. **No se abre hasta terminar la hoja**; la abre
  `build_error_review.py score`.

La hoja vacía es la que entra a git en este commit; la hoja completada se registra en un commit aparte.

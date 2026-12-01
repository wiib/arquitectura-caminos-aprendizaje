# Análisis del banco de la selección de modelos (2026-11-03)

Generado sin llamadas, desde `prototypes/reference_implementation`:

`../../.venv/bin/python scripts/analyze_model_selection.py --input-dir ../../data/results/model_selection_2026-11-03
--baseline deepseek:deepseek-flash --output ../../data/results/model_selection_2026-11-03_analysis/analysis.json`
(salida estándar en `REPORT.md`).

- `REPORT.md`: tablas descriptivas y diferencias pareadas contra DeepSeek con IC 95 %.
- `analysis.json`: los mismos valores, más la prueba de Friedman (análisis secundario).

No incluye `SM-P5`, `SM-P6`, `SM-G2` ni `SM-G3`, que dependen del juicio y de la revisión de errores.
Corrida: [`../model_selection_2026-11-03/`](../model_selection_2026-11-03/README.md).

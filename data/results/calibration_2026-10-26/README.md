# Conjunto de calibración del juez

Instrumento de la puerta de calibración de `MODEL_SELECTION_PROTOCOL.md` §6.4 (`R4`), construido con
`scripts/build_calibration_set.py` a partir de `data/results/regenerated_sample_2026-10-26`.

- **Evaluadores:** abra solo `hojas/`. Cada evaluador puntúa su cuadernillo (`hojas/evaluador_1.md`, `hojas/evaluador_2.md`) y completa su CSV
  por separado, sin ver al juez ni las puntuaciones del otro.
- **No abra `privado/`** hasta que ambos CSV estén completos: contiene la clave de los errores sembrados y los
  ítems con metadatos.
- **Contenido:** 6 ítems de camino y 24 de nodo con códigos neutros `CAL-xx`. Algunos nodos llevan
  errores sembrados por el script; su número y ubicación están solo en la clave.
- **Análisis:** `scripts/analyze_judgments.py --items privado/items.jsonl --judge-dir <salida del juez>
  --human-ratings <CSV combinado>`.

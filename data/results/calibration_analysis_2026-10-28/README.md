# Puerta de calibración del juez con la referencia preregistrada (2026-10-28)

Primera aplicación de la puerta de [`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md)
§6.4 (v0.9): ICC(A,1) entre cada juez y la **media** de los dos evaluadores, más la detección de errores
sembrados. Generado con `scripts/analyze_judgments.py` sobre
[`../calibration_2026-10-26/`](../calibration_2026-10-26/README.md) y las corridas de jueces
`../judge_calibration_2026-10-27_r2/claude/` (Claude Haiku 5.5,
`high`) y [`../judge_calibration_2026-10-27/openrouter/`](../judge_calibration_2026-10-27/README.md) (GLM-5.3
Flash, `max`).

- **Archivos:** `claude.json`, `glm.json`.
- **Hojas humanas (SHA-256, registradas antes de abrir los juicios):** `evaluador_1.csv` `16292e79…`,
  `evaluador_2.csv` `7108c7a4…` (completas, 132/132 filas cada una).
- **Resultado:** ningún juez pasa el criterio de ICC (límite inferior del IC 95 % ≥ 0,50) en ninguna dimensión.
  Ambos pasan la detección: Haiku 6/6 y GLM 5/6. El ICC humano–humano está entre −0,30 y 0,12 en las siete
  dimensiones, con puntuaciones concentradas en 5 (el evaluador 2 dio 5 a los 24 nodos en la dimensión 1).
- **Cifras secundarias (calculadas aparte, no en los JSON):** en la dimensión 7 (corrección), los evaluadores
  puntuaron 4 o 5 en 6/6 (evaluador 1) y 3/6 (evaluador 2) de los nodos con un error de cálculo o de distractor
  sembrado; los errores son visibles en los cuadernillos.

Este resultado se conserva. La v0.10 del protocolo agrega una referencia de consenso
([`../calibration_consensus_2026-10-28/`](../calibration_consensus_2026-10-28/README.md)) y reporta ambas.

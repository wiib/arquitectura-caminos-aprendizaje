# Puerta de calibración del juez contra el consenso (2026-10-28, v0.10)

Aplicación de la puerta de [`MODEL_SELECTION_PROTOCOL.md`](../../../thesis/MODEL_SELECTION_PROTOCOL.md) §6.4,
v0.10: ICC(A,1) entre cada juez y el **consenso** de los dos evaluadores, más la detección de errores sembrados.
Generado con `scripts/analyze_judgments.py --consensus` (commit `a1b8ed1`) sobre:

- ítems: [`../calibration_2026-10-26/privado/items.jsonl`](../calibration_2026-10-26/README.md);
- hojas independientes: `evaluador_1.csv` `16292e79…`, `evaluador_2.csv` `7108c7a4…` (commit `641c537`);
- consenso: [`../calibration_consensus_2026-10-28/consenso.csv`](../calibration_consensus_2026-10-28/README.md)
  `eafb644d…`, registrado en el commit `935f551` antes de calcular esta puerta; 63 filas conciliadas con motivo,
  ninguna sin acuerdo;
- jueces: Claude Haiku 5.5 (`high`, `../judge_calibration_2026-10-27_r2/claude/`)
  y GLM-5.3 Flash (`max`, [`../judge_calibration_2026-10-27/openrouter/`](../judge_calibration_2026-10-27/README.md)).

Archivos: `claude.json`, `glm.json`. Cada uno incluye también el ICC contra la media humana (v0.9) y el ICC
humano–humano de las hojas independientes.

## Resultado

ICC(A,1) juez–consenso [IC 95 %]; la puerta exige un límite inferior ≥ 0,50.

| Dimensión | n | Claude Haiku 5.5 | GLM-5.3 Flash |
| :--- | ---: | :--- | :--- |
| 1 Alineación | 24 | 0,01 [−0,02; 0,06] | 0,04 [−0,10; 0,27] |
| 2 Progresión de Bloom | 6 | −0,17 [−0,90; 0,69] | −0,25 [−0,98; 0,66] |
| 3 Claridad | 24 | −0,06 [−0,32; 0,27] | −0,15 [−0,49; 0,25] |
| 4 Evaluación formativa | 16 | 0,59 [0,14; 0,84] | 0,69 [0,33; 0,88] |
| 5 Errores conceptuales | 24 | 0,17 [−0,15; 0,50] | 0,10 [−0,26; 0,46] |
| 6 Carga docente | 6 | −0,36 [−1,13; 0,62] | −0,25 [−0,50; 0,50] |
| 7 Corrección | 24 | 0,20 [−0,10; 0,53] | 0,60 [0,28; 0,80] |

- **Ninguna dimensión pasa para ningún juez.** Detección de errores sembrados: Haiku 6/6, GLM 5/6 (pasan el 80 %).
- **Frente a la media humana (v0.9)**, el acuerdo subió sobre todo en las dimensiones 4 y 7. Son las dimensiones en
  que el autor conocía la clave y las puntuaciones de los jueces antes de conciliar (§6.4); esa mejora no puede
  separarse de esa exposición.
- **Consecuencia según la §5 (v0.10):** todas las dimensiones del juez se reportan de forma descriptiva; `SM-G3` y
  el margen de calidad no tienen dimensiones calibradas. Si `SM-G2` puede seguir usando las marcas de error del
  juez (detección aprobada, ICC de la dimensión 7 no aprobado) queda como decisión del equipo.

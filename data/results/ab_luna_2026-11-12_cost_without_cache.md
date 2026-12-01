# Costo de la réplica con `gpt-6-luna` sin descuento por caché (2026-11-12)

Complemento de [`ab_luna_2026-11-12_corrida2/REPORT.md`](ab_luna_2026-11-12_corrida2/REPORT.md), que no se edita.

**Motivo.** El costo del informe usa la tarifa del catálogo del cliente, que cobra los *tokens* de entrada servidos
desde la caché a USD 0,01/M. El capítulo 6 informa el costo del A/B con `deepseek-flash` sin descuento por caché.
Para que el signo de la diferencia no dependa de esa elección, se recalculó el costo de cada camino con todos los
*tokens* de entrada a USD 0,10/M y los de salida a USD 0,50/M.

**Método.** `load_runs` y `summarize` de `analyze_paired_evaluation.py` sobre los 36 pares de
[`ab_luna_2026-11-12_paired_selection.json`](ab_luna_2026-11-12_paired_selection.json), sustituyendo en memoria
`cost_usd = (prompt_tokens × 0,10 + completion_tokens × 0,50) / 10^6`; mismo *bootstrap* (10 000 remuestreos,
semilla `20261020`). No se escribió ningún otro archivo.

| Costo por camino | Δ mediana (esqueleto-primero − *one-shot*), USD | IC 95 % | Mediana de las razones por par |
| :--- | ---: | :--- | ---: |
| Con descuento por caché (informe) | −0,001295 | [−0,002070, −0,000908] | 0,71 |
| Sin descuento por caché | −0,001697 | [−0,002448, −0,001111] | 0,73 |

El signo y la exclusión del cero se mantienen.

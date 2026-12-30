# Corrida confirmatoria de la adenda B con `gpt-6-luna` (2026-11-24)

Corrida de la adenda B del [protocolo de evaluación](../../../thesis/EVALUATION_PROTOCOL.md) (§12), congelada el
2026-11-24 con la aprobación del compañero y del tutor. Contrasta `HB1` (validez de primera pasada) y `HB2` (costo por
camino sin descuento por caché) con la regla de la §12.2: decide el intervalo al 97,5 %.

## 1. Ejecución

- **Código:** commit de congelación `8b4934a`, desde un *worktree* separado y sin cambios; cada `results.json` y el
  manifiesto registran `code.commit = 8b4934a…` y `code.dirty = false`. La salida se escribió fuera de ese árbol, en
  este directorio del repositorio principal.
- **Configuración (§12.3):** `openai:gpt-6-luna`; `SEND_SAMPLING_PARAMS=false`, `RICH_CONTENT_ENABLED=false`,
  `NODE_PROMPT_VERSION=node-v1`, `SKELETON_PROMPT_VERSION=skeleton-v1`, `LLM_MAX_TOKENS=40960`; objetivos
  `golden_set_confirmatorio_2026-11-14.json` (SHA-256 `76dbb56d…`); semilla del calendario `20261116`.
- **Orden:**

  ```bash
  ../../.venv/bin/python scripts/run_ab_evaluation.py --execute \
      --golden-set ../../data/results/golden_set_confirmatorio_2026-11-14.json \
      --model openai:gpt-6-luna --seed 20261116 \
      --output-dir ../../data/results/ab_luna_confirmatoria_2026-11-24
  ```

- **Ventana:** 2026-11-25 02:24:54 a 03:22:53 UTC (21:24 a 22:22 del 2026-11-24, hora de Ecuador), 58 min.
- **Gasto:** USD 0,336857 facturado (con descuento por caché) y USD 0,364770 sin descuento, sumando todas las
  llamadas de los 72 caminos, también las del brazo fallido. Con el humo
  (`ab_luna_confirmatoria_smoke_2026-11-24`), unos USD 0,35,
  por debajo del tope de USD 2.
- **Reintentos:** ninguno. `--retry-failed` sin `--execute` y con las variables de la §12.3 informa 0 pares para
  reintentar; el único fallo es de validez (§12.6). Sin esas variables, el arnés rechaza el reintento por configuración
  distinta, como está previsto.

## 2. Muestra

- 36/36 pares completos, 12 objetivos con 3 repeticiones cada uno; ningún objetivo sin par completo.
- **Un par con un brazo fallido:** `science-velocity-8no`, repetición 1 (`baseline_first`, `cold_expected`). El brazo
  *one-shot* agotó las reparaciones del bucle de validación (`ArtifactRegenerationExhaustedError`) y vale 0 en `P1`;
  su costo está registrado en `failed_arm_usage` (3 llamadas, 29 906 *tokens*, USD 0,006759 con descuento). El brazo
  esqueleto-primero de ese par fue válido en primera pasada. Las métricas continuas distintas del costo quedan sin
  valor en ese par, como fija la §12.6.
- Intentos fallidos conservados: 1 (el mismo par; no se reintenta por ser de validez).

## 3. Veredictos (§12.2)

| Hipótesis | Métrica | Dirección | n objetivos | Mediana Δ | IC 97,5 % (decide) | IC 95 % | Veredicto |
| :--- | :--- | :---: | ---: | ---: | :--- | :--- | :--- |
| `HB1` | `P1`, validez de primera pasada | > 0 | 12 | +1,0 | [+1,0, +1,0] | [+1,0, +1,0] | **Confirmada** (intervalo degenerado) |
| `HB2` | Costo por camino sin descuento por caché (USD) | < 0 | 12 | −0,001745 | [−0,004008, −0,001429] | [−0,003738, −0,001429] | **Confirmada** |

*Bootstrap* por conglomerados de objetivos, 10 000 remuestreos, semilla `20261020`
([análisis pareado](../ab_luna_confirmatoria_2026-11-24_paired_analysis.json),
[selección](../ab_luna_confirmatoria_2026-11-24_paired_selection.json)).

### `HB1`: lectura del intervalo degenerado

Como fija la §12.2, el intervalo [+1,0, +1,0] no mide precisión: indica que casi todos los objetivos tuvieron la misma
diferencia. Se informa con los conteos, las diferencias por objetivo y la sensibilidad.

- **Conteos:** esqueleto-primero 36/36 caminos válidos en primera pasada; *one-shot* 1/36 (definición corregida de
  `P1`: en *one-shot*, `regeneration_attempts == 1` y validación superada; en esqueleto-primero, un solo intento en el
  esqueleto y en cada nodo y materialización completa).
- **Diferencias por objetivo:** +1,0 en 11 objetivos; +0,67 en `math-central-dispersion-9no`, donde *one-shot* pasó
  en primera pasada en la repetición 3.
- **Sensibilidad con modelo mixto** ([`primary_36_pairs.json`](../ab_luna_confirmatoria_2026-11-24_mixed_model/primary_36_pairs.json)):
  modelo lineal mixto Δ +0,972, IC 95 % [+0,918, +1,027], varianza del intercepto por objetivo 0,0000 (converge, con
  el aviso de `statsmodels` de que el estimador queda en el borde del espacio de parámetros); logístico bayesiano,
  log-odds +6,122 [+4,575, +7,668]. Ninguno incluye el cero. Con *one-shot* casi siempre en 0, estas cifras tampoco
  miden bien la magnitud; se informan como comprobación de dirección.

### `HB2`: diferencias por objetivo

Esqueleto-primero costó menos en 11 de 12 objetivos (Δ por objetivo entre −0,004852 y −0,000824 USD). En
`math-quadratic-equations-10mo` costó algo más (Δ +0,000092 USD).

## 4. Secundarias (descriptivas, IC 95 %)

Sin lectura confirmatoria aunque el intervalo excluya el cero (§12.1). Diferencia `esqueleto-primero − one-shot`,
mediana por objetivo, n = 12 objetivos.

| Métrica | Mediana Δ | IC 95 % |
| :--- | ---: | :--- |
| *Tokens* por camino (`P2`) | −383,75 | [−13 104,5, +2 174,0] |
| Costo por 1 000 palabras (`P3`, USD) | −0,008445 | [−0,010954, −0,006746] |
| Tiempo de generación (ms) | −21 797,0 | [−26 789,5, −14 955,0] |
| Tiempo de pared (`P4`, ms) | −21 707,5 | [−26 713,5, −14 869,0] |
| Costo por camino con descuento por caché (USD) | −0,001691 | [−0,002842, −0,001205] |
| Costo por artefacto (USD) | −0,000462 | [−0,000606, −0,000280] |

**No calculado en este informe:** las puertas G4 (`D-01`) y G5 (`D-02`), RNF-02 y el desglose por asignatura
(`D-29`). En la réplica se calcularon sin script versionado (§12.7); quedan como descriptivos pendientes y no
cambian los veredictos.

## 5. Desviaciones

Ninguna respecto de la adenda B congelada. Notas de ejecución, sin efecto en el diseño ni en el análisis:

- La corrida y el humo salieron de un *worktree* en el commit de congelación, para que los cambios del manuscrito
  que el equipo hacía en paralelo no ensuciaran el árbol registrado.
- Las carpetas llevan la fecha local (2026-11-24); las marcas de tiempo de los archivos están en UTC (2026-11-25).
- El análisis pareado y el modelo mixto se ejecutaron desde el mismo *worktree*, con los scripts del commit
  `8b4934a`.

## 6. Archivos

| Archivo | Contenido |
| :--- | :--- |
| `manifest.json` | Calendario, configuración, commit y estado de cada par. |
| `<objetivo>/run_<n>/` | `results.json`, caminos de ambos brazos y contexto recuperado de cada par. |
| [`../ab_luna_confirmatoria_2026-11-24_paired_selection.json`](../ab_luna_confirmatoria_2026-11-24_paired_selection.json) | Pares seleccionados y fallos conservados. |
| [`../ab_luna_confirmatoria_2026-11-24_paired_analysis.json`](../ab_luna_confirmatoria_2026-11-24_paired_analysis.json) | Análisis pareado con la lectura de la adenda B. |
| [`../ab_luna_confirmatoria_2026-11-24_mixed_model/`](../ab_luna_confirmatoria_2026-11-24_mixed_model/primary_36_pairs.json) | Sensibilidad con modelo mixto. |

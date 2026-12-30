# Adenda C — paridad del contrato de salida: informe de la corrida (2026-12-04)

- **Protocolo:** [adenda C](../../../thesis/EVALUATION_PROTOCOL.md) (§13), congelada el 2026-12-04. Análisis de
  sensibilidad prerregistrado de la corrida confirmatoria de la adenda B (`E-26`), sobre los mismos 12 objetivos. No
  es un estudio sobre objetivos inéditos ni una confirmación independiente.
- **Código:** commit `01f9abf` (rama `feature/adenda-c-paridad-contrato`), desde un *worktree* separado y sin cambios;
  cada `results.json` registra `code.commit = 01f9abf…` y `code.dirty = false` (36/36). La salida se escribió fuera de
  ese árbol, en este directorio del repositorio principal, como en la adenda B.
- **Configuración (§13.3):** `openai:gpt-6-luna`; `SEND_SAMPLING_PARAMS=false`, `RICH_CONTENT_ENABLED=false`,
  `NODE_PROMPT_VERSION=node-v1`, `SKELETON_PROMPT_VERSION=skeleton-v1`, `GENERATION_PROMPT_VERSION=bundle-v2`,
  `LLM_MAX_TOKENS=40960`; objetivos `golden_set_confirmatorio_2026-11-14.json` (SHA-256 `76dbb56d…`); semilla del
  calendario `20261204`; semilla del análisis `20261020`.
- **Ejecución:** 36 pares, del 2026-12-05 04:58:21 a 05:51:30 UTC (53 min); 0 fallos, 0 reintentos.
- **Gasto:** USD 0,298181 sin descuento por caché (USD 0,281300 con descuento); con el humo, USD 0,308809 sin
  descuento. Tope: USD 2.
- **Integridad:** [`SHA256SUMS`](SHA256SUMS) (145 archivos), generado al terminar la corrida y antes del análisis.
  Este informe y los análisis no entran en él.

## 1. Contrastes principales (IC 97,5 %, §12.2)

Diferencia esqueleto-primero − *one-shot*, mediana por objetivo; *bootstrap* de objetivos con 10 000 remuestreos.
El script rotula los contrastes `HB1` y `HB2`; aquí se leen como `HC1` y `HC2`.

| Contraste | Métrica | Dirección prevista | Mediana Δ | IC 97,5 % | IC 95 % | Veredicto |
| :--- | :--- | :---: | ---: | :--- | :--- | :--- |
| `HC1` | Primera pasada (`P1`): 36/36 frente a 26/36 | > 0 | +0,333 | 0,0 a +0,667 | 0,0 a +0,5 | **no confirmada** |
| `HC2` | Costo por camino sin caché, USD | < 0 | +0,000237 | −0,002421 a +0,000938 | −0,001388 a +0,000817 | **no confirmada** |

- `HC1`: el extremo inferior del intervalo es 0 (en 5 de los 12 objetivos la diferencia fue 0), así que la regla de
  la §12.2 no confirma la hipótesis. La dirección se mantiene: esqueleto-primero pasó en 36/36 y *one-shot* en
  26/36. El caso no es degenerado.
- `HC2`: el intervalo incluye el cero y la mediana tiene el signo contrario al previsto; no hay diferencia de costo
  detectable.

## 2. Descriptivas (IC 95 %, sin lectura de contraste)

| Métrica | Mediana Δ | IC 95 % |
| :--- | ---: | :--- |
| *Tokens* por camino | +8 072,5 | +1 114,0 a +10 668,0 |
| Latencia extremo a extremo, s | −3,2 | −21,6 a +1,2 |
| Costo por camino con caché, USD | +0,000232 | −0,000996 a +0,000913 |
| Costo por 1 000 palabras, USD | +0,000512 | −0,002928 a +0,001259 |
| Costo por artefacto, USD | −0,000006 | −0,000140 a +0,000114 |
| Palabras por camino | +28,5 | −10,0 a +76,5 |
| Artefactos por camino | −1,0 | −2,0 a −0,5 |

Medianas por brazo (36 caminos cada uno):

| Brazo | `P1` | Costo sin caché, USD | *Tokens* | Palabras | Artefactos | Latencia, s |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Esqueleto-primero | 36/36 | 0,003902 | 18 963 | 478 | 8,0 | 30,8 |
| *One-shot* (`bundle-v2`) | 26/36 | 0,003339 | 9 317 | 460 | 8,0 | 32,8 |

**Modelo lineal mixto** (`P1 ~ brazo`, intercepto aleatorio por objetivo, REML; `statsmodels` 0.15.0): +0,278
(IC 95 % de +0,131 a +0,424); convergió, con el aviso de que el estimador queda en el borde del espacio de
parámetros (varianza del intercepto 0,0026). Secundario (logístico bayesiano): *log-odds* +3,339 (IC 95 % de +1,370
a +5,308). Son sensibilidades descriptivas; no deciden `HC1`.

**Por asignatura** (descriptivo, `D-29`): *one-shot* pasó en 11/18 caminos de Matemática y 15/18 de Ciencias
Naturales; esqueleto-primero, en 18/18 en las dos.

## 3. Métrica diagnóstica: errores del primer intento *one-shot*

[`../ab_luna_paridad_2026-12-04_contract_errors.json`](../ab_luna_paridad_2026-12-04_contract_errors.json)
(`scripts/analyze_contract_parity.py`).

| Corrida | Primera pasada | Primeros intentos fallidos con errores | Con algún error de enumerados | Errores de enumerados | Otros errores | Con la lista llena (10) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Adenda B (`bundle-v1`, `E-26`) | 1/35 con métricas | 34 | 34 | 207 | 29 | 10 |
| Adenda C (`bundle-v2`) | 26/36 | 10 | **0** | **0** | 68 | 0 |

Con `bundle-v2` desaparecieron los valores fuera de los enumerados. Los 68 errores restantes son todos del mismo
tipo: `assessment_rubric` con `question_prompt` vacío y `options: []` en artefactos que no son de evaluación (el
esquema admite `null` o una rúbrica completa). Esa restricción está en las reglas de `node-v1` y en su validador,
no en los bloques de contrato; es una de las diferencias que la §13.4 declara. Las 10 reparaciones la corrigieron en
el segundo intento.

## 4. Cambio del brazo *one-shot* respecto de la adenda B (descriptivo)

Mismos objetivos, días distintos; no es una comparación pareada y no lleva intervalo.

| Objetivo | `P1` *one-shot*, adenda B | `P1` *one-shot*, adenda C |
| :--- | ---: | ---: |
| `math-central-dispersion-9no` | 1/3 | 3/3 |
| `math-counting-probability-9no` | 0/3 | 2/3 |
| `math-pythagorean-theorem-8no` | 0/3 | 2/3 |
| `math-quadratic-equations-10mo` | 0/3 | 1/3 |
| `math-quadratic-function-10mo` | 0/3 | 1/3 |
| `math-rational-powers-8no` | 0/3 | 2/3 |
| `science-balanced-forces-9no` | 0/3 | 3/3 |
| `science-cell-cycle-9no` | 0/3 | 2/3 |
| `science-food-webs-8no` | 0/3 | 1/3 |
| `science-rock-cycle-10mo` | 0/3 | 3/3 |
| `science-velocity-8no` | 0/3 | 3/3 |
| `science-viruses-10mo` | 0/3 | 3/3 |
| **Total** | **1/36** | **26/36** |

Mediana del costo *one-shot* sin caché: USD 0,005715 en la adenda B y 0,003339 en la adenda C; *tokens*: 19 268 y
9 317. Esqueleto-primero, con los mismos *prompts* en las dos corridas, quedó estable (36/36 en ambas; USD 0,003850
y 0,003902; 18 765 y 18 963 *tokens*).

## 5. Lectura según la §13.7

Con la misma información del contrato en los dos brazos, la ventaja de primera pasada de la adenda B **no se
mantiene** con la regla prerregistrada, y la diferencia de costo desaparece. La mayor parte de la diferencia medida
en `E-26` (36/36 frente a 1/36) se debía a la información del *prompt*, no al flujo. Queda una diferencia en la misma
dirección (36/36 frente a 26/36), que el modelo mixto estima en +0,28, pero el intervalo de decisión de `HC1` toca el
cero y no basta para confirmarla. Según la §13.7, la ventaja de primera pasada no se atribuye al flujo, y la
justificación de esqueleto-primero descansa en la revisión docente de la estructura antes del contenido; la misma
regla rige para `HC2` y `C-05`.

Las diferencias que se mantienen entre los brazos (§13.4) siguen vigentes: los validadores semánticos adicionales de
esqueleto-primero hacen su primera pasada más estricta, y el único error *one-shot* restante corresponde a una regla
que solo los *prompts* de esqueleto-primero escriben.

## 6. Notas de ejecución y desviaciones

Ninguna respecto de la adenda C congelada. Notas, sin efecto en el diseño ni en el análisis:

- **Humo** (`../ab_luna_paridad_smoke_2026-12-04`, fuera de la muestra): un
  par (`math-rational-powers-8no` r1, `baseline_first`), sin fallos, USD 0,010628 sin descuento. Salió del commit
  congelado en el repositorio principal y su `results.json` registra `dirty: true` por su propia carpeta de salida,
  sin seguimiento mientras corría (el manifiesto, escrito antes, registra `false`). Por eso la corrida salió de un
  *worktree*, como la adenda B. El primer intento *one-shot* del humo falló por `assessment_rubric` vacío; es un
  resultado del modelo, no un problema técnico, y no detuvo la corrida.
- **Modelo mixto:** el `.venv` no tiene `statsmodels`; se usó un entorno aparte con el extra `analysis` del proyecto
  (`statsmodels` 0.15.0, la versión de `E-26`) y las dependencias del proyecto. Con ese entorno, el modelo principal
  reproduce exactamente el de `E-26`; el secundario difiere en la séptima cifra decimal.
- El análisis pareado, el modelo mixto y la métrica diagnóstica se ejecutaron con los scripts del commit `01f9abf`
  desde el *worktree*. El análisis pareado reproduce byte a byte el de `E-26` sobre sus datos.
- Las carpetas llevan la fecha local de inicio (2026-12-04); las marcas de tiempo están en UTC (2026-12-05).

## 7. Archivos

- `manifest.json`, `<objetivo>/run_<n>/` — datos crudos de la corrida.
- `SHA256SUMS` — integridad de los datos crudos.
- `../ab_luna_paridad_2026-12-04_paired_selection.json`, `../ab_luna_paridad_2026-12-04_paired_analysis.json` —
  selección y análisis pareado (`--addendum-b --volume-metrics`).
- `../ab_luna_paridad_2026-12-04_mixed_model/primary_36_pairs.json` — modelo mixto.
- `../ab_luna_paridad_2026-12-04_contract_errors.json` — métrica diagnóstica de las adendas B y C.

# Réplica exploratoria de la comparación de flujos con `gpt-6-luna` (2026-11-12)

- **Estado:** completa, **36/36 pares**, sin fallos ni reintentos. Réplica **exploratoria** (adenda A, `D-27`); el
  resultado pre-registrado con `deepseek-flash` ([`ab_2026-10-22/REPORT.md`](../ab_2026-10-22/REPORT.md) y su
  [corrección de `P1`](../ab_2026-10-22_first_pass_correction.md)) no cambia.
- **Protocolo:** [`thesis/EVALUATION_PROTOCOL.md`](../../../thesis/EVALUATION_PROTOCOL.md) §11 (adenda A), con visto
  bueno del autor y del tutor el 2026-11-12.
- **Código:** commit `6a7f5d0` (rama `feature/replica-luna`), árbol limpio al iniciar (`manifest.json`).
- **Configuración:** `openai:gpt-6-luna`; `SEND_SAMPLING_PARAMS=false`, `RICH_CONTENT_ENABLED=false`,
  `NODE_PROMPT_VERSION=node-v1`, `LLM_MAX_TOKENS=40960`; semilla del calendario `20261020`. *Prompts* `skeleton-v1`,
  `node-v1` y `bundle-v1` con las huellas del A/B (`0ec9dc22…`, `f2b8c1de…`, `986bd789…`).
- **Ventana:** 2026-11-12, 14:19–15:59 UTC (99,5 min).

## 1. Ejecución

| Elemento | Valor |
| :--- | :--- |
| Pares programados / completos | 36 / 36 (18 `baseline_first`, 18 `skeleton_first`) |
| Fallos de transporte o decodificación | 0 (no se aplicó la política de reintentos) |
| Llamadas truncadas | 0 |
| Costo estimado de la corrida | USD 0,353579 (esqueleto-primero 0,142987; *one-shot* 0,210592) |

El costo es una estimación con la tarifa del catálogo del cliente (USD 0,10/M de entrada, 0,50/M de salida,
0,01/M de entrada en caché), no una factura. Gasto total de la réplica, sumando el humo y el intento interrumpido
(sección 5): USD 0,548786, bajo la cota de USD 2.

## 2. Análisis pareado

`analyze_paired_evaluation.py` sobre los 36 pares
([`ab_luna_2026-11-12_paired_selection.json`](../ab_luna_2026-11-12_paired_selection.json)): mediana por objetivo,
diferencia pareada y bootstrap por conglomerados de objetivos (10 000 remuestreos, semilla `20261020`), con la
definición corregida de `P1` (`D-16`). Salida:
[`ab_luna_2026-11-12_paired_analysis.json`](../ab_luna_2026-11-12_paired_analysis.json).

| Métrica | Δ mediana (esqueleto-primero − *one-shot*) | IC 95 % bootstrap | ¿Excluye 0? |
| :--- | ---: | :--- | :---: |
| `path_first_pass` (`P1`) | +1,0 | [+1,0, +1,0] | sí |
| `tokens` | +1 517,5 | [−1 364,5, +2 792,5] | no |
| `cost_usd` | −0,001295 | [−0,002070, −0,000908] | sí |
| `generation_ms` | −8 525 | [−16 785, +5 474,5] | no |
| `wall_ms` | −8 467,5 | [−16 721,5, +5 530] | no |
| `cost_per_1k_words` | −0,006522 | [−0,010176, −0,004555] | sí |
| `cost_per_artifact` | −0,000343 | [−0,000449, −0,000311] | sí |

**Primera pasada:** esqueleto-primero 35/36, *one-shot* 0/36. La diferencia por objetivo es +1,0 en 11 de 12 y
+0,67 en `math-algebraic-language-8no`, cuyo esqueleto necesitó una reparación en `r1`.

### Medianas absolutas (36 caminos por brazo)

| Métrica | Esqueleto-primero | *One-shot* | Razón |
| :--- | ---: | ---: | ---: |
| Tokens | 19 023,5 | 19 376,5 | 0,98 |
| Tokens de entrada | 13 640 | 10 423 | 1,31 |
| Tokens de salida | 5 034 | 9 557,5 | 0,53 |
| Tokens de razonamiento | 2 220 | 1 759,5 | 1,26 |
| Costo (USD) | 0,003843 | 0,005380 | 0,71 |
| Tiempo de pared (ms) | 67 469,5 | 76 103 | 0,89 |
| Palabras | 468 | 369 | 1,27 |
| Artefactos | 7 | 6 | 1,17 |
| Nodos | 4 | 5 | 0,80 |
| Intentos del *one-shot* | — | 2 | — |

El costo baja con casi los mismos tokens porque cambia su composición: el *one-shot* repite la generación completa
del camino al reparar (mediana de 2 intentos), así que produce casi el doble de tokens de salida, que cuestan cinco
veces más que los de entrada. La salida pesa el 66 % del costo en esqueleto-primero y el 88 % en *one-shot*
(medianas de `cost_breakdown.output_share`).

### Por qué falla la primera pasada del *one-shot*

Los 36 caminos *one-shot* necesitaron reparación (25 con 2 intentos, 11 con 3). En el primer intento, el validador
rechazó sobre todo valores fuera de los enumerados del contrato: `edge_type` en 34 caminos (p. ej. `ADAPTIVE`,
`CONDITIONAL`), `node_type` en 25 (`ASSESSMENT`) y `feedback_category` en 21; en 18 caminos solo hubo errores de ese
tipo. Le siguen la falta de `text_content` (14) y campos requeridos de `curriculum_metadata` (2). Con `deepseek-flash`
el mecanismo fue el mismo, con menor frecuencia: 27 de 34 caminos necesitaron reparación, 22 solo por enumerados,
sobre todo `feedback_category` (26). En esqueleto-primero el modelo genera un nodo a la vez contra un esquema más
pequeño, y ese tipo de error no apareció.

### Sensibilidad con modelo mixto (`P1`, §4.4)

`analyze_mixed_model.py` con la especificación de `V-01` (salida:
[`ab_luna_2026-11-12_mixed_model/primary_36_pairs.json`](../ab_luna_2026-11-12_mixed_model/primary_36_pairs.json)):

- **Principal** (lineal mixto, intercepto aleatorio por objetivo, REML): Δ +0,972, IC 95 % [+0,918, +1,027];
  convergió, con aviso de estimación en el borde (varianza del intercepto ≈ 0). El límite superior pasa de 1 porque el
  modelo es lineal sobre una proporción casi en el extremo.
- **Secundario** (logístico mixto bayesiano, Bayes variacional): log-odds +5,895, IC 95 % [+4,627, +7,164].

Ambos excluyen 0 y concuerdan con el análisis pareado. No hay pares faltantes, así que no aplica la sensibilidad por
exclusión de objetivos del A/B original.

### Puertas `D-01` (G4) y `D-02` (G5)

- **G4 (camino esqueleto-primero ≤ 60 s):** falla. 13/36 caminos quedaron en ≤ 60 s; mediana 67,5 s (mínimo 42,0,
  máximo 663,3).
- **G5 (tokens ≤ +20 % frente a *one-shot*):** 30/36 pares quedaron en ≤ +20 %; razón mediana 1,031. La puerta se
  aplica por par como en el A/B; no se cumple en los 36.

### Desglose por asignatura (descriptivo, `D-29`)

| Asignatura | Pares | Razón mediana de costo | Razón mediana de tiempo | Primera pasada esqueleto-primero |
| :--- | ---: | ---: | ---: | ---: |
| Matemática | 18 | 0,76 | 0,95 | 17/18 |
| Ciencias Naturales | 18 | 0,75 | 0,89 | 18/18 |

Los resultados de Ciencias Naturales son exploratorios; no se afirma nada de esa asignatura por separado.

## 3. Comparación descriptiva con el A/B de `deepseek-flash`

Los *prompts* son idénticos, pero cambian el modelo, el muestreo, la cota de salida y el resto del código (§11.3); la
comparación es descriptiva.

| Métrica | `deepseek-flash` (34 pares) | `gpt-6-luna` (36 pares) |
| :--- | :--- | :--- |
| `P1`, primera pasada | 22/34 frente a 7/34; Δ +0,33 [+0,17, +0,83] | 35/36 frente a 0/36; Δ +1,0 [+1,0, +1,0] |
| Δ tokens | +21 611,5 (excluye 0) | +1 517,5 (no excluye 0) |
| Δ costo (USD) | +0,004504 (excluye 0) | −0,001295 (excluye 0) |
| Δ tiempo de pared (ms) | +57 401 (excluye 0) | −8 467,5 (no excluye 0) |
| Δ costo por 1 000 palabras | −0,005827 (excluye 0) | −0,006522 (excluye 0) |
| Δ costo por artefacto | +0,000224 (excluye 0) | −0,000343 (excluye 0) |
| Razón mediana de palabras | 4,18 | 1,27 |
| G4 / G5 | 0/34 / 2/34 | 13/36 / 30/36 |

Se mantienen la ventaja de esqueleto-primero en primera pasada y el menor costo por 1 000 palabras. Cambia el signo
del costo por camino y del costo por artefacto, y la diferencia de tokens y tiempo deja de ser concluyente. Con
`deepseek-flash`, esqueleto-primero escribía cuatro veces más que *one-shot*; con `gpt-6-luna`, 1,27 veces. Buena parte
del sobrecosto del A/B original era, por tanto, volumen de contenido, y depende del modelo.

## 4. Desviaciones y notas

1. **Intento interrumpido, no analizado.** Un primer intento con la misma configuración se cortó al cerrarse la sesión
   de la terminal (pares 1–14, commit `ac004e5`), y su reanudación con `--start-pair 15` (pares 15–19, commit
   `8d45d36`) se pausó a pedido del autor. Ninguno de esos 19 pares falló. El autor decidió repetir los 36 pares en una
   sola corrida **antes de analizar** esos datos. Se conservan en `../ab_luna_2026-11-12/`
   y `../ab_luna_2026-11-12_resume/`.
2. **Commit distinto del de la adenda.** La §11.4 nombra `ac004e5`; la corrida usó `6a7f5d0`, que añade `--start-pair`
   al runner (sin efecto en un calendario completo) y los datos del intento interrumpido. El arnés, los *prompts* y la
   configuración no cambian.
3. **Latencia atípica.** En `math-inequalities-q-9no` r3, una llamada del esqueleto tardó 616,5 s en devolver
   1 277 tokens, sin reintentos ni truncamiento (camino de 663,3 s). Se conserva; el análisis usa medianas por
   objetivo.
4. **Caché.** Las etiquetas `cold_expected`/`warm_expected` son del calendario; la caché del proveedor no se controla
   y se registra solo como covariable descriptiva (§2.2).
5. **Costo de los reintentos.** El costo de *one-shot* incluye sus intentos de reparación, como en el A/B original.

## 5. Archivos

- `manifest.json` — calendario, códigos de salida y tiempos de los 36 pares; `run.log` — salida completa.
- `<objetivo>/run_<n>/` — `results.json`, `bundle_skeleton_first.json`, `bundle_one_shot.json`, `rag_context.json`.
- [`../ab_luna_2026-11-12_paired_selection.json`](../ab_luna_2026-11-12_paired_selection.json) — los 36 pares analizados.
- [`../ab_luna_2026-11-12_paired_analysis.json`](../ab_luna_2026-11-12_paired_analysis.json) — análisis pareado.
- [`../ab_luna_2026-11-12_mixed_model/primary_36_pairs.json`](../ab_luna_2026-11-12_mixed_model/primary_36_pairs.json) — modelo mixto.
- `../ab_luna_smoke_2026-11-12/` — par de humo, fuera de la muestra.

## 6. Interpretación

Con un segundo modelo, de forma exploratoria, esqueleto-primero mantuvo su ventaja en validez de primera pasada y en
costo por 1 000 palabras. El sobrecosto de *tokens*, costo y tiempo que mostró `deepseek-flash` no se repitió: con
`gpt-6-luna` el costo por camino fue menor y las diferencias de *tokens* y tiempo no fueron concluyentes. Las dos
puertas (G4, G5) siguen sin cumplirse en todos los pares. La réplica no cambia el resultado pre-registrado; indica que
el costo relativo de los dos flujos depende del modelo, sobre todo de cuánto contenido escribe cada flujo y de cuántas
veces debe repetirse la generación completa.

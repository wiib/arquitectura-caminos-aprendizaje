# T-11 — Viabilidad del SLM en el teléfono

Generado por `tools/consolidar_viabilidad.py --analisis` (VR6, `PLAN-edge-analysis.md` fase 4). No se transcribe a mano (protocolo §8).

## Procedencia

- Fecha (UTC): 2026-11-23T21:51:27Z
- Commit: `27968249e6e62f1c444bcfe7b539de9814f64b72`
- Umbrales: `umbrales_viabilidad.json`, SHA-256 `e21a0e5afe68025c311a65b4c78aa891783aeac6ed9637a7719df3d81798efb7`, estado congelado (v1.0)
- Bootstrap por conglomerados: 10000 remuestreos, semilla 42
- CSV de entrada: 25 (SHA-256 en `analisis.json`, clave `procedencia`)

Lectura: los resultados son por teléfono; no hay inferencia entre teléfonos ni por gama (EA-D4). «no disponible» significa que falta la entrada de la métrica, no que la celda falle.

## Tabla por celda

| Teléfono | Modelo | Runtime | Backend | Sesiones T1/T2/T0 | EV-P5 | IC 95 % | SLM − base (EV-G4) | TTFT mediana, ms | Decode, tok/s | RAM pico, MB | Memoria A/B | EV-G4 | Activación | Evaluación local |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `4581751f3ddfc5aa` (3.6 GB) | Gemma 4 E2B | LiteRT-LM | CPU | 0/2/0 | — | — | — | — | — | 1250 | no cumple / cumple | no disponible | no cumple | no cumple |
| `4581751f3ddfc5aa` (3.6 GB) | Gemma 4 E2B | LiteRT-LM | GPU | 0/2/0 | — | — | — | 18531 | — | 2008 | no cumple / cumple | no disponible | no cumple | no cumple |
| `4581751f3ddfc5aa` (3.6 GB) | Qwen3-1.7B-Q4_0.gguf | llama.cpp | CPU | 0/2/0 | — | — | — | — | — | 1327 | no cumple / cumple | no disponible | no cumple | no cumple |
| `4581751f3ddfc5aa` (3.6 GB) | Ternary Bonsai 2 2B | llama.cpp | CPU | 0/2/0 | — | — | — | — | — | 759 | cumple / cumple | no disponible | no cumple | no cumple |
| `4581751f3ddfc5aa` | Ternary Bonsai 2 2B | ninguno |  | 0/0/1 | — | — | — | — | — | — | — / — | — | — | — |
| `64aeb65c411df2b3` (7.3 GB) | Gemma 4 E2B | LiteRT-LM | CPU | 0/2/0 | — | — | — | 7054 | — | 1544 | no cumple / cumple | no disponible | no cumple | no cumple |
| `64aeb65c411df2b3` (7.3 GB) | Gemma 4 E2B | LiteRT-LM | GPU | 0/2/0 | — | — | — | 705 | 9.90 | 2299 | no cumple / cumple | no disponible | no cumple | no cumple |
| `64aeb65c411df2b3` (7.3 GB) | Qwen3-1.7B-Q4_0.gguf | llama.cpp | CPU | 0/2/0 | — | — | — | 1546 | 18.89 | 2411 | no cumple / cumple | no disponible | no cumple | no cumple |
| `64aeb65c411df2b3` (7.3 GB) | Ternary Bonsai 2 2B | llama.cpp | CPU | 0/2/0 | — | — | — | 4784 | 11.06 | 855 | cumple / cumple | no disponible | no cumple | no cumple |
| `763ad71ebd74783d` (7.5 GB) | Gemma 4 E2B | LiteRT-LM | CPU | 0/2/0 | — | — | — | — | — | 1852 | no cumple / cumple | no disponible | no cumple | no cumple |
| `763ad71ebd74783d` (7.5 GB) | Gemma 4 E2B | LiteRT-LM | GPU | 0/2/0 | — | — | — | — | — | 1952 | no cumple / cumple | no disponible | no cumple | no cumple |
| `763ad71ebd74783d` (7.5 GB) | Qwen3-1.7B-Q4_0.gguf | llama.cpp | CPU | 0/2/0 | — | — | — | — | — | 1334 | no cumple / cumple | no disponible | no cumple | no cumple |
| `763ad71ebd74783d` (7.5 GB) | Ternary Bonsai 2 2B | llama.cpp | CPU | 0/2/0 | — | — | — | — | — | 782 | cumple / cumple | no disponible | no cumple | no cumple |

EV-G4 provisional: sin las líneas base numéricas (`--verificador`), solo se compara con la textual.

## Por teléfono (propuestas para el equipo, §5.2 y §5.3)

### `4581751f3ddfc5aa`

- Gama declarada en el CSV: mid-range
- EV-G6: cumple
- Propuesta de modelo: ninguna celda activa el módulo: degradación controlada (§5.4)
- Entradas del umbral de hardware: —

### `64aeb65c411df2b3`

- Gama declarada en el CSV: mid-range
- EV-G6: no disponible (el teléfono no tiene sesiones de T0)
- Propuesta de modelo: ninguna celda activa el módulo: degradación controlada (§5.4)
- Entradas del umbral de hardware: —

### `763ad71ebd74783d`

- Gama declarada en el CSV: mid-range
- EV-G6: no disponible (el teléfono no tiene sesiones de T0)
- Propuesta de modelo: ninguna celda activa el módulo: degradación controlada (§5.4)
- Entradas del umbral de hardware: —

## Comparaciones pareadas dentro de cada teléfono (§4.4)

| Teléfono | Métrica | A | B | Casos comunes | A − B | IC 95 % |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| `4581751f3ddfc5aa` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Gemma 4 E2B · LiteRT-LM · GPU | 45 | 0.000 | [0.000, 0.000] |
| `4581751f3ddfc5aa` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `4581751f3ddfc5aa` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `4581751f3ddfc5aa` | EV-P6 | Gemma 4 E2B · LiteRT-LM · GPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `4581751f3ddfc5aa` | EV-P6 | Gemma 4 E2B · LiteRT-LM · GPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `4581751f3ddfc5aa` | EV-P6 | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `64aeb65c411df2b3` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Gemma 4 E2B · LiteRT-LM · GPU | 45 | -0.322 | [-0.389, -0.244] |
| `64aeb65c411df2b3` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | -0.256 | [-0.389, -0.133] |
| `64aeb65c411df2b3` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | -0.122 | [-0.211, -0.056] |
| `64aeb65c411df2b3` | EV-P6 | Gemma 4 E2B · LiteRT-LM · GPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | 0.067 | [-0.100, 0.222] |
| `64aeb65c411df2b3` | EV-P6 | Gemma 4 E2B · LiteRT-LM · GPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.200 | [0.078, 0.311] |
| `64aeb65c411df2b3` | EV-P6 | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.133 | [-0.011, 0.289] |
| `763ad71ebd74783d` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Gemma 4 E2B · LiteRT-LM · GPU | 45 | 0.000 | [0.000, 0.000] |
| `763ad71ebd74783d` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `763ad71ebd74783d` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `763ad71ebd74783d` | EV-P6 | Gemma 4 E2B · LiteRT-LM · GPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `763ad71ebd74783d` | EV-P6 | Gemma 4 E2B · LiteRT-LM · GPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `763ad71ebd74783d` | EV-P6 | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |

## Métricas no disponibles

| Métrica | Motivo | Celdas |
| :--- | :--- | ---: |
| EV-P2 | sin ram_pico_mb | 1 |
| EV-P5 | la celda no tiene sesiones de T1 | 13 |
| EV-P6 | la celda no tiene sesiones de T2 (modo de reformulación: VR9) | 1 |
| EV-P7 | sin carga_modelo_ms | 1 |
| EV-P8 | la celda no tiene sesiones de T0 | 12 |
| EV-P9 | la celda no tiene sesiones de T2 (modo de reformulación: VR9) | 1 |
| EV-S1 | la celda no tiene sesiones de T1 | 13 |
| EV-S10 | la celda no tiene sesiones de T1 | 13 |
| EV-S6 | la celda no tiene sesiones de T1 | 13 |
| EV-S7 | requiere la decisión de la puerta en modo PRODUCCION frente al resultado (modo_puerta; VR5) | 13 |
| EV-S8 | sin pesos_mb en la bitácora | 1 |
| EV-S9 | la celda no tiene sesiones de T2 (modo de reformulación: VR9) | 1 |

## Sesiones excluidas (§2.6)

Ninguna.

## Advertencias

- edge_bench_ejercicios_20261123_110836.csv · 1: 44 casos de T2 con el módulo local desactivado (motor no listo, tipo_inferencia «ninguna»); cuentan en T2 como no a tiempo y no aceptados (EV-P6, EV-P9).
- edge_bench_ejercicios_20261123_110920.csv · 1: 44 casos de T2 con el módulo local desactivado (motor no listo, tipo_inferencia «ninguna»); cuentan en T2 como no a tiempo y no aceptados (EV-P6, EV-P9).
- edge_bench_ejercicios_20261123_155613.csv · 1: 40 casos de T2 con el módulo local desactivado (motor no listo, tipo_inferencia «ninguna»); cuentan en T2 como no a tiempo y no aceptados (EV-P6, EV-P9).

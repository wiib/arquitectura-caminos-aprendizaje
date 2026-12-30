# T-11 — Viabilidad del SLM en el teléfono

Generado por `tools/consolidar_viabilidad.py --analisis` (VR6, `PLAN-edge-analysis.md` fase 4). No se transcribe a mano (protocolo §8).

## Procedencia

- Fecha (UTC): 2026-11-23T02:13:17Z
- Commit: `2bbfea98fd38c0e8c37692fef81359ec35fc5da7` (árbol con cambios)
- Umbrales: `umbrales_viabilidad.json`, SHA-256 `90f6df0db816bbf8fb33f3d5a3080f23f043f7f7fafb1306b63f2eddc8e25f32`, estado propuesta
- Bootstrap por conglomerados: 10000 remuestreos, semilla 42
- CSV de entrada: 6 (SHA-256 en `analisis.json`, clave `procedencia`)

Lectura: los resultados son por teléfono; no hay inferencia entre teléfonos ni por gama (EA-D4). «no disponible» significa que falta la entrada de la métrica, no que la celda falle.

## Tabla por celda

| Teléfono | Modelo | Runtime | Backend | Sesiones T1/T2/T0 | EV-P5 | IC 95 % | SLM − base (EV-G4) | TTFT mediana, ms | Decode, tok/s | RAM pico, MB | Memoria A/B | EV-G4 | Activación | Evaluación local |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `64aeb65c411df2b3` (7.3 GB) | Gemma 4 E2B | LiteRT-LM | CPU | 0/2/0 | — | — | — | 7054 | — | 1544 | no cumple / cumple | no disponible | no cumple | no cumple |
| `64aeb65c411df2b3` (7.3 GB) | Qwen3-1.7B-Q4_0.gguf | llama.cpp | CPU | 0/2/0 | — | — | — | 1546 | 18.89 | 2411 | no cumple / cumple | no disponible | no cumple | no cumple |
| `64aeb65c411df2b3` (7.3 GB) | Ternary Bonsai 2 2B | llama.cpp | CPU | 0/2/0 | — | — | — | 4784 | 11.06 | 855 | cumple / cumple | no disponible | no cumple | no cumple |

EV-G4 provisional: sin las líneas base numéricas (`--verificador`), solo se compara con la textual.

## Por teléfono (propuestas para el equipo, §5.2 y §5.3)

### `64aeb65c411df2b3`

- Gama declarada en el CSV: mid-range
- EV-G6: no disponible (el teléfono no tiene sesiones de T0)
- Propuesta de modelo: ninguna celda activa el módulo: degradación controlada (§5.4)
- Entradas del umbral de hardware: —

## Comparaciones pareadas dentro de cada teléfono (§4.4)

| Teléfono | Métrica | A | B | Casos comunes | A − B | IC 95 % |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| `64aeb65c411df2b3` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | -0.256 | [-0.389, -0.133] |
| `64aeb65c411df2b3` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | -0.122 | [-0.211, -0.056] |
| `64aeb65c411df2b3` | EV-P6 | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.133 | [-0.011, 0.289] |

## Métricas no disponibles

| Métrica | Motivo | Celdas |
| :--- | :--- | ---: |
| EV-P5 | la celda no tiene sesiones de T1 | 3 |
| EV-P8 | la celda no tiene sesiones de T0 | 3 |
| EV-S1 | la celda no tiene sesiones de T1 | 3 |
| EV-S10 | la celda no tiene sesiones de T1 | 3 |
| EV-S6 | la celda no tiene sesiones de T1 | 3 |
| EV-S7 | requiere la decisión de la puerta en modo PRODUCCION frente al resultado (modo_puerta; VR5) | 3 |

## Sesiones excluidas (§2.6)

Ninguna.

## Advertencias

Ninguna.

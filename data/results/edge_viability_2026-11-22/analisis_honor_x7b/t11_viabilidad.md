# T-11 — Viabilidad del SLM en el teléfono

Generado por `tools/consolidar_viabilidad.py --analisis` (VR6, `PLAN-edge-analysis.md` fase 4). No se transcribe a mano (protocolo §8).

## Procedencia

- Fecha (UTC): 2026-11-23T04:26:56Z
- Commit: `609fa1625e45e82daf9273e09bd252a1befab33e`
- Umbrales: `umbrales_viabilidad.json`, SHA-256 `e21a0e5afe68025c311a65b4c78aa891783aeac6ed9637a7719df3d81798efb7`, estado congelado (v1.0)
- Bootstrap por conglomerados: 10000 remuestreos, semilla 42
- CSV de entrada: 6 (SHA-256 en `analisis.json`, clave `procedencia`)

Lectura: los resultados son por teléfono; no hay inferencia entre teléfonos ni por gama (EA-D4). «no disponible» significa que falta la entrada de la métrica, no que la celda falle.

## Tabla por celda

| Teléfono | Modelo | Runtime | Backend | Sesiones T1/T2/T0 | EV-P5 | IC 95 % | SLM − base (EV-G4) | TTFT mediana, ms | Decode, tok/s | RAM pico, MB | Memoria A/B | EV-G4 | Activación | Evaluación local |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `763ad71ebd74783d` (7.5 GB) | Gemma 4 E2B | LiteRT-LM | CPU | 0/2/0 | — | — | — | — | — | 1852 | no cumple / cumple | no disponible | no cumple | no cumple |
| `763ad71ebd74783d` (7.5 GB) | Qwen3-1.7B-Q4_0.gguf | llama.cpp | CPU | 0/2/0 | — | — | — | — | — | 1334 | no cumple / cumple | no disponible | no cumple | no cumple |
| `763ad71ebd74783d` (7.5 GB) | Ternary Bonsai 2 2B | llama.cpp | CPU | 0/2/0 | — | — | — | — | — | 782 | cumple / cumple | no disponible | no cumple | no cumple |

EV-G4 provisional: sin las líneas base numéricas (`--verificador`), solo se compara con la textual.

## Por teléfono (propuestas para el equipo, §5.2 y §5.3)

### `763ad71ebd74783d`

- Gama declarada en el CSV: mid-range
- EV-G6: no disponible (el teléfono no tiene sesiones de T0)
- Propuesta de modelo: ninguna celda activa el módulo: degradación controlada (§5.4)
- Entradas del umbral de hardware: —

## Comparaciones pareadas dentro de cada teléfono (§4.4)

| Teléfono | Métrica | A | B | Casos comunes | A − B | IC 95 % |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| `763ad71ebd74783d` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `763ad71ebd74783d` | EV-P6 | Gemma 4 E2B · LiteRT-LM · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |
| `763ad71ebd74783d` | EV-P6 | Qwen3-1.7B-Q4_0.gguf · llama.cpp · CPU | Ternary Bonsai 2 2B · llama.cpp · CPU | 45 | 0.000 | [0.000, 0.000] |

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

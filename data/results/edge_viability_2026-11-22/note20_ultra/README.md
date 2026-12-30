# Muestra formal `T2` — Samsung Galaxy Note 20 Ultra (`SM-N985F`, protocolo v1.0)

- **Fecha:** 2026-11-22 (protocolo `EDGE_VIABILITY_PROTOCOL.md` v1.0 congelado, commit `2bbfea9`).
- **Teléfono:** Samsung Galaxy Note 20 Ultra (`SM-N985F`, `device_id = 64aeb65c411df2b3`), Android 13 (API 33), `arm64-v8a`, Exynos 990 con `asimddp` (`armv82`), `MemTotal` = 7 622 552 kB (7 443,9 MB, gama alta).
- **Condiciones:** modo avión activo (`true`), batería al 99–100 % (umbral v1.0 ≥ 50 %; cable USB ADB conectado, sin inferencia de consumo neto de batería), pantalla encendida y desbloqueada, reposo térmico `NONE` antes de cada sesión, `precondiciones_ok = true` en **270/270 filas**.
- **Orden de modelos (aleatorizado antes de recolectar con `random.Random(20261122)`):**
  1. `Qwen3-1.7B-Q4_0.gguf` (`llama.cpp`, CPU, calibración `tg 4h@todos p50 · pp 4h@todos` en `calibracion/edge_calibracion_20261122_195404.csv`)
  2. `Ternary-Bonsai-2-2B-Q2_0.gguf` (`llama.cpp`, CPU, calibración `tg 4h@todos p50 · pp 4h@todos` en `calibracion/edge_calibracion_20261122_133746.csv`)
  3. `gemma-4-E2B-it.litertlm` (`LiteRT-LM`, CPU)

## Resumen oficial (`consolidar_viabilidad.py` → `../analisis_note20_ultra/`)

| Modelo (runtime, CPU) | Cierres (`EV-G1`) | RAM pico / MemTotal (`EV-P2`) | Memoria A / B | En ≤ 8 s (`EV-P9`, `EV-G3`) | Aceptadas a tiempo (`EV-P6`, IC 95 %, `EV-G5`) | Veredicto |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Qwen3-1.7B-Q4_0.gguf` (`llama.cpp`) | 0 (cumple) | 2 411 MB / 32,4 % (pesos 1 008 MB) | no cumple / cumple (B) | **90/90 (100 %)**, med. 3,77 s (cumple) | **23/90 (25,6 %)** `[13,3 %, 38,9 %]` (s42: 9/45; s28617: 14/45) (no cumple) | **no cumple** (`EV-G5`) |
| `Ternary Bonsai 2 2B` (`llama.cpp`) | 0 (cumple) | **855 MB** / 11,5 % (pesos 521 MB) | **cumple (A)** / cumple (B) | **43/90 (47,8 %)**, med. 8,00 s (no cumple) | **11/90 (12,2 %)** `[4,4 %, 20,0 %]` (s42: 7/45; s28617: 4/45) (no cumple) | **no cumple** (`EV-G3`, `EV-G5`) |
| `Gemma 4 E2B` (`LiteRT-LM`) | 0 (cumple) | 1 544 MB / 20,7 % (pesos 2 474 MB) | no cumple / cumple (B) | **0/90 (0,0 %)**, med. 8,04 s (no cumple) | **0/90 (0,0 %)** `[0,0 %, 0,0 %]` (s42: 0/45; s28617: 0/45) (no cumple) | **no cumple** (`EV-G3`, `EV-G5`) |

- **Conmutación a plantilla:** ≤ 23 ms en las seis sesiones (`Qwen3`: máx. 23 ms; `Bonsai`: máx. 5 ms; `Gemma`: máx. 6 ms).
- **Veredicto del teléfono:** ninguna celda activa el módulo local; opera la degradación controlada a plantillas validadas (`ADR-017`, §5.4).
- **Reproducción:**
  ```bash
  cd prototypes/edge_feedback_prototype/android
  python3 tools/consolidar_viabilidad.py \
    ../../../data/results/edge_viability_2026-11-22/note20_ultra/edge_bench_ejercicios_*.csv \
    --bitacora ../../../data/results/edge_viability_2026-11-22/note20_ultra/bitacora.csv \
    --ficha ../../../data/results/edge_viability_2026-11-22/note20_ultra/ficha_64aeb65c411df2b3.txt \
    --analisis ../../../data/results/edge_viability_2026-11-22/analisis_note20_ultra
  ```

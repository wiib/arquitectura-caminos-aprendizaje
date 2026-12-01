# Muestra formal `T2` — HONOR X7b (`CLK-LX3`, protocolo v1.0)

- **Fecha:** 2026-11-22, 22:11–23:26 (protocolo [`EDGE_VIABILITY_PROTOCOL.md`](../../../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0 congelado; umbrales ratificados en `7e0ed22`; corrida desde el commit `576d9cb`).
- **Teléfono:** HONOR X7b (`CLK-LX3`, `device_id = 763ad71ebd74783d`), Android 14 (API 34), `arm64-v8a`, Snapdragon 680 (`SM6225`) **sin `asimddp`**, APK compilada con `-PedgeCpu=armv80`; `MemTotal` = 7 839 808 kB (7 656 MB, gama alta). Ficha `VR2`: `ficha_honor_x7b.txt` (copia idéntica en `ficha_763ad71ebd74783d.txt`, nombre que exige `consolidar_viabilidad.py`).
- **Condiciones:** modo avión activo (`true`) en las 6 sesiones, batería al 96–99 % (umbral v1.0 ≥ 50 %; cable USB ADB conectado, sin inferencia de consumo neto de batería), pantalla encendida y desbloqueada, estado térmico `NONE` al inicio de cada sesión (batería a ≤ 34,5 °C), `precondiciones_ok = true` en **270/270 filas**, 0 cierres (instrumentación `OK` en las 8 corridas).
- **Pesos verificados en el teléfono (SHA-256 v1.0):** `Ternary-Bonsai-2-2B-Q2_0.gguf` (`c2893fa6…560650`), `Qwen3-1.7B-Q4_0.gguf` (`c876f159…e81c5`) y `gemma-4-E2B-it.litertlm` (`18193810…b97139a63c`). El archivo `Ternary-Bonsai-2-2B-PQ2_0.gguf` sigue en el teléfono, pero las sesiones seleccionan `-Q2_0` por nombre y el CSV registra `Ternary Bonsai 2 2B` con la configuración calibrada del `Q2_0`.
- **Orden de modelos (aleatorizado antes de recolectar con `random.Random(20261122)`):**
  1. `Ternary-Bonsai-2-2B-Q2_0.gguf` (`llama.cpp`, CPU, calibración `VR8` `tg 6h@todos p50 · pp 6h@todos` en `calibracion/edge_calibracion_20261122_221109.csv`)
  2. `Qwen3-1.7B-Q4_0.gguf` (`llama.cpp`, CPU, calibración `VR8` `tg 4h@4-7 p50 · pp 4h@4-7` en `calibracion/edge_calibracion_20261122_221821.csv`)
  3. `gemma-4-E2B-it.litertlm` (`LiteRT-LM`, CPU, hilos por defecto)
- **Script:** `correr_x7b_v10.sh` (derivado de `../note20_ultra/correr_note20_v10.sh`; escribe en `bitacora.csv` el `device_id` y el nombre de modelo del CSV). Registro de la corrida: `registro.txt`; salida de cada instrumentación: `logs/`.

## Resumen oficial (`consolidar_viabilidad.py` → `../analisis_honor_x7b/`)

0 sesiones excluidas, 0 advertencias, 10 000 remuestreos bootstrap por conglomerados.

| Modelo | Cierres (`EV-G1`) | RAM pico / `MemTotal` | Memoria A / B | En ≤ 8 s (`EV-P9`, `EV-G3`) | Aceptadas (`EV-P6`, `EV-G5`) | Activación |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Ternary Bonsai 2 2B | 0 | 782 MB / 10,2 % (pesos 521 MB) | cumple / cumple | 0/90, duración mediana 8 035 ms | 0/90, IC 95 % [0; 0] | no cumple (`EV-G3`, `EV-G5`) |
| Qwen3-1.7B-Q4_0 | 0 | 1 334 MB / 17,4 % (pesos 1 008 MB) | no cumple / cumple | 0/90, duración mediana 8 028 ms | 0/90, IC 95 % [0; 0] | no cumple (`EV-G3`, `EV-G5`) |
| Gemma 4 E2B | 0 | 1 852 MB / 24,2 % (pesos 2 468 MB) | no cumple / cumple | 0/90, duración mediana 14 335 ms | 0/90, IC 95 % [0; 0] | no cumple (`EV-G3`, `EV-G5`) |

- **Veredicto del teléfono:** ninguna celda activa el módulo local; opera la degradación controlada a plantillas validadas (`ADR-017`, §5.4).
- **Lectura:** en los 270 casos el modelo no produjo ningún token antes del tope de 8 s (`timeout = true`, `tokens_generados = 0`, `fuente_feedback = STATIC_TEMPLATE_FALLBACK`). Por eso el TTFT y la decodificación figuran como no disponibles en `T-11`. La causa es el prellenado: en la calibración `VR8`, con la configuración elegida, Bonsai prellenó 113 tokens a 6,9 tok/s (TTFT 16,3 s) y Qwen3 115 tokens a 11,3 tok/s (TTFT 10,2 s). Las corridas exploratorias del X7b sin tope (2026-11-07/08) ya daban TTFT medianos de 12,6–15,9 s.
- **Gemma excede el tope:** con `LiteRT-LM` la duración del caso llegó a 14,3 s de mediana (máximo 15,9 s), porque la generación no se interrumpe durante el prellenado. La plantilla se muestra desde el inicio igualmente: conmutación a plantilla ≤ 13 ms en los 270 casos (Bonsai ≤ 5 ms, Qwen3 ≤ 13 ms, Gemma ≤ 5 ms).
- **Reproducción:**
  ```bash
  cd prototypes/edge_feedback_prototype/android
  python3 tools/consolidar_viabilidad.py \
    ../../../data/results/edge_viability_2026-11-22/honor_x7b/edge_bench_ejercicios_*.csv \
    --bitacora ../../../data/results/edge_viability_2026-11-22/honor_x7b/bitacora.csv \
    --ficha ../../../data/results/edge_viability_2026-11-22/honor_x7b/ficha_763ad71ebd74783d.txt \
    --analisis ../../../data/results/edge_viability_2026-11-22/analisis_honor_x7b
  ```
  La procedencia de `analisis_honor_x7b/` registra el commit `609fa16` (datos crudos ya commiteados) sin cambios en `tools/`.

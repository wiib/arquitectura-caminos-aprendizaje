# Muestra formal `T0` y `T2` — Samsung Galaxy A21s (`SM-A217M`, protocolo v1.0)

- **Fecha:** 2026-11-23, 10:20–11:10 (protocolo [`EDGE_VIABILITY_PROTOCOL.md`](../../../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0 congelado; umbrales ratificados en `7e0ed22`; corrida desde el commit `27ee139`).
- **Teléfono:** Samsung Galaxy A21s (`SM-A217M`, `device_id = 4581751f3ddfc5aa`), Android 12 (API 31), `arm64-v8a`, Exynos 850 (8 × Cortex-A55) **sin `asimddp`**, APK compilada con `-PedgeCpu=armv80`; `MemTotal` = 3 799 732 kB (3 711 MB). Es el único teléfono de la muestra con 6 GB o menos. Ficha `VR2`: `ficha_galaxy_a21s.txt` (copia idéntica en `ficha_4581751f3ddfc5aa.txt`, nombre que exige `consolidar_viabilidad.py`).
- **Preparación:** la app no estaba instalada; se instaló la APK congelada y se copiaron por cable los tres pesos v1.0 desde el PC, con SHA-256 verificado en el teléfono: `Qwen3-1.7B-Q4_0.gguf` (`c876f159…e81c5`), `Ternary-Bonsai-2-2B-Q2_0.gguf` (`c2893fa6…560650`) y `gemma-4-E2B-it.litertlm` (`18193810…b97139a63c`).
- **Condiciones:** modo avión activo (`true`) en las 7 sesiones, batería al 75–90 % (umbral v1.0 ≥ 50 %; cable USB ADB conectado, sin inferencia de consumo neto), pantalla encendida y desbloqueada (pantalla siempre encendida con USB y, como respaldo, `screen_off_timeout` subido de 30 s a 30 min durante la corrida y restaurado al final; un vigilante cada 15 s no registró ningún apagado ni bloqueo), estado térmico `NONE` al inicio de cada sesión, `precondiciones_ok = true` en **315/315 filas**, 0 cierres (instrumentación `OK` en las 9 corridas).
- **Orden (aleatorizado antes de recolectar con `random.Random(20261122)`):** `T0` (45 casos, módulo local desactivado, semilla 42), luego la calibración `VR8` y `T2` (2 × 45 casos, semillas 42 y 28617, tope de 8 000 ms):
  1. `Qwen3-1.7B-Q4_0.gguf` (`llama.cpp`, CPU, calibración `tg 6h@todos p50 · pp 8h@todos` en `calibracion/edge_calibracion_20261123_102026.csv`)
  2. `Ternary-Bonsai-2-2B-Q2_0.gguf` (`llama.cpp`, CPU, calibración `tg 8h@todos p50 · pp 8h@todos` en `calibracion/edge_calibracion_20261123_102635.csv`)
  3. `gemma-4-E2B-it.litertlm` (`LiteRT-LM`, CPU, hilos por defecto)
- **Script:** `correr_a21s_v10.sh` (derivado de `../honor_x7b/correr_x7b_v10.sh`; agrega `T0`, la clasificación del tipo de cierre y la espera hasta que la pantalla esté desbloqueada). Registro: `registro.txt`; salida de cada instrumentación: `logs/`.
- **Intento abortado (no entra en la muestra):** `intento_abortado_20261123_1008/`, con su `LEEME.md`. El teléfono tiene bloqueo seguro y se bloqueó mientras se copiaban los pesos; el primer intento corrió `T0` con la pantalla bloqueada y se detuvo a mano al empezar la calibración. Se repitió la corrida completa.

## Resumen oficial (`consolidar_viabilidad.py` → `../analisis_galaxy_a21s/`)

0 sesiones excluidas, 10 000 remuestreos bootstrap por conglomerados. Análisis desde el commit `133487c`, con las correcciones `66f3ef6` (casos con el módulo desactivado) y `133487c` (unión de la bitácora por sesión); con ellas, los resultados del Note 20 Ultra y del HONOR X7b no cambian (`t11_viabilidad.csv` idéntico).

- **Funcionamiento mínimo (`EV-G6`): cumple.** `T0`: 45/45 casos con plantilla (`STATIC_TEMPLATE_DETERMINISTIC`), 0 cierres, conmutación a plantilla con mediana de 4 ms (máximo 14 ms).

| Modelo | Cierres (`EV-G1`) | RAM pico / `MemTotal` | Memoria A / B | En ≤ 8 s (`EV-P9`, `EV-G3`) | Aceptadas (`EV-P6`, `EV-G5`) | Activación |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Qwen3-1.7B-Q4_0 | 0 | 1 327 MB / 35,8 % (pesos 1 008 MB) | no cumple / cumple | 0/90, duración mediana 8 068,5 ms | 0/90, IC 95 % [0; 0] | no cumple (`EV-G3`, `EV-G5`) |
| Ternary Bonsai 2 2B | 0 | 759 MB / 20,5 % (pesos 521 MB) | cumple / cumple | 0/90, duración mediana 8 086,5 ms | 0/90, IC 95 % [0; 0] | no cumple (`EV-G3`, `EV-G5`) |
| Gemma 4 E2B | 0 | 1 250 MB / 33,7 % (pesos 2 468 MB) | no cumple / cumple | 0/90 (88 con el módulo desactivado) | 0/90, IC 95 % [0; 0] | no cumple (`EV-G3`, `EV-G5`) |

- **Veredicto del teléfono:** ninguna celda activa el módulo local; opera la degradación controlada a plantillas validadas (`ADR-017`, §5.4). Sin celda activa no hay entradas para el umbral mínimo de hardware (§5.3).
- **Qwen3 y Bonsai:** en los 180 casos el modelo no produjo ningún token antes del tope (`timeout = true`, `tokens_generados = 0`). Según la calibración `VR8`, el prellenado de unos 115 tokens tarda unos 15,9 s con Qwen3 (7,2 tok/s) y unos 24 s con Bonsai (4,6 tok/s).
- **Gemma:** el primer caso de cada sesión agotó el tope y el motor de `LiteRT-LM` no respondió a la cancelación (duración del caso en el CSV, `timestamp_fin` − `timestamp_inicio`: 23,0 s en ambas sesiones; total que registra la app en `logs/`: 33,2–33,4 s). La app marcó el motor como fallido (`LocalSlmEngine`, «El motor no respondió a la cancelación») y sirvió la plantilla sin conexión (`STATIC_TEMPLATE_OFFLINE`, `tipo_inferencia = ninguna`) en los 44 casos restantes de cada sesión, sin cierre de la app. El análisis cuenta esos 88 casos en `T2` como no a tiempo y no aceptados, los informa aparte (`casos_modulo_desactivado`) y deja su duración fuera de la distribución de `EV-P9`. La comprobación de memoria previa de la app ya estimaba ≈ 3 948 MB necesarios frente a 1 640–1 713 MB disponibles (`preflight_ram`, informativa).
- **Gama del CSV:** la app escribe `gama = mid-range` en los tres teléfonos; la clasificación del protocolo usa `MemTotal` de la ficha (§2.2).
- **Reproducción:**
  ```bash
  cd prototypes/edge_feedback_prototype/android
  python3 tools/consolidar_viabilidad.py \
    ../../../data/results/edge_viability_2026-11-22/galaxy_a21s/edge_bench_t0_*.csv \
    ../../../data/results/edge_viability_2026-11-22/galaxy_a21s/edge_bench_ejercicios_*.csv \
    --bitacora ../../../data/results/edge_viability_2026-11-22/galaxy_a21s/bitacora.csv \
    --ficha ../../../data/results/edge_viability_2026-11-22/galaxy_a21s/ficha_4581751f3ddfc5aa.txt \
    --analisis ../../../data/results/edge_viability_2026-11-22/analisis_galaxy_a21s
  ```
- **Nota de la bitácora:** la fila de `T0` anota `backend = CPU`, mientras que la app deja `backend` vacío en `T0`; por eso el análisis une la bitácora con cada celda por sesión (CSV y repetición) desde `133487c`.

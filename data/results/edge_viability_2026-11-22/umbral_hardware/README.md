# Umbral mínimo de hardware de la muestra formal (§5.2 y §5.3)

Aplicación de las reglas de la §5.3 del [protocolo del teléfono](../../../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0,
fijadas antes de recolectar, al análisis consolidado de la muestra formal
([`analisis_consolidado_con_gpu/`](../analisis_consolidado_con_gpu/README.md)) y al
[perfil de hardware](../perfil_hardware/README.md). No hay datos nuevos: es un análisis de los ya registrados.
Descriptivo y por teléfono (`EA-D4`), sin inferencia entre teléfonos.

- [`umbral_hardware.md`](umbral_hardware.md) y [`umbral_hardware.json`](umbral_hardware.json): generados por
  [`tools/umbral_hardware.py`](../../../../prototypes/edge_feedback_prototype/android/tools/umbral_hardware.py)
  (commit `a1a3b6f`; procedencia y huellas de las entradas dentro de cada archivo). No se editan a mano.
- Regenerar desde `prototypes/edge_feedback_prototype/android/`:

  ```bash
  python3 tools/umbral_hardware.py \
    --analisis ../../../data/results/edge_viability_2026-11-22/analisis_consolidado_con_gpu/analisis.json \
    --perfil ../../../data/results/edge_viability_2026-11-22/perfil_hardware/perfil_hardware.csv \
    --salida ../../../data/results/edge_viability_2026-11-22/umbral_hardware
  ```

## Resultado

1. **Umbral de activación (RF-19): no existe en la muestra.** La §5.3 deriva el umbral «para cada modelo elegido» en
   la §5.2, y ninguna de las 12 celdas de `T2` activa el módulo en ningún teléfono. RF-19 deja el módulo local
   desactivado en los tres teléfonos medidos y la app opera con las plantillas (degradación controlada, §5.4).
2. **Condiciones necesarias** (cotas inferiores medidas, que no garantizan la activación):
   - **CPU con llama.cpp: ARMv8.2 con *dotprod* (`asimddp`).** Se aplica la regla de la §5.3: ninguna celda de los
     teléfonos sin `asimddp` (compilación `armv80`) pasa `EV-G3`; en el Galaxy A21s, que fija el umbral por ser el único
     de ≤ 6 GB, Qwen3 1.7B y Bonsai 2 2B terminan 0 de 90 casos en 8 s (en el HONOR X7b, que se reporta, también
     0 de 90). La condición no basta: en el Note 20 Ultra, con `asimddp`, Qwen3 1.7B pasa `EV-G3` (90 de 90) pero las
     salvaguardas aceptan 23 de 90, y Bonsai 2 2B termina 43 de 90.
   - **CPU y GPU con LiteRT-LM:** la §5.3 no fija una regla, y ninguna celda pasa `EV-G3` (la mejor, Gemma 4 E2B en la
     GPU del Note 20 Ultra, termina 31 de 90 en 8 s); no se deriva condición.
   - **RAM disponible al cargar ≥ RAM pico × 1,25** (`VE-D5`): por el pico máximo de la muestra, 1 069 MB para
     Bonsai 2 2B, 3 014 MB para Qwen3 1.7B, 2 315 MB para Gemma 4 E2B en CPU y 2 874 MB en GPU. Los picos del A21s
     (759, 1 327 y 1 250 MB en CPU) vienen de celdas sin primer token y subestiman la RAM necesaria. La condición de
     RAM total no aplica: la regla usa el teléfono más pequeño donde la celda activó el módulo.
   - **Almacenamiento (pesos + caché del runtime):** 521 MB (Bonsai 2 2B), 1 008 MB (Qwen3 1.7B) y 2 468–2 474 MB
     (Gemma 4 E2B); el margen no se fijó en `VE-D5`.
   - **Android:** los dos runtimes funcionaron sin cierres desde Android 12 (API 31), la versión más baja de la
     muestra; no se probó por debajo.
3. **Puerta de diseño de la app.** `HardwareProfiler.kt` aplica los valores de ADR-003 para GGUF (RAM total
   ≥ 3 072 MB y disponible ≥ 1 536 MB) y solo comprueba `asimddp` en la compilación `armv82`. Con la compilación
   `armv80`, esa puerta admite por RAM total el A21s y el HONOR X7b, que no cumplen la condición de CPU y en los que
   ningún modelo produjo un token en 8 s. Ajustar la puerta (exigir `asimddp` también con `armv80`) es una propuesta
   para el equipo, registrada en ADR-003; el código no se cambió.

## Límites

- Tres teléfonos y un solo teléfono de ≤ 6 GB; la gama baja no se evaluó (`D-26`). Las condiciones valen para la
  instrucción `t2_reformulacion_v4`, el tope de 8 s de ADR-017 y los tres modelos de la muestra.
- La condición de CPU se lee como asociación en la muestra: en los dos teléfonos sin `asimddp` el prellenado de unos
  115 tokens supera los 8 s ([perfil de hardware](../perfil_hardware/perfil_hardware.md)). No se midió la NPU, la GPU
  con llama.cpp ni otros runtimes.
- La RAM disponible en el momento de cargar no se evalúa aquí; la comparación con la puerta de la app usa la RAM total.

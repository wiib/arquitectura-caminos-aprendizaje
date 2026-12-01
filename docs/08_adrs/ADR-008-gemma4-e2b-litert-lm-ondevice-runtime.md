# ADR-008: Gemma 4 E2B sobre LiteRT-LM como Runtime de Inferencia On-Device (Prototipo)

* **Estado:** **No adoptado** (2026-11-23): no cumplió su criterio de aceptación en la muestra formal del [protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0 (`E-25`), ni en CPU ni en GPU, en ninguno de los tres teléfonos. Según el propio criterio, rige [ADR-003](ADR-003-ondevice-inference-runtime.md) con [ADR-017](ADR-017-retroalimentacion-local-plantilla-inmediata.md) y Gemma 4 E2B queda documentado como no viable en el hardware medido. El prototipo Android conserva el adaptador `LiteRT-LM` como instrumento de evaluación. Estado anterior: Propuesto (en evaluación como runtime alternativo del prototipo).
* **Fecha:** 2026-10-14
* **Interesados:** Estudiante EGB Superior, Arquitecto de Software, Evaluador Pedagógico
* **Relacionado con:** ADR-003 (lo modificaría parcialmente), ADR-005, ADR-007, RF-09, RF-19, RF-21, RNF-01, RNF-03, RNF-04

---

## Contexto
ADR-003 fijó `llama.cpp` con un SLM GGUF Q4_K_M de ≈ 1.1 GB y umbrales de RAM ≥ 3 GB / disponible ≥ 1.5 GB. Se desea evaluar **Gemma 4 E2B** (Google, Apache 2.0), un modelo pensado para dispositivos, distribuido en formato `.litertlm` para el runtime **LiteRT-LM** de Google AI Edge, con API Kotlin estable y backends CPU, GPU (OpenCL) y NPU.

Datos publicados por Google para Gemma 4 E2B (Samsung S26 Ultra, 1024 tokens de prefill, 256 de decodificación, contexto 2048):

| Backend | Prefill (tok/s) | Decode (tok/s) | TTFT (s) | RAM CPU pico (MB) |
| :--- | :---: | :---: | :---: | :---: |
| CPU | 557 | 46.9 | 1.8 | 1733 |
| GPU | 3808 | 52.1 | 0.3 | 676 |

Tamaño del archivo: ≈ 2.58 GB.

## Decisión (propuesta)
1. Implementar el adaptador local con **LiteRT-LM + Gemma 4 E2B** detrás de la misma interfaz de reformulación de plantillas (RNF-13: el cambio queda confinado al adaptador `LocalSlmEngine`). Se conservan íntegros el acotamiento a reformulación, los guardrails R-GD01–R-GD04 y la degradación a plantilla.
2. Preferir **GPU** y caer a **CPU** si la inicialización falla.
3. Recalibrar provisionalmente la puerta de hardware a **RAM total ≥ 4 GB, disponible ≥ 2 GB, arm64-v8a y ≥ 3 GB libres** (si el modelo aún no está instalado). Los valores definitivos saldrán del experimento de viabilidad.
4. Añadir dos guardrails que aprovechan que un modelo más capaz tiende a "ayudar de más":
   - **R-GD02b Invarianza numérica:** toda cifra de la salida debe existir en la plantilla interpolada.
   - **R-GD05 No revelar la respuesta:** ante un intento incorrecto, la salida no puede contener la opción correcta.
5. Distribuir el modelo **fuera del bundle** (descarga única por Wi-Fi o copia local), dado que supera el límite de 400 MB de RNF-04 para bundles.

## Consecuencias
### Positivas
- Menor TTFT en equipos con GPU compatible y menor RAM pico en GPU que el GGUF previsto.
- API Kotlin con corrutinas y streaming, sin mantener un puente JNI propio sobre `llama.cpp`.
- Licencia Apache 2.0 compatible con distribución educativa.

### Negativas / Mitigaciones
- **Incumple RNF-04 (≤ 1.2 GB de pesos) y, en CPU, RNF-03 (≤ 1.2 GB de RAM).** Mitigación: reformular ambos RNF con las mediciones o restringir la IA local a equipos con GPU compatible; en el resto rige la degradación controlada (sin pérdida de rigor, ver ADR-003).
- **Excluye a más dispositivos de 2–3 GB de RAM** que el diseño original. Mitigación: idéntica experiencia didáctica con plantillas (RF-26).
- **Dependencia de un runtime de un proveedor.** Mitigación: el adaptador es intercambiable; `llama.cpp` sigue siendo alternativa (Gemma 4 también se distribuye en GGUF).

## Criterio de aceptación
El ADR pasa a **Aceptado** si, en al menos un equipo de gama media objetivo, al menos el 90 % de las reformulaciones termina en ≤ 8 s (RNF-01 reformulado por [ADR-017](ADR-017-retroalimentacion-local-plantilla-inmediata.md); hasta 2026-11-07, mediana de TTFT ≤ 1.5 s), no hay cierres por OOM en 30 corridas y ≥ 90 % de las salidas supera los guardrails. En caso contrario, se mantiene ADR-003 y se documenta Gemma 4 E2B como no viable para el hardware objetivo.

## Resultado de la evaluación (2026-11-23)

Muestra formal del protocolo del teléfono v1.0 (`E-25`): `T2` con 2 sesiones de 45 casos por celda (semillas 42 y
28617, tope de 8 s, instrucción `t2_reformulacion_v4`), `gemma-4-E2B-it.litertlm` (2 468 MiB, SHA-256
`18193810…b97139a63c`). Fuente: [análisis consolidado con las celdas de GPU](../../data/results/edge_viability_2026-11-22/analisis_consolidado_con_gpu/README.md);
las celdas de GPU, en [`celdas_gpu/`](../../data/results/edge_viability_2026-11-22/celdas_gpu/README.md).

| Teléfono (`MemTotal`) | Backend | En ≤ 8 s | Aceptadas (guardrails, a tiempo) | RAM pico | Cierres |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Galaxy Note 20 Ultra (7 444 MB) | CPU | 0/90 | 0/90 | 1 544 MB | 0 |
| Galaxy Note 20 Ultra | GPU | 31/90 | 29/90 (IC 95 % [24,4 %; 38,9 %]; 29 y 0 por sesión) | 2 299 MB | 0 |
| HONOR X7b (7 656 MB) | CPU | 0/90 | 0/90 | 1 852 MB | 0 |
| HONOR X7b | GPU | 0/90 | 0/90 | 1 952 MB | 0 |
| Galaxy A21s (3 711 MB) | CPU | 0/90 (88 con el módulo desactivado) | 0/90 | 1 250 MB | 0 |
| Galaxy A21s | GPU | 0/90 (40 con el módulo desactivado) | 0/90 | 2 008 MB | 0 |

- **Criterio:** ningún teléfono llega al 90 % de reformulaciones en ≤ 8 s ni al 90 % de salidas aceptadas. No hubo
  cierres por OOM. Se aplica la rama «en caso contrario»: se mantiene ADR-003.
- **Memoria:** con pesos de 2 468 MiB incumple RNF-04 en todos los teléfonos, y con 1 250–2 299 MB de RAM pico, RNF-03;
  la RAM pico queda por debajo del 60 % de `MemTotal` en las seis celdas.
- **Cancelación:** en el Galaxy A21s, en CPU y en GPU, el motor no respondió a la cancelación tras agotar el tope; la app
  marcó el motor como fallido y sirvió la plantilla sin conexión en el resto de la sesión, sin cierre (RF-21, RNF-07).
- **Lo que no se evaluó:** la NPU, otras versiones del modelo o de LiteRT-LM, Gemma 4 en GGUF sobre `llama.cpp` (`VR10`,
  retirado en la v0.14 del protocolo) y otras instrucciones. El resultado vale para estos tres teléfonos.
- **Lo que se conserva:** los guardrails del punto 4 (R-GD02b y R-GD05) siguen en el
  [contrato del SLM](../04_llm_contracts/02_ondevice_slm_contracts.md) y en la app para todos los modelos.

## Alternativas en Evaluación

Registro retrospectivo (2026-10-26), a partir del contexto, las consecuencias y el criterio de aceptación de este ADR,
escrito cuando estaba en estado `Propuesto`:

- **Mantener ADR-003** (`llama.cpp` con un GGUF de ≈ 1.1 GB): es la alternativa por defecto si no se cumple el criterio
  de aceptación.
- **Gemma 4 sobre `llama.cpp` en formato GGUF**: conserva el runtime de ADR-003 con el mismo modelo (Consecuencias,
  «Dependencia de un runtime de un proveedor»); no se midió en la muestra: `VR10` se retiró en la v0.14 del
  [protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md).
- **LiteRT-LM solo en CPU**: queda como respaldo cuando la GPU no inicializa, pero en CPU incumple RNF-03
  (Consecuencias, primera negativa).

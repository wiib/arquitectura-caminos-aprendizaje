# Protocolo de Viabilidad de Modelos Locales en el Dispositivo (OE1)

- **Versión:** 1.0 — **congelado antes de recolectar** (2026-11-22).
- **Ámbito:** viabilidad de ejecutar un modelo de lenguaje pequeño (SLM) en el teléfono para generar
  **retroalimentación y evaluaciones sin conexión** (`OE1`, `RQ1`, `C-11`), según la
  propuesta. El eje central son los teléfonos de **gama baja y media (2 GB a 6 GB de RAM)**,
  donde se busca un funcionamiento mínimo adecuado; también se analiza un teléfono de gama alta. Desde la v0.17, las gamas
  baja y media forman **una sola gama de ≤ 6 GB** de `MemTotal`, cubierta por el Galaxy A21s; la gama alta la cubren el
  HONOR X7b, el Note 20 Ultra y el Realme 7 como referencia (§2.2). El protocolo contrasta los resultados con RNF-01, RNF-03, RNF-04, RNF-06 y
  RNF-07 y deriva el umbral mínimo de hardware de RF-18 y RF-19.
- **Fuera de alcance:** la selección del modelo en la nube ([`MODEL_SELECTION_PROTOCOL.md`](MODEL_SELECTION_PROTOCOL.md)),
  el A/B de `OE4` ([`EVALUATION_PROTOCOL.md`](EVALUATION_PROTOCOL.md)) y la calidad pedagógica evaluada por
  expertos.
- **Estado:** **congelado (v1.0, 2026-11-22)** antes de iniciar las sesiones formales de la muestra; todo cambio posterior se registra como desviación en la §12.
- **Documentos relacionados:**
  plan de evidencia (`C-11`, `T-11`, `G-07`, `G-08`, `D-12`),
  [requisitos no funcionales](../docs/01_requirements/02_non_functional_requirements.md),
  [contrato del SLM en el dispositivo](../docs/04_llm_contracts/02_ondevice_slm_contracts.md),
  [ADR-003](../docs/08_adrs/ADR-003-ondevice-inference-runtime.md),
  [ADR-008](../docs/08_adrs/ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md),
  [ADR-017](../docs/08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md),
  [prototipo Edge](../prototypes/edge_feedback_prototype/README.md) y sus hallazgos F1–F21,
  planes de `T2` (reformulación,
  otros teléfonos y
  ajuste exploratorio),
  decisiones `RD-15`–`RD-19` y `RD-23` de `thesis/PLAN-decisiones-redaccion.md` (en `main`),
  [LLMBenchCollector](../prototypes/llm_bench_collector/README.md),
  libro de análisis de viabilidad,
  banco de prompts de retroalimentación y sus
  versiones v2–v7 y v9 en `data/prompt_banks/json/`.

Este protocolo es la etapa de confirmación en teléfonos reales del cribado de viabilidad. Dos estudios previos
informaron el diseño, pero **no forman parte de la muestra**:

- el cribado de SLM (`E-16`), corrido casi todo en emuladores de 4, 6 y 8 GB, donde la velocidad refleja la CPU
  del anfitrión, el tope de RAM solo prueba si el modelo carga y ningún candidato alcanzó el 80 % de aciertos;
- los benchmarks del prototipo Edge (`E-08`), en equipos de 7,6 y 11,3 GB, fuera del rango objetivo.

---

## 0. Alineación con la propuesta

| La propuesta establece | Cómo lo aplica este protocolo |
| :--- | :--- |
| «Se analizará la viabilidad de ejecutar un modelo ligero directamente en el dispositivo móvil para generar retroalimentación y evaluaciones sin conexión». | Dos tareas evaluadas: retroalimentación (`T2`) y evaluación del desarrollo del estudiante (`T1`), cada una con su veredicto (§5.1). «Evaluaciones» se interpreta como **evaluar el trabajo del estudiante**, no como generar ítems de evaluación en el teléfono: esos ítems se generan en la nube y los aprueba el docente (RNF-15, ADR-003) (`VE-D7`). |
| «…procediendo con su implementación únicamente si dicho análisis determina que el hardware objetivo cumple con umbrales mínimos de desempeño definidos». | Los umbrales se fijan en la §5 antes de recolectar; el módulo local se activa solo en las celdas que los cumplen. |
| «En ese caso se utilizará llama.cpp, restringido a reformulación de plantillas estáticas previamente validadas». | llama.cpp es el **brazo principal**. La retroalimentación se mide como reformulación de plantillas (`T2`), y esa tarea decide la activación. LiteRT-LM entra solo como **brazo comparativo** (ADR-008, §2.3); elegirlo sería una desviación de la propuesta. |
| «Caso contrario, se implementará un sistema de degradación controlada, recurriendo a la generación en la nube». | Primero se usan las plantillas locales del docente; con conexión, queda abierta la opción de solicitar retroalimentación generada en la nube (§5.4). |
| «Guardrails […] reglas deterministas sobre la estructura de la retroalimentación en el módulo local». | Guardrails R-GD01–R-GD05 del contrato y de ADR-008 sobre `T2` (`EV-P6`, `EV-G5`). |
| «Se medirán la latencia de inferencia y el consumo de memoria RAM en dispositivos de gama baja y media (2GB a 6GB de RAM)». | Métricas primarias `EV-P2`–`EV-P4`, `EV-P7` y `EV-P9` en los teléfonos de gama baja y media. El de gama alta se analiza aparte (§2.2). |
| «…estableciendo umbrales mínimos de hardware (RAM, CPU, almacenamiento) para la implementación del módulo local». | La §5.3 deriva los umbrales de RAM, CPU, almacenamiento y versión de Android a partir de los teléfonos de gama baja y media. |

---

## 1. Preguntas

La numeración continúa la de `RQ1` en el protocolo de selección en la nube (`RQ1.1`–`RQ1.5`).

| ID | Pregunta | Tipo |
| :--- | :--- | :--- |
| `RQ1.6` | ¿Qué candidatos cargan y completan las tareas sin cierres (OOM, fallo nativo, cierre por el sistema o ANR) en cada teléfono? | Descriptiva por teléfono |
| `RQ1.7` | ¿Cuánta memoria, tiempo de carga, TTFT y velocidad de decodificación tiene cada candidato en cada teléfono, y cómo se comparan con RNF-01, RNF-03 y RNF-04? | Descriptiva, contrastada con RNF |
| `RQ1.8` | ¿Qué proporción de las reformulaciones de plantillas supera los guardrails dentro del presupuesto de tiempo? | Comparativa entre modelos dentro de cada teléfono |
| `RQ1.9` | ¿Con qué exactitud evalúa cada candidato el desarrollo del estudiante frente al veredicto esperado? | Comparativa entre modelos dentro de cada teléfono |
| `RQ1.10` | ¿Se sostiene el rendimiento en una sesión prolongada, en términos de temperatura, frecuencia y batería? | Exploratoria. **No se evalúa desde la v0.14:** `T3` sale del alcance (`RD-16`, §6.4) |
| `RQ1.11` | ¿Cuál es el umbral mínimo de hardware (RAM, CPU, almacenamiento y versión de Android) para activar el módulo local, y la app mantiene un funcionamiento mínimo adecuado en gama baja y media, con plantillas y sin cierres, cuando el módulo no se activa (RNF-06, RNF-07)? | Derivada de `RQ1.6`–`RQ1.9` |

No se formulan hipótesis direccionales. El resultado esperado es una **frontera de viabilidad** (teléfono ×
modelo × tarea), y un resultado negativo, como que ningún SLM sea viable en 2 GB, es un hallazgo válido (§11).

---

## 2. Diseño

### 2.1 Unidad de análisis

- **Celda:** teléfono × modelo × runtime × backend (CPU o GPU). Es la unidad de reporte y de decisión.
- **Unidad de medición:** el caso de `T2` (ejercicio × opción) o el turno de `T1` (ítem × turno), anidado en una
  sesión, que a su vez está anidada en una celda.
- **Conglomerado para la inferencia:** el ejercicio en `T2` y el ítem en `T1`. Las repeticiones de un mismo caso
  no son observaciones independientes.
- **Teléfono:** hay uno solo por gama. Las conclusiones se redactan **por teléfono**, no por gama (§4.6).

### 2.2 Teléfonos y clasificación por gama

| Gama | Teléfono previsto | RAM declarada | Android | Papel en el diseño |
| :--- | :--- | :--- | :--- | :--- |
| Baja | Samsung Galaxy J4+ | 2 GB | 9 (API 28) | Previsto como límite inferior del rango (RNF-03, ADR-003). **Android de 32 bits:** la app no se instala y queda fuera de la muestra (ver abajo). |
| Baja | Ninguno: no se consiguió un teléfono de 64 bits con `MemTotal` ≤ 3 GB | — | — | La búsqueda de `RD-15` cerró el 2026-11-20 sin teléfono; el de 3 GB del compañero no tiene ficha y no entra. **Desde la v0.17 no hay una gama baja aparte:** se une a la media en la gama de ≤ 6 GB (ver la regla de clasificación). |
| Media | HONOR X7b | 6 GB declarados; `MemTotal` 7 656 MB | 14 (API 34) | Previsto como eje central y como «equipo de gama media objetivo» de ADR-008. Con la regla de clasificación queda en **gama alta** (ver abajo y `VR2`). Sigue en la corrida congelada de `T2` (`RD-19`). La variante medida tiene **8 GB**, según la corrección del 2026-11-23 en el historial; los 6 GB corresponden a la ficha inicial. |
| Media | Samsung Galaxy A21s (SM-A217M) | 4 GB declarados; `MemTotal` 3 710 MB | 12 (API 31) | Teléfono del autor (2026-11-07, anotado entonces como A20s). Android de 64 bits; ficha del 2026-11-08 (ver abajo, `VR2`). Desde la v0.17 es el único teléfono de la gama baja y media (≤ 6 GB) y se mide en el protocolo congelado (`RD-15`). |
| Alta | Samsung Galaxy Note 20 Ultra (SM-N985F) | `MemTotal` 7 444 MB (corregido el 2026-11-11; antes decía 12 GB) | 13 (API 33) | Se analiza su funcionamiento y recibe sus propios veredictos, pero **no fija el umbral mínimo**. Ayuda a separar los límites del modelo de los del hardware. |

**Clasificación (propuesta en `VE-D1`).** Antes de la primera celda se levanta la ficha de cada teléfono
(Anexo A). La gama se asigna con la RAM física de `MemTotal`, no con la etiqueta comercial ni con la RAM virtual
del fabricante:

| Gama | RAM física (`MemTotal`) |
| :--- | :--- |
| Baja y media | ≤ 6 GB |
| Alta | > 6 GB |

**Desde la v0.17 (2026-11-21, autor, a propuesta del compañero):** las gamas baja (≤ 3 GB) y media (> 3 GB y ≤ 6 GB)
se unen en una sola, la de **≤ 6 GB**, que corresponde al rango de la propuesta («2 GB a 6 GB»). No se consiguió un
teléfono de 64 bits con ≤ 3 GB (`RD-15`), y el único teléfono medido por debajo de 6 GB es el A21s; con una gama por
teléfono, separar la baja de la media no aportaba nada que el análisis pudiera usar (§5.2, punto 5). Es una desviación
anterior a la recolección de la muestra (§12).

El SoC, la ABI y las extensiones de la CPU se registran como descriptores, pero no cambian la gama. Si un teléfono
previsto cae en otra gama, se reclasifica, y la gama que quede vacía se cubre con otro teléfono antes del
congelamiento. Dos casos ya conocidos:

- **HONOR X7b.** La hoja `Dispositivos` registra 6 GB y una GPU Adreno 610, la del Snapdragon 680 (SM6225) del
  HONOR CLK-LX3 medido por CLI en F5–F12. **Ficha parcial (2026-10-24/25):** `ro.soc.model = SM6225`;
  `/proc/cpuinfo` con `fp asimd evtstrm aes pmull sha1 sha2 crc32 cpuid`, sin `asimddp` (ARMv8.0 sin *dotprod*);
  `MemTotal` = 7 839 808 kB (7 656 MB), el mismo valor que el CLK-LX3 y que el CSV «D5» de `E-16`
  ([defecto 5 de la importación](../data/results/drive_import_2026-10-23/README.md)). Con la regla de esta sección
  el teléfono pasa a la **gama alta**, y la gama media queda vacía: hace falta otro teléfono de 3–6 GB (`VR2`). El
  X7b sigue siendo útil como teléfono ARMv8.0 de gama alta por RAM, y separa el efecto de la CPU del de la memoria.
- **Galaxy J4+.** La app Edge baja a `minSdk = 28` (Android 9) en `3196f6a`; en Android 9 el estado térmico no se
  puede leer y se registra `NO_DISPONIBLE` (§2.5). Su Snapdragon 425 (Cortex-A53) es ARMv8.0: con la compilación por
  defecto, la app se cierra al cargar Bonsai (F5), así que se
  usa la compilación `-PedgeCpu=armv80` (`486bb37`), sin *dotprod* y más lenta. **ABI confirmada por el autor
  (2026-10-25): Android de 32 bits**, sin `arm64-v8a`. La app, LiteRT-LM y LLMBenchCollector solo empaquetan
  `arm64-v8a` y `x86_64`, así que ninguno se instala, y la vista de despliegue fija `arm64-v8a` como arquitectura del
  dispositivo del estudiante ([vista de despliegue](../docs/06_views/04_deployment_view.md)). Por eso el J4+ no
  puede medir ni `T0`: se reporta como **fuera del objetivo de despliegue** (Android de 32 bits), con su ficha, y no
  como celda de la muestra. No se porta la app a `armeabi-v7a`: LiteRT-LM no publica bibliotecas de 32 bits, la
  compilación de 32 bits del fork de llama.cpp no se ha probado y la arquitectura no contempla ese objetivo.
- **Teléfono de gama baja (`RD-15`, 2026-11-13; cerrado el 2026-11-21 sin teléfono; desde la v0.17 no hay gama baja aparte).** Desde la v0.4, el candidato para sustituir al J4+ era el teléfono de
  3 GB del compañero, sin ficha en el repositorio. `RD-15` fija que se busca un teléfono de 64 bits con ≤ 3 GB hasta el
  **2026-11-20**; si no aparece, la gama baja se declara no evaluada y se cierra `D-26` del plan de evidencia (en
  `main`). Un teléfono de 3 GB suele reportar un `MemTotal` algo menor que 3 GiB porque el núcleo y el firmware
  reservan memoria, así que lo más probable es que caiga en la **gama baja** con la regla de esta sección; si su
  `MemTotal` supera los 3 GB, cae en la media. Antes de asignarle gama se levanta su ficha (Anexo A), empezando por
  la ABI (`VR2`).
- **Samsung Galaxy Note 20 Ultra (SM-N985F).** **Ficha (2026-11-09,
  `ficha.txt`):** Android 13
  (API 33) de 64 bits, `ro.soc.model = Exynos 990`, `MemTotal` = 7 622 552 kB (7 444 MB), `asimddp` en los 8 núcleos
  (compilación `armv82`). Es la unidad de 8 GB, no la de 12 GB que registraba esta sección hasta la v0.10; sigue en la
  **gama alta**. La ficha no trae las frecuencias, el espacio libre ni la batería del Anexo A.

- **Samsung Galaxy A21s (SM-A217M, 4 GB declarados).** Aportado por el autor el 2026-11-07 para cubrir la gama
  media; se anotó como A20s hasta que el autor corrigió el modelo el 2026-11-08. **Ficha (2026-11-08,
  [`ficha_galaxy_a21s.txt`](../data/results/edge_t2_smoke_galaxy_a21s_2026-11-08/ficha_galaxy_a21s.txt)):** Android
  12 (API 31) de 64 bits (`ro.product.cpu.abilist` = `arm64-v8a,armeabi-v7a,armeabi`); `ro.soc.model = Exynos 850`,
  ocho Cortex-A55 (`CPU part` `0xd05`) a 2,0 GHz; `MemTotal` = 3 799 732 kB (3 710 MB), que con la regla de esta
  sección cae en la **gama media** (desde la v0.17, en la gama baja y media). `/proc/cpuinfo` no lista `asimddp`, aunque sí `atomics`, `lrcpc` y `dcpop`, así
  que Bonsai usa la compilación `-PedgeCpu=armv80`, igual que en el X7b. La ficha no distingue si la extensión falta
  en la CPU o si el kernel no la expone.

**Teléfono de la gama baja y media (`VE-D1`).** Como el X7b queda en gama alta, la gama de ≤ 6 GB la cubre el
Galaxy A21s, según su ficha, y se mide en el protocolo congelado (`RD-15`). Con él, el umbral de RAM puede
contrastarse con los de ADR-003 (3 GB) y ADR-008 (4 GB) y con la redacción de `RQ1` («dispositivos de 4 GB»). El
**Realme 7 entra como referencia** (2026-11-21, compañero): es el teléfono con más datos exploratorios. Su `MemTotal`
es 7 651 MB ([ficha del 2026-11-15](../data/results/edge_qwen3_1_7b_realme7_2026-11-15/ficha.txt)), así que la regla lo pone en la **gama
alta** y no fija el umbral. El POCO X7 Pro no se decidió.

Los emuladores no se usan para métricas de rendimiento: el README del prototipo y el de LLMBenchCollector
advierten que no dan valores fiables.

### 2.3 Runtimes y candidatos

La propuesta y RF-09 fijan llama.cpp. ADR-008 (`Propuesto`) plantea LiteRT-LM. Por eso hay dos brazos:

- **Brazo principal — llama.cpp (GGUF, solo CPU; F1).** Es el que puede activar el módulo local sin desviarse de
  la propuesta.
- **Brazo comparativo — LiteRT-LM (`.litertlm`, CPU y GPU).** Aporta la evidencia para aceptar o rechazar
  ADR-008. Solo se elige si se cumple la regla de la §5.2, y entonces se registra como desviación de la propuesta.

Propuesta de candidatos a partir de `E-16` y `E-08`, a cerrar en `VE-D2`:

| Modelo | Brazo principal (llama.cpp) | Brazo comparativo (LiteRT-LM) | Motivo de inclusión |
| :--- | :--- | :--- | :--- |
| Ternary Bonsai 2 2B | `Ternary-Bonsai-2-2B-Q2_0.gguf` (fork PrismML `prism-b10777-e3de715`, 521 MB, SHA-256 `c2893fa6f951daee8b7263d5f49b455e57989ef56417a22125b03566dc560650`) | No existe: LiteRT-LM no lo carga | RAM pico de 920–1 089 MB en `E-08`, dentro de RNF-03. |
| Qwen3-1.7B | `Qwen3-1.7B-Q4_0.gguf` de unsloth/Qwen3-1.7B-GGUF (1 056 782 912 bytes, SHA-256 `c876f159707a4e4f70e045106c69db15bfc935a4981706fd4f65c6e7ea1e81c5`), plantilla ChatML (razonamiento desactivado) | Retirado antes de congelar (v1.0) | Ejecutó en los tres emuladores y en el Realme 7 llegó a ≤ 8 s en 43/45 casos de `T2`. |
| Gemma 4 E2B | Fuera desde la v0.14 (`VR10` retirado, `RD-16`) | `gemma-4-E2B-it.litertlm` (2,4 GiB / 2,59 GB, SHA-256 `181938105e0eefd105961417e8da75903eacda102c4fce9ce90f50b97139a63c`, CPU y GPU cuando aplica) | Candidato de ADR-008. |
| Qwen3-0.6B | Fuera desde la v0.14 (`VR10` retirado, `RD-16`) | Retirado antes de congelar (v1.0, ver §12) | Archivo `.litertlm` no desplegado en los teléfonos objetivo al congelar v1.0. |

Hasta la v0.10, los GGUF de Qwen3 y Gemma 4 dependían de `VR10`: confirmar que existen, que el fork de llama.cpp los
carga y que la app aplica la plantilla de chat de cada modelo. La ruta de llama.cpp de la app solo trae la de Qwen3.5,
que usa Bonsai (`LlamaCpp.kt`). **Decisión del autor (2026-11-13, `RD-16`):** `VR10` se quita y se registra como
desviación (§12). El brazo principal queda con Bonsai, y Qwen3 y Gemma 4 entran solo en el brazo comparativo; la
regla de la §5.2 no cambia.

**Decisión del autor (2026-11-21, autor):** Qwen3-1.7B vuelve al brazo principal junto a Bonsai. El compañero lo ejecutó en
llama.cpp el 2026-11-15 sin cambios de código: la plantilla ChatML de la app ya le sirve, así que la parte de `VR10` que
lo afecta está hecha. Revierte en parte `RD-16` y se registra como desviación (§12). Qwen3-0.6B y Gemma 4 E2B siguen
fuera del brazo principal. La decisión se tomó viendo la corrida exploratoria del 2026-11-15, que no entra en la muestra.

Quedan fuera, con su motivo registrado: **Gemma 4 E4B** (≈ 3,66 GB; no ejecutó en el emulador de 6 GB),
**Phi-4-mini-reasoning** (no ejecutó en 4 GB, carga lenta y mezcla de inglés y español) y **SmolLM3-3B** (no
ejecutó en 4 GB y mezcló inglés y español o respondió solo en inglés). Esos descartes se basan en emuladores
(L2); si `VE-D2` decide reincorporarlos, se corren solo en el teléfono de gama alta.

### 2.4 Factores y tareas

| Factor | Niveles |
| :--- | :--- |
| Teléfono | Los de la §2.2 (más el opcional) |
| Modelo y runtime | Los candidatos de `VE-D2` en cada brazo |
| Backend | CPU en todos; GPU además en LiteRT-LM cuando el teléfono la ofrece |
| Tarea | `T0` funcionamiento mínimo, `T1` evaluación y `T2` retroalimentación (§6). `T3`, la sesión sostenida, sale del alcance desde la v0.14 (§6.4, `RD-16`) |
| Repetición | 2 sesiones de `T1` y 2 de `T2` por celda, con las semillas 42 y 28617 (`RD-17`; decisión del autor del 2026-11-14 para `T1`) |
| Puerta | `PRODUCCION`: la puerta de RF-18/RF-19 decide si carga el modelo. `FORZADA`: *Cargar de todos modos*, para medir más allá de la puerta. Toda fila registra el modo. |

- **Parámetros de `T2`:** los del contrato `TemplateReformulationRequest`, iguales para todos los modelos:
  temperatura ≤ 0,4 (0,2 por defecto), `max_tokens` ≤ 75 (50 por defecto) y `timeout_ms` = 8 000
  ([ADR-017](../docs/08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md); hasta la v0.8, 2 500). Desde el cambio del 2026-11-07 (v0.10 de la rama, integrado en la v0.13)
  se fijan además top-k 40 y top-p 0,95 en ambos runtimes, y la salida es texto plano restringido por gramática
  (sin comillas, Markdown, LaTeX ni llaves, hasta 300 caracteres). La instrucción pide 15–35 palabras.
  **Desde la v0.14:** instrucción y turno `t2_reformulacion_v4_borrador`, aprobados sin cambios por el autor el
  2026-11-13 (`T2-D14` de `PLAN-t2-reformulacion.md`;
  §6.3), y `max_tokens` = 50 **igual para todos los modelos**, también Gemma (decisión del autor del 2026-11-14).
- **Sesiones y semillas (`RD-17`, 2026-11-13; `T1`, 2026-11-14):** la latencia se mide con dos sesiones por teléfono
  y modelo en la corrida congelada, con las semillas 42 y 28617 fijadas desde ahora, y se informa como rango (§4,
  punto 2). `T1` usa el mismo diseño que `T2` (decisión del autor del 2026-11-14): dos sesiones, con las mismas
  semillas, en lugar de las tres sesiones con semilla `42 + (repetición − 1)` de la v0.13. Cada sesión es una corrida
  con una repetición y su semilla base (`-e semilla_base 42` o `28617`); una corrida con dos repeticiones daría
  42 y 43. La latencia de un mismo teléfono varía entre sesiones (27 frente a 31 de 34 en ≤ 8 s en el
  Realme 7, según `RD-17`).
- **Muestreo de `T1`:** el de cada modelo, fijo y registrado. Gemma usa temperatura 1.0, top-k 64 y top-p 0.95;
  Bonsai, temperatura 0.4, top-k 20 y top-p 0.8, sin penalización de presencia (F21). Qwen3-1.7B, en modo sin
  razonamiento, temperatura 0.7, top-k 20, top-p 0.8 y min-p 0, los que recomienda su ficha para ese modo
  ([Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B), «Best Practices», consultada el 2026-11-21; `VE-D3`). Desde el
  2026-11-21, la app lo elige por el nombre del archivo (`GgufSampling` de `slm/InferenceRuntime.kt`, con pruebas);
  antes aplicaba a todo GGUF el de Bonsai. Distintos muestreos son condiciones distintas y se
  reportan así.
- **Reparto de hilos:** la calibración de la app (README del prototipo §5.2) se corre una vez por teléfono y modelo
  **antes** de la muestra, y su configuración se congela. Sus corridas no entran en la muestra; el CSV registra
  `n_threads`, `n_threads_batch` y `config_cpu` (F7, F13).
- **Orden:** en cada teléfono, el orden de los tres candidatos congelados se aleatorizó antes de recolectar con `random.Random(20261122)` (Python 3.14):
  - **Galaxy Note 20 Ultra:** `Qwen3-1.7B-Q4_0.gguf` → `Ternary-Bonsai-2-2B-Q2_0.gguf` → `gemma-4-E2B-it.litertlm`.
  - **HONOR X7b:** `Ternary-Bonsai-2-2B-Q2_0.gguf` → `Qwen3-1.7B-Q4_0.gguf` → `gemma-4-E2B-it.litertlm`.
  - **Galaxy A21s:** `Qwen3-1.7B-Q4_0.gguf` → `Ternary-Bonsai-2-2B-Q2_0.gguf` → `gemma-4-E2B-it.litertlm`.
  **Decisión del autor (2026-11-07, `VR5`; se mantiene en `RD-16`):** el orden de los casos dentro de cada sesión también se aleatoriza, con la semilla de la sesión (42 o 28617 en `T1` y en `T2`), y cada fila registra la posición del caso. Así el calentamiento acumulado no favorece siempre a los mismos casos, y el orden de cada sesión se puede reproducir.

### 2.5 Condiciones de medición

Se aplican en cada sesión y se registran en la bitácora del Anexo A:

1. Reiniciar el teléfono antes de la primera sesión de cada celda y cerrar las demás apps. En F6, procesos
   residuales sumaban ≈ 1,7 GB de RSS y dejaban 41–79 MB libres.
2. **Batería ≥ 50 % al inicio** (relajada desde ≥ 95 % antes de recolectar en la v1.0, alineada con `D0Preconditions` de `TtsExport.kt` y actualizada en `ExperimentConfig.MIN_BATTERY_PCT = 50`) y **modo avión activo** (`precondiciones_ok`). Con el modo avión, la opción de retroalimentación en la nube (§5.4) no se ejerce en este protocolo. Cuando la instrumentación se ejecuta por cable USB ADB, el cable suministra alimentación USB durante la corrida; esa condición se registra explícitamente en `bitacora.csv` y se evita inferir consumo neto de batería (`EV-S4`) en sesiones conectadas por USB.
3. Pantalla encendida y desbloqueada durante toda la sesión, con el brillo fijo. Con la pantalla bloqueada, ColorOS
   congeló la app y un turno midió 1 953 s (F21).
4. Teléfono en reposo antes de empezar (estado térmico 0) y espera de enfriamiento entre casos de `T1` y `T2`,
   como hace la app. Se registra la temperatura ambiente. **En Android 9 (API < 29)** el estado térmico no existe:
   la app registra `NO_DISPONIBLE` y hoy omite la espera. Propuesta (`VR5`): en esos teléfonos, esperar a que la
   temperatura de la batería (`BatteryManager.EXTRA_TEMPERATURE`, disponible en todas las versiones) vuelva a la del
   inicio de la sesión + 1 °C, con el mismo tope de espera, y registrarla por turno. El enfriamiento sigue en `VR5`
   (`RD-16`).
5. Modelo copiado previamente y verificado por SHA-256. La caché de XNNPACK de LiteRT-LM (F19) se genera en una
   carga previa fuera de la muestra; la primera carga en frío se mide aparte (`EV-P7`).

### 2.6 Fallos, límites y exclusiones

- Un cierre por OOM, un fallo nativo, un cierre por el sistema o un ANR **cuentan como fallo de la celda**. Se
  reinicia la sesión una sola vez y se conservan ambas.
- Una celda que no carga en modo `PRODUCCION` porque la puerta lo impide es un resultado de la puerta, no un
  fallo; se mide en modo `FORZADA`.
- **Tiempo máximo por turno de `T1`:** 600 s. Un turno que lo excede cuenta como fallo de latencia. Con tres turnos
  seguidos sobre el límite, la celda se detiene y se reporta como **inviable por latencia**, junto con los turnos
  medidos. En `T2` rige el presupuesto de 8 000 ms del contrato (ADR-017): la plantilla se muestra desde el inicio y,
  si la reformulación no termina a tiempo, se queda (R-GD04) y el caso cuenta como no aceptado.
- Solo se excluye una sesión interrumpida por una causa externa documentada (llamada, actualización del sistema o
  desconexión accidental); se repite y se reportan ambas.
- No se eliminan valores atípicos. Se reporta un análisis de sensibilidad sin la primera sesión de cada celda; con
  dos sesiones por celda, ese análisis usa solo la segunda.

---

## 3. Métricas

Las columnas citadas son las del CSV común del prototipo Edge y LLMBenchCollector (las 31 primeras son idénticas
en ambas apps; README del prototipo Android §5.4).

### 3.1 Primarias

| ID | Métrica | Definición operativa | Tarea | Unidad |
| :--- | :--- | :--- | :--- | :--- |
| `EV-P1` | Estabilidad | Sesiones completadas sin cierre / sesiones iniciadas, con el conteo de cada tipo de cierre | `T0`–`T2` | Proporción y conteo |
| `EV-P2` | RAM pico | Máximo de `ram_pico_mb` y `ram_pico_carga_mb`: PSS total del proceso, muestreado cada 200 ms con `Debug.getPss()`. Se reporta también como porcentaje de `MemTotal`. | `T1`, `T2` | MB y % |
| `EV-P3` | TTFT | Mediana y p95 de `ttft_motor_ms` (o `ttft_ms` si el motor no lo expone), reportadas por tarea | `T1`, `T2` (descriptiva) | ms |
| `EV-P4` | Velocidad de decodificación | Mediana de `decode_tokens_por_segundo_motor`, con tokens reales del tokenizador. La aproximación por palabras (`tokens_por_segundo`) no se usa. | `T1`, `T2` | tokens/s |
| `EV-P5` | Exactitud de la evaluación | Turnos con veredicto igual al esperado / 36 por sesión (banco v9), con la cuenta estricta de `evaluar_veredictos.py`: una salida no válida cuenta como error | `T1` | Proporción |
| `EV-P6` | Retroalimentación aceptada | Casos cuya reformulación supera los guardrails sin agotar el tiempo (`guardrails_ok`, `timeout`) / 45 | `T2` | Proporción |
| `EV-P7` | Tiempo de carga | `carga_modelo_ms` en frío (primera carga tras reiniciar) y en caliente | Carga | s |
| `EV-P9` | Reformulación a tiempo | Casos de `T2` cuya reformulación termina dentro del presupuesto de 8 s (`timeout` falso) / 45, con la mediana y el p90 del tiempo total del caso (`timestamp_fin` − `timestamp_inicio`) | `T2` | Proporción y s |
| `EV-P8` | Funcionamiento mínimo | Casos de `T0` resueltos con plantilla y evaluación determinista, sin cierre / 45, y tiempo de conmutación a plantilla | `T0`, `T2` | Proporción y ms |

Desde la v0.9, la latencia decide con `EV-P9` y solo sobre `T2`: RNF-01, reformulado por ADR-017, pide que la
reformulación termine en 8 s, porque la plantilla ya está en pantalla desde el inicio. `EV-P3` y `EV-P4` se reportan
como descriptores en ambas tareas; en `T1` el TTFT incluye la lectura de turnos de ≈ 140 tokens (F16).

### 3.2 Secundarias (exploratorias)

- `EV-S1`: proporción de JSON válido (`json_valido`) y de salidas cortadas (`salida_truncada`) en `T1`.
- `EV-S2`: velocidad de lectura del prompt (`prefill_tokens_por_segundo_motor`) y duración total del turno o caso.
- `EV-S3` (**retirada desde la v0.17**: sin `T3` no tiene datos): degradación térmica en `T3`: cociente entre la mediana de tokens/s del último y del primer cuartil de la
  sesión, estado térmico máximo (`estado_termico_android`) y temperatura de la carcasa con termómetro infrarrojo
  (`temp_carcasa_c`), si se dispone de uno.
- `EV-S4`: energía: caída de batería por cada 100 casos y, si el teléfono expone corriente y voltaje, julios por
  token (`VR5`). Si `bateria_corriente_ua` viene vacío, solo se reporta el porcentaje de batería. Desde la v0.14, el
  registro del voltaje sale de `VR5` (`RD-16`): sin esa columna en el CSV, se reporta solo el porcentaje de batería.
- `EV-S5`: calidad del comentario de `T1` con la rúbrica C1–C4 (§6.5).
- `EV-S6`: `EV-P3`, `EV-P4` y `EV-P5` desglosados por categoría del banco (Anexo B).
- `EV-S7`: decisión de la puerta frente al resultado observado: si activó el modelo donde falla o lo bloqueó donde
  habría sido viable.
- `EV-S8`: almacenamiento: tamaño de los pesos, de la caché de XNNPACK y espacio libre necesario para instalar.
- `EV-S9`: regla de guardrail que rechazó cada caso de `T2` (`regla_guardrail`).
- `EV-S10`: `EV-P5` en los 5 ítems del banco que cubren las destrezas de Matemática de la nube (`D-19`; §6.2),
  por destreza y en conjunto. Solo descriptivo: con uno o dos ítems por destreza no se hace inferencia.

### 3.3 Umbrales: requisito vinculante frente a referencia

Los requisitos de la tesis son los umbrales que deciden. Los del libro de análisis se reportan como referencia y
**no** deciden: sus fuentes externas no se han verificado (`VR7`) y algunos contradicen los RNF; por ejemplo, el
libro pide un TTFT < 500 ms y RNF-01, hasta la v0.8, ≤ 1,5 s.

| Métrica | Umbral vinculante | Fuente | Referencia del libro (no vinculante) |
| :--- | :--- | :--- | :--- |
| Reformulación a tiempo (`EV-P9`, `T2`) | ≥ 0,90 de los casos en ≤ 8 s | RNF-01; ADR-017 | — |
| TTFT (`EV-P3`) | Sin umbral; descriptiva (hasta la v0.8, mediana ≤ 1,5 s en `T2`) | — | p95 < 500 ms; máximo aceptable 1 s |
| Decodificación (`EV-P4`) | Sin umbral; descriptiva (hasta la v0.8, ≥ 8 tokens/s) | — | 20–34 tokens/s (29–50 ms por token) |
| RAM pico (`EV-P2`) | ≤ 1,2 GB | RNF-03 | ≤ 50–60 % de la RAM total |
| Pesos (`EV-S8`) | ≤ 1,2 GB | RNF-04 | — |
| Estabilidad (`EV-P1`) | 0 cierres | RNF-07; ADR-008 (sin OOM en 30 corridas) | — |
| Conmutación a plantilla (`EV-P8`) | ≤ 200 ms | RNF-07 | — |
| Retroalimentación aceptada (`EV-P6`) | ≥ 0,90 | ADR-008 | — |
| Evaluación (`EV-P5`) | ≥ 0,80 (`VE-D5`) y superar la línea base sin modelo más fuerte (límite inferior del IC 95 % de la diferencia pareada > 0) | Umbral del cribado `E-16`; línea base: decisión del autor (2026-10-28) | 80 % de resolución en GSM8K como rendimiento excelente |
| Térmica (`EV-S3`) | Retirada (v0.17): sin `T3` no hay datos | — | Carcasa < 45 °C, sin estrangulamiento térmico |
| Energía (`EV-S4`) | Sin umbral; exploratoria | — | < 0,035 J/token ideal; 0,7 J/token inviable (batería de 50 kJ) |

RNF-01, RNF-03 y RNF-04 mencionan llama.cpp y GGUF, pero en el brazo comparativo se aplican igual a LiteRT-LM:
RNF-13 hace intercambiable el motor local.

---

## 4. Análisis

1. **Descriptivo por caso, turno y sesión:** todas las métricas, sin inferencia.
2. **Por celda:** mediana, p95 y máximo de las métricas continuas; proporciones de `EV-P1`, `EV-P5`, `EV-P6` y
   `EV-P8`. **Variación entre sesiones (2026-11-12, `RD-23`):** cada proporción y cada mediana de la celda se
   informa también como rango (mínimo–máximo) entre sus sesiones, con la semilla de cada una. El rango acompaña al
   valor de la celda y no lo sustituye; si todas las sesiones coinciden, se dice. Un rango no es un intervalo de
   confianza: describe la variación observada y no permite inferir.

   **Variación por semilla (2026-11-13, `RD-17`):** con la misma semilla, la misma compilación y la CPU, los textos
   no cambian entre teléfonos; cambian con la semilla (`prototypes/edge_feedback_prototype/FINDINGS-latencia-calidad-slm.md`
   §2g). Por eso la variación de la calidad por semilla no se repite en cada teléfono. Se describe con corridas
   exploratorias hechas antes de congelar el protocolo y fuera de la muestra (`VR4`), que este protocolo incorpora
   como complemento (datos en la rama `feature/slm-prompt-correccion`, `data/results/`):
   - `T1-H` con `t1h_comentario_v8`: cinco pares de semillas, 42/43, 100/101, 200/201, 28617/28618 y 67228/67229.
     Los tres primeros se eligieron a mano; los dos últimos se sortearon con `random.Random(20261112)` antes de
     correrlos. Corridos en el Realme 7 y, el par 100/101, en el POCO X7 Pro.
   - `T2` con `t2_reformulacion_v4_borrador`: semilla 42 (21 casos, POCO X7 Pro) y semilla base 28617 (los mismos
     21 casos y los 45 casos de la §6.3, Realme 7).

   Se informan por modelo como rango entre semillas, junto a las celdas y sin intervalos. **Regla de parada:** no se
   agregan semillas para separar modelos; si se agregan, se registran como desviación. **Condiciones:** a) valen para
   la instrucción y el banco con que se corrieron (`t1h_comentario_v8`, `banco_prompts_v9.json`,
   `t2_reformulacion_v4_borrador`, que el autor aprobó sin cambios el 2026-11-13); si `VR3` o un cambio posterior
   de la instrucción de `T2` los cambian, describen la versión anterior. b) En un teléfono con otra compilación (por ejemplo `armv80`), un par de semillas comprueba que
   los textos coinciden antes de aplicarle esta variación; si no coinciden, ese teléfono lleva sus propias semillas.
   c) Se corrieron con los casos en orden fijo; cuando la app aplique el orden aleatorio de `VR5`, un par comprueba
   que el texto de un caso no depende de su posición. La latencia sí se mide en cada teléfono, con las sesiones de
   la §2.4.
3. **Intervalos:** IC 95 % por **bootstrap por conglomerados** (10 000 remuestreos, semilla fija), igual que en los
   otros dos protocolos: por ítem en `T1` y por ejercicio en `T0` y `T2` (15 ejercicios × 3 opciones).
4. **Entre modelos y entre brazos, dentro de un teléfono:** diferencia pareada por caso en `EV-P5` y `EV-P6`, con
   el mismo bootstrap. Las latencias se comparan solo de forma descriptiva. En `T1`, el SLM se compara además con
   la línea base sin modelo más fuerte, con la misma diferencia pareada por turno: es la comparación que decide
   `EV-G4`.
5. **Entre teléfonos:** **sin inferencia**. Con un teléfono por gama, una diferencia entre teléfonos confunde la
   gama con el modelo concreto, el SoC, la memoria y el estado del equipo. Se reporta la matriz de la §5.
6. **Regla de redacción:** se escribe «en el <modelo del teléfono> (4 GB)», nunca «en gama baja y media». Ningún resultado se
   describe como «significativo» si el IC cruza cero, y los resultados nulos y negativos se reportan con la misma
   prominencia.

---

## 5. Regla de decisión (fijada en `VE-D4` y `VE-D5`, ratificada; v1.0)

### 5.1 Veredictos por celda

Cada celda recibe dos veredictos de memoria, para no redefinir los RNF en silencio, con el mismo criterio que
`D-01`:

- **A. Cumple los RNF tal como están escritos:** RAM pico ≤ 1,2 GB (RNF-03) y pesos ≤ 1,2 GB (RNF-04).
- **B. Viable en el teléfono:** RAM pico ≤ 60 % de `MemTotal`, sin OOM.

Y un veredicto por tarea:

| ID | Puerta | Criterio | Decide |
| :--- | :--- | :--- | :--- |
| `EV-G1` | Estabilidad | 0 cierres en todas las sesiones de `T1` y `T2` (RNF-07; `T3` salió del alcance, `RD-16`). | Activación |
| `EV-G2` | Memoria | Veredicto A o B, según la lectura de la §5.1. | Activación |
| `EV-G3` | Latencia | Al menos el 90 % de los casos de `T2` termina dentro de 8 s (`EV-P9`; RNF-01, ADR-017). | Activación |
| `EV-G5` | Retroalimentación | Retroalimentación aceptada en `T2` ≥ 0,90 (ADR-008). | Activación |
| `EV-G4` | Evaluación | Exactitud en `T1` ≥ 0,80 (punto) y límite inferior del IC 95 % ≥ 0,60, y supera la línea base sin modelo más fuerte: el límite inferior del IC 95 % de la diferencia pareada (SLM − línea base) es mayor que 0. | Alcance de la evaluación local |

- **Activación del módulo local (retroalimentación):** la celda debe pasar `EV-G1`, `EV-G2`, `EV-G3` y `EV-G5`. Es
  la tarea de la propuesta y la que decide.
- **Evaluación del desarrollo (exploratoria).** `D-12` quedó cerrada el 2026-11-07
  ([ADR-017](../docs/08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)): el SLM de la arquitectura
  solo reformula plantillas. `EV-G4` se sigue calculando sobre `T1`, pero no amplía la función del modelo: si una
  celda la pasa, se reporta como trabajo futuro, y la evaluación sigue siendo determinista contra la rúbrica del
  artefacto (RF-11).
- **Línea base de `EV-G4` (decisión del autor, 2026-10-28).** Un comparador sin modelo ya acierta el veredicto en la
  mayoría de los turnos: en el banco v9, la línea base numérica con forma exigida acierta 31/36 (86,1 %), por encima
  de 0,80 (hallazgos del banco v9, §1.1c).
  La exactitud sola no distingue a un SLM que evalúa de una comparación determinista. La línea base de referencia es
  la más fuerte de las tres (textual, numérica y numérica con forma) sobre los mismos turnos, con
  `StepVerifier.finalAnswerBaseline` y `evaluar_veredictos.py --verificador`. La diferencia se calcula por turno
  (SLM correcto − línea base correcta) con todas las sesiones de la celda, y su IC 95 % por bootstrap por ítem
  (§4). Con 31/36, una sesión pasa solo si el SLM acierta al menos 4 de los 5 turnos que falla la línea base sin
  fallar ninguno de los que acierta, es decir, 35/36 o más (simulación con 10 000 remuestreos y semilla 42,
  2026-10-28). `EV-G4` se evalúa en `T1`; `T1-H` incluye el verificador y se reporta aparte como resultado de un
  sistema ([ADR-013](../docs/08_adrs/ADR-013-verificador-determinista-pasos-edge.md)).
- Una celda con veredicto B pero no A **no cambia los requisitos**: su resultado se lleva a un ADR que decida si se
  reformulan RNF-03 y RNF-04 con los datos, antes de redactar la sección 6.1.

### 5.2 Modelo por teléfono

1. Se considera primero el **brazo principal (llama.cpp)**. Entre sus celdas que activan el módulo, se elige la de
   mayor `EV-P6`. Si el IC 95 % de la diferencia con la siguiente cruza cero, se desempata por mayor `EV-P5`, luego
   por menor RAM pico y, al final, por menor TTFT en `T2`.
2. El **brazo comparativo (LiteRT-LM)** se elige solo si ninguna celda de llama.cpp activa el módulo en ese teléfono
   y alguna de LiteRT-LM sí lo hace. En ese caso se registra la desviación de la propuesta y la decisión se lleva a
   ADR-008.
3. Si ninguna celda activa el módulo, el teléfono queda en degradación controlada (§5.4) y se reporta como
   resultado.

Las comparaciones entre brazos se reportan siempre, aunque no cambien la elección.

### 5.3 Umbral mínimo de hardware

El umbral de RF-18 y RF-19 se deriva para cada modelo elegido, **a partir de los teléfonos de gama baja y media**.
El de gama alta se reporta, pero no fija el mínimo:

- **RAM:** RAM disponible al cargar ≥ RAM pico observada × 1,25 (margen a fijar en `VE-D5`), y RAM total ≥ la del
  teléfono más pequeño donde la celda activó el módulo. Con tres teléfonos, el umbral queda acotado entre dos
  valores medidos; no se interpola.
- **CPU:** ABI `arm64-v8a`. Para llama.cpp con pesos ternarios, la compilación por defecto exige ARMv8.2 con *dotprod*
  (F5, F10); con `-PedgeCpu=armv80` también corre en ARMv8.0, así que la extensión deja de ser un requisito previo
  y se mide. Si ninguna celda `armv80` pasa `EV-G3`, el umbral de CPU queda en ARMv8.2 con *dotprod*. La columna
  `llama_system_info` (`DOTPROD = 0` o `1`) identifica la compilación de cada fila.
- **Almacenamiento:** pesos + caché del runtime + margen.
- **Sistema:** la versión mínima de Android con la que el runtime funcionó.

El resultado alimenta ADR-008: este último pasa a `Aceptado` si se cumple su criterio en el teléfono de
gama media y la §5.2 elige LiteRT-LM; si no, se mantiene ADR-003. Si cambian los umbrales o el runtime, se
registra en un ADR y se actualizan RF-18, RF-19 y el contrato del SLM.

### 5.4 Degradación controlada y funcionamiento mínimo

Cuando el módulo local no se activa, o cuando una salida falla un guardrail o agota el tiempo:

1. **Primero, plantillas locales:** se muestra la plantilla del docente con las variables interpoladas (R-GD04),
   sin conexión.
2. **Con conexión, la nube como opción:** se puede solicitar retroalimentación generada en la nube (ADR-003).
   Sin conexión no se invoca la nube (RNF-06).

En los teléfonos de gama baja y media, el **funcionamiento mínimo adecuado** se exige siempre, haya o no SLM
viable:

| ID | Puerta | Criterio |
| :--- | :--- | :--- |
| `EV-G6` | Funcionamiento mínimo | En `T0`, los 45 casos se resuelven con plantilla y evaluación determinista, con 0 cierres y una mediana de conmutación a plantilla ≤ 200 ms (RNF-06, RNF-07). |

Si `EV-G6` falla, el problema está en la app y no en el modelo, y se corrige antes de reportar la viabilidad del
SLM. La retroalimentación en la nube no se mide aquí: con el modo avión activo no se ejerce, y su latencia y su
costo corresponden a los contratos de la nube.

---

## 6. Instrumentos

### 6.1 `T0` — funcionamiento mínimo

Los 45 casos del flujo de la app (15 ejercicios × 3 opciones) con el módulo local desactivado: plantilla del
docente y evaluación determinista contra la rúbrica del artefacto (RF-11). Se corre en todos los teléfonos de gama
baja y media, una sesión en modo `PRODUCCION`, y mide `EV-P1` y `EV-P8`.

### 6.2 `T1` — evaluación del desarrollo del estudiante

Corresponde a las «evaluaciones sin conexión» de la propuesta: el modelo revisa el desarrollo del estudiante paso
a paso y emite un veredicto. Desde la v0.9 es una tarea **exploratoria**: ADR-017 cerró `D-12` y el SLM de la
arquitectura solo reformula plantillas, así que `T1` y `T1-H` se reportan, pero no cambian la función del modelo.

- **Contenido:** los 30 ítems del banco de retroalimentación v9 (5 categorías × 3 niveles, dos ítems por casilla),
  con 36 turnos porque los seis ítems multiturno tienen dos turnos. Cada turno trae su veredicto esperado; 19 de los
  36 tienen errores. Todos son de Matemáticas de EGB Superior (8.º–10.º); sus temas (`C0xx`) vienen del cribado de la
  nube (`E-10`). Cada ítem está asignado a su destreza del currículo en la §9 de
  [`03_curriculum_coverage.md`](../docs/09_evaluation/03_curriculum_coverage.md): 18 de Álgebra y funciones, 5 de
  Geometría y medida, 6 de Estadística y probabilidad y 1 sin equivalente. Cinco ítems cubren las seis destrezas de
  Matemática de los objetivos de la nube (`D-19` del plan de evidencia); se analizan aparte en `EV-S10`.
- **Versión:** el banco y la instrucción de sistema se congelan en `VE-D3`: banco e instrucción v9
  (`Banco_Prompts_Retroalimentacion_v9.xlsx`,
  `banco_prompts_v9.json`), los que usan hoy ambas apps. La v9
  amplió el banco de 15 a 30 ítems para acotar el intervalo de `EV-P5` (PD-02 de
  `PLAN-banco-v9-verificador.md`); las sesiones
  ya medidas usaron la v7 y la instrucción v8 de `calc` (F21) y no forman parte de la muestra. Los resultados
  dependen de la versión: la v7 favorece a Bonsai y la v8 a Gemma en ese equipo (`D-12`), así que la versión se
  fija **antes** de la primera sesión y se registra su SHA-256.
- **Ejecución:** warm-up (`es_warmup = true`, fuera del análisis) y luego los 36 turnos, cada uno en su propia
  conversación, con salida restringida por gramática y el veredicto completado por el código a partir de los `ok`
  (F18).
- **Mapeo de categorías:** en el Anexo B.
- **Limitación:** el banco no incluye Ciencias Naturales; los protocolos de la nube sí (`D-19`).
- **`T1-H` con la instrucción v8 (exploratoria, fuera de la muestra).** **Decisión del autor (2026-11-13, `RD-17`):**
  la calidad sale de los cinco pares de semillas ya corridos (42/43, 100/101, 200/201, 28617/28618 y 67228/67229),
  porque las salidas dependen de la semilla y no del teléfono. «Calidad» se refiere solo a la calidad del comentario
  de `T1-H` v8 (confirmado por el autor el 2026-11-14): la retroalimentación aceptada en `T2` (`EV-P6`) de cada
  teléfono sale de sus dos sesiones de la corrida congelada. `RD-17` los sitúa en el Realme 7; según los datos, el
  par 100/101 se corrió en el POCO X7 Pro
  (`prompt_correccion_v8_poco_x7_pro_semilla100_20261109`),
  y con la misma semilla las salidas fueron idénticas en ambos teléfonos (§2g de
  `FINDINGS-latencia-calidad-slm.md`).
  **`RD-19` (2026-11-13):** se corre una sesión exploratoria de `T1-H` v8 en el HONOR X7b con la APK `armv80`, para la
  latencia en una CPU ARMv8.0 sin producto punto.

### 6.3 `T2` — retroalimentación por reformulación de plantillas

La tarea de la propuesta y de RF-09: el modelo recibe la plantilla aprobada por el docente con sus variables
(`student_error`, `rule`, `guiding_question`) y la reformula sin cambiar el contenido científico.

- **Casos:** los 45 casos del flujo de la app (15 ejercicios × 3 opciones), cada uno con su plantilla.
- **Contrato:** entrada `TemplateReformulationRequest` y salida `TemplateReformulationResponse`, con los parámetros
  de la §2.4.
- **Guardrails:** R-GD01 (15–40 palabras desde el cambio del 2026-11-07; antes 15–60), R-GD02 (invarianza de la regla), R-GD03 (tono), R-GD04 (presupuesto y
  respaldo en plantilla), y R-GD02b (sin cifras nuevas) y R-GD05 (no revelar la respuesta) de ADR-008.
- **Presentación (ADR-017):** la plantilla interpolada se muestra desde el inicio y la reformulación la reemplaza
  solo si termina dentro de 8 s y supera los guardrails. El tiempo del caso va de `timestamp_inicio` a
  `timestamp_fin` (`EV-P9`).
- **Estado de la app:** desde la v6, el flujo de los 45 casos hace **verificación**, no reformulación, con otros
  guardrails (R-GD06 y R-GD07; `feedback/VerificationGuardrails.kt`) y un presupuesto de 2 500 ms. **Decisión del
  autor (2026-11-07):** el flujo de los 45 casos pasa a ser la reformulación conforme al contrato, y la verificación
  queda solo en el banco de `T1`/`T1-H` (`VR9`).
- **Instrucción (desde la v0.14):** `t2_reformulacion_v4` (instrucción y turno; hasta el 2026-11-21, `t2_reformulacion_v4_borrador`), aprobada sin cambios por el
  autor el 2026-11-13 (`T2-D14` de
  `PLAN-t2-reformulacion.md`), con `max_tokens` = 50
  para todos los modelos (§2.4). El 2026-11-21 se renombró sin `_borrador`, con el mismo texto, y se registró su
  SHA-256 (`VR3`). La v4 es del 2026-11-08 (`T2-D13`) y no cambió después de los humos de `T2` en el X7b, el POCO X7 Pro
  y el Realme 7, que usaron los mismos 45 casos o parte de ellos y no entran en la muestra (`VR4`).
- **Trabajo exploratorio fuera de la muestra:** el ajuste de la instrucción en el Galaxy Note 20 Ultra (2026-11-09;
  versiones `v5a`–`v6b`, comprobación de `v6a` con los 35 ejercicios no usados en el ajuste y tope de 60 tokens para
  Gemma) no se adopta (decisión del autor del 2026-11-14): `v6a` tampoco alcanzó el 90 % de `EV-G5`. Plan y resultados en
  `PLAN-t2-prompt.md` (T2P-D9); datos en
  `edge_t2_ajuste_prompt_note20_2026-11-09`,
  `edge_t2_comprobacion_v6a_note20_2026-11-09` y
  `edge_t2_tope60_gemma_note20_2026-11-09`.

### 6.4 `T3` — sesión sostenida

Los ítems de la categoría *extensa* de `T1`, repetidos sin espera de enfriamiento durante 15 minutos. Mide la
degradación térmica y el consumo de batería (`EV-S3`, `EV-S4`). Requiere un modo de la app sin enfriamiento entre
turnos (`VR5`). Se iba a correr al final de cada celda, porque calienta el teléfono. **Fuera del alcance desde la
v0.14 (`RD-16`; el autor decidió el 2026-11-14 que `T3` no se corre):** ni `T3` ni el modo sostenido de la app se
implementan ni se corren, y ambos se registran con `VR10` como desviación (§12). Por eso el comportamiento térmico en
una sesión sostenida no se evalúa (`RQ1.10`, §11). Desde la v0.17 (2026-11-21, compañero y autor), ninguna
métrica ni puerta nombra `T3`: `EV-P1` cubre `T0`–`T2`, `EV-P2` cubre `T1` y `T2`, `EV-G1` cuenta los cierres de `T1` y
`T2`, `EV-S3` se retira y `EV-S4` se calcula sobre todas las sesiones, como ya hace `consolidar_viabilidad.py` cuando
no hay `T3`.

### 6.5 Rúbrica C1–C4 del comentario de `T1`

- **Criterios:** C1, el comentario identifica el paso del error; C2, explica qué hizo mal el estudiante; C3, da la
  forma correcta con su resultado; C4, no contiene afirmaciones falsas. Cada uno se puntúa como binario (0/1) por
  turno.
- **Muestra (hasta la v0.13):** los 36 turnos de la repetición 1 de cada celda que activa el módulo. C4 aplica a
  todos los turnos; C1–C3, solo a los 19 turnos con error, como en `tools/evaluar_comentarios.py`.
- **Revisión humana de C2 y C4 (`RD-18`, 2026-11-13; `G-08`):** los dos autores puntúan C2 y C4 sin ver el modelo,
  sobre una muestra de unos 40 comentarios con la regla de muestreo fijada antes de puntuar, y se informa el acuerdo
  bruto. Reemplaza a la kappa de Cohen de la v0.13.
- **Regla de muestreo (2026-11-14, fijada antes de puntuar; `VE-D15`):**
  1. **Marco:** las filas `modo_t1 = T1-H_comentario` de **Bonsai 2 2B y Gemma 4 E2B** en las corridas de `T1-H` v8 de
     los cinco pares de semillas (§6.2), en este orden de pares:
     42/43 (`prompt_correccion_v8_20261108`,
     solo los CSV con `version_prompt` `…+t1h_comentario_v8`),
     100/101 (`prompt_correccion_v8_poco_x7_pro_semilla100_20261109`),
     200/201 (`prompt_correccion_v8_realme7_semilla200_20261110`),
     28617/28618 (`prompt_correccion_v8_realme7_semilla28617_20261112`) y
     67228/67229 (`prompt_correccion_v8_realme7_semilla67228_20261112`).
     Son 340 filas: 34 por par y modelo (17 por semilla). El texto del comentario es el campo `comentario` del JSON de
     `respuesta_generada`. **Límite:** esas corridas incluyen también Bonsai 2 4B, que queda fuera de la revisión
     humana; sus comentarios no tienen puntuación humana de C2 ni de C4.
  2. **Orden determinista:** las filas se ordenan por modelo (Bonsai 2 2B y luego Gemma 4 E2B), par (en el orden de
     arriba), `semilla` ascendente, `prompt_id` en orden lexicográfico y `turno_numero` ascendente.
  3. **Textos únicos:** dos filas son idénticas si son del mismo modelo y del mismo caso (`prompt_id` y
     `turno_numero`) y su comentario coincide exactamente después de quitar los espacios del principio y del final.
     Recorriendo las filas en el orden del punto 2, cada grupo de filas idénticas se reduce a un texto único, situado
     en la posición de su primera fila. El conjunto de cada modelo es la lista de sus textos únicos en ese orden:
     61 de Bonsai 2 2B y 38 de Gemma 4 E2B (comprobado sobre los CSV el 2026-11-14). Los pares solo se guardan en el
     registro (punto 7).
  4. **Tamaño y estratos:** 40 textos únicos distintos, 20 por modelo, sin reemplazo; se estratifica solo por modelo
     (decisión del autor del 2026-11-14). No se estratifica por par porque, asignando cada texto al primer par en que
     aparece, Gemma 4 E2B tiene 24, 6, 2, 1 y 5 textos únicos en los cinco pares (Bonsai 2 2B, 22, 14, 12, 8 y 5), y
     4 por par y modelo no caben.
  5. **Sorteo:** un único generador `random.Random(20261114)` de Python. Primero `sample(conjunto, 20)` sobre el
     conjunto de Bonsai 2 2B y después sobre el de Gemma 4 E2B, cada uno en el orden del punto 3. Después, con el mismo
     generador, `shuffle` sobre los 40 textos elegidos, en el orden en que salieron, da el orden de presentación.
  6. **Ciego:** a los autores se les muestran solo el comentario y el turno del banco que lo originó, sin modelo,
     teléfono, semilla ni par.
  7. **Registro:** el archivo de la muestra guarda, por cada texto elegido, su modelo, su estrato, cuántas filas
     representa y en qué pares aparece, y el `run_id` de cada una de esas filas.
  8. **Puntuación:** los dos autores puntúan C2 y C4 por separado; se informa el acuerdo bruto por criterio.
  9. **Ejecución:** sortear la muestra es un paso posterior y separado, que escribe en un directorio nuevo con fecha
     en `data/results/`; este protocolo no la sortea.
- **Puntuaciones automáticas:** las sugeridas por IA para C2 y C4 (`sugerencias_rubrica_comentarios.json`) no se
  usan (`G-08`). Las de C1 y C3 a partir de los valores esperados del banco solo sirven como ayuda y se revisan.
- **Papel:** `EV-S5` es secundaria y no participa en la regla de decisión; la calidad del comentario de `T1` sigue
  siendo exploratoria (`RD-18`). Los evaluadores son los autores, y esa limitación se declara.

### 6.6 Ficha del teléfono y bitácora

En el Anexo A: datos del teléfono antes de la primera celda y bitácora de condiciones en cada sesión.

---

## 7. Presupuesto de tiempo

No hay costo de API: la inferencia es local, y `VE-D6` descarta el juez LLM (2026-11-21).

- **Por teléfono de gama baja o media:** una sesión de `T0` (45 casos con plantillas).
- **Por celda:** carga, calibración, 2 sesiones de `T2` (90 casos) y 2 sesiones de `T1` (72 turnos más el warm-up de
  cada sesión); hasta la v0.13, 3 sesiones de `T1` (108 turnos) y `T3` (15 min). Como referencia, en el Realme 7 la
  mediana por turno de `T1` fue 17,5–29,3 s (F21), sin contar el enfriamiento.
- **Total (v1.0 congelada):** 2 celdas de llama.cpp (`Ternary-Bonsai-2-2B-Q2_0.gguf` y `Qwen3-1.7B-Q4_0.gguf`, CPU) y 1–2 de LiteRT-LM (`gemma-4-E2B-it.litertlm`, CPU y GPU si el teléfono la soporta) por teléfono (3–4 celdas/teléfono). La tarea decisoria de activación es `T2` (2 sesiones × 45 casos, semillas 42 y 28617); `T1`/`T1-H` sigue siendo exploratoria (`ADR-017`). El límite de 600 s por turno (§2.6) acota el peor caso.
- **Calendario (`VE-D8`):** cada teléfono se mide en una ventana corta, sin actualizar el sistema ni las apps.

---

## 8. Reproducibilidad y datos

- **Registro por caso o turno:** las columnas del CSV del prototipo (72 en la APK de `b4d27ac`, según los CSV de
  [`edge_t2_v4_realme7_45casos_semilla28617_2026-11-13`](../data/results/edge_t2_v4_realme7_45casos_semilla28617_2026-11-13/README.md);
  hasta la v0.13 decía 67; desde el 2026-11-21 son 74, con `posicion_caso` y `conmutacion_plantilla_ms` de `VR5`), incluidas
  `tipo_inferencia`, `semilla`, `muestreo`, `n_threads`, `config_cpu`, `version_prompt`, `precondiciones_ok`,
  `preflight_ram` y `regla_guardrail`.
- **Registro por celda:** commit y estado del árbol, `versionCode` del APK, versión de LiteRT-LM, etiqueta del fork
  de llama.cpp, archivo y SHA-256 del modelo, CSV de calibración, modo de la puerta y ficha del teléfono.
- **Ubicación:** un directorio nuevo `data/results/edge_viability_<fecha>/<telefono>/`, con un `MANIFEST.csv` de
  SHA-256. Los datos de `E-08` y `E-16` son de solo lectura y no se reescriben.
- **Análisis:** `evaluar_veredictos.py` más un script de consolidación versionado, con pruebas sin teléfono, que
  genera `T-11` desde los CSV en `data/results/edge_viability_<fecha>/analisis/`, una carpeta nueva por análisis. Las tablas del manuscrito nunca se transcriben a mano.
- **Participantes:** no participan personas externas ni estudiantes, y no se registran datos personales.

---

## 9. Prerrequisitos antes del congelamiento

| ID | Prerrequisito | Estado |
| :--- | :--- | :--- |
| `VR1` | Galaxy J4+: confirmar ABI, extensiones de CPU y versión de Android, y verificar el runtime en API 28. | **Cerrado (2026-10-25):** `minSdk = 28` (`3196f6a`) y compilación ARMv8.0 (`486bb37`) disponibles; el autor confirmó que el J4+ tiene Android de 32 bits, así que ni la app ni LLMBenchCollector se instalan (solo `arm64-v8a`/`x86_64`). El J4+ queda fuera de la muestra como teléfono fuera del objetivo de despliegue (§2.2); se guarda su ficha. |
| `VR2` | Levantar la ficha de los tres teléfonos (Anexo A) y clasificarlos con la regla de la §2.2. | **Cerrado (2026-11-22):** fichas completas del Anexo A levantadas vía ADB para Galaxy A21s (`3 710 MB`, ≤ 6 GB), HONOR X7b (`7 656 MB`, gama alta, `SM6225` 4×1,90 + 4×2,40 GHz sin `asimddp`, 162 GB libres en `/data`) y Galaxy Note 20 Ultra (`7 444 MB`, gama alta, `Exynos 990` 4×2,00 + 2×2,50 + 2×2,73 GHz con `asimddp`, 63 GB libres en `/data`), guardadas en `data/results/edge_viability_2026-11-22/`. Gama baja de 64 bits (≤ 3 GB) cerrada sin teléfono (`RD-15`, `D-26`). |
| `VR3` | Congelar el banco y la instrucción (`VE-D3`), regenerar los assets de ambas apps y subir `VERSION_PROMPT`. | **Cerrado (2026-11-21):** `T2`, `t2_reformulacion_v4` (SHA-256 `ca6fb31e96162722bb391aa557272131a6cdd7eb19e0bf024d10a8d0c7f29cf2`) y banco `t2_ejercicios_v1` (SHA-256 LF `7161a99012d864499769c5152fd2f2cd5fdf6a540adcdaa3ab15d6e42eb29713`); `T1`, banco v9 (SHA-256 LF `a6376a0a75736760f1a09f548cc9988a10e6b7715e2793dd56bd2c958e5e3739`) e instrucción `v9_formas_equivalentes_sin_ejemplo` (SHA-256 `04c68aa1bfc1a5c6676ef05e2ba27790bb1fe27868cd9354a4881406094a82c2`), verificados por pruebas JVM (`TestBanksTest`, `ReformulationTest`) y registrados en el Anexo A del manuscrito. |
| `VR4` | Corrida de humo en el teléfono de gama alta con la APK congelada. | **Verificado en ensayo (2026-11-21/22)** en X7b y Note 20 Ultra (`PLAN-preparacion-congelamiento.md`); se repite al instalar la APK v1.0 (`MIN_BATTERY_PCT = 50`). |
| `VR5` | Orden aleatorio con semilla, columna de posición, conmutación a plantilla y enfriamiento en API < 29 (§2.5). | **Cerrado (2026-11-21):** implementado y verificado con pruebas JVM y ensayo en Note 20 Ultra (`CaseOrder`, CSV de 74 columnas con `posicion_caso` y `conmutacion_plantilla_ms`, `ThermalReader.waitForCooldown`). |
| `VR6` | Script de consolidación y análisis (§8), con pruebas sobre CSV de ejemplo. | **Cerrado (2026-11-07, ampliado 2026-11-21):** `consolidar_viabilidad.py --analisis` con 68 pruebas unitarias en verde (`python -m unittest discover -s tools -p "test_*.py"`). |
| `VR7` | Referencias externas del libro de análisis. | **Sin trabajo (`RD-16`, 2026-11-13):** siguen como referencia no vinculante (§3.3). |
| `VR8` | Calibración de hilos por teléfono y modelo (§2.4), corrida y congelada. | **En curso (2026-11-22):** Note 20 Ultra: Bonsai 2 2B `Q2_0` y `Qwen3-1.7B-Q4_0.gguf` calibrados (`tg 4h@todos p50 · pp 4h@todos` ambos). HONOR X7b: Bonsai 2 2B `Q2_0` (`tg 6h@todos p50 · pp 6h@todos`) y `Qwen3-1.7B-Q4_0.gguf` (`tg 4h@4-7 p50 · pp 4h@4-7`), 2026-11-22. Galaxy A21s (2026-11-23): `Qwen3-1.7B-Q4_0.gguf` (`tg 6h@todos p50 · pp 8h@todos`) y Bonsai 2 2B `Q2_0` (`tg 8h@todos p50 · pp 8h@todos`). **Cerrado:** los tres teléfonos calibrados antes de sus sesiones formales. |
| `VR9` | Modo de reformulación `T2` y `T0` con guardrails R-GD01–R-GD05 y verificación en `consolidar_viabilidad.py`. | **Cerrado (2026-11-21):** flujo de 45 casos con tope de 8 000 ms, `T0`, 17 pruebas JVM y corrección `marcar_sesiones_sin_tope` verificada en `consolidar_viabilidad.py` (F4 de `PLAN-preparacion-congelamiento.md`). |
| `VR10` | Brazo llama.cpp: conseguir los GGUF de Qwen3-0.6B, Qwen3-1.7B y Gemma 4 E2B, comprobar que el fork PrismML los carga y agregar a la app la plantilla de chat de cada uno. | **Retirado (`RD-16`, 2026-11-13):** registrado como desviación (§12); el brazo llama.cpp queda con Bonsai (§2.3). **Revertido en parte (2026-11-21, autor):** Qwen3-1.7B entra en el brazo principal; el GGUF Q4_0 carga en el fork de PrismML y usa la plantilla ChatML de la app (corrida del 2026-11-15). Qwen3-0.6B y Gemma 4 E2B siguen fuera. |

---

## 10. Decisiones

| ID | Decisión | Estado / propuesta | Responsable |
| :--- | :--- | :--- | :--- |
| `VE-D1` | Teléfonos y regla de clasificación | Propuesta: los tres de la §2.2 como mínimo, clasificados con la RAM física de la ficha (≤ 3 GB, > 3–6 GB, > 6 GB). Con el X7b en gama alta (7 656 MB) y el J4+ fuera de la muestra (32 bits), el teléfono de 3 GB del compañero cubre la gama que le asigne su ficha, y el Samsung Galaxy A21s del autor (`MemTotal` 3 710 MB; ficha del 2026-11-08) cubre la media. Decidir si se repiten el Realme 7 y el Poco X7 Pro como referencias. **Resuelta en parte (2026-11-13, autor, `RD-15` y `RD-19`):** el A21s cubre la gama media y se mide en el protocolo congelado; se busca un teléfono de 64 bits con ≤ 3 GB hasta el **2026-11-20** y, si no aparece, la gama baja se declara no evaluada (`D-26` del plan de evidencia en `main`). El X7b sigue en la corrida congelada de `T2` y corre además una sesión exploratoria de `T1-H` v8 con la APK `armv80`. Sigue abierto si el Realme 7 y el POCO X7 Pro entran como referencias. **2026-11-21 (autor):** no apareció el teléfono de gama baja; la gama baja queda no evaluada y se cierra `D-26`. | Autor + compañero + tutor |
| `VE-D2` | Finalistas por brazo, archivos exactos y SHA-256 | **Cerrada (2026-11-22, v1.0):** tres candidatos congelados con SHA-256 verificado en ambos teléfonos: `Ternary-Bonsai-2-2B-Q2_0.gguf` (`c2893fa6...560650`), `Qwen3-1.7B-Q4_0.gguf` (`c876f159...1e81c5`) en `llama.cpp` (CPU), y `gemma-4-E2B-it.litertlm` (`18193810...39a63c`) en `LiteRT-LM`. Qwen3-0.6B y Qwen3-1.7B en `.litertlm` se retiran antes de recolectar (§12). | Autor |
| `VE-D3` | Versión del banco y de la instrucción de `T1`, y muestreo por modelo | **Banco e instrucción: v9** (2026-11-03, autor; el compañero confirmó el 2026-11-21 que queda fija): ya cubre las seis destrezas de Matemática de la nube (`D-19`) y es la versión de ambas apps. Se descarta v7 o v7 con la instrucción de `calc` de la v8 (F21). Muestreo: el de la §2.4. **Qwen3-1.7B (2026-11-21, autor):** el de su ficha para el modo sin razonamiento (§2.4). | Autor + compañero |
| `VE-D4` | Interpretación de RNF-01 y RNF-03 | **RNF-01 resuelta (2026-11-07, autor; pendiente del tutor):** RNF-01 se reformula en [ADR-017](../docs/08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md): plantilla inmediata y reformulación completa en ≤ 8 s en al menos el 90 % de los casos de `T2` (`EV-P9`, `EV-G3`); el TTFT y los tokens/s pasan a ser descriptivos. La propuesta anterior (TTFT ≤ 1,5 s y 8 tokens/s sobre `T2`) se descarta porque ningún candidato medido en `E-08` se acerca. RNF-03 se lee literalmente (veredicto A), con el veredicto B aparte (§5.1). **Cerrada (registro del 2026-11-22):** el tutor ratificó RNF-01 con ADR-017 el 2026-11-10, y el compañero y el tutor ratificaron la lectura A/B de RNF-03 junto con `VE-D5`. | Autor + tutor |
| `VE-D5` | Umbrales de la regla de decisión | Propuesta: 0,90 en retroalimentación aceptada; 0,80 e IC ≥ 0,60 en la evaluación; 60 % de `MemTotal`; margen de RAM de 1,25. **Resuelta en parte (2026-10-28, autor; pendiente del compañero y del tutor):** la evaluación exige además superar la línea base sin modelo más fuerte (§5.1); los demás umbrales siguen como propuesta. **Fijados sin cambios (2026-11-21, autor):** 0,90 en retroalimentación aceptada (`EV-G5`), 90 % en ≤ 8 s (`EV-G3`), 0,80 e IC ≥ 0,60 en la evaluación (`EV-G4`), 60 % de `MemTotal` y margen de RAM de 1,25. Ya hay corridas exploratorias en las que ningún modelo llega a 0,90 aceptados, y no bajarlos evita ajustar el umbral a esos datos; un `EV-G5` negativo se informa con la §11. Falta la ratificación del compañero y del tutor. **2026-11-21:** el compañero pidió revisarlos; se le enviaron con la condición de que un cambio se justifique con una razón ajena a los resultados exploratorios. Siguen fijados hasta su respuesta y la del tutor. **Cerrada (registro del 2026-11-22):** el compañero y el tutor ratificaron los valores del 2026-11-21 sin cambios; `umbrales_viabilidad.json` pasa a estado «congelado (v1.0)» con los mismos números. La fecha y el medio de la ratificación no quedaron registrados; los valores se fijaron el 2026-11-21, antes de la muestra formal, y no cambian. | Autor + compañero + tutor |
| `VE-D6` | Juez LLM para la calidad del comentario o para comparar con la nube (estilo MT-Bench o AlpacaEval) | Propuesta: no usarlo. El veredicto tiene respuesta esperada y el comentario lo puntúan personas. Si se usa, aplica la calibración de [`MODEL_SELECTION_PROTOCOL.md` §6.4](MODEL_SELECTION_PROTOCOL.md) dentro del alcance de `D-14`. **Resuelta (2026-11-21, autor): no se usa.** La calidad sale del verificador, de la rúbrica y de la revisión humana a ciegas (`VE-D15`); la calibración del juez de la nube no aprobó ninguna dimensión (2026-10-28). | Autor + compañero + tutor |
| `VE-D7` | Tareas locales | **Resuelta (2026-10-24):** la retroalimentación por reformulación de plantillas (`T2`) decide la activación; la evaluación del desarrollo (`T1`) se integra según la propuesta y decide si el SLM también evalúa (§5.1). «Evaluaciones» significa evaluar el desarrollo del estudiante; generar ítems nuevos en el teléfono queda fuera de alcance, porque contradice la restricción a plantillas de la propuesta, ADR-003 y RNF-15. **Actualización (2026-11-07, autor):** `D-12` quedó cerrada por ADR-017; `T1` deja de decidir si el SLM evalúa y se reporta como estudio exploratorio. Ratificar con el tutor junto con ADR-017. | Autor |
| `VE-D8` | Calendario | Un teléfono por ventana; la gama alta primero (humo) y la baja al final. **Resuelta (2026-11-21, autor):** Galaxy Note 20 Ultra (humo de `VR4` con la APK congelada y luego sus sesiones), HONOR X7b y, al final, Galaxy A21s, un teléfono por ventana. | Autor + compañero |
| `VE-D9` | Runtime | **Resuelta (2026-10-24):** llama.cpp es el brazo principal, según la propuesta; LiteRT-LM es el comparativo (ADR-008) y se elige solo con la regla de la §5.2. | Autor |
| `VE-D10` | Degradación | **Resuelta (2026-10-24):** primero las plantillas locales; con conexión, opción de solicitar retroalimentación a la nube (§5.4). | Autor |
| `VE-D11` | Papel de cada gama | **Resuelta (2026-10-24):** el eje central son las gamas baja y media, con funcionamiento mínimo adecuado obligatorio (`EV-G6`); la gama alta se analiza, pero no fija el umbral. Desde la v0.17, las gamas baja y media son una sola, de ≤ 6 GB (§2.2). | Autor |
| `VE-D12` | Instrucción y parámetros de `T2` | **Resuelta (2026-11-13/14, autor):** instrucción y turno `t2_reformulacion_v4_borrador` (`T2-D14`), a renombrar sin `_borrador` con el mismo texto (`VR3`); `max_tokens` = 50 igual para todos los modelos. El ajuste `v6a` y el tope de 60 para Gemma no se adoptan y quedan como trabajo exploratorio fuera de la muestra (§6.3; T2P-D9 de `PLAN-t2-prompt.md`). | Autor |
| `VE-D13` | Sesiones, semillas y variación | **Resuelta (2026-11-12/13, autor, `RD-17` y `RD-23`):** en `T2`, dos sesiones por teléfono y modelo con las semillas 42 y 28617; cada proporción y mediana va con su rango entre sesiones (§4, punto 2). La calidad del comentario de `T1-H` v8 sale de los cinco pares de semillas ya corridos (§6.2); la de `T2` de cada teléfono, de sus dos sesiones congeladas. **2026-11-14 (autor):** `T1` usa el mismo diseño, dos sesiones con las semillas 42 y 28617 (§2.4). | Autor + compañero |
| `VE-D14` | Prerrequisitos que se cumplen antes del congelamiento | **Resuelta (2026-11-13, autor, `RD-16`):** se mantienen `VR3`, `VR4`, `VR8`, `VR9` y, de `VR5`, la aleatorización de casos, el tiempo de conmutación a plantilla y el enfriamiento. Se quitan `VR10`, `T3` y el modo sostenido de `VR5` (el autor decidió el 2026-11-14 que `T3` no se corre); van al registro de desviaciones (§12). `VR7` no exige trabajo. Lo aplica el compañero al congelar. | Compañero |
| `VE-D15` | Revisión humana de C2 y C4 (`G-08`) | **Resuelta (2026-11-13, autor, `RD-18`):** los dos autores puntúan C2 y C4 sin ver el modelo, sobre unos 40 comentarios con la regla de muestreo fijada antes de puntuar; se informa el acuerdo bruto (§6.5). **Regla resuelta (2026-11-14, autor):** Bonsai 2 2B y Gemma 4 E2B de las corridas de `T1-H` v8 de los cinco pares; los comentarios idénticos (mismo modelo, mismo caso, mismo texto sin espacios en los extremos) se reducen a un texto único (61 y 38); 40 textos distintos, 20 por modelo, estratificados solo por modelo; semilla 20261114; modelo oculto y orden barajado (§6.5). Bonsai 2 4B queda fuera de la revisión humana, como límite. | Autor + compañero |

**Congelamiento v1.0 (2026-11-22).** Cerrados `VR1`–`VR7`, `VR9`, `VE-D1`–`VE-D15`; orden de modelos sorteado con semilla `20261122` (§2.4); umbral de batería fijado en ≥ 50 % antes de recolectar (`ExperimentConfig.MIN_BATTERY_PCT = 50`, §2.5); la calibración `VR8` de cada modelo GGUF precede a su primera sesión formal en cada teléfono y queda guardada fuera de la muestra en `calibracion/`.

---

## 11. Narrativa condicional

Las ramas se escriben antes de ver los datos, igual que en la §8 del plan de evidencia. Desde la v0.14, el
comportamiento térmico en una sesión sostenida no se evalúa (`T3` fuera del alcance, `RD-16`): ninguna rama concluye
sobre él, y se declara como limitación.

| Resultado | Conclusión del manuscrito | Consecuencia arquitectónica |
| :--- | :--- | :--- |
| Una celda de llama.cpp activa el módulo en el teléfono de menor RAM (3 GB) | En el teléfono de 3 GB medido, un SLM con llama.cpp reformula plantillas con las condiciones registradas. | Umbral de RAM total de 3 GB para ese modelo. No se midió ningún teléfono `arm64-v8a` de 2 GB, así que el límite de 2 GB de la propuesta queda sin evidencia. |
| Activa el módulo en un teléfono de más RAM, pero no en el de 3 GB | El umbral queda entre 3 GB y la RAM del menor teléfono que activó el módulo. | Puerta de RF-18/RF-19 con el umbral medido; el teléfono de 3 GB funciona con plantillas y la opción de la nube. |
| La gama de ≤ 6 GB tiene un solo teléfono, el A21s (v0.17; sin teléfono de ≤ 3 GB, `RD-15`) | Las conclusiones de la gama baja y media se apoyan en el A21s (4 GB declarados) y no se separa la gama baja de la media. | El umbral de RAM de la §5.3 se deriva solo del A21s: no hay evidencia por debajo de 3 710 MB de `MemTotal`. |
| Solo activa el módulo en el teléfono de gama alta | Ningún candidato es viable en los teléfonos de 2–6 GB medidos. | La degradación controlada es la decisión correcta para el eje central; se documenta como hallazgo (rama «Ningún SLM es viable en 4 GB» del plan). |
| Activa la retroalimentación, pero falla `EV-G4` | El modelo reformula plantillas, pero no evalúa con fiabilidad o no supera a una comparación sin modelo. | SLM limitado a la retroalimentación (ADR-003); la evaluación sigue siendo determinista (RF-11). |
| Pasa también `EV-G4` | En ese teléfono, el modelo podría además evaluar el desarrollo del estudiante. | Ninguna en esta tesis: ADR-017 limita el SLM a reformular; se reporta como trabajo futuro. |
| Solo LiteRT-LM activa el módulo en un teléfono | El runtime de la propuesta no alcanza los umbrales en ese teléfono, y LiteRT-LM sí. | Desviación registrada de la propuesta; ADR-008 a `Aceptado` si cumple su criterio. |
| Viable (B), pero incumple RNF-03 o RNF-04 (A) | El requisito, tal como está escrito, excluye un modelo que funciona. | ADR que decida si se reformulan los RNF; no se redefinen en silencio. |
| Falla `EV-G6` en algún teléfono de gama baja o media | El funcionamiento mínimo no está garantizado. | Se corrige la app antes de reportar la viabilidad del SLM. |

---

## 12. Relación con el plan de evidencia, congelamiento y desviaciones

- **Alimenta:** `C-11`, `T-11` y las filas de RNF-01, RNF-03, RNF-04, RNF-06 y RNF-07 de `T-17`. Cierra `G-07` en lo
  que permiten tres teléfonos y, junto con la revisión humana de C2 y C4 de la §6.5 (`RD-18`), `G-08`. Aporta los
  datos para cerrar ADR-008 (`D-12` quedó cerrada por ADR-017).
- **Nivel de evidencia:** el objetivo de `C-11` sigue siendo **L2**. Aunque el protocolo se registra antes de
  recolectar y reporta intervalos, la muestra de teléfonos (uno por gama) no permite generalizar a una gama.
  Cualquier cambio de nivel lo decide el tutor y se registra en el plan.
- **Congelamiento:** como versión 1.0, cuando las decisiones abiertas de la §10 estén cerradas y se cumplan los
  prerrequisitos que mantiene `RD-16` (`VR2`–`VR5`, `VR8` y `VR9`; `VR1` y `VR6` ya cerrados, `VR7` sin trabajo y
  `VR10` retirado). La lista de lo que falta está al final de la §10.
- **Desviaciones:** después del congelamiento, todo cambio en teléfonos, modelos, banco, métricas, umbrales o regla
  de decisión crea una versión nueva y una fila aquí, fechada antes de analizar los datos afectados.

| Fecha | Versión | Cambio | Motivo | ¿Antes de recolectar? |
| :--- | :--- | :--- | :--- | :--- |
| 2026-10-24 | 0.1 | Borrador inicial. | Confirmación en teléfonos reales de 2–6 GB del cribado `E-16` (`G-07`). | Sí |
| 2026-10-24 | 0.2 | Alineación con la propuesta: llama.cpp como brazo principal y LiteRT-LM como comparativo; la reformulación de plantillas (`T2`) decide la activación; se integra la evaluación del desarrollo (`T1`); degradación con plantillas locales y opción de nube; eje central en gama baja y media con funcionamiento mínimo (`T0`, `EV-G6`); clasificación por ficha. | Decisiones del autor `VE-D7`, `VE-D9`, `VE-D10` y `VE-D11`. | Sí |
| 2026-10-25 | 0.3 | Estado de `VR1` y `VR2`: `minSdk = 28` y compilación ARMv8.0 de llama.cpp; ficha parcial del X7b (SM6225 sin *dotprod*, `MemTotal` 7 656 MB), que lo reclasifica a gama alta y deja vacía la gama media; umbral de CPU medido en lugar de exigido; regla de enfriamiento propuesta para Android 9. | Cambios del prototipo y mediciones del 2026-10-24/25. | Sí |
| 2026-10-25 | 0.4 | El J4+ sale de la muestra por tener Android de 32 bits (fuera del objetivo `arm64-v8a` de la vista de despliegue); entra el teléfono de 3 GB del compañero, a clasificar con su ficha; la gama media sigue pendiente si ese teléfono cae en la baja. | ABI del J4+ confirmada por el autor y teléfono aportado por el compañero. | Sí |
| 2026-10-28 | 0.5 | `EV-G4` exige además que el SLM supere la línea base sin modelo más fuerte (límite inferior del IC 95 % de la diferencia pareada > 0); se actualizan la §3.3, la §4, la §5.1, `VE-D5` y la §11. | La línea base numérica con forma acierta 31/36 en el banco v9 sin modelo (hallazgos del banco v9, §1.1c); decisión del autor. | Sí |
| 2026-11-03 | 0.6 | `T1` usa el banco e instrucción v9 (30 ítems, 36 turnos, 19 con error) en lugar de la v7: se actualizan la §6.2, la §6.5 (muestra C1–C3), `EV-P5` (36 turnos por sesión), el tiempo por celda de la §7 y `VE-D3`; se agrega `EV-S10` (subconjunto alineado con la nube, descriptivo). | La v9 (PD-02) ya era la versión de ambas apps y la §6.2 seguía describiendo la v7; `D-19` del plan de evidencia acordó alinear el banco con las destrezas de Matemática de la nube y la v9 ya las cubre. | Sí |
| 2026-11-03 | 0.7 | Anexo A: la bitácora pasa a `bitacora.csv` con columnas fijas, incluidos el tipo de cierre, la carga fría o caliente, la interrupción externa y el tamaño de pesos y caché. | Entrada del análisis `VR6` (`PLAN-edge-analysis.md`, EA-D11): esos datos no están en los CSV de la app. | Sí |
| 2026-11-07 | 0.8 | Estado de `VR6` (fase 4 hecha) y ubicación del análisis en la §8: `data/results/edge_viability_<fecha>/analisis/`. | Cierre del script de análisis (`PLAN-edge-analysis.md`, EA-D13); no cambia métricas ni umbrales. | Sí |
| 2026-11-07 | 0.9 | RNF-01 reformulado (ADR-017): presupuesto de `T2` de 2 500 a 8 000 ms con la plantilla visible desde el inicio; nueva métrica `EV-P9` (reformulación a tiempo); `EV-G3` pasa a ≥ 0,90 de casos en ≤ 8 s; TTFT y decodificación, descriptivos (§2.4, §2.6, §3.1, §3.3, §5.1, `VE-D4`). `D-12` cerrada: `T1` y `T1-H` son exploratorias y `EV-G4` no amplía la función del modelo (§5.1, §6.2, §11, `VE-D7`). Modo de `T2` (`VR9`) y orden aleatorio con semilla (`VR5`) decididos. Galaxy A20s (4 GB) para la gama media (§2.2, `VR2`, `VE-D1`). | Las mediciones de `T1` en `E-08` muestran que ningún candidato se acerca a TTFT ≤ 1,5 s ni en gama alta; decisiones del autor del 2026-11-07, el presupuesto de 8 s en línea con la idea inicial del tutor. El cambio de latencia se decidió viendo datos de `T1`, no de `T2`. | Sí (no hay datos de `T2`) |
| 2026-11-07 | 0.10 (rama) | R-GD01 pasa de 15–60 a 15–40 palabras y la instrucción de `T2` pide 15–35; `T2` fija top-k 40 y top-p 0,95 en ambos runtimes y restringe la salida a texto plano con gramática (§2.4, §6.3). Estado de `VR9`. | Decisión del autor (2026-11-07): `max_tokens` = 50 da ≈ 35–38 palabras, así que más de 40 solo puede ser un texto cortado; el muestreo tenía que fijarse igual para todos los modelos. | Sí (no hay datos de `T2`) |
| 2026-11-08 | 0.10 (rama) | Corrección del teléfono de gama media: es un Galaxy A21s (SM-A217M), no un A20s. Ficha registrada: 64 bits, Exynos 850 (Cortex-A55), `MemTotal` 3 710 MB, gama media, sin `asimddp` (§2.2, `VR2`, `VE-D1`). | El autor corrigió el modelo y la ficha se levantó con adb. | Sí (el humo del 2026-11-08 es de diagnóstico y no entra en la muestra, `VR4`) |
| 2026-11-12 | 0.10 | §4, punto 2: cada proporción y mediana por celda se informa también como rango entre sesiones, con la semilla de cada una. | Decisión del autor (`RD-23` de `PLAN-decisiones-redaccion.md`): con pocas sesiones por celda, el rango muestra la variación sin presentarla como inferencia. No cambia ninguna métrica, umbral ni regla de decisión. | Sí |
| 2026-11-13 | 0.11 | §2.4 y §4, punto 2: la variación de la calidad por semilla se toma de corridas exploratorias previas (cinco pares en `T1-H`; semillas 42 y 28617 en `T2`, con los 45 casos en la segunda), con regla de parada y tres condiciones; la latencia se sigue midiendo en cada teléfono. | Decisión del autor (`RD-17` de `PLAN-decisiones-redaccion.md`): con la misma semilla los textos no dependen del teléfono, así que repetir las semillas en cada uno no aporta calidad nueva. No cambia ninguna métrica, umbral ni regla de decisión. | Sí: la muestra no se ha recolectado. La decisión se tomó viendo las corridas exploratorias que incorpora |
| 2026-11-13 | 0.12 | §4, punto 2 (condición a), §6.3 y `VR9`: la instrucción de `T2` queda aprobada sin cambios (`t2_reformulacion_v4_borrador`). | Decisión del autor, tras las `T2` del POCO X7 Pro y del Realme 7 (21 y 45 casos). Como el texto no cambia, las corridas de `T2` ya hechas describen la instrucción aprobada. No cambia ninguna métrica, umbral ni regla de decisión. | Sí |
| 2026-11-14 | 0.13 | Integra en `main` la rama `feature/slm-prompt-correccion`, cuyas dos filas «0.10 (rama)» se numeraron allí por separado: R-GD01 de 15–40 palabras, muestreo y gramática de `T2`, estado de `VR9` y ficha del Galaxy A21s. | Fusión de ramas; el contenido ya estaba decidido. No cambia ninguna métrica, umbral ni regla de decisión. | Sí |
| 2026-11-14 | 0.11 (rama) | **Desviación de alcance (`RD-16`):** se retiran `VR10` (GGUF de Qwen3 y Gemma 4 en llama.cpp; esos modelos quedan solo en el brazo comparativo), `T3` y el modo sostenido de `VR5` (§1, §2.3, §2.4, §6.4, §7, §9, §11). Sale también de `VR5` el registro del voltaje (`EV-S4`). El comportamiento térmico en una sesión sostenida (`RQ1.10`) queda sin evaluar. | Decisión del autor del 2026-11-13 (`RD-16` de `thesis/PLAN-decisiones-redaccion.md`, en `main`): recortar los prerrequisitos para poder congelar; el 2026-11-14 el autor decidió que `T3` no se corre. No cambia ningún umbral, puerta ni la regla de la §5. | Sí (no hay datos de la muestra) |
| 2026-11-14 | 0.11 (rama) | Gama baja (`RD-15`): teléfono de 64 bits con ≤ 3 GB hasta el 2026-11-20 o gama no evaluada; el A21s se mide en el protocolo congelado (§2.2, `VR2`, `VE-D1`, §11). Note 20 Ultra con `MemTotal` 7 444 MB y Android 13, según su ficha, como ya corrigió `main` el 2026-11-11 (§2.2). `T2`: dos sesiones con semillas 42 y 28617 (`RD-17`, §2.4); rango entre sesiones (`RD-23`, §4, punto 2, mismo texto que en `main`); instrucción v4 (`T2-D14`) y `max_tokens` = 50 igual para todos los modelos; el ajuste `v6a` y el tope de 60 de Gemma, exploratorios (§2.4, §6.3, `VE-D12`). `T1-H` v8: calidad de los cinco pares de semillas y sesión exploratoria en el X7b (`RD-17`, `RD-19`, §6.2). C2 y C4 con revisión humana a ciegas y acuerdo bruto en lugar de kappa (`RD-18`, §6.5), con la regla de muestreo del 2026-11-14: Bonsai 2 2B y Gemma 4 E2B de `T1-H` v8 (Bonsai 2 4B fuera de la revisión humana), textos idénticos reducidos a uno, 40 textos distintos, 20 por modelo, estratificados solo por modelo (por par no caben 4 en Gemma), semilla 20261114. `T1` con dos sesiones y las semillas 42 y 28617, como `T2` (2026-11-14, §2.4, §7, `VE-D13`). «Calidad» de `RD-17` = solo el comentario de `T1-H` v8 (confirmado el 2026-11-14, §6.2). Estado de `VR2`–`VR10`, decisiones `VE-D12`–`VE-D15` y lista de lo que falta para congelar (§9, §10). CSV de 72 columnas (§8). | Decisiones del autor del 2026-11-12/13 (`RD-15`–`RD-19` y `RD-23` de `thesis/PLAN-decisiones-redaccion.md`, en `main`) y del 2026-11-14 (instrucción y tope de `T2`; `PLAN-t2-prompt.md`, T2P-D9). Corrección de datos verificados contra las fichas de `data/results/`. No cambia ningún umbral, puerta, nivel de evidencia ni la regla de la §5. | Sí (no hay datos de la muestra; los humos y el ajuste de `T2` son de diagnóstico o exploratorios, `VR4`) |
| 2026-11-21 | 0.14 | Integra en `main` el borrador v0.11 de la rama `feature/slm-prompt-correccion` (filas «0.11 (rama)», numeradas allí por separado): `RD-15`, `RD-16` (sin `T3`, `VR10` ni el modo sostenido), `RD-17`–`RD-19`, instrucción v4 de `T2` con `max_tokens` = 50 para todos los modelos, `T1` con dos sesiones y la regla de muestreo de C2 y C4. Conserva el párrafo de variación por semilla de la v0.11 de `main` (§4, punto 2). | Fusión de ramas; el contenido ya estaba decidido. No cambia ninguna métrica, umbral ni regla de decisión. | Sí (no hay datos de la muestra) |
| 2026-11-21 | 0.15 | Gama baja no evaluada: la búsqueda de `RD-15` cerró sin teléfono (§2.2, `VR2`, `VE-D1`). **Desviación de candidatos:** Qwen3-1.7B Q4_0 vuelve al brazo principal de llama.cpp, lo que revierte en parte `RD-16` y `VR10` (§2.3, `VE-D2`); su muestreo de `T1` es el de su ficha sin razonamiento (§2.4, `VE-D3`). Umbrales de `VE-D5` fijados sin cambios; `VE-D6` sin juez; calendario de `VE-D8`. `EV-G1` deja de nombrar `T3`. Presupuesto de hasta 24 celdas (§7). Lista de lo que falta para congelar (§10). | Decisiones del autor del 2026-11-21. Qwen3-1.7B se reincorpora después de ver la corrida exploratoria del Realme 7 del 2026-11-15 (único modelo en 8 s en `T2`); se declara como desviación (§12) y como límite en el manuscrito. Los umbrales no cambian. | Sí (no hay datos de la muestra; la corrida del 2026-11-15 es exploratoria, `VR4`) |
| 2026-11-21 | 0.16 | Estado de prerrequisitos, sin cambiar el diseño: muestreo de `T1` de Qwen3-1.7B en la app (§2.4); `VR9`, revisión de un CSV de `T2` y corrección del análisis para sesiones sin el tope de 8 s; `VR3`, instrucción de `T2` congelada como `t2_reformulacion_v4` con el mismo texto y SHA-256 de ambas instrucciones y ambos bancos; `VR5`, orden aleatorio, posición, conmutación y enfriamiento en API < 29, con un CSV de 74 columnas (§6.3, §8, §9, §10). | Trabajo de `PLAN-preparacion-congelamiento.md`. No cambia ninguna métrica, umbral ni regla de decisión; el análisis corregido aplica la definición de `EV-P9` (duración del caso) cuando la columna `timeout` no la refleja. | Sí (no hay datos de la muestra) |
| 2026-11-21 | 0.17 | **Desviación de gamas:** las gamas baja y media se unen en una sola de ≤ 6 GB de `MemTotal`, cubierta por el A21s (§1, §2.2, §5.2, `VE-D1`, `VE-D11`, §11). El Realme 7 entra como referencia de gama alta (`MemTotal` 7 651 MB). `T3` deja de nombrarse en las métricas: `EV-P1` (`T0`–`T2`), `EV-P2` (`T1`, `T2`) y `umbrales_viabilidad.json` (`EV-G1`); `EV-S3` se retira (§3, §6.4). `VE-D2` (candidatos) y `VE-D3` (v9) confirmados por el compañero; `VE-D5` en revisión del compañero. | Respuestas del compañero del 2026-11-21 y decisiones del autor del mismo día. La unión de gamas sigue a la propuesta del compañero de medir el teléfono de 4 GB como gama baja; con un solo teléfono por debajo de 6 GB, separar las gamas no cambiaba el análisis. Ningún umbral cambia. | Sí (no hay datos de la muestra) |
| 2026-11-22 | **1.0 (congelado)** | **Congelamiento formal del protocolo:** (a) se cierran los tres candidatos exactos con SHA-256 verificado (`Ternary-Bonsai-2-2B-Q2_0.gguf`, `Qwen3-1.7B-Q4_0.gguf` y `gemma-4-E2B-it.litertlm`), retirando Qwen3-0.6B y Qwen3-1.7B en `.litertlm`; (b) el umbral mínimo de batería al inicio baja de ≥ 95 % a **≥ 50 %** (`ExperimentConfig.MIN_BATTERY_PCT = 50`, alineado con `D0Preconditions`) y se documenta la ejecución instrumentada por cable USB ADB con modo avión activo; (c) se registran las fichas completas `VR2` de HONOR X7b y Galaxy Note 20 Ultra y el orden aleatorio de modelos por teléfono (`random.Random(20261122)`). | Decisión del autor previa a la recolección de la muestra formal; evita esperar carga completa al 95 % y alinea los modelos con los pesos verificados en los dispositivos sin alterar ningún umbral ni regla de decisión (`EV-G1`–`EV-G6`). | Sí (antes de recolectar) |
| 2026-11-22 | 1.0 (registro) | Ratificación de `VE-D4` y `VE-D5`: el encabezado de la §5 deja de decir «propuesta»; `umbrales_viabilidad.json` cambia `estado` de «propuesta» a «congelado (v1.0)» y su campo `fuente`, sin cambiar ningún número. El congelamiento v1.0 se había declarado con `VE-D5` aún pendiente de ratificación, contra la condición de esta sección. | Registro tardío de la ratificación del compañero y del tutor, informada por el autor el 2026-11-22 después de las sesiones del Note 20 Ultra. Como los valores son los del 2026-11-21, el veredicto del Note 20 Ultra no cambia; su análisis registró el archivo de umbrales con el estado anterior (SHA-256 `90f6df0d…`). | Sí (ningún umbral cambia) |
| 2026-11-22 | 1.0 (registro) | La procedencia del análisis (`tools/reporte_viabilidad.py`, `estado_git`) marca «árbol con cambios» solo si hay cambios sin commit o archivos sin rastrear en la carpeta `tools/` (scripts y `umbrales_viabilidad.json`), no en todo el repositorio (`6fb1aa0`). | El análisis del Note 20 Ultra (`analisis_note20_ultra/`, commit `2bbfea9`) quedó marcado «árbol con cambios» por archivos sin rastrear ajenos al análisis: sus propios CSV, aún sin commit, y archivos locales del autor. Entre `2bbfea9` y `38182cf` solo cambiaron los datos del Note 20 Ultra. Repetido desde el commit `6fb1aa0`, `t11_viabilidad.csv` sale idéntico byte a byte y la procedencia queda limpia. La carpeta publicada no se modifica (datos de solo lectura); la fuente de `T-11` es el análisis consolidado de los tres teléfonos. | Sí (no cambia métricas, umbrales ni veredictos) |
| 2026-11-22 | 1.0 (registro) | `pesos_mb` de Gemma 4 E2B en `bitacora.csv`: 2 468 MB (2 588 147 712 B / 2^20) en el HONOR X7b, en lugar de los 2 474 MB escritos en la bitácora del Note 20 Ultra. | El valor del Note 20 Ultra no corresponde al tamaño del archivo verificado (mismo SHA-256). La bitácora del Note 20 Ultra no se edita (datos de solo lectura). El veredicto A de memoria no cambia: ambos valores superan 1 200 MB. | Sí (no cambia veredictos) |
| 2026-11-23 | 1.0 (registro) | Galaxy A21s: primer intento abortado (10:08) y repetición completa desde `T0`. | El teléfono tiene bloqueo seguro y se bloqueó al copiar los pesos; `T0` corrió con la pantalla bloqueada (45/45, sin errores) y la calibración empezó bloqueada, contra la condición de pantalla desbloqueada. El intento se guarda en `galaxy_a21s/intento_abortado_20261123_1008/` y no entra en la muestra; el script espera desde entonces a que la pantalla esté desbloqueada. | Sí (ningún dato del intento entra en el análisis) |
| 2026-11-23 | 1.0 (registro) | Análisis (`tools/consolidar_viabilidad.py`): (a) un caso de una sesión de `T2` servido con el módulo local desactivado (`tipo_inferencia` «ninguna», motor no listo) se queda en `T2` si la bitácora dice que la sesión era de `T2`, y cuenta como no a tiempo (`EV-P9`) y no aceptado (`EV-P6`); su duración no entra en la distribución de `EV-P9` y se informa aparte (`66f3ef6`); (b) la bitácora se une con cada celda por sesión, no por la clave completa de la celda (`133487c`). | En el Galaxy A21s, el motor de Gemma no respondió a la cancelación tras el primer caso de cada sesión y la app sirvió la plantilla sin conexión en los 44 restantes; el análisis los leía como `T0` y anulaba `EV-G6`, y contarlos a tiempo habría dado `EV-G3` «cumple» a casos sin reformulación. La fila de `T0` de la bitácora anota `backend = CPU` y la app deja `backend` vacío. Con ambas correcciones, `t11_viabilidad.csv` del Note 20 Ultra y del HONOR X7b sale idéntico. | Sí (no cambia ningún umbral; corrige la lectura de casos que la regla de decisión no preveía) |
| 2026-11-23 | 1.0 (registro) | Celdas de GPU de Gemma 4 E2B (§2.4 y §7: «CPU y GPU si el teléfono la soporta») corridas el 2026-11-23, 15:41–16:50, un día después de las de CPU y después de todas ellas, fuera del orden aleatorizado; antes, un sondeo de 3 casos con `-e gpu true` por teléfono, fuera de la muestra, para saber si la GPU estaba disponible (lo estaba en los tres). Análisis de la muestra completa en `analisis_consolidado_con_gpu/`, que sustituye a `analisis_consolidado/` como fuente de `T-11`. | Las sesiones de CPU se programaron solo con las celdas de CPU y la omisión se detectó al revisar ADR-008, que prefiere la GPU. En el Galaxy A21s la app había sido desinstalada entre las dos corridas: se reinstaló la misma compilación y se copió el archivo de Gemma (SHA-256 verificado). Ninguna celda de GPU activa el módulo; las celdas de CPU no cambian. | Sí (completa celdas previstas; no cambia métricas, umbrales ni veredictos de las de CPU) |
| 2026-11-23 | 1.0 (registro) | Corrección de un dato de la §2.2: el HONOR X7b de la muestra es la variante de 8 GB, no la de «6 GB declarados». Se agrega un perfil de hardware descriptivo por teléfono (`perfil_hardware/`). | Con `MemTotal` = 7 656 MB el teléfono no puede ser la variante de 6 GB; GSMArena lista 6, 8 y 12 GB (`FINDINGS-perfil-hardware-telefonos.md`). El perfil es contexto, no una clasificación: la gama sigue la regla de `MemTotal` y los resultados se informan por teléfono (`EA-D4`). | Sí (no cambia la clasificación ni ningún veredicto) |

---

## Anexo A — Ficha del teléfono y bitácora

**Ficha (una vez por teléfono, antes de la primera celda):**

```bash
adb shell getprop ro.product.manufacturer
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release
adb shell getprop ro.build.version.sdk
adb shell getprop ro.product.cpu.abilist
adb shell getprop ro.board.platform
adb shell getprop ro.soc.model                      # puede estar vacío en Android < 12
adb shell cat /proc/meminfo | head -n 3             # MemTotal, MemFree, MemAvailable
adb shell cat /proc/cpuinfo                          # Features: asimddp (dotprod), i8mm
adb shell "cat /sys/devices/system/cpu/cpu*/cpufreq/cpuinfo_max_freq"
adb shell df -h /data
adb shell dumpsys battery
```

Se guardan como `ficha_<telefono>.txt` en el directorio de resultados, junto con la gama asignada con la regla de
la §2.2 y la RAM física usada para clasificar el teléfono.

**Bitácora (una fila por sesión):** se guarda como `bitacora.csv` en el directorio del teléfono, con estas columnas
(el análisis de `VR6` la lee junto con los CSV de la app):

| Columna | Contenido |
| :--- | :--- |
| `fecha_hora` | Inicio de la sesión (ISO 8601, hora local) |
| `telefono` | `device_id` del CSV de la app |
| `modelo`, `runtime`, `backend` | La celda (`runtime`: `llama.cpp` o `LiteRT-LM`; `backend`: `CPU` o `GPU`) |
| `tarea` | `T0`, `T1`, `T2` o `T3` |
| `ultimo_reinicio` | Hora del último reinicio del teléfono |
| `bateria_inicio_pct`, `bateria_fin_pct` | Batería al empezar y al terminar |
| `modo_avion` | `si` o `no` |
| `temperatura_ambiente_c`, `estado_termico_inicial` | Condiciones al empezar |
| `modo_puerta` | `PRODUCCION` o `FORZADA` |
| `carga` | `fria` (primera carga tras reiniciar) o `caliente` |
| `cierre` | `ninguno`, `OOM`, `fallo_nativo`, `cierre_sistema` o `ANR` (§2.6) |
| `interrupcion_externa` | Vacío, o la causa documentada (llamada, actualización, desconexión); la sesión se repite (§2.6) |
| `pesos_mb`, `cache_runtime_mb` | Tamaño de los pesos y de la caché del runtime (`EV-S8`), una vez por celda |
| `csv`, `repeticion` | Nombre del CSV exportado y la `repeticion` de la sesión dentro de él: juntos identifican la sesión (`run_id` del CSV es único por fila, no por sesión) |
| `incidencias` | Texto libre |

La RAM física (`MemTotal`) se toma de la ficha del teléfono.

## Anexo B — Categorías del banco y objetivo técnico

La correspondencia sigue la hoja `Categoría Prompts` del libro de análisis y aplica a `T1` y `T3`.

| Categoría | Longitud aproximada | Objetivo técnico (libro) | Métricas de este protocolo |
| :--- | :--- | :--- | :--- |
| Corta | 10–40 tokens | TTFT en el caso más frecuente | `EV-P3`, `EV-P5` |
| Media | 100–200 tokens | Comparación por pares estilo AlpacaEval | `EV-P5`; la comparación con la nube depende de `VE-D6` |
| Extensa | Tarea de ≈ 300–500 palabras; salida > 500 tokens | Rendimiento sostenido, temperatura y batería | `EV-P4`, `T3` (`EV-S3`, `EV-S4`) |
| Razonamiento | 50–120 tokens con el procedimiento completo | Verificar una solución dada, estilo GSM8K | `EV-P5` |
| Multiturno | 2 turnos | Corrección y nueva revisión, estilo MT-Bench | `EV-P5` por turno; `EV-S5` |

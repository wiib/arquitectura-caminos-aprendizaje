# Protocolo de Evaluación de Síntesis de Voz (`D-13`)

- **Versión:** 1.0 — **congelado** (2026-11-07; v0.13: 2026-11-07; v0.12: 2026-11-05;
  v0.11: 2026-11-05; v0.10: 2026-11-05; v0.9: 2026-11-05; v0.8: 2026-11-04; v0.7: 2026-11-04; v0.6: 2026-11-03; v0.5: 2026-10-30; v0.4: 2026-10-29; v0.3 y v0.2: 2026-10-28; v0.1: 2026-10-27).
- **Ámbito:** comparación de cuatro formas de entregar en audio el texto de los artefactos al estudiante:
  - en la nube, el modelo **Gemini 3.8 Flash TTS**;
  - en el teléfono, el **lector integrado** (el motor TTS del sistema Android, línea base) y dos modelos locales,
    **Kokoro-82M** y **Qwen3-TTS-12Hz-0.6B-CustomVoice**.

  `D1` y `D2` se ejecutan en el Realme 7, pero no cumplen la puerta de recursos `AU-G6` (`AR4b` y `AR4c`), así que
  su calidad no se evalúa y **la comparación de calidad queda entre `N` y `D0`** (§2.3).

  Los resultados se contrastan con RNF-03, RNF-04, RNF-05, RNF-06, RNF-07, RNF-15 y RF-25. Por ahora no entran
  otros modelos (`AU-D1`).
- **Fuera de alcance:** la selección del modelo de texto ([`MODEL_SELECTION_PROTOCOL.md`](MODEL_SELECTION_PROTOCOL.md)),
  los SLM de retroalimentación en el dispositivo ([`EDGE_VIABILITY_PROTOCOL.md`](EDGE_VIABILITY_PROTOCOL.md)), la
  imagen y el video de `D-13`, el reconocimiento de voz del estudiante y la evaluación pedagógica de `OE4`.
- **Estado:** **congelado como v1.0 el 2026-11-07**, con la aprobación del compañero y del tutor (registrada por el
  autor) y los prerrequisitos de la §9 cumplidos; desde entonces, todo cambio se registra como desviación (§12).
- **Documentos relacionados:**
  plan de evidencia (`D-13`, `D-08`, `E-17`),
  [requisitos no funcionales](../docs/01_requirements/02_non_functional_requirements.md),
  [interfaz de la app del estudiante](../docs/10_user_interfaces/01_student_mobile_app_ui.md) (pantalla E-04,
  «Leer en voz alta»),
  [modelo de revisión y material](../docs/03_data_model/04_review_and_material_model.md) (límite de 400 MB por
  bundle),
  [ADR-006](../docs/08_adrs/ADR-006-human-in-the-loop-review-and-manual-material.md),
  [ADR-010](../docs/08_adrs/ADR-010-model-catalog-and-provider-adapters.md),
  [ADR-011](../docs/08_adrs/ADR-011-rich-content-contract.md),
  [ADR-014](../docs/08_adrs/ADR-014-block-artifact-body.md) (texto para voz, `AU-D13`),
  [ADR-015](../docs/08_adrs/ADR-015-teacher-triggered-media.md) (audio de la nube a pedido del docente),
  [muestra regenerada](../data/results/regenerated_sample_2026-10-26/REPORT.md) (fuente del corpus).

No existe un estudio previo de audio. `D-13` registra la propuesta del compañero (TTS en la nube y un modelo
pequeño en el dispositivo frente al TTS integrado de Android como línea base) y exige un documento de hallazgos
con fuentes antes de elegir (`AR1`). Este protocolo fija cómo se obtendrá la evidencia; **no incorpora el audio
generado ni los modelos locales al producto**.

---

## 0. Alineación con la propuesta y el alcance

| Fuente | Qué establece | Cómo lo aplica este protocolo |
| :--- | :--- | :--- |
| `01_PROPUESTA.md` | No menciona audio. Restringe el modelo local a llama.cpp para reformular plantillas. | El audio generado (en la nube o con un modelo local) es alcance nuevo. Los resultados alimentan `D-13`; entrar al producto exige un RF nuevo, un ADR y un plan, con la confirmación del compañero y del tutor. Kokoro y Qwen3-TTS no son SLM de retroalimentación, así que no compiten con el módulo de llama.cpp, pero sí con sus recursos (RAM y almacenamiento). |
| Pantalla E-04 de la app del estudiante | «Leer en voz alta: botón opcional con TTS del sistema (offline si el paquete de voz está instalado)». | La condición `D0` evalúa una función **ya especificada**. Es la línea base y no amplía el alcance. |
| RF-25 y RNF-16 (jerarquía Edge → Back → Nube) | No se invoca un nivel superior si uno inferior elegible produjo un resultado válido. | La regla de decisión (§5) prefiere el lector integrado, después un modelo local y, al final, la nube; solo sube de nivel si el inferior no cumple sus puertas o si el superior muestra un margen de calidad fijado antes de recolectar. |
| RNF-06 (offline-first) | Experiencia 100 % funcional sin conexión. | El audio de la nube solo sirve si viaja empaquetado en el bundle. Las condiciones del teléfono se miden en modo avión. |
| RNF-03 y RNF-04 (RAM y almacenamiento) | Están escritos para el SLM en llama.cpp: RAM pico ≤ 1,2 GB y pesos ≤ 1,2 GB; bundles y base de datos ≤ 400 MB. | Para los modelos locales se aplican **por analogía**, sin emitir un veredicto de esos RNF, y se reporta la suma con el SLM que elija el protocolo de viabilidad (`AU-P10`). El audio de la nube se mide contra los 400 MB (`AU-P6`). |
| RF-18 y RF-19 (puerta de hardware) | El módulo local se activa solo si el teléfono cumple umbrales mínimos. | Si un modelo local de voz avanza, su umbral se deriva igual que en el protocolo de viabilidad y extender RF-18/RF-19 se decide en el ADR. |
| RNF-15 y RF-22 (revisión humana) | Ningún material generado por IA llega al estudiante sin aprobación. | El audio de la nube es material generado por IA y debe revisarse, así que se mide la carga de escucha del docente (`AU-S5`). Las condiciones del teléfono leen en el momento un texto ya aprobado. Si esa lectura cuenta como material nuevo lo decide el ADR, no este protocolo (§11). |
| RNF-05 (costo operativo) | Costo sostenible. | El costo de la nube se mide por camino (`AU-P5`). |

---

## 1. Preguntas

| ID | Pregunta | Tipo |
| :--- | :--- | :--- |
| `AU-Q1` | ¿En qué teléfonos hay una voz del sistema en español que funcione sin conexión, y con qué motor y variante de idioma? | Descriptiva por teléfono |
| `AU-Q2` | ¿Con qué fidelidad reproduce cada condición el texto aprobado (omisiones, inserciones o sustituciones)? | Comparativa pareada por ítem |
| `AU-Q3` | ¿Con qué frecuencia lee cada condición correctamente la notación STEM (fracciones, potencias, desigualdades, decimales, unidades y fórmulas químicas)? | Comparativa pareada por ítem |
| `AU-Q4` | ¿Qué calidad percibida y qué facilidad de comprensión asignan los oyentes a cada condición? | Comparativa pareada por ítem |
| `AU-Q5` | ¿Cuánto cuesta, cuánto ocupa y cuánto tarda el audio de la nube por camino, y cómo se compara con RNF-04 y RNF-05? | Descriptiva, contrastada con RNF |
| `AU-Q6` | ¿Cuánto tarda cada condición del teléfono en empezar a hablar y se mantiene estable (RNF-07)? | Descriptiva por teléfono |
| `AU-Q7` | ¿Se pueden ejecutar Kokoro-82M y Qwen3-TTS en los teléfonos, con qué RAM, almacenamiento, tiempo de carga y factor de tiempo real? | Descriptiva por teléfono, contrastada con RNF-03 y RNF-04 por analogía |

No se formulan hipótesis direccionales. Un resultado negativo, como que el lector integrado baste en todos los
teléfonos o que ningún modelo local pueda ejecutarse en ellos, es un hallazgo válido (§11).

---

## 2. Diseño

### 2.1 Unidad de análisis

- **Unidad de medición:** el **ítem** del corpus (§2.4) sintetizado por una condición, en un teléfono o una
  repetición.
- **Unidad pareada:** el ítem, comparado entre condiciones.
- **Conglomerado para la inferencia:** el **objetivo** del conjunto dorado. Los ítems de un mismo objetivo no
  son independientes.
- **Teléfono:** como en el protocolo de viabilidad, hay uno por gama, así que las conclusiones de las
  condiciones del teléfono se redactan **por teléfono**, no por gama (§4).
- **Calidad de los modelos locales:** con los mismos pesos, el mismo runtime y la misma entrada, se espera el
  mismo audio en todos los teléfonos. Por eso la calidad de `D1` y `D2` (`AU-P2`–`AU-P4`) se mide en un solo
  teléfono (`AU-D12`), y el rendimiento (`AU-P7`–`AU-P11`) en todos. El humo comprueba ese supuesto comparando el
  audio de un mismo ítem en dos teléfonos (`AR6`); si no se cumple, la calidad se mide por teléfono.

### 2.2 Condiciones

| Condición | Qué se mide | Momento de la síntesis | Salida |
| :--- | :--- | :--- | :--- |
| **N — Nube** | Gemini 3.8 Flash TTS (`gemini-3.8-flash-tts`) por la API de Gemini, petición unaria (sin streaming). | Antes de empaquetar; en el producto, solo cuando el docente pulsa «Generar audio» (ADR-015, decisión 10). El audio viaja en el bundle y se reproduce sin conexión. | WAV con cabecera RIFF, 24 kHz, mono, PCM de 16 bits [R1] (`AU-D8`). |
| **D0 — Lector integrado** (línea base) | Motor TTS del sistema Android, con la voz en español elegida según `AU-D3`. | En el teléfono, cuando el estudiante pulsa «Leer en voz alta». No ocupa espacio en el bundle. | `speak()` para la latencia; `synthesizeToFile()` para obtener el archivo que se evalúa [R4]. |
| **D1 — Kokoro-82M** | Modelo local de 82 millones de parámetros, licencia Apache 2.0 [R12], con la voz en español `ef_dora` [R13]. | En el teléfono, a partir del texto aprobado. Los pesos se descargan una vez. | 24 kHz [R12]. |
| **D2 — Qwen3-TTS-12Hz-0.6B-CustomVoice** | Modelo local, licencia Apache 2.0, con una voz femenina precompuesta (`AU-D11`) [R14, R15]. | Igual que `D1`. | Formato registrado en el humo; la página del modelo no indica la frecuencia de muestreo [R15]. |

- **Mismo texto de entrada, con la notación verbalizada:** las cuatro condiciones reciben el texto que ve el
  estudiante con los signos escritos como palabras (`4x - 3 = 9` → «4x menos 3 igual a 9»), por decisión del autor
  (`AU-D4`). La verbalización es determinista: la hace
  [`src/shared/verbalization.py`](../prototypes/reference_implementation/src/shared/verbalization.py) con las
  reglas del Anexo D (CLI: `scripts/verbalize_notation.py`), cuya versión se congela con el corpus (`AR2`). El
  estudiante sigue viendo el texto original.
- **Qué mide entonces `AU-P3`:** si cada condición lee bien la notación ya escrita como palabras. Un error de la
  verbalización se separa de uno de la síntesis (`AU-S9`), y se comprueba en texto, sin audio, antes de congelar
  (§6.1).

**Persona de la voz (`AU-D2`).** El autor fijó la persona: una profesora de matemáticas de unos 30 años, con
acento latinoamericano neutro, voz cálida y clara, que explica con paciencia y un entusiasmo moderado. Cada
condición la reproduce hasta donde lo permite:

| Condición | Cómo se aplica la persona | Limitación |
| :--- | :--- | :--- |
| N | Voz creada con *Voice Design* a partir de una descripción [R1], más el estilo de entrega en `speech_metadata.style`. | Ninguna conocida antes del humo. |
| D0 | Voz femenina del sistema: `es-EC` si existe y, si no, `es-ES` (`AU-D3`, v0.8). Sin control de estilo. | Depende de las voces instaladas en cada teléfono. Una voz `es-ES` no reproduce el acento latinoamericano de la persona. |
| D1 | `ef_dora`, la única voz femenina en español de Kokoro [R13]. Sin control de estilo. | Su acento no está documentado; el respaldo de pronunciación es `es` de espeak-ng [R13]. |
| D2 | La voz femenina precompuesta elegida con la frase de prueba (`AU-D11`) y, si la variante 0.6B lo acepta, la instrucción de estilo. | Ninguna de las 9 voces es nativa del español [R14]. |

La persona solo se reproduce por completo en `N`. La diferencia es parte de lo que se compara y se declara como
amenaza a la validez: una mejor puntuación de `N` puede deberse a la voz elegida y no solo al modelo.

**Condición N, parámetros.**

- Google recomienda no poner edad, género, nombres ni cambios de acento permanentes en `speech_metadata.style`,
  sino elegir una voz regional o crearla con *Voice Design* [R1]. Por eso la persona se divide en dos textos,
  aprobados por el autor el 2026-10-28 (`AU-D2`):
  - **Descripción de la voz (*Voice Design*):** «Profesora de matemáticas de unos 30 años, con acento
    latinoamericano neutro y voz cálida y clara.»
  - **Estilo de entrega (`style`):** «Explica con paciencia y con un entusiasmo moderado.»
- *Voice Design* devuelve un identificador `voice_...` persistente y un audio de muestra [R1]. Se registran el
  identificador, el SHA-256 de la muestra y ambos textos. Una voz guardada se borra tras un año sin uso, con un
  límite de 200 voces por proyecto [R1], así que la muestra se conserva como respaldo de reproducibilidad.
- **Voz de la evaluación (`AR6`, elegida por el autor el 2026-11-05):** `V2b`, creada con la descripción aprobada y
  `language_code` = `es-419` en el nivel de `voice` (la API rechaza el campo dentro de `prompted`, aunque su
  referencia lo lista ahí). `V1`, con la descripción sola, queda como alternativa probada. Las dos vencen el
  2027-11-05. Datos en `audio_smoke_2026-11-05/`.
- Gemini 3.8 TTS trata el campo `text` como transcripción literal [R1]. Sin parámetros de muestreo. Se registran
  la versión del modelo servido y los tokens de uso.
- **Riesgo de las etiquetas:** Gemini interpreta las etiquetas entre ángulos (por ejemplo, `<short pause>` o
  `<laugh>`) como eventos vocales [R1]. Los 12 caminos del corpus contienen 59 signos `<` y 47 signos `>`
  (desigualdades). Con la verbalización de `AU-D4`, esos signos llegan como «menor que» y «mayor que», así que el
  riesgo desaparece para el texto del corpus. El humo (`AR6`) comprueba que el texto enviado no contiene `<` ni
  `>`.

**Condición D0, parámetros.** Velocidad y tono por defecto (`setSpeechRate(1.0)`, `setPitch(1.0)`); motor, voz,
variante de idioma y versión del paquete registrados. El texto de cada llamada no supera
`getMaxSpeechInputLength()`, que en AOSP devuelve 4 000 caracteres [R4]. El artefacto más largo del corpus tiene
2 527 caracteres, así que no hace falta dividirlo.

**Condición D1, parámetros.** Código de idioma `e` y voz `ef_dora` [R13], velocidad por defecto.

- La documentación de voces advierte que el soporte de los idiomas distintos del inglés «may be absent or thin
  due to weak G2P and/or lack of training data» [R13]. `AU-P3` y `AU-P4` lo miden.
- **Runtime en Android (`AU-D10`, ruta A):** sherpa-onnx publica Kokoro en ONNX (`model.onnx` de 310 MB en
  `kokoro-multi-lang-v1_0`), y su documentación solo menciona inglés y chino [R16]. Desde un cambio de junio de
  2025, la opción `lang` de Kokoro selecciona otros idiomas, con un ejemplo en español (`--kokoro-lang=es`) que
  convierte el texto a fonemas con el espeak-ng incluido [R18]. La versión 2.0.0 quitó espeak-ng de sherpa-onnx
  (piper-phonemize es GPL); desde entonces los fonemas se calculan por fuera y se pasan en `phoneme_codepoints`
  [R19, R20, R21]. Por eso se fija **la última versión 1.13.x**, que aún incluye espeak-ng, en precisión completa,
  y se registra la versión exacta. espeak-ng va dentro del prototipo; su licencia se anota para el ADR y no limita
  la evaluación.
- Sin muestreo aleatorio previsto. El humo confirma que el mismo ítem produce el mismo audio (`AR6`).
- **División del texto:** con espeak-ng, Kokoro no divide los párrafos y corta cada fragmento en 510 fonemas. El
  texto verbalizado es más largo, así que se divide por oraciones y por líneas antes de sintetizar; el patrón se
  fija en `AU-D10`.
- **Antecedentes exploratorios (2026-10-28, en PC):**
  - Sin verbalizar (`kokoro_smoke_2026-10-28/`): la conversión
    a fonemas por defecto (`es`) da pronunciación peninsular, con /θ/, y omite signos de la notación; la variante
    `es-419` da seseo.
  - Con la notación verbalizada
    (`kokoro_smoke_verbalized_2026-10-28/`): 12 de
    12 ejemplos de notación con la lectura esperada según los fonemas; sin dividir por oraciones, un fragmento de
    `L1` llegó al límite de 510 fonemas.

  Entre `es` y `es-419` decide la frase de prueba (`AU-D11`), con la secuencia anómala de «calle» como punto de
  control, siempre que `lang` acepte `es-419` en Android; si no lo acepta, se usa `es` y su pronunciación
  peninsular se declara como limitación frente a la persona de `AU-D2`. `AR4b` lo comprueba.
- **Resultado de `AR4b` en el Realme 7 (2026-11-05):** sherpa-onnx 1.13.8 acepta `es-419` y el autor eligió esa
  variante. En la sesión corta del factor (6 ítems, fuera de la muestra), Kokoro no cumple `AU-G6`: mediana del
  factor de tiempo real 1,609 en `L1` y `L2` y RAM pico 1 466 MB (pesos 354,5 MB, sin cierres). **Por decisión del
  autor, `D1` no entra en la muestra ni en la prueba de escucha**; además, al escuchar la frase de prueba le pareció
  que no suena bien (impresión, no medición). Datos en
  `audio_d1_prueba_2026-11-05/` (rama
  `feature/audio-kokoro-android`). Si `D1` se mide en los demás teléfonos queda abierto.

**Frase de prueba (`AU-D11`, aprobada por el autor el 2026-10-29).** Fuera del corpus, para elegir la voz de
`D2` y la variante de `D1` antes de la muestra:

> Ayer llegó el niño por la calle; ya lleva un año estudiando y resuelve la ecuación 4x menos 3 igual a 9.

Se escucha en ll e y (yeísmo), ñ, la vibrante múltiple de la r inicial de «resuelve» y la «y» como conjunción.
Cada muestra se guarda con su SHA-256 y la elección, con su motivo, en el directorio de resultados del humo.

**Condición D2, parámetros.** Una voz femenina precompuesta (`AU-D11`), idioma español, semilla fija y dos
repeticiones por ítem, porque la generación puede ser estocástica.

- Las voces femeninas son Vivian y Serena (chino), Ono_Anna (japonés) y Sohee (coreano); las masculinas, Uncle_Fu,
  Dylan y Eric (chino) y Ryan y Aiden (inglés) [R14, R15]. Ninguna es nativa del español, pero cualquier voz puede
  hablar cualquiera de los 10 idiomas, entre ellos el español [R14]. Se usa una femenina, por la persona de
  `AU-D2`. Dos vías que darían un acento latinoamericano quedan fuera de esta versión: VoiceDesign, que solo existe
  en 1,7B, y la clonación de voz de la variante Base [R14], que exigiría grabar a una persona con su
  consentimiento.
- **Elección de la voz (`AU-D11`):** las cuatro femeninas leen la frase de prueba y el autor elige escuchando la
  ll, la y, la ñ y la r inicial. La voz elegida se fija para todo el corpus.
- **Control de estilo:** la página del modelo atribuye control por instrucciones a la variante CustomVoice
  [R15], pero la tabla del repositorio no lo indica para la de 0.6B [R14]. El humo lo comprueba; si no lo acepta,
  `D2` se corre sin instrucción y se registra.
- **Tamaño:** la página indica 0,9 B parámetros en BF16 [R15], es decir, ≈ 1,8 GB sin cuantizar (0,9 × 10⁹ × 2
  bytes), por encima de los 1,2 GB de RNF-04. En el teléfono hace falta una versión cuantizada.
- **Runtime en Android (`AU-D10`):** los ejemplos oficiales usan una GPU CUDA y FlashAttention 2 [R14, R15]. El
  candidato para el teléfono es qwentts.cpp, una adaptación comunitaria a GGML (MIT) que cuantiza la parte
  autorregresiva en Q8_0 o Q4_K_M y deja el códec en F32. No documenta Android: solo trae un script de
  compilación para Termux [R17]. Integrarlo es parte de `AR4c` y puede terminar en un resultado negativo.
- **Resultado de `AR4c` en el Realme 7 (2026-11-05):** qwentts.cpp (`5916bf7`) compilado con el NDK se ejecuta por
  `adb` con el *talker* y el tokenizador en Q4_K_M (820 MiB) y reconoce `Spanish`. Con la frase de prueba y la voz
  `vivian`, no cumple `AU-G6`: factor de tiempo real 4,434 y 4,517 en dos corridas iguales, y RAM pico (Max RSS)
  de 2 672 y 3 210 MiB. Solo la parte autorregresiva ya va ≈ 1,8 veces más lenta que el tiempo real. **Por decisión
  del autor, `D2` no entra en la muestra ni en la prueba de escucha.** Prueba de un solo texto, por `adb` y con el
  cable conectado. Datos en `audio_d2_prueba_2026-11-05/` (rama `feature/audio-qwen-android`).

**Equidad declarada.** Las condiciones no son simétricas. `N` sintetiza una vez en la nube y el estudiante
reproduce un archivo; `D0`, `D1` y `D2` sintetizan cada vez en el teléfono. Por eso la latencia se compara con su
propio uso (§3) y no con la de `N`.

### 2.3 Teléfonos

Los mismos del [protocolo de viabilidad §2.2](EDGE_VIABILITY_PROTOCOL.md), con la misma regla de clasificación
por `MemTotal`: el teléfono de 3 GB del compañero, el HONOR X7b (gama alta por RAM física) y el Galaxy Note 20
Ultra, más el teléfono de gama media si se consigue (`VE-D1`). El Galaxy J4+ queda fuera por la misma razón que
allí: Android de 32 bits, fuera del objetivo `arm64-v8a` de la vista de despliegue.

**Realme 7 (`AU-D12`).** Se agrega el Realme 7 (RMX2151, `MemTotal` 7 835 196 kB, Android 12), que el protocolo
de viabilidad usa como equipo de ablaciones y referencia adicional de gama alta. Con la regla de clasificación
queda en **gama alta**. Es el primer teléfono de esta evaluación y el que mide la calidad de `D1` y `D2`. Los
demás teléfonos se suman después, con la misma ficha y el mismo procedimiento; hasta entonces, las conclusiones
se escriben solo para el Realme 7.

- **D0:** el motor TTS depende del fabricante y de lo que el usuario instaló, así que cada teléfono aporta su
  propio resultado de calidad.
- **D1 y D2:** el rendimiento se mide en todos los teléfonos; la calidad, en el teléfono de `AU-D12`. Ninguno
  cumplió `AU-G6` en el Realme 7, así que la calidad de los dos no se evalúa (§2.2, resultados de `AR4b` y
  `AR4c`). La comparación de calidad queda entre `N` y `D0`. Queda abierta la posibilidad de medir `D1` y `D2` en los
  demás teléfonos (autor, 2026-11-07). Se espera que la RAM pico siga por encima de 1,2 GB, porque depende sobre todo
  del modelo y del runtime (1 466 MB en Kokoro y ≥ 2 672 MiB en Qwen); es una inferencia, no una medición. Si en un
  teléfono alguno cumple `AU-G6`, su calidad se evalúa allí, con una versión nueva del protocolo.

Antes de la primera sesión se levanta la ficha TTS (Anexo A).

### 2.4 Corpus

El corpus sale de los **12 caminos esqueleto-primero** de la
[muestra regenerada](../data/results/regenerated_sample_2026-10-26/REPORT.md) (6 de Matemática y 6 de
Ciencias Naturales; `deepseek-flash`, commit `398deee`), que conservan el texto completo. Las cifras de esta
sección se obtuvieron sobre esos archivos el 2026-10-27:

| Categoría | Ítems | Regla de selección (determinista) | Longitud en la muestra |
| :--- | :--- | :--- | :--- |
| `L1` Explicación | 12 | Primer `THEORETICAL_EXPLANATION` de cada camino, en el orden de los nodos | Mediana 286 palabras (74–444) |
| `L2` Ejemplo resuelto | 12 | Primer `WORKED_EXAMPLE` de cada camino | Mediana 299 palabras (185–513) |
| `C` Pista | 12 | Primera pista (`hints[0]`) del primer `PRACTICE_EXERCISE` de cada camino | Mediana de todas las pistas: 17 palabras |
| `N` Notación | 24 | Construidos por el equipo (Anexo C): 12 tipos × 2 ítems, repartidos entre Matemática y Ciencias Naturales según el tipo | Una frase por ítem |

- **Total:** 60 ítems. Los 36 ítems `L1`, `L2` y `C` se copian sin editar a un directorio nuevo, con su ruta de
  origen y su SHA-256; la evidencia original no se modifica.
- **Por qué hace falta `N`:** en los textos de la muestra aparecen 147 fracciones con barra (`2/3`), 84
  superíndices (`²`, `³`), 89 decimales con coma, 64 fórmulas químicas o subíndices (`CO2`, `H2O`), 45 signos `≤`
  o `≥`, 106 signos `<` o `>`, 23 productos con punto medio (`2 · 4`) y 9 códigos curriculares (`M.4.1.10`). Los
  ítems `N` aíslan cada caso para puntuarlo sin ambigüedad.
- **Lectura esperada:** para cada ítem, el equipo escribe antes de recolectar la transcripción verbal esperada
  (por ejemplo, `2/3` → «dos tercios»; `x ≤ 5` → «x menor o igual que cinco»). Se congela con SHA-256 (`AR2`).
- **Texto verbalizado:** cada ítem guarda también el texto que reciben las condiciones (`AU-D4`), con su SHA-256
  y la versión de las reglas del Anexo D.
- **Limitación:** el texto lo generó un solo modelo (`deepseek-flash`). La notación de otros modelos puede diferir.

### 2.5 Factores y repeticiones

| Factor | Niveles |
| :--- | :--- |
| Condición | `N`, `D0`, `D1` y `D2` |
| Teléfono | Los de la §2.3 (no aplica a `N`) |
| Ítem | Los 60 del corpus |
| Repetición | `N` y `D2`: 2 por ítem, para estimar la variación entre síntesis. `D0` y `D1`: 1 archivo por ítem para la evaluación. En las tres condiciones del teléfono, además, 3 síntesis por ítem `C`, `L1` y `L2` para la latencia. Mientras `D1` y `D2` sigan fuera (§2.3), solo aplican las filas de `N` y `D0`. |
| Orden | Aleatorizado con semilla fija, dentro de cada condición y teléfono. |

### 2.6 Condiciones de medición

**Condiciones del teléfono** (bitácora del Anexo A):

1. Modo avión activo durante toda la sesión. En `D0`, una voz que requiere red
   (`Voice.isNetworkConnectionRequired()` verdadero [R5]) no se usa.
2. En `D0`: batería ≥ 50 %, cargador desconectado, pantalla encendida, volumen y brillo fijos. En `D1` y `D2`
   rigen además las condiciones de la §2.5 del protocolo de viabilidad (reinicio antes de cada celda, batería
   ≥ 95 %, estado térmico inicial y pesos verificados por SHA-256), porque cargan pesos y compiten por RAM.
3. Antes de la primera síntesis, una síntesis de calentamiento fuera de la muestra. La primera llamada en frío y
   la carga en frío de los pesos se registran aparte (`AU-S3`).
4. **Latencia de inicio:**
   - `D0`: tiempo entre la llamada a `speak()` y `onStart()`, que Android documenta como «soon before audio is
     played back» [R6]. `onBeginSynthesis()` informa la frecuencia de muestreo, el formato y los canales [R6].
   - `D1` y `D2`: tiempo entre la petición y la primera muestra de audio disponible. Si el runtime no entrega
     audio parcial, se mide hasta el audio completo de la primera oración, y se registra cuál de las dos se usó.

**Condición N:**

1. Script de evaluación separado del servicio, con tope de gasto y modo de simulación por defecto (`AR3`).
2. Solo se reintenta por errores de transporte (HTTP 5xx, tiempo agotado, límite de tasa), con un máximo de dos
   reintentos por ítem. Los intentos fallidos se conservan.
3. Se registran el tiempo de reloj de cada petición y la duración del audio devuelto.
4. Las corridas se hacen en el nivel pago de la API de Gemini, no en el gratuito, porque Google usa el uso
   gratuito para mejorar sus productos (`AR1`, recomendación 3).

### 2.7 Fallos y exclusiones

- **N:** un ítem que sigue fallando tras los reintentos cuenta como fallo de síntesis, no se excluye.
- **D0:** un cierre de la app, un ANR o un `onError()` cuentan como fallo. Si el teléfono no tiene una voz en
  español sin red, se registra como resultado de `AU-P1`, y el teléfono no aporta ítems al análisis pareado de
  `D0` salvo en la condición secundaria de `AU-D3`.
- **D1 y D2:** un cierre por OOM, un fallo nativo, un cierre por el sistema o un ANR cuentan como fallo, igual que
  en el protocolo de viabilidad (§2.6 de ese documento). Si un modelo no se puede integrar en Android con los
  runtimes disponibles (`AR4b`, `AR4c`), se reporta como **no ejecutable**, con el motivo, y no como exclusión.
- No se eliminan valores atípicos; se reporta un análisis de sensibilidad sin la categoría `N`.

---

## 3. Métricas

### 3.1 Primarias

| ID | Métrica | Definición operativa | Condición | Unidad |
| :--- | :--- | :--- | :--- | :--- |
| `AU-P1` | Disponibilidad sin conexión | El teléfono tiene una voz en español con `isNetworkConnectionRequired()` falso, `isLanguageAvailable()` ≥ `LANG_AVAILABLE` [R4, R5], y sintetiza en modo avión. Se registran el motor, la voz y la variante de idioma. | D0 | Sí/No por teléfono |
| `AU-P2` | Fidelidad al texto | Proporción de ítems `L1`, `L2` y `C` sin errores que cambien el contenido (omisión, inserción o sustitución de una palabra o cifra con significado), confirmada por una persona (§6.2). | Todas | Proporción |
| `AU-P3` | Lectura de la notación | Proporción de ítems `N` leídos según la lectura esperada, puntuada por dos personas por separado (§6.3). | Todas | Proporción |
| `AU-P4` | Calidad percibida | Mediana por ítem de la escala ACR de 5 puntos (§6.4) [R7]. | Todas | Puntuación 1–5 |
| `AU-P5` | Costo por camino | Tokens de entrada de texto y de salida de audio × tarifa vigente de `AU-D9`, sin descuento por lotes. | N | USD |
| `AU-P6` | Almacenamiento por camino | Bytes del audio de todos los artefactos con texto de un camino, en el formato que entrega la API. | N | MB |
| `AU-P7` | Latencia de inicio | Mediana y p95 del tiempo de la §2.6, punto 4, en los ítems `C`, `L1` y `L2`. | D0, D1, D2 | ms |
| `AU-P8` | Estabilidad | Síntesis completadas sin cierre, ANR ni error / síntesis iniciadas, con el conteo de cada tipo. | D0, D1, D2 | Proporción y conteo |
| `AU-P9` | RAM pico | PSS máximo del proceso durante la carga y la síntesis, muestreado como en el protocolo de viabilidad (`EV-P2`). Se reporta también como porcentaje de `MemTotal`. | D1, D2 | MB y % |
| `AU-P10` | Pesos | Tamaño en disco de los pesos y archivos auxiliares (voces, léxico, códec), y su suma con los pesos del SLM elegido en el protocolo de viabilidad. | D1, D2 | MB |
| `AU-P11` | Factor de tiempo real | Tiempo de síntesis / duración del audio, mediana por teléfono en los ítems `L1` y `L2`. Un valor > 1 significa que el modelo sintetiza más lento de lo que se reproduce. | D1, D2 | Cociente |

`AU-P5` y `AU-P6` se miden sobre los ítems del corpus y se extrapolan al camino completo con las palabras
medidas por camino (mediana de 2 622, rango 1 501–3 640 en la muestra) y la tasa de habla observada en el humo
(`AR6`). La extrapolación se reporta como estimación.

### 3.2 Secundarias (exploratorias)

- `AU-S1`: tasa de error de palabras (WER) y de caracteres (CER) de un ASR frente a la lectura esperada. **No se
  reporta en esta versión**, porque no se usa ASR (`AU-D6`); el identificador se reserva.
- `AU-S2`: facilidad de comprensión para un estudiante de 12–15 años, en la escala 1–5 del Anexo B.
- `AU-S3`: primera síntesis en frío; tiempo de carga de los pesos en frío y en caliente (`D1`, `D2`); factor de
  tiempo real de `synthesizeToFile()` en `D0`.
- `AU-S4`: latencia de `N` por petición y su factor de tiempo real. Ocurre al materializar, no ante el
  estudiante, así que se compara con el tiempo de materialización y no con RNF-01.
- `AU-S5`: carga de revisión docente: minutos de audio por camino que el docente tendría que escuchar para
  aprobar el material de `N`.
- `AU-S6`: tasa de habla (palabras por minuto) por condición.
- `AU-S7`: variación entre las dos repeticiones de `N` y de `D2` en `AU-P2`, `AU-P3` y duración.
- `AU-S8`: predicción automática de MOS con UTMOS [R9], como comparación con la escala humana. No decide: UTMOS
  se entrenó con datos de los Blizzard y Voice Conversion Challenges, y su validez en español no está verificada.
- `AU-S9`: tipo de error de notación (Anexo C), separado en error de la verbalización (el texto verbalizado no
  lleva a la lectura esperada) y error de la síntesis (el texto es correcto y la condición lo lee mal), y lectura
  de los códigos curriculares que aparecen en los ítems `L1` y `L2`.
- `AU-S10`: batería y estado térmico durante las síntesis de `D1` y `D2`, como en `EV-S3` y `EV-S4`.

### 3.3 Umbrales

Ningún requisito de la tesis fija umbrales para la síntesis de voz. Los de la v0.1 los aprobó el autor el
2026-10-28, y los de los modelos locales, agregados en la v0.2, el 2026-10-29; el compañero y el tutor los
confirmaron, junto con el margen de la §5 (registrado el 2026-11-05; `AU-D5`). Donde se toma prestado
un RNF, se indica la analogía y no se emite un veredicto de ese RNF.

| Métrica | Umbral | Estado | Base |
| :--- | :--- | :--- | :--- |
| Disponibilidad (`AU-P1`) | Sí | Aprobado | RNF-06: el lector debe funcionar sin conexión. |
| Fidelidad (`AU-P2`) | ≥ 0,95 de los ítems | Aprobado | Igual al umbral de corrección de `SM-G2`. |
| Notación (`AU-P3`) | ≥ 0,90 de los ítems | Aprobado | Criterio del equipo. |
| Calidad percibida (`AU-P4`) | Mediana ≥ 3,0 | Aprobado | El punto medio de la escala ACR. |
| Latencia de inicio (`AU-P7`) | Mediana ≤ 1,5 s | Aprobado | Analogía con RNF-01 (fluidez del estudiante); no es un veredicto de RNF-01. |
| Estabilidad (`AU-P8`) | 0 cierres | Aprobado | RNF-07. |
| Almacenamiento (`AU-P6`) | El bundle con audio ≤ 400 MB | Aprobado | RNF-04 y la validación de aprobación del bundle. |
| Costo (`AU-P5`) | Sin umbral; se reporta | Aprobado | RNF-05 no fija un monto. |
| RAM pico (`AU-P9`) | ≤ 1,2 GB | Aprobado | Analogía con RNF-03. |
| Pesos (`AU-P10`) | ≤ 1,2 GB por sí solo; la suma con el SLM se reporta | Aprobado | Analogía con RNF-04. |
| Factor de tiempo real (`AU-P11`) | Mediana ≤ 1,0 | Aprobado | Por encima de 1, la lectura se detiene esperando audio si se reproduce mientras se sintetiza; para no cortarse, tendría que adelantar ≈ (factor − 1) × duración del audio antes de empezar (con 1,2 y una explicación de 110 s, ≈ 22 s), lo que ya no cumple el umbral de `AU-P7`. |

---

## 4. Análisis

1. **Descriptivo por ítem, teléfono y repetición:** todas las métricas, sin inferencia.
2. **Por condición y teléfono:** proporciones de `AU-P2`, `AU-P3` y `AU-P8`; mediana y p95 de `AU-P7`; mediana de
   `AU-P4`, `AU-P9` y `AU-P11`.
3. **Comparación pareada contra la línea base:** `N − D0`, `D1 − D0` y `D2 − D0` dentro de cada teléfono, por
   ítem, en `AU-P2`, `AU-P3` y `AU-P4`, con IC 95 % por **bootstrap por conglomerados de objetivos** (10 000
   remuestreos, semilla fija), como en los otros protocolos. En `N` y `D2` se usa la repetición 1; la 2 solo
   alimenta `AU-S7`. Mientras solo se comparen `N` y `D0` (§2.3), la única comparación es `N − D0`. Como prueba
   secundaria, Friedman con las condiciones de un mismo teléfono; **no aplica mientras solo se comparen `N` y
   `D0`**, porque con dos condiciones se reduce a la prueba del signo y no aporta nada sobre la comparación pareada.
4. **Entre teléfonos:** sin inferencia, por la misma razón que en el protocolo de viabilidad (§4, punto 5, de
   ese documento).
5. **Acuerdo entre evaluadores:** kappa de Cohen en `AU-P2` (sobre los ítems de la segunda escucha, §6.2) y
   `AU-P3`; ICC(2,1) de acuerdo absoluto
   con IC 95 % en `AU-P4`, reportando el software. Los desacuerdos de `AU-P2` y `AU-P3` se resuelven por consenso y
   se cuentan.
6. **Regla de redacción:** «en el <modelo del teléfono>», nunca «en gama baja». Si un IC cruza cero, el texto dice
   «no se observó una diferencia concluyente». Los resultados nulos y negativos se reportan con la misma
   prominencia.

---

## 5. Regla de decisión

### 5.1 Puertas por condición

| ID | Puerta | Criterio | Condición |
| :--- | :--- | :--- | :--- |
| `AU-G1` | Disponibilidad | `AU-P1` = Sí. | D0 |
| `AU-G2` | Fidelidad | `AU-P2` ≥ 0,95. | Todas |
| `AU-G3` | Notación | `AU-P3` ≥ 0,90. | Todas |
| `AU-G4` | Fluidez y estabilidad | `AU-P7` mediana ≤ 1,5 s y `AU-P8` sin cierres. | D0, D1, D2 |
| `AU-G5` | Almacenamiento | El audio estimado del camino de mayor tamaño de la muestra, sumado al bundle sin audio, ≤ 400 MB. | N |
| `AU-G6` | Recursos | `AU-P9` ≤ 1,2 GB, `AU-P10` ≤ 1,2 GB y `AU-P11` mediana ≤ 1,0, en ese teléfono. | D1, D2 |

Todas las puertas usan umbrales aprobados por el autor (§3.3).

### 5.2 Decisión por teléfono

La decisión sigue la jerarquía de RF-25: primero el nivel más cercano y con menos recursos.

1. **Lector integrado.** Si `D0` pasa `AU-G1`–`AU-G4` en un teléfono, es el mecanismo de lectura en voz alta en
   ese teléfono, tal como ya lo especifica la pantalla E-04.
2. **Modelo local.** `D1` o `D2` se considera en un teléfono solo si pasa `AU-G2`, `AU-G3`, `AU-G4` y `AU-G6` y
   además se cumple una de estas:
   - `D0` no pasa alguna puerta en ese teléfono; o
   - el modelo local supera a `D0` en `AU-P4` por al menos **0,5 puntos**, con el límite inferior del IC 95 % de
     la diferencia por encima de 0.

   Si ambos califican, se elige el de mayor `AU-P4`. Si el IC 95 % de su diferencia cruza cero, se desempata por
   menor `AU-P10` y luego por menor `AU-P9`. En el Realme 7 ningún modelo local cumple `AU-G6` (`AR4b` y `AR4c`),
   así que la decisión en ese teléfono es entre `D0` y `N`.
3. **Nube.** `N` se considera solo si pasa `AU-G2`, `AU-G3` y `AU-G5` y además se cumple una de estas:
   - ninguna condición del teléfono califica en ese teléfono; o
   - `N` supera por el mismo margen (0,5 puntos, IC 95 % sobre 0) a la condición del teléfono que calificó.
4. **Si ninguna califica**, la lectura en voz alta queda fuera en ese teléfono. El texto sigue disponible, así que
   RNF-06 no se ve afectado: el audio es un complemento, no la única vía de acceso al contenido.
5. **Resultado.** Que una condición distinta de `D0` califique **no** la incorpora al producto: lleva la decisión
   al ADR de `D-13`, junto con el costo (`AU-P5`), el almacenamiento (`AU-P6`, `AU-P10`), la carga de revisión
   (`AU-S5`) y, para un modelo local, el umbral de hardware derivado como en la §5.3 del protocolo de viabilidad.

---

## 6. Instrumentos

### 6.1 Corpus y lecturas esperadas

Según la §2.4. El script de construcción del corpus es determinista, guarda la ruta de origen y el SHA-256 de cada
ítem, y aplica la misma extracción de texto plano y la misma verbalización (Anexo D) a todas las condiciones. Las
lecturas esperadas las escriben los dos integrantes por separado; las diferencias se resuelven por consenso antes
de congelar.

**Verificación de la verbalización, antes de congelar:** los dos integrantes revisan el texto verbalizado de los
60 ítems frente a la lectura esperada. Un ítem `N` cuyo texto verbalizado no lleve a la lectura esperada obliga a
corregir las reglas (versión nueva del Anexo D) antes de sintetizar; en los ítems `L1`, `L2` y `C`, una
verbalización que cambie el contenido se corrige igual. Así, un error de lectura en la muestra se atribuye a la
condición y no a las reglas.

### 6.2 Fidelidad: escucha completa

Por ahora no se usa reconocimiento automático de voz (`AU-D6`), así que la fidelidad se evalúa escuchando:

1. **Primera escucha:** un integrante escucha completo cada ítem `L1`, `L2` y `C` de cada configuración, con la
   lectura esperada delante, y marca cada omisión, inserción o sustitución que cambie el contenido.
2. **Segunda escucha:** el otro integrante escucha todos los ítems marcados y un 20 % de los no marcados, elegidos
   al azar con semilla fija, sin ver las marcas del primero.
3. **Acuerdo:** sobre los ítems que escucharon ambos se calcula la kappa de Cohen; los desacuerdos se resuelven
   por consenso. Solo los errores confirmados cuentan en `AU-P2`.
4. **Asignación:** cada integrante hace la primera escucha de la mitad de las configuraciones, para repartir la
   carga y no concentrar el sesgo de un evaluador en una condición.

**Carga estimada (con las tasas de habla del humo, `AR6`):** en el corpus congelado (2026-11-04), los 36 ítems
suman 6 851 palabras de texto original y 7 531 de texto verbalizado, que es lo que se escucha. Con la tasa de
`N` (`V2b`, 156,5 palabras por minuto) son ≈ 48 min de audio, y con la de `D0` en el Realme 7 (≈ 139 palabras por
minuto, medida en un solo ítem, `L2-02`) ≈ 54 min: ≈ 1,7 h para las 2 configuraciones del Realme 7, sin contar
las pausas para comparar con el texto. Con tres teléfonos serían 4 configuraciones (≈ 3,5 h, si el lector
integrado de los otros teléfonos habla a una tasa parecida). La versión 0.12 estimaba ≈ 5,0 h para 6
configuraciones a 150 palabras por minuto.

**Alternativa descartada por ahora:** un cribado con un ASR como Whisper [R10], que marcaría las diferencias para
escuchar solo esos ítems. SP-MCQA señala que la evaluación de la inteligibilidad de un TTS depende sobre todo de
la WER (en ese trabajo, calculada sobre transcripciones de Whisper-large-v3), pero muestra que una WER baja no
garantiza que se transmita la información clave [R11]. Incorporarlo exige una
dependencia nueva y una versión nueva del protocolo.

### 6.3 Lectura de la notación

Cada ítem `N` se puntúa como binario (1 si se lee según la lectura esperada o una equivalente aceptada en el
Anexo C; 0 si no), escuchando el audio que la condición produjo a partir del texto verbalizado. Los dos integrantes puntúan por separado, sin ver la condición ni el teléfono cuando el audio
lo permite. El Anexo C lista los tipos de notación y las variantes aceptadas.

### 6.4 Prueba de escucha

- **Escala:** calificación por categorías absolutas (ACR) de 5 puntos, el método del Anexo B de ITU-T P.800
  [R7]. Calidad global de 1 (mala) a 5 (excelente) (`AU-P4`) y facilidad de comprensión de 1 a 5 (`AU-S2`), con
  anclas en el Anexo B de este protocolo.
- **Muestra:** los 12 ítems `L1` o `L2` (uno por objetivo, alternando la categoría) y los 12 ítems `C`, en cada
  configuración: `N` y `D0` en cada teléfono (`D1` y `D2` quedan fuera, §2.3). Con el Realme 7 son 2
  configuraciones, es decir, 48 fragmentos por evaluador; con tres teléfonos, 4 configuraciones y 96 fragmentos,
  repartidos en varias sesiones. La versión 0.12 preveía 6 configuraciones y 144 fragmentos.
- **Presentación:** orden aleatorio con semilla fija, distinto para cada evaluador, mismo audífono y volumen para
  todos los fragmentos, sin mostrar la condición: cada fragmento lleva un código aleatorio. Antes de escuchar, cada
  fragmento se lleva a un mismo nivel RMS (−26 dBFS) con una ganancia lineal limitada por el pico, para que una
  voz no parezca mejor solo por sonar más fuerte; es una aproximación, no la medición de nivel activo de ITU-T
  P.56, y se declara. Sesiones de 25 min de audio como máximo, cada una con 3 fragmentos de práctica fuera de la
  muestra que no se puntúan. El evaluador ve las cinco categorías (5 Excelente, 4 Buena, 3 Regular, 2 Mediocre,
  1 Mala) y las anclas del Anexo B; son las de la versión en español de P.800 (08/96), Anexo B, B.4.5 a) [R7]. El ciego es **parcial**: las voces se distinguen al oído, y se declara.
- **Evaluadores (`AU-D7`):** los dos integrantes del equipo. No participan estudiantes, porque son menores de edad
  y la prueba no está cubierta por el anexo F. ITU-T P.808 describe la evaluación con muchos oyentes por
  *crowdsourcing* [R8]; aquí no se usa, y la limitación se declara.

### 6.5 Ficha TTS del teléfono y bitácora

En el Anexo A.

---

## 7. Presupuesto

### 7.1 Costo de la condición N

Tarifas de Gemini 3.8 Flash TTS consultadas el 2026-10-27 [R3] (nivel estándar, por millón de tokens):

| Concepto | Hasta el 2026-12-31 | Desde el 2027-01-01 |
| :--- | ---: | ---: |
| Entrada (texto) | USD 0,50 | USD 1,00 |
| Salida (audio) | USD 9,00 | USD 18,00 |
| Lotes: entrada / salida | USD 0,25 / 4,50 | El doble |

- Google indica que el audio equivale a **25 tokens por segundo** [R3]. Un minuto de audio son 1 500 tokens:
  **USD 0,0135** con la tarifa de 2026 y USD 0,027 con la de 2027.
- La tarifa se duplica el 2027-01-01, así que la fecha de la corrida cambia `AU-P5`. Se reportan ambas tarifas
  (`AU-D9`).
- **Ejemplo de orden de magnitud (supuesto, no medido):** si la tasa de habla fuera de 150 palabras por minuto,
  un camino de 2 622 palabras duraría ≈ 17,5 min y costaría ≈ USD 0,24 en 2026. La tasa real se mide en el humo.
- **Voice Design:** su costo no figura en las fuentes consultadas (tampoco en la página de precios revisada el
  2026-11-05). Según el `usage` del humo, crear una voz cuesta ≈ USD 0,005–0,014, según se cobren o no los tokens de
  razonamiento.
- **Medido en el humo (2026-11-05):** 25,0 tokens de audio por segundo en las 12 síntesis; con `V2b`, mediana de
  156,5 palabras verbalizadas por minuto (`V1`: 165,4). Con `V2b`, el camino de 2 622 palabras duraría ≈ 16,8 min y
  costaría ≈ USD 0,23 en 2026.
- **Corpus:** 60 ítems × 2 repeticiones. Con la tasa de `V2b`, la estimación del script es USD 1,37 en 2026; el
  **tope de gasto del corpus es USD 2,74** (2 × la estimación, como en `SM-D2`).

### 7.2 Almacenamiento de la condición N

- WAV a 24 kHz, mono y 16 bits [R1]: 48 000 bytes por segundo, es decir, **2,88 MB por minuto**.
- Con el mismo supuesto de 150 palabras por minuto, un camino de 2 622 palabras ocuparía ≈ 50 MB en WAV, un 12,6 %
  del límite de 400 MB de RNF-04. Comprimir el audio exige un codificador, que sería una dependencia nueva, así
  que queda fuera de este protocolo (`AU-D8`).

### 7.3 Tiempo de las condiciones del teléfono

- **D0, por teléfono:** ficha, 60 síntesis a archivo y 108 síntesis de latencia (36 ítems × 3).
- **D1 y D2, por teléfono:** carga en frío y en caliente y 108 síntesis de latencia; en el teléfono de `AU-D12`,
  además, 60 síntesis a archivo (`D1`) o 120 (`D2`, dos repeticiones).
- La integración en Android (`AR4b`, `AR4c`) es el mayor costo de tiempo del protocolo. Sherpa-onnx informa un
  factor de tiempo real de 3,191 para `kokoro-multi-lang-v1_0` con 4 hilos en una Raspberry Pi 4 [R16]: si un
  teléfono de gama baja rinde parecido, `D1` sintetizaría más lento de lo que se reproduce. Es una referencia de
  otro hardware, no una medición de este protocolo.

---

## 8. Reproducibilidad y datos

- **Registro por síntesis de N:** commit y estado del árbol, modelo pedido y servido, identificador de la voz de
  *Voice Design*, textos de la descripción y del estilo con su SHA-256, SHA-256 de la muestra de la voz, SHA-256
  del texto original y del verbalizado, versión de las reglas de verbalización, parámetros enviados, tokens de entrada y salida, tiempo de la petición, duración y bytes
  del audio, SHA-256 del audio, reintentos y errores.
- **Registro por síntesis de D0:** teléfono, motor (`getDefaultEngine()`) y su versión, voz (`getName()`),
  variante de idioma, `isNetworkConnectionRequired()`, calidad y latencia declaradas por la voz [R5], frecuencia
  de muestreo, formato y canales informados por `onBeginSynthesis()` [R6], tiempos de `speak()`, `onStart()` y
  `onDone()`, duración y SHA-256 del archivo, y errores.
- **Registro por síntesis de D1 y D2:** teléfono, runtime y su versión o commit, archivos de pesos con su
  SHA-256 y cuantización, voz, instrucción (si aplica), semilla, hilos, RAM pico, tiempos de carga, de inicio y
  de síntesis, duración y SHA-256 del audio, y errores.
- **En `D0`, `D1` y `D2`**, además: SHA-256 del texto verbalizado que recibió el motor y versión de las reglas.
  En `D1`, el patrón de división del texto.
- **Registro por juicio:** evaluador, ítem, fragmento, puntuación y fecha.
- **Ubicación:** un directorio nuevo `data/results/audio_synthesis_<fecha>/`, con un `MANIFEST.csv` de SHA-256.
  Los archivos de audio quedan en Drive, como las imágenes y los videos de `D-08`, y el repositorio guarda solo
  el manifiesto, las transcripciones, los registros y las puntuaciones. Los pesos de los modelos no se suben al
  repositorio (AGENTS.md §4.7).
- **Análisis:** un script versionado, con pruebas sin llamadas reales, genera las tablas desde esos archivos.
- **Participantes:** no participan personas externas ni estudiantes, y no se registran datos personales.

---

## 9. Prerrequisitos antes del congelamiento

| ID | Prerrequisito | Estado |
| :--- | :--- | :--- |
| `AR1` | `FINDINGS-audio-synthesis.md` con fuentes abiertas y leídas, exigido por `D-13`: alternativas (Gemini 3.8 Flash-Lite TTS y otros modelos locales), variantes de español de cada condición, runtimes de Kokoro y Qwen3-TTS en Android, lectura de notación matemática y métodos de evaluación. Las fuentes de la §13 sirven de punto de partida. | **Cumplido (2026-11-05):** `FINDINGS-audio-synthesis.md` revisado por el autor, con sus 8 recomendaciones decididas (§5 del documento): se aplican en `AU-D1`, §2.6, `AR4b`, §6.4 y [R7]; la recomendación 2 (probar en el humo una segunda voz de `N` con `language_code`) se aplica en `AR6` (`PLAN-audio-smoke-cloud.md`, decisión 3). |
| `AR2` | Corpus, lecturas esperadas y texto verbalizado (§2.4, §6.1, Anexos C y D) construidos con un script determinista, verificación de la verbalización hecha (§6.1) y todo congelado con SHA-256 y la versión de las reglas. | **Cumplido (2026-11-04):** corpus congelado en `audio_corpus_congelado_2026-11-04/` con `scripts/freeze_audio_corpus.py` (commit `15d32a2`, árbol limpio): 60 ítems con el texto original, el verbalizado con las reglas `3` y la lectura esperada, cada uno con su SHA-256 (`PLAN-audio-corpus.md`, en inglés). Historial: **Verbalizador:** reglas versión `1` (2026-10-28) y versión `2` (2026-10-30, paréntesis de la multiplicación implícita), con 58 pruebas unitarias. **Script del corpus (2026-10-29):** `scripts/build_audio_corpus.py`, con 18 pruebas. **Ítems `N` aprobados (2026-10-29).** El corpus con las reglas `1` (`audio_corpus_2026-10-29/`) se reemplaza, sin revisar, por uno con las reglas `2` (`audio_corpus_2026-10-30/`). **Revisión del corpus con las reglas `2` (2026-11-03):** los dos integrantes escribieron las lecturas esperadas y revisaron los 36 ítems largos y cortos; la verificación falla en `N06` y `N17` y los dos rechazan 9 verbalizaciones de ítems largos y cortos, así que se pasa a las reglas `3` (v0.6). Consenso cerrado por los dos integrantes (2026-11-03). **Corpus con las reglas `3` (2026-11-03):** `audio_corpus_2026-11-03/`; los dos integrantes verificaron los 17 ítems que cambian: 15 coinciden y en `L1-10` y `L1-11` aceptan el texto de las reglas `3` con dos límites conocidos del Anexo D (`consenso_verificacion_reglas_3.csv`). |
| `AR3` | Script de `N`, separado del servicio: REST con el `httpx` ya declarado (sin dependencias nuevas), creación de la voz con *Voice Design*, tope de gasto, simulación por defecto, reintentos solo por transporte y registro de la §8. Pruebas sin llamadas reales. | **Cumplido (2026-11-01)** (`PLAN-audio-cloud-synthesis.md`): [`scripts/run_cloud_tts.py`](../prototypes/reference_implementation/scripts/run_cloud_tts.py) con los subcomandos `create-voice` y `synthesize`, sobre la API de Interactions que documenta Google para Gemini 3.8 TTS, con 48 pruebas sin llamadas reales. Aún no se creó la voz ni se sintetizó nada; el costo de *Voice Design* sigue sin documentar y se mide en `AR6`. |
| `AR4a` | Modo de medición de `D0` en una app Android (el prototipo Edge o LLMBenchCollector): ficha de motores y voces, selección de voz según `AU-D3`, `speak()` con latencia hasta `onStart()`, `synthesizeToFile()`, exportación de CSV y archivos. Con pruebas. | **Cumplido (2026-11-04):** en el prototipo Edge (rama `feature/audio-d0-measurement`, `PLAN-audio-d0-measurement.md`), con 10 pruebas JVM y la prueba corta en el Realme 7 (`audio_d0_prueba_2026-11-04/`): ficha, latencia, WAV PCM de 16 bits a 24 kHz y `MANIFEST.csv`, que lee `build_listening_test.py`. En ese teléfono el motor efectivo es Google TTS, sin `es-EC`; voz `es-es-x-eee-local` (`AU-D3`, v0.8). Queda por comprobar en el humo si el motor guarda en caché los textos cortos repetidos (`AU-P7`). |
| `AR4b` | Kokoro-82M en Android con español por la ruta A de `AU-D10` (sherpa-onnx 1.13.x con `lang`): comprobar que el AAR trae los datos de espeak-ng para el español y si `lang` acepta `es-419`, y medir RAM y tiempos con el mismo CSV que `AR4a`. Puede terminar en «no ejecutable», con el motivo. | **Cumplido (2026-11-05): ejecutable, no cumple `AU-G6` en el Realme 7.** El AAR trae espeak-ng con `es` y `es-419`; `lang` acepta `es-419`. Factor de tiempo real 1,609 (mediana `L1` y `L2`), RAM pico 1 466 MB, pesos 354,5 MB; por decisión del autor, `D1` sale de la muestra y de la prueba de escucha (`audio_d1_prueba_2026-11-05/`). |
| `AR4c` | Qwen3-TTS-12Hz-0.6B-CustomVoice en Android: compilar qwentts.cpp u otro runtime para `arm64-v8a`, elegir la cuantización (`AU-D10`) y medir con el mismo CSV. Puede terminar en «no ejecutable», con el motivo. | **Cumplido (2026-11-05): ejecutable, no cumple `AU-G6` en el Realme 7.** qwentts.cpp `5916bf7` compilado con el NDK y corrido por `adb`; Q4_K_M (820 MiB). Factor de tiempo real 4,434–4,517 y RAM pico 2 672–3 210 MiB con la frase de prueba; por decisión del autor, `D2` sale de la muestra y de la prueba de escucha (`audio_d2_prueba_2026-11-05/`). |
| `AR5` | Cribado por ASR (§6.2): modelo, versión y regla de normalización fijos. | **No aplica (2026-10-28):** sin ASR por ahora (`AU-D6`). |
| `AR6` | Corrida de humo, fuera de la muestra, con 3 ítems por condición. Verifica: el formato del audio y los tokens por segundo de `N`; la voz de *Voice Design* y su acento; que el texto verbalizado enviado a `N` no contenga `<` ni `>`; si `D2` acepta la instrucción de estilo; que `D1` produzca el mismo audio en dos teléfonos (§2.1); la tasa de habla y el costo. | **Cumplido (2026-11-07).** **`N` (2026-11-05):** `audio_smoke_2026-11-05/`; formato 24 kHz, mono, 16 bits (`AU-D8`); 25,0 tokens por segundo; texto enviado sin `<` ni `>`; voz `V2b` elegida por el autor; tasa de habla 156,5 palabras por minuto; costo del humo ≈ USD 0,27. **`D0` (2026-11-04):** cubierto por la prueba corta de `AR4a` (`audio_d0_prueba_2026-11-04/`, rama `feature/audio-d0-measurement`): WAV a 24 kHz, mono, 16 bits; la frase de prueba se sintetizó como calentamiento; ≈ 139 palabras por minuto en `L2-02`; sin costo. Desviación: usó 3 ítems del corpus (`N12`, `L2-02` y `N14`) en una sesión marcada fuera de la muestra, no 3 ítems fuera del corpus. **`D1` y `D2`:** sus comprobaciones (mismo audio en dos teléfonos, instrucción de estilo) no aplican, porque no cumplen `AU-G6` (`AR4b` y `AR4c`). |
| `AR7` | Instrumento de la prueba de escucha (§6.4): lista aleatorizada, formulario y procedimiento de volumen. | **Cumplido (2026-11-04):** [`scripts/build_listening_test.py`](../prototypes/reference_implementation/scripts/build_listening_test.py), con 12 pruebas (`PLAN-listening-test.md`): `plan` arma la lista, los códigos, las sesiones, los formularios y las instrucciones desde el corpus congelado; `stage` verifica el SHA-256 de cada WAV, lo normaliza y lo reparte con la duración real. El instrumento de la muestra se arma con las configuraciones definitivas, después de `AR4` y `AR6`. |
| `AR8` | Textos de la descripción de la voz y del estilo de `N` (§2.2) aprobados por el autor antes del humo, y voz de `D2` elegida (`AU-D11`). | **Cumplido (2026-11-07):** textos de `N` aprobados (2026-10-28), frase de prueba aprobada (2026-10-29) y voz `V2b` elegida por el autor tras escuchar las muestras (2026-11-05). La voz de `D2` no se elige porque `D2` quedó fuera (`AR4c`). |

---

## 10. Decisiones

| ID | Decisión | Estado / propuesta | Responsable |
| :--- | :--- | :--- | :--- |
| `AU-D1` | Condiciones | **Resuelta (2026-10-28, autor; revisa la de 2026-10-27):** en la nube, solo Gemini 3.8 Flash TTS; en el teléfono, el lector integrado (línea base), Kokoro-82M y Qwen3-TTS-12Hz-0.6B-CustomVoice. Gemini 3.8 Flash-Lite TTS y otros modelos quedan para una versión posterior, con su motivo en `AR1`. **Con `AR1` cerrado (2026-11-05, autor):** Flash-Lite TTS queda descartada, porque Google solo atribuye la cobertura de dialectos a Flash TTS y la persona pide un acento latinoamericano; Piper `es_MX` queda como alternativa local para reemplazar a `D2` si `AR4c` termina en «no ejecutable», después de confirmar escuchando que la voz es femenina (`FINDINGS-audio-synthesis.md`, §5). | Autor |
| `AU-D2` | Persona de la voz | **Persona acordada (2026-10-28, autor):** profesora de matemáticas de unos 30 años, con acento latinoamericano neutro, voz cálida y clara, que explica con paciencia y un entusiasmo moderado. En `N` se divide en la descripción de *Voice Design* y el estilo de entrega, como recomienda Google [R1]; **textos de la §2.2 aprobados por el autor el mismo día.** | Autor + compañero |
| `AU-D3` | Motor y voz de `D0` | **Resuelta (2026-10-29, autor).** El motor por defecto del teléfono, tal como lo tendría el estudiante, con una voz femenina en español sin red, en coherencia con `AU-D2`. Si no hay una voz `es-EC`, se intenta descargarla desde los ajustes del motor. Si el motor no la ofrece, se sigue con `es-ES`, luego `es-US` o `es-419` y, en último caso, cualquier otra `es-*` (**orden revisado el 2026-11-04 por el autor, v0.8**: antes, `es-US` o `es-419` iban antes que cualquier `es-*` y `es-ES` quedaba al final; el autor considera que la voz `es-ES` suena mejor que la `es-US` porque el texto está en español; en el Realme 7 las voces `es-US` del motor no estaban descargadas, así que no se escucharon en el teléfono). No se verificó en una fuente que algún motor ofrezca `es-EC`; la ficha del Anexo A registra lo que se encontró. Condición secundaria: si el motor por defecto no tiene voz sin red, se instala el paquete de voz en español del motor de Google y se mide aparte. | Autor + compañero |
| `AU-D4` | Texto de entrada | **Resuelta (2026-10-28, autor; revisa la propuesta de la v0.1):** todas las condiciones reciben el texto con los signos escritos como palabras, con las reglas deterministas del Anexo D (versión `3` desde el 2026-11-03; la `2` rigió desde el 2026-10-30 y la `1` antes). La versión de las reglas se congela con el corpus; un cambio posterior crea una versión del protocolo. | Autor |
| `AU-D5` | Umbrales y margen | **Acordada por el autor** para los umbrales de la v0.1 (2026-10-28): 0,95 / 0,90 / 3,0 / 1,5 s / 0 cierres / 400 MB y un margen de 0,5 puntos con IC 95 % sobre 0; y para los de la v0.2 (2026-10-29): RAM pico ≤ 1,2 GB, pesos ≤ 1,2 GB y mediana del factor de tiempo real ≤ 1,0 para `D1` y `D2` (§3.3). **Confirmada por el compañero y el tutor** (el autor lo registra el 2026-11-05): umbrales de la v0.1 y de la v0.2 y el margen. | Autor + compañero + tutor |
| `AU-D6` | ASR del cribado | **Resuelta (2026-10-28, autor):** por ahora no se usa Whisper ni otro ASR; la fidelidad se evalúa con la escucha completa de la §6.2 y `AU-S1` no se reporta. | Autor |
| `AU-D7` | Evaluadores de la prueba de escucha | **Resuelta (2026-10-29, autor):** los dos integrantes. Sumar docentes del estudio de usabilidad (`G-03`) exigiría consentimiento y entraría al anexo F. | Autor + compañero + tutor |
| `AU-D8` | Formato del audio en el bundle | **Resuelta (2026-10-29, autor):** WAV a 24 kHz, mono, PCM de 16 bits, el formato por defecto de las peticiones unarias. La API también ofrece `audio/l16` (las mismas muestras sin cabecera), `audio/mulaw` y `audio/alaw` (8 bits, de telefonía) y frecuencias de 16 000 u 8 000 Hz, y no menciona MP3 ni OGG [R1]; los formatos de 8 bits o de menor frecuencia bajarían la calidad de `N` por el formato y no por el modelo. La compresión (dependencia nueva) se decide en el ADR si el audio de la nube avanza. | Autor |
| `AU-D9` | Tarifa | **Resuelta (2026-10-29, autor):** las corridas de `N` se hacen antes del 2026-12-31, con la tarifa de 2026. Se revalidan las tarifas el día del congelamiento, como en `SM-D2`, y `AU-P5` se reporta con la tarifa vigente y con la de 2027, que es la que pagaría el producto. **Revalidadas el 2026-11-07, día del congelamiento** (<https://aistudio.google.com/docs/pricing>, a la que redirige ai.google.dev): nivel pago estándar, USD 0,50 por millón de tokens de entrada (texto) y USD 9,00 de salida (audio) hasta el 2026-12-31, y USD 1,00 y 18,00 desde el 2027-01-01; sin cambios desde el 2026-11-05. La página sigue sin precio para *Voice Design*. | Autor |
| `AU-D10` | Runtimes y cuantización de `D1` y `D2` | **`D1` resuelta (2026-10-29, autor), ruta A:** sherpa-onnx en la última versión 1.13.x, que aún incluye espeak-ng, con `lang` en español y precisión completa (§2.2) [R18–R21]. Rutas descartadas: la versión 2.x con fonemas calculados en el PC, que ocultaría el costo de la conversión en el teléfono, y compilar espeak-ng para Android, de mayor esfuerzo. **`D2` resuelta (2026-11-05, autor):** qwentts.cpp con Q4_K_M, porque con Q8_0 los pesos (≈ 1,26 GB) ya superan el umbral de `AU-P10`. `AR4b` y `AR4c` muestran que ninguno de los dos cumple `AU-G6` en el Realme 7 (§2.2). | Autor + compañero |
| `AU-D11` | Voz de `D2` | **Sin efecto para `D2` (2026-11-07):** `D2` quedó fuera (`AR4c`), así que su voz no se elige. **`D1`:** la frase de prueba se usó y el autor eligió `es-419` (`AR4b`, 2026-11-05). Método original (2026-10-29): las cuatro voces femeninas (Vivian, Serena, Ono_Anna y Sohee) leen la frase de prueba de la §2.2, con ll, y, ñ y r inicial. | Autor |
| `AU-D12` | Teléfono que mide la calidad de `D1` y `D2` | **Sin efecto mientras `D1` y `D2` sigan fuera (2026-11-07):** su calidad no se evalúa (§2.3). Decisión original (2026-10-29, autor; revisa la propuesta del Galaxy Note 20 Ultra): el Realme 7. | Autor + compañero |
| `AU-D13` | Dónde se verbaliza en el producto | **Resuelta por [ADR-014](../docs/08_adrs/ADR-014-block-artifact-body.md), decisión 9 (2026-10-29):** el servidor deriva al empaquetar un texto para voz (`speech_text`), opcional y aditivo, a partir de los bloques aprobados y con las reglas de `src/shared/verbalization.py`; no modifica ningún campo congelado. Las cuatro condiciones leerían ese mismo texto; qué motor lo lee sigue siendo lo que mide este protocolo. | Autor + compañero + tutor |

---

## 11. Narrativa condicional

Las ramas se escriben antes de ver los datos.

| Resultado | Conclusión del manuscrito | Consecuencia arquitectónica |
| :--- | :--- | :--- |
| `D0` pasa sus puertas en todos los teléfonos y ninguna otra condición muestra el margen | La lectura con el TTS del sistema basta en los teléfonos medidos. | Se mantiene la pantalla E-04 como está; `D-13` se cierra sin audio generado ni modelo local de voz. |
| Un modelo local califica (§5.2, punto 2) en algún teléfono | Un modelo local de voz mejora la lectura o la hace posible en ese teléfono, con los recursos medidos. | ADR de `D-13` con el umbral de hardware del modelo; extender RF-18/RF-19; reportar la suma de pesos con el SLM (`AU-P10`). |
| Un modelo local tiene buena calidad, pero falla `AU-G6` en los teléfonos de gama baja o media | El modelo es viable solo con más recursos que los del eje central. | Se documenta como límite; `D0` (o el texto) sigue en esos teléfonos. |
| `D1` o `D2` no se pueden integrar en Android | Con los runtimes disponibles, el modelo no se ejecutó en los teléfonos. | Se reporta como resultado negativo, con el motivo; no se reintenta con otro runtime en esta versión. |
| `N` califica (§5.2, punto 3) | La nube mejora la calidad percibida con un costo, un almacenamiento y una carga de revisión medidos. | ADR de `D-13` que pondere el margen frente a `AU-P5`, `AU-P6` y `AU-S5`; RF nuevo solo si se adopta. |
| `D0` no tiene voz en español sin red en algún teléfono | La lectura sin conexión depende de lo que el usuario tenga instalado. | Opciones para el ADR: guiar la instalación del paquete de voz, un modelo local o audio de la nube. |
| `D0` falla `AU-G3` (notación) y otra condición la pasa | Aun con la notación escrita como palabras, el lector del sistema no la lee bien. | Opciones para el ADR: usar la condición que la pasa en ese tipo de contenido o mostrar el texto sin lectura en voz alta para la notación. |
| Ninguna condición pasa `AU-G3` | Ninguna condición lee con fiabilidad la notación medida, ni siquiera verbalizada. | Revisar las reglas del Anexo D en otra versión del protocolo o limitar la lectura en voz alta a texto sin notación. |
| Las condiciones pasan `AU-G3` | Con la notación verbalizada, la notación medida se lee bien. | El ADR de `D-13` adopta la verbalización, que se ejecuta en el servidor al empaquetar (ADR-014, decisión 9; `AU-D13`). |
| `N` falla `AU-G2` (omite o cambia contenido) | El audio de la nube no reproduce con fidelidad el texto aprobado. | El audio de la nube no avanza, o exige una verificación automática de fidelidad antes de la revisión docente (RNF-15). |
| `N` falla `AU-G5` | El audio de un camino no cabe en el límite de RNF-04. | El audio de la nube no avanza sin compresión (`AU-D8`) o sin un cambio de RNF-04 registrado en un ADR. |

---

## 12. Relación con el plan de evidencia, congelamiento y desviaciones

- **Alimenta:** `D-13` (parte de audio) y el ADR que la cierre. No hay todavía un `C-xx` ni un `T-xx` de audio:
  se crean en el plan de evidencia solo si el tutor acepta el audio en el alcance.
- **Nivel de evidencia:** **L2**. Uno o pocos teléfonos por gama, dos evaluadores que son los autores y un corpus
  generado por un solo modelo no permiten generalizar.
- **Congelamiento:** como versión 1.0, cuando `AU-D2`–`AU-D12` estén cerradas (`AU-D13` quedó resuelta por ADR-014) y
  `AR1`–`AR8` cumplidos (`AR4b` y `AR4c` se cumplen también con un resultado de «no ejecutable» documentado).
- **Desviaciones:** después del congelamiento, todo cambio en condiciones, corpus, métricas, umbrales o regla de
  decisión crea una versión nueva y una fila aquí, fechada antes de analizar los datos afectados.

| Fecha | Versión | Cambio | Motivo | ¿Antes de recolectar? |
| :--- | :--- | :--- | :--- | :--- |
| 2026-10-27 | 0.1 | Borrador inicial. | Parte de audio de `D-13`: Gemini 3.8 Flash TTS frente al lector integrado (`AU-D1`). | Sí |
| 2026-10-28 | 0.2 | `AU-D1`: entran Kokoro-82M (`D1`) y Qwen3-TTS-12Hz-0.6B-CustomVoice (`D2`) en el teléfono, con métricas de recursos (`AU-P9`–`AU-P11`), puerta `AU-G6`, jerarquía lector integrado → modelo local → nube, prerrequisitos `AR4b`/`AR4c` y decisiones `AU-D10`–`AU-D12`. `AU-D2`: persona y textos acordados; en `N`, *Voice Design* más estilo. `AU-D5`: umbrales de la v0.1 acordados. `AU-D6`: sin ASR; §6.2 pasa a escucha completa con segunda escucha del 20 % de lo no marcado, y `AR5` no aplica. `AU-D9`: revalidación de tarifas. | Decisiones del autor; recomendación de Google de no poner edad, género ni acento en `style` [R1]. | Sí |
| 2026-10-28 | 0.3 | `AU-D4`: todas las condiciones reciben la notación escrita como palabras, con las reglas deterministas del Anexo D (nuevo), y `AU-P3` mide la lectura de ese texto. §6.1 agrega la verificación de la verbalización antes de congelar; `AU-S9` separa errores de la verbalización y de la síntesis; el riesgo de las etiquetas de `N` desaparece para el corpus; `D1` divide el texto por oraciones; nueva `AU-D13` (dónde se verbaliza en el producto); narrativa de `AU-G3` ajustada. | Decisión del autor tras el humo exploratorio de Kokoro, en el que 0 de 12 ejemplos de notación salían con la lectura esperada según los fonemas. | Sí |
| 2026-10-30 | 0.5 | Anexo D en versión `2`: la regla 8 lee «abre paréntesis… cierra paréntesis» cuando un paréntesis pegado a una cifra o a otro paréntesis agrupa una operación, y quita los paréntesis de un solo término; la limpieza final quita las comas sueltas. `AU-D4` y `AR2` lo registran. El corpus con las reglas `1` se reemplaza sin haberse revisado. | Acuerdo de los dos integrantes: con las reglas `1`, «4 por (x más 2 menos y sobre 2)» no deja oír dónde cierra el paréntesis. Las fracciones con variables siguen con «sobre», también por acuerdo. | Sí |
| 2026-11-03 | 0.6 | Anexo D en versión `3`: en la regla 3, la barra entre dos unidades tras una cifra se lee «por» y se quita la abreviatura que repite una unidad ya escrita; en la regla 8, pares e intervalos, paréntesis junto a un signo o con una letra pegada después y paréntesis anidados, y todo paréntesis de una cuenta se lee «abre paréntesis… cierra paréntesis» aunque tenga un solo término (en la versión `2` se quitaba); en la regla 10, `<=` y `>=`; en la regla 12, llaves, corchetes y puntos suspensivos; en la regla 13, siglas deletreadas (`ADN`, `ARN`, `ATP`, `CFC`, `UV`, `ppm`, `pH`). La limpieza final quita la coma después de un signo de puntuación. `AU-D4` y `AR2` lo registran. | Revisión del corpus con las reglas `2` por los dos integrantes (2026-11-03): la verificación de la §6.1 falla en `N06` («pH») y `N17` («15 L sobre min»), y los dos rechazan 9 verbalizaciones de ítems largos y cortos. Decisiones del autor del mismo día, confirmadas por el compañero. Leer siempre los paréntesis cambia la lectura de `N24` y del ejemplo `4(3)` del Anexo C; los dos integrantes aceptaron ambas lecturas en el consenso. | Sí |
| 2026-10-29 | 0.4 | Decisiones del autor: `AU-D3` (descargar `es-EC` y orden de respaldo), `AU-D5` (RAM pico, pesos y factor de tiempo real ≤ 1,0 aprobados; falta la confirmación del compañero y del tutor), `AU-D7` (los dos integrantes), `AU-D8` (WAV a 24 kHz), `AU-D9` (corridas antes del 2026-12-31), `AU-D10` para `D1` (ruta A: sherpa-onnx 1.13.x con `lang`), `AU-D11` (método con la frase de prueba de la §2.2) y `AU-D12` (Realme 7, que se agrega a la §2.3). `AU-D13` se cierra con ADR-014, decisión 9, y el momento de la síntesis de `N` en el producto sigue ADR-015. `AR4b` y `AR8` se ajustan; fuentes [R18]–[R21]. | Respuestas del autor del 2026-10-29 a las decisiones abiertas y aceptación de ADR-014 y ADR-015 el mismo día. | Sí |
| 2026-11-04 | 0.7 | §6.4 y Anexo B: orden distinto por evaluador, códigos aleatorios, normalización del nivel RMS de cada fragmento a −26 dBFS (aproximación, no P.56), sesiones de 25 min como máximo con 3 fragmentos de práctica, y las cinco etiquetas en español junto con las anclas. `AR7` cumplido. | Decisiones del autor del 2026-11-04 sobre las propuestas de `PLAN-listening-test.md` (decisiones 1–10; la 6 y la 7 eran del autor). | Sí |
| 2026-11-04 | 0.8 | `AU-D3`: si no hay voz `es-EC`, el orden pasa a `es-ES`, luego `es-US` o `es-419` y luego cualquier otra `es-*`; antes `es-ES` era el último recurso. La persona de `D0` (§2.2) declara que una voz `es-ES` no reproduce el acento latinoamericano de `AU-D2`. | Decisión del autor tras la prueba corta de `AR4a` en el Realme 7: el motor efectivo (Google; el ajuste apunta a `com.samsung.SMT`, que no está instalado) no ofrece `es-EC`, solo tiene descargadas voces `es-ES` y ofrece `es-US` sin descargar; el autor considera que `es-ES` suena mejor porque el texto está en español. | Sí |
| 2026-11-05 | 0.9 | `AR1` cumplido. `AU-D1`: Flash-Lite TTS descartada y Piper `es_MX` como alternativa local de `D2`. §2.6: las corridas de `N` van en el nivel pago. `AR4b`: primero el factor de tiempo real en el Realme 7. §6.4 y [R7]: las etiquetas de la escala quedan verificadas en la versión en español de P.800. `AR6`: dos voces de `N` en el humo, una con `language_code`. `AU-D5` confirmada por el compañero y el tutor. | Revisión de `FINDINGS-audio-synthesis.md` por el autor (2026-11-05) y lectura de la versión en español de P.800 el mismo día. | Sí |
| 2026-11-05 | 0.10 | §2.2, condición `N`: la voz de la evaluación es `V2b` (`language_code` = `es-419` en el nivel de `voice`). §7.1: tasa de habla y tokens por segundo medidos, costo de *Voice Design* según el `usage` y tope del corpus de USD 2,74. `AR6`: parte de `N` hecha. | Corrida de humo de `N` del 2026-11-05 y elección del autor (decisiones 7 y 8 de `PLAN-audio-smoke-cloud.md`). | Sí |
| 2026-11-05 | 0.11 | `AR4b` cumplido: Kokoro se ejecuta en el Realme 7 con `es-419`, pero no cumple `AU-G6` (factor 1,609, RAM pico 1 466 MB); `D1` sale de la muestra y de la prueba de escucha (§2.2 y §2.3). | Sesión corta del factor del 2026-11-05 y decisión del autor (`PLAN-audio-kokoro-android.md`, decisión 6). | Sí |
| 2026-11-05 | 0.12 | `AR4c` cumplido: Qwen3-TTS 0.6B CustomVoice con qwentts.cpp y Q4_K_M se ejecuta en el Realme 7, pero no cumple `AU-G6` (factor 4,434–4,517, RAM pico 2 672–3 210 MiB); `D2` sale de la muestra y de la prueba de escucha (§2.2 y §2.3). `AU-D10` resuelta para `D2`. | Prueba rápida por `adb` del 2026-11-05 y decisión del autor (`PLAN-audio-qwen-android.md`). | Sí |
| 2026-11-07 | 0.13 | `AR6` y `AR8` cumplidos (`D0` cubierto por la prueba corta de `AR4a`, con desviación); `AU-D11` y `AU-D12` sin efecto. Ámbito, §2.3, §2.5, §4 (Friedman no aplica mientras solo se comparen `N` y `D0`), §5.2, §6.2 (carga con las tasas medidas: ≈ 1,7 h) y §6.4 (48 fragmentos por evaluador con el Realme 7). Sigue abierta la posibilidad de medir `D1` y `D2` en otros teléfonos. Estado: listo para la revisión del compañero y del tutor. Sin cambios en umbrales, métricas, puertas ni corpus. | Decisiones del autor del 2026-11-07 sobre las propuestas a–e y la prueba de Friedman. | Sí |
| 2026-11-07 | 1.0 | **Congelamiento.** El compañero y el tutor aprueban la v0.13; tarifas revalidadas (`AU-D9`) sin cambios. Desde aquí, todo cambio en condiciones, corpus, métricas, umbrales o regla de decisión crea una versión nueva y una fila en esta tabla (§12). | Aprobación del compañero y del tutor, registrada por el autor el 2026-11-07. | Sí |

---

## 13. Fuentes externas

**Método.** Búsquedas y lecturas del 2026-10-27 y del 2026-10-28: documentación oficial de la API de Gemini
(página del modelo, guía de generación de voz y precios), código fuente de AOSP para las clases de
`android.speech.tts` (las páginas de referencia de developer.android.com no se pudieron leer completas con la
herramienta, así que se leyó el Javadoc en el código), las recomendaciones de ITU-T, los resúmenes de arXiv, las
páginas de Kokoro y Qwen3-TTS en Hugging Face y GitHub, la documentación de sherpa-onnx y el repositorio de
qwentts.cpp. No se hizo una revisión sistemática; la completa `AR1`. No se ejecutó ninguna síntesis. Se
descartaron dos artículos que la búsqueda asociaba con Whisper y WER (arXiv:2210.17264, retirado en su v2, y
arXiv:2303.01261) porque sus resúmenes no respaldan esa afirmación. Las apps y bibliotecas de terceros que
ejecutan Kokoro o Qwen3-TTS en Android (por ejemplo, VoxSherpa TTS o SeasonTTS) solo aparecieron en resultados
de búsqueda; no se abrieron y no respaldan ninguna afirmación de este protocolo.

**Lecturas del 2026-10-29 (v0.4).** Se releyó la guía de generación de voz de Gemini para los formatos de salida
(`AU-D8`) y se leyeron, de sherpa-onnx, dos *pull requests*, la cabecera de configuración de Kokoro y el registro
de cambios (`AU-D10`). Una búsqueda sobre las voces en español del motor TTS de Google no encontró ninguna fuente
que confirme una voz `es-EC`; los resultados no se usan como respaldo (`AU-D3`). La *issue* #4139 de sherpa-onnx,
citada en la PR #4055 por la pérdida de números con el léxico, no se abrió.

| ID | Fuente | Qué respalda |
| :--- | :--- | :--- |
| [R1] | Google AI for Developers, *Speech generation (text-to-speech)*. <https://ai.google.dev/gemini-api/docs/speech-generation> | WAV de 24 kHz, mono, PCM de 16 bits en peticiones unarias; PCM sin cabecera (`audio/l16`) por defecto con streaming; `mime_type` configurable (`audio/wav`, `audio/l16`, `audio/mulaw`, `audio/alaw`) y `sample_rate` (por ejemplo 24 000, 16 000 u 8 000 Hz), sin mención de MP3 ni OGG (releída el 2026-10-29); 30 voces precompuestas; estilo en `speech_metadata`; recomendación de no poner edad, género, nombres ni cambios de acento permanentes en `style`, sino usar una voz regional o *Voice Design*; *Voice Design* (`POST /v1beta/voices`, `type="prompted"`, identificador persistente, audio de muestra, 200 voces por proyecto, borrado tras un año sin uso); el campo `text` como transcripción literal; etiquetas entre ángulos; detección automática del idioma; español entre los idiomas. |
| [R2] | Google AI for Developers, *Gemini 3.8 Flash TTS*. <https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash-tts> | Código `gemini-3.8-flash-tts`; 8 192 tokens de entrada y 16 384 de salida; entrada de texto y salida de audio; API de lotes admitida; sin caché; actualización de septiembre de 2026. |
| [R3] | Google AI for Developers, *Gemini Developer API pricing*. <https://ai.google.dev/gemini-api/docs/pricing> | Tarifas de la §7.1, su cambio el 2027-01-01 y 25 tokens de audio por segundo. |
| [R4] | AOSP, `TextToSpeech.java`. <https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/speech/tts/TextToSpeech.java> | `synthesizeToFile()` asíncrono; `getMaxSpeechInputLength()` = 4 000; constantes `LANG_*`; selección de voces sin red mediante `getVoices()` y `isNetworkConnectionRequired()` desde la API 21. |
| [R5] | AOSP, `Voice.java`. <https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/speech/tts/Voice.java> | `isNetworkConnectionRequired()`; constantes `QUALITY_*` y `LATENCY_*`. |
| [R6] | AOSP, `UtteranceProgressListener.java`. <https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/speech/tts/UtteranceProgressListener.java> | `onStart()` «soon before audio is played back»; `onBeginSynthesis()` con frecuencia, formato y canales; `onDone()` y `onError()`. |
| [R7] | ITU-T, *P.800: Methods for subjective determination of transmission quality* (08/96, en vigor). <https://www.itu.int/rec/T-REC-P.800-199608-I/en> | El Anexo B se titula «Listening tests – Absolute Category Rating (ACR)». **Verificado (2026-11-05)** en la versión en español (PDF, artículo S 9715, <https://www.itu.int/rec/T-REC-P.800-199608-I/es>): el Anexo B, B.4.5 a) «Escala de calidad de escucha» da Excelente 5, Buena 4, Regular 3, Mediocre 2 y Mala 1, y pide usar las denominaciones equivalentes de cada idioma con variaciones mínimas respecto del inglés. |
| [R8] | ITU-T, *P.808: Subjective evaluation of speech quality with a crowdsourcing approach* (06/21, en vigor). <https://www.itu.int/rec/T-REC-P.808/en> | Existencia del método por *crowdsourcing*; no se usa aquí. |
| [R9] | Saeki, T. et al. (2022). *UTMOS: UTokyo-SaruLab System for VoiceMOS Challenge 2022*. INTERSPEECH 2022. arXiv:2204.02152. <https://arxiv.org/abs/2204.02152> | Predicción automática de MOS entrenada con datos de los Blizzard y Voice Conversion Challenges. La página no indica los idiomas. |
| [R10] | Radford, A. et al. (2022). *Robust Speech Recognition via Large-Scale Weak Supervision*. arXiv:2212.04356. <https://arxiv.org/abs/2212.04356> | Whisper, entrenado con 680 000 horas de supervisión multilingüe. |
| [R11] | Tee, H. J. L., Wang, C., Zhang, Z. y Wu, Z. (2025). *SP-MCQA: Evaluating Intelligibility of TTS Beyond the Word Level*. arXiv:2510.26190. <https://arxiv.org/abs/2510.26190> | «existing assessments heavily rely on word-by-word accuracy metrics such as WER»; su WER se calcula sobre transcripciones de Whisper-large-v3 (§4.2); «low WER does not necessarily guarantee high key-information accuracy»; los sistemas actuales muestran debilidades en la normalización del texto. |
| [R12] | hexgrad, *Kokoro-82M* (página del modelo). <https://huggingface.co/hexgrad/Kokoro-82M> | 82 millones de parámetros; licencia Apache 2.0; 54 voces en la v1.0; salida a 24 kHz; biblioteca `kokoro` con `misaki` para la conversión de texto a fonemas; no describe control de estilo. |
| [R13] | hexgrad, *Kokoro-82M: VOICES.md*. <https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md> | Español con código `e` y respaldo `es` de espeak-ng; voces `ef_dora` (femenina), `em_alex` y `em_santa` (masculinas), sin calificación de calidad; «Support for non-English languages may be absent or thin due to weak G2P and/or lack of training data». |
| [R14] | QwenLM, *Qwen3-TTS* (repositorio). <https://github.com/QwenLM/Qwen3-TTS> | Modelos publicados (Base, CustomVoice y VoiceDesign; VoiceDesign solo en 1,7B); 9 voces de CustomVoice, ninguna nativa del español; 10 idiomas, entre ellos el español; ejemplos con CUDA y FlashAttention 2; sin mención de ejecución en móviles. Las cifras de WER que reporta el repositorio son del proveedor y no se usan como resultado de este protocolo. |
| [R15] | Qwen, *Qwen3-TTS-12Hz-0.6B-CustomVoice* (página del modelo). <https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice> | Licencia Apache 2.0; 0,9 B parámetros en BF16 según el campo de tamaño; control de estilo por instrucciones atribuido a CustomVoice; voces y género; frecuencia de muestreo no indicada. |
| [R16] | k2-fsa, *sherpa-onnx: Kokoro pretrained models*. <https://k2-fsa.github.io/sherpa/onnx/tts/pretrained_models/kokoro.html> | Paquetes ONNX de Kokoro (`model.onnx` de 310 MB en `kokoro-multi-lang-v1_0`); en ese paquete solo se habilitaron inglés y chino; 24 kHz; factor de tiempo real de 3,191 con 4 hilos en una Raspberry Pi 4. |
| [R17] | ServeurpersoCom, *qwentts.cpp*. <https://github.com/ServeurpersoCom/qwentts.cpp> | Adaptación a C++/GGML de Qwen3-TTS 12 Hz (MIT); 0,6B y 1,7B; cuantización Q8_0 y Q4_K_M de la parte autorregresiva con el códec en F32; salida mono a 24 kHz; sin instrucciones de Android, salvo un script de compilación para Termux; sin cifras de rendimiento en el README. |
| [R18] | k2-fsa, *sherpa-onnx*, PR #2303, «Support extra languages in multi-lang kokoro tts» (fusionada el 2025-06-20). <https://github.com/k2-fsa/sherpa-onnx/pull/2303> | `kokoro-multi-lang-v1_0` admite más idiomas con `--kokoro-lang`; ejemplo en español con `--kokoro-lang=es --sid=28`; el idioma se fija al crear el objeto TTS. |
| [R19] | k2-fsa, *sherpa-onnx*, PR #4055, «Remove espeak-ng and piper-phonemize from sherpa-onnx». <https://github.com/k2-fsa/sherpa-onnx/pull/4055> | Desde la 2.0.0, espeak-ng y piper-phonemize ya no vienen incluidos; piper-phonemize es GPL y queda opcional; frente de léxico incluido o fonemas calculados por fuera y pasados en `phoneme_codepoints` o `tokens`. |
| [R20] | k2-fsa, *sherpa-onnx*, `offline-tts-kokoro-model-config.h` (rama `master`, leída el 2026-10-29). <https://github.com/k2-fsa/sherpa-onnx/blob/master/sherpa-onnx/csrc/offline-tts-kokoro-model-config.h> | Campo `lang` para Kokoro ≥ 1.0 (ejemplos `es`, `fr`, `pt`); `data_dir` obsoleto e ignorado desde la 2.0.0 porque «espeak-ng is no longer used». |
| [R21] | k2-fsa, *sherpa-onnx*, `CHANGELOG.md` (leído el 2026-10-29). <https://github.com/k2-fsa/sherpa-onnx/blob/master/CHANGELOG.md> | 1.12.2: «Support extra languages in multi-lang kokoro tts»; 1.13.5: no abortar cuando espeak-ng rechaza la voz; 2.0.0: retiro de espeak-ng y piper-phonemize. |

---

## Anexo A — Ficha TTS del teléfono y bitácora

**Ficha (una vez por teléfono).** Se reutiliza la ficha del
[protocolo de viabilidad](EDGE_VIABILITY_PROTOCOL.md) (Anexo A) y se añade, desde la app de medición (`AR4a`):

- motor por defecto (`getDefaultEngine()`), motores instalados (`getEngines()`) y versión del paquete del motor;
- lista de voces (`getVoices()`) con nombre, `Locale`, `isNetworkConnectionRequired()`, `getQuality()` y
  `getLatency()`;
- resultado de `isLanguageAvailable()` para `es-EC`, `es-US`, `es-419` y `es-ES`;
- si no había voz `es-EC`, el intento de descargarla desde los ajustes del motor y su resultado (`AU-D3`);
- voz elegida según `AU-D3` y el motivo;
- espacio libre en `/data` antes de copiar los pesos de `D1` y `D2`.

Se guarda como `ficha_tts_<telefono>.json` en el directorio de resultados.

**Bitácora (una fila por sesión):** fecha y hora, teléfono, condición, variante (`AU-D3`, cuantización de
`AU-D10`), batería inicial y final, modo avión, estado térmico inicial (`D1`, `D2`), volumen, incidencias y nombre
del CSV exportado.

## Anexo B — Anclas de la prueba de escucha (1–5)

Las puntuaciones 2 (Mediocre) y 4 (Buena) son intermedias entre los descriptores adyacentes.

| Escala | 1 | 3 | 5 |
| :--- | :--- | :--- | :--- |
| Etiqueta (v0.7) | Mala | Regular | Excelente |
| Calidad global (`AU-P4`) | Mala: voz muy artificial, cortes o ruidos que molestan. | Regular: se entiende, con artificialidad o defectos evidentes. | Excelente: voz natural, sin defectos audibles. |
| Facilidad de comprensión (`AU-S2`) | Un estudiante de 12–15 años no seguiría la explicación sin leer el texto. | La seguiría con esfuerzo: ritmo, pausas o pronunciación poco ajustados. | La seguiría sin esfuerzo: ritmo, pausas y pronunciación adecuados. |

## Anexo C — Tipos de notación del corpus `N`

Cada tipo tiene dos ítems, de Matemática o de Ciencias Naturales según corresponda: 12 tipos × 2 = 24 ítems. Los
ítems concretos y sus lecturas esperadas se escriben y congelan en `AR2`. Los códigos curriculares (`M.4.1.10`, 9
apariciones en la muestra) no forman parte de `N`: se registra cómo los lee cada condición en los ítems `L1` y
`L2` (`AU-S9`).

| Tipo | Ejemplo | Texto verbalizado (reglas `3`) | Lectura esperada | Variantes aceptadas |
| :--- | :--- | :--- | :--- | :--- |
| Fracción con barra | `2/3` | 2 tercios | «dos tercios» | «dos sobre tres» |
| Potencia con superíndice | `x²` | x al cuadrado | «x al cuadrado» | «x elevado a dos» |
| Desigualdad estricta | `x < 5` | x menor que 5 | «x menor que cinco» | — |
| Desigualdad no estricta | `x ≥ -2` | x mayor o igual que menos 2 | «x mayor o igual que menos dos» | — |
| Número negativo | `-3` | menos 3 | «menos tres» | «tres negativo» |
| Decimal con coma | `0,75` | 0 coma 75 | «cero coma setenta y cinco» | — |
| Producto con punto medio | `2 · 4` | 2 por 4 | «dos por cuatro» | — |
| Ecuación | `4x - 3 = 9` | 4x menos 3 igual a 9 | «cuatro x menos tres igual a nueve» | «… es igual a nueve» |
| Unidad compuesta | `km/h` | kilómetros por hora | «kilómetros por hora» | — |
| Fórmula química | `CO2` | ce o 2 | «ce o dos» | «dióxido de carbono» |
| Notación científica | `3 × 10⁸` | 3 por 10 a la 8 | «tres por diez a la ocho» | «… elevado a la ocho» |
| Multiplicación con paréntesis | `4(3)` | 4 por, abre paréntesis, 3, cierra paréntesis | «cuatro por, abre paréntesis, tres, cierra paréntesis» | «cuatro por tres», «cuatro multiplicado por tres» |

## Anexo D — Reglas de verbalización de la notación (versión `3`)

Las aplica [`src/shared/verbalization.py`](../prototypes/reference_implementation/src/shared/verbalization.py)
en este orden, con pruebas en `tests/unit/test_verbalize_notation.py`. Salen de los contextos observados en los
12 caminos de la muestra regenerada (2026-10-28). La versión `2` (2026-10-30) cambia solo la regla 8 y la limpieza
final de comas, por acuerdo de los dos integrantes antes de revisar el corpus. La versión `3` (2026-11-03) corrige
lo que encontró la revisión del corpus con las reglas `2`: las reglas 3, 8, 12 y 13 y la limpieza final. Las cifras se dejan como cifras, porque los motores las leen;
las reglas solo cambian los signos y lo que un motor podría deletrear o confundir.

| Orden | Qué cambia | Ejemplo |
| ---: | :--- | :--- |
| 1 | Viñetas al inicio de línea (`-`, `•`, `·`, `✔`, `✓`, `*`) se eliminan. | `- Fuerza neta` → Fuerza neta |
| 2 | Códigos curriculares y siglos en números romanos. | `M.4.1.10` → eme punto 4 punto 1 punto 10; `siglo XIX` → siglo 19 |
| 3 | Unidades (compuestas en cualquier lugar; de una letra y `min`, solo tras una cifra y un espacio), °C y monedas. Tras una cifra, la barra entre dos unidades se lee «por». La abreviatura entre paréntesis que repite una unidad ya escrita se quita. | `7,8 g/cm³` → 7,8 gramos por centímetro cúbico; `15 L/min` → 15 litros por minuto; `20 N` → 20 newtons; `kilogramos (kg)` → kilogramos; `$8` → 8 dólares |
| 4 | Fórmulas químicas con al menos una cifra y solo símbolos de elementos. | `CO2` → ce o 2; `H2O` → hache 2 o |
| 5 | Fracciones numéricas con denominador 2–10; la barra restante es «sobre». | `1/2` → un medio; `3/12` → 3 sobre 12; `x/4` → x sobre 4 |
| 6 | Superíndices y subíndices. | `x²` → x al cuadrado; `10⁸` → 10 a la 8; `a₁` → a 1 |
| 7 | Decimales; los ceros iniciales de la parte decimal se leen uno a uno. | `0,0013` → 0 coma 0 0 13; `-1.5` → menos 1 punto 5 |
| 8 | Pares ordenados e intervalos (dos elementos, cada uno una cifra, una letra o `∞`): «abre paréntesis» o «abre corchete», «coma» entre los elementos, «cierra paréntesis» o «cierra corchete». Después, los paréntesis de una cuenta: pegados a una cifra o a otro paréntesis (multiplicación implícita, «por»), junto a un signo de operación o relación, o con una letra pegada después. Se leen «abre paréntesis… cierra paréntesis», aunque tengan un solo término, y se aplican de adentro hacia afuera. Un paréntesis tras una palabra o con palabras dentro es un comentario y no cambia; tampoco uno pegado a una letra (`mcm(2, 4)`, `f(x)`). | `(3, 4)` → abre paréntesis, 3 coma 4, cierra paréntesis; `[a, +∞)` → abre corchete, a coma más infinito, cierra paréntesis; `4(3)` → 4 por, abre paréntesis, 3, cierra paréntesis; `5(x + 2)` → 5 por, abre paréntesis, x más 2, cierra paréntesis; `-15 ÷ (-3)` → menos 15 entre, abre paréntesis, menos 3, cierra paréntesis; `(3/4)x` → abre paréntesis, 3 cuartos, cierra paréntesis, x; `Paso 2 (x = 7)` → Paso 2 (x igual a 7) |
| 9 | Punto medio: «por» entre operandos; en otro lugar, una pausa. | `m · a` → m por a; `cuadernos · Total` → cuadernos, Total |
| 10 | Operadores y relaciones: `≤ ≥ <= >= ≠ ≈ ± < > = + × ÷ ∞ Δ √ π %`. | `x ≤ 4` → x menor o igual que 4; `≈` → es aproximadamente |
| 11 | Menos: `−` y la raya corta ante una cifra siempre; el guion, salvo entre dos palabras (compuesto). | `x - 2` → x menos 2; `causa-efecto` → causa efecto |
| 12 | Flechas, rayas, guiones bajos, llaves, corchetes y puntos suspensivos. | `→` → entonces; `—` → pausa; `F_neta` → F neta; `{4}` → abre llave, 4, cierra llave; `[ ]` → abre corchete… cierra corchete; `…` → puntos suspensivos |
| 13 | Las siglas `ADN`, `ARN`, `ATP`, `CFC`, `UV`, `ppm` y `pH` se deletrean con el nombre de cada letra; `ONU` se lee como palabra; las demás mayúsculas de énfasis pasan a minúsculas. | `ADN` → a de ene; `pH` → pe hache; `DOS` → dos |

**Límites conocidos:** la `y` variable se escribe igual que la conjunción; `→` se lee siempre «entonces», aunque
en algunas listas signifique «se escribe»; una sigla que no esté en la lista se lee como palabra; las fracciones
con variables se leen con «sobre» y no como un docente podría decirlas («la mitad de x»), por decisión de los dos
integrantes (2026-10-30). La regla 8 no trata los paréntesis de un comentario aunque lleven una cuenta
(`Paso 2 (x = 7)`, `Reemplazamos y por (2x + 1)`), las funciones (`mcm(2, 5, 10)` se lee como la palabra «mcm») ni
una letra pegada (`a(b + c)`; ningún caso en la muestra). En un par, «3 coma 4» puede confundirse con el decimal
3,4; lo delimitan «abre paréntesis… cierra paréntesis». El signo `:` de la división no se lee. Las abreviaturas
de una letra entre paréntesis después de otra palabra (`masa (g)`, `su unidad (N)`) no se expanden, porque suelen ser
variables. La abreviatura compuesta entre paréntesis que repite una unidad ya escrita no se quita: se expande y la
unidad se lee dos veces (`metros por segundo al cuadrado (m/s²)`). Los dos integrantes aceptaron estos dos límites
en la verificación del corpus con las reglas `3` (2026-11-03; `L1-10`, `L1-11` y `L2-11`), porque no cambian el
contenido y afectan por igual a todas las condiciones.

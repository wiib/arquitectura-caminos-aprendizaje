# LLM Bench Collector (MVP)

Proyecto Android Studio que implementa la sección **"Protocolo"** de
`análisis_de_viabilidad_claude.md`: una app prototipo que carga un LLM
on-device, recorre el banco de prompts de matemáticas, instrumenta las
métricas técnicas (TTFT, tokens/s, RAM pico, batería, estado térmico) y
exporta un CSV con una fila por corrida.

Alcance de este MVP (ver conversación): **un modelo, un dispositivo/celda de
la matriz, exportación CSV**. No incluye selector de modelos ni la matriz
completa dispositivo×modelo×cuantización — eso queda en "Próximos pasos"
más abajo.

---

## 0. Lo que este entorno de chat NO pudo hacer (y por qué)

- **No se compiló un .apk aquí.** Este proyecto se generó en un sandbox sin
  Android SDK/NDK ni acceso al repositorio Maven de Google. Tú vas a
  compilar el .apk real en tu propia máquina con Android Studio.
- **No se incluyó el archivo del modelo.** Pesa >2 GB y no se puede
  descargar en este entorno. La sección 2 te explica cómo obtenerlo.
- **Los nombres exactos de la API de LiteRT-LM se verificaron por búsqueda
  web**, no desde documentación cacheada en el entrenamiento del modelo
  (LiteRT-LM y Gemma 4 son posteriores a mi fecha de corte de
  conocimiento). Están correctos hasta donde pude confirmar, pero como el
  propio documento recomienda "reconfirmar justo antes de ejecutar las
  pruebas", revisa la sección 4 ("Antes de compilar: verificar la API")
  antes de dar por buena la primera compilación.

## 1. Requisitos

- Android Studio (Ladybug o más reciente) con JDK 17.
- Un dispositivo Android real de gama Ultra-Budget (o el que hayas
  configurado en `BenchmarkConfig.kt`) con **modo desarrollador y depuración
  USB activados**, o un AVD si vas a usar modalidad `emulador` (recuerda:
  LiteRT-LM **no soporta de forma confiable emuladores** para métricas de
  rendimiento — coincide exactamente con la restricción que ya anticipa el
  documento para esa modalidad).

## 2. Cómo obtener y colocar el modelo (Gemma 4 E2B)

El `BenchmarkConfig.kt` viene configurado para **Gemma 4 E2B** (candidato
Ultra-Budget del documento), en formato `.litertlm` cuantizado INT4,
publicado oficialmente por Google en Hugging Face.

**Opción A — descarga directa (recomendada para empezar rápido):**

1. En tu computadora, instala la CLI oficial: `pip install -U litert-lm`
2. Descarga el modelo:
   ```
   litert-lm run --from-huggingface-repo=litert-community/gemma-4-E2B-it-litert-lm \
     gemma-4-E2B-it.litertlm --prompt="test"
   ```
   Esto descarga el archivo a la caché local de `litert-lm` (usualmente
   bajo tu directorio home). Ubícalo, o descarga el archivo directamente
   desde la página del repo en Hugging Face:
   `https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm`
3. Súbelo al dispositivo con `adb`:
   ```
   adb push gemma-4-E2B-it.litertlm \
     /sdcard/Android/data/com.example.llmbenchcollector/files/models/gemma-4-E2B-it.litertlm
   ```
   (Esa ruta es `getExternalFilesDir("models")` de la app — no necesita
   permisos de almacenamiento porque es almacenamiento específico de la
   app. Si cambiaste el `applicationId`, ajusta la ruta.)

**Opción B — convertir tu propio checkpoint** (por ejemplo si vas a probar
otro modelo de la lista del documento, o una variante fine-tuneada):
```
pip install litert-torch-nightly
litert-torch export_hf --model=<repo_hf_del_modelo> \
  --output_dir=/tmp/modelo_convertido --externalize_embedder
```
Esto genera un `.litertlm` que puedes subir igual que en la Opción A.

Para probar **otros modelos del documento** (Phi-4-mini, Llama 3.2,
Qwen 3.5, etc.), busca si ya existe una versión `.litertlm` en la
comunidad de Hugging Face (`litert-community`), o conviértelo con la
Opción B — LiteRT-LM declara soporte para Gemma, Llama, Phi-4 y Qwen.

### Cambiar a Gemma 4 E4B (u otra variante)

El proyecto ya viene configurado para **Gemma 4 E4B**
(`litert-community/gemma-4-E4B-it-litert-lm`, archivo
`gemma-4-E4B-it.litertlm`, ~3.66 GB — notablemente más pesado que los
~2.58 GB de E2B). Para descargarlo y colocarlo:

```
litert-lm run --from-huggingface-repo=litert-community/gemma-4-E4B-it-litert-lm \
  gemma-4-E4B-it.litertlm --prompt="test"

adb push gemma-4-E4B-it.litertlm \
  /sdcard/Android/data/com.example.llmbenchcollector/files/models/gemma-4-E4B-it.litertlm
```

**Antes de correrlo en un dispositivo Ultra-Budget**: por su tamaño, es muy
probable que `RamPreflightChecker` (ver sección 6) detecte que no cabe y
registre una fila `preflight` en vez de intentar cargarlo — eso es
exactamente el comportamiento esperado, no un error. Si tu intención es
evaluar E4B como candidato de otra gama (Budget/Mid-Range según lo que
diga tu documento para ese modelo), recuerda actualizar también `GAMA` y
`CHIPSET_REFERENCIA` en `BenchmarkConfig.kt` para que coincidan con el
dispositivo real donde lo vayas a correr — esos dos campos describen el
dispositivo, no se infieren del modelo.

Para volver a E2B, `BenchmarkConfig.kt` trae las tres constantes de E2B
comentadas justo debajo de las de E4B — descoméntalas y comenta las de
E4B.

### Cambiar a Llama 3.2 1B Instruct (configuración actual)

El proyecto está configurado ahora para **Llama 3.2 1B Instruct**
(`litert-community/Llama-3.2-1B-Instruct`), candidato Ultra-Budget del
documento — coincide con la `GAMA = "ultra-budget"` ya configurada, así que
no necesitas tocar ese campo.

**Diferencia importante frente a Gemma: el repositorio está bloqueado por
licencia (gated).** A diferencia de `litert-community/gemma-4-*`, no pude
leer el listado de archivos de `litert-community/Llama-3.2-1B-Instruct`
para confirmarte el nombre exacto del `.litertlm` ni su esquema de
cuantización — Hugging Face devuelve error de acceso a menos que hayas
aceptado la *Llama 3.2 Community License* de Meta con una cuenta
autenticada. Antes de descargar:

1. Crea una cuenta en Hugging Face si no tienes una, y genera un token de
   acceso en https://huggingface.co/settings/tokens (basta con permisos de
   lectura).
2. Abre https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct (el modelo
   base de Meta) y acepta la licencia ahí — el acceso se hereda a las
   conversiones de la comunidad como `litert-community/Llama-3.2-1B-Instruct`.
3. En tu computadora, autentícate antes de descargar. `huggingface-cli` está
   **deprecado** — el comando actual es `hf`:
   ```
   pip install -U huggingface_hub
   hf auth login
   ```
   Si en Windows `hf` no se reconoce como comando después de instalar (típico
   problema de PATH), usa el instalador independiente en su lugar, desde
   PowerShell (no `cmd`):
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://hf.co/cli/install.ps1 | iex"
   ```
   y abre una terminal nueva antes de volver a intentar `hf auth login`.
4. **Corrección importante respecto a lo que decía antes esta sección:**
   el segundo argumento de `litert-lm run --from-huggingface-repo=...` (lo
   que aquí llamamos `MODEL_REFERENCE`) **no es un nombre de archivo local
   arbitrario que el comando "resuelve solo"** — en los ejemplos oficiales
   (p. ej. `... gemma-4-E2B-it-litert-lm gemma-4-E2B-it.litertlm ...`) ese
   argumento coincide exactamente con el nombre real del archivo `.litertlm`
   dentro del repositorio. Eso es justo lo que no pude confirmarte para
   `litert-community/Llama-3.2-1B-Instruct`: el repo está gated y me da
   error 401 al intentar leer su listado de archivos, así que no puedo
   verlo por ti.

   **No uses `huggingface-cli download ... --include "original/*"` del
   model card de `meta-llama/Llama-3.2-1B-Instruct`** — ese comando trae el
   checkpoint ORIGINAL de Meta (formato PyTorch: `consolidated.00.pth`,
   `tokenizer.model`, `params.json`), que LiteRT-LM no puede cargar
   directamente; convertirlo a `.litertlm` tú mismo es la "Opción B"
   (mucho más trabajo, con `ai-edge-torch`) y no es necesario para este
   MVP, porque `litert-community` ya publica la versión `.litertlm` lista
   para usar del mismo modelo.

   La forma más simple de evitar tener que adivinar/copiar el nombre exacto
   del archivo es descargar el **repositorio completo** de `litert-community`
   (que solo debería tener el `.litertlm` más un par de archivos de
   metadatos) con el comando actual `hf` (no el deprecado `huggingface-cli`),
   **en una sola línea** — recuerda que en `cmd.exe` de Windows el `\` para
   partir un comando en varias líneas (sintaxis de bash/PowerShell) no
   funciona como continuación de línea, así que si lo usas ahí Windows lo
   trata como un argumento suelto y el comando falla con "Got unexpected
   extra argument", como ya te pasó:
   ```
   hf download litert-community/Llama-3.2-1B-Instruct --local-dir Llama-3.2-1B-Instruct-litertlm
   ```
   Si da error de acceso pese a haber hecho `hf auth login` y aceptado la
   licencia, añade el token explícitamente (genéralo en
   https://huggingface.co/settings/tokens si no lo tienes):
   ```
   hf download litert-community/Llama-3.2-1B-Instruct --local-dir Llama-3.2-1B-Instruct-litertlm --token TU_TOKEN
   ```
   Cuando termine, revisa qué se descargó (en `cmd`: `dir Llama-3.2-1B-Instruct-litertlm`)
   y ahí verás el nombre real del archivo `.litertlm` — ese es el que usarás
   en el paso 5.
5. Sube el archivo descargado y ajusta `MODEL_FILE_NAME` en
   `BenchmarkConfig.kt` para que coincida EXACTAMENTE con el nombre real
   que descargaste (el valor actual, `llama-3.2-1b-instruct.litertlm`, es
   un nombre de trabajo, no confirmado — reemplázalo por el nombre real que
   viste en el paso 4, aquí como ejemplo `NOMBRE-REAL.litertlm`):
   ```
   adb push Llama-3.2-1B-Instruct-litertlm/NOMBRE-REAL.litertlm /sdcard/Android/data/com.example.llmbenchcollector/files/models/NOMBRE-REAL.litertlm
   ```
   (comando en una sola línea, por la misma razón del `\` explicada arriba).
6. Antes de reportar resultados en el estudio, revisa el README/model card
   de `litert-community/Llama-3.2-1B-Instruct` (una vez que puedas acceder)
   para confirmar el esquema exacto de cuantización y actualizar
   `MODELO_CUANTIZACION` en `BenchmarkConfig.kt` — quedó marcado como "sin
   confirmar" a propósito.

Si en cambio quieres **Llama 3.2 3B** (Budget) o **Llama 3.1 8B**
(Mid-Range) — las otras dos variantes que lista el documento para esta
familia — el mismo procedimiento de licencia/autenticación aplica; solo
cambia el repositorio en el comando (`litert-community/Llama-3.2-3B-Instruct`
para 3B) y recuerda que **sí** debes actualizar `GAMA` y
`CHIPSET_REFERENCIA` en ese caso, porque esas variantes corresponden a otra
gama de dispositivo.

## 3. Compilar y correr

1. Abre la carpeta `prototypes/llm_bench_collector/` con Android Studio (`Open`, no
   `Open recent` — es un proyecto nuevo). Si te pregunta por el Gradle
   Wrapper, acepta que lo genere automáticamente.
2. Antes de sincronizar, revisa/edita `app/src/main/java/com/example/llmbenchcollector/BenchmarkConfig.kt`
   con los datos reales de la celda que estás corriendo (gama, modalidad,
   chipset, repeticiones).
3. Sync + Run en el dispositivo conectado.
4. En la app: "Verificar precondiciones" (batería ≥ 95%, modo avión activo,
   modelo presente) → "Iniciar recolección". En Android 13+ te pedirá
   permiso de notificaciones (para ver el progreso mientras corre en
   primer plano) — puedes negarlo, la recolección sigue igual, solo no
   verás la notificación. El log en pantalla muestra TTFT/tokens-s/RAM/
   térmico por cada corrida en tiempo real.
5. Al terminar, "Compartir archivo exportado" abre el Sharesheet de Android
   para mandarlo por Drive/correo/Bluetooth, tal como describe el Paso 9.

### 3.1. Banco de prompts e instrucción de sistema (v9)

`data/PromptBank.kt` contiene los 30 ítems de
`data/prompt_banks/Banco_Prompts_Retroalimentacion_v9.xlsx` (5 categorías × 3 niveles × 2,
36 turnos, currículo EGB Superior) y la instrucción `v9_formas_equivalentes_sin_ejemplo`,
copiados tal cual. Los cambios de la v9 están en la hoja *Cambios v7 → v9*
del Excel y en el
plan del banco v9;
la descripción de la gramática que sigue es la de la v5 y sus límites
cambiaron en la v7 (ver más abajo). Son los mismos que usa el prototipo
([`banco_prompts_retroalimentacion.json`](../edge_feedback_prototype/android/app/src/main/assets/banco_prompts_retroalimentacion.json) y
[`data/TestBanks.kt`](../edge_feedback_prototype/android/app/src/main/java/ec/edu/ucuenca/tesis/edge/data/TestBanks.kt)), así que los CSV de ambas apps son comparables. Si
cambias el banco o la instrucción, cámbialos en los tres lugares y sube
`VERSION_PROMPT`.

Cada turno envía el enunciado, la **respuesta correcta** y el desarrollo
del estudiante en pasos `1)`, `2)`… o preguntas `a)`, `b)`…; el turno 2 de
los multiturno va en una conversación nueva con una línea `Contexto: …`.
La salida es `{"pasos":[{"calc","ok"}],"comentario","veredicto"}` y la
impone una gramática por turno (`inference/OutputGrammar.kt`, a partir de
`PromptItem.estructuras`): GBNF en llama.cpp y regex en LiteRT-LM (JSON
Schema si el motor no acepta la regex). La gramática fija el número de
elementos, corta en el primer paso incorrecto, limita `calc` (80
caracteres) y `comentario` (180), prohíbe `\` y hace que el veredicto sea
coherente con los `ok`; por eso la instrucción quedó en 596 caracteres. La
hoja *Cambios v4 → v5* del Excel explica cada cambio. Para medir la
exactitud del veredicto de un CSV exportado contra el veredicto esperado de
cada turno:

```bash
python prototypes/edge_feedback_prototype/android/tools/evaluar_veredictos.py data/results/llm_bench_collector/llmbench_<fecha>.csv --detalle
```

Límites (iguales en el prototipo, v7): contexto de 1536 tokens y salida de
hasta 768 tokens por turno (`LlmEngineWrapper.CONTEXT_TOKENS` y
`MAX_OUTPUT_TOKENS`). Desde la v7 el modelo no escribe el `veredicto`:
`OutputGrammar.completeVerdict` lo agrega a partir de los `ok` (el mismo
que imponía la gramática) y el CSV guarda el JSON completo como antes.
La gramática limita `calc` a 240 caracteres y
`comentario` a 500, el doble de lo que pide la instrucción (20 y 40
palabras), para no cortar frases; `evaluar_veredictos.py` cuenta las
salidas que llegaron al tope («salida cortada»). Con llama.cpp el prompt de sistema se procesa en la
primera conversación y luego se restaura de la caché, así el prefill solo
procesa el turno; LiteRT-LM 0.18 no ofrece esa función.

### 3.2. Ternary Bonsai 2 2B (GGUF, llama.cpp) — configuración actual

[`prism-ml/Ternary-Bonsai-2-2B-gguf`](https://huggingface.co/prism-ml/Ternary-Bonsai-2-2B-gguf)
(Apache 2.0) tiene pesos ternarios {-1, 0, +1} sobre la arquitectura de
Qwen3.5-2B. LiteRT-LM no lo puede cargar, así que `LlmEngineWrapper` usa
**llama.cpp** cuando `MODEL_FILE_NAME` termina en `.gguf` (y LiteRT-LM
cuando termina en `.litertlm`). El código nativo está en `app/src/main/cpp/`
y es el mismo que el del prototipo.

1. En Android Studio instala **NDK 26.1.10909125** y **CMake 3.22.1**
   (*SDK Manager → SDK Tools*).
2. La primera compilación necesita internet: CMake descarga el fork de
   llama.cpp de PrismML (tag `prism-b10777-e3de715`, ≈ 37 MB, con SHA-256
   verificado). Hace falta el fork porque llama.cpp upstream solo acepta el
   empaquetado `Q2_0`.
3. Descarga `Ternary-Bonsai-2-2B-Q2_0.gguf` (≈ 0.55 GB; no hace falta el
   `mmproj` de visión) y cópialo con
   `adb push Ternary-Bonsai-2-2B-Q2_0.gguf /sdcard/Android/data/com.example.llmbenchcollector/files/models/`.
   `PQ2_0` y `PTQ1_0` también funcionan: cambia `MODEL_FILE_NAME` y
   `MODELO_CUANTIZACION` en `BenchmarkConfig.kt`.
4. Requiere un CPU **ARMv8.2 con dotprod** (Cortex-A55/A75 o posterior).
   En un ARMv8.0 la app se cierra al cargar el modelo.

Corre en CPU con la plantilla ChatML de Qwen3.5 y el razonamiento
(`<think>`) desactivado, con temperatura 0.4, top-p 0.8, top-k 20 y sin
presence penalty. La ficha del modelo recomienda temperatura 0.7 y presence
penalty 1.5, pero en el banco v7 el muestreo actual subió el veredicto de
72 % a 83 % (FINDINGS.md F21 del prototipo); las corridas anteriores al 18
de octubre usan el de la ficha. Gemma (LiteRT-LM) usa el muestreo recomendado por Google
(temperatura 1.0, top-k 64, top-p 0.95); desde la v7 se fija explícitamente
porque el muestreo por defecto del modelo no admite semilla. Repórtalos como
condiciones distintas. Semilla (v7): 42 + (repetición - 1), es decir 42, 43…
(columna `semilla` del CSV); con la semilla fija de la v6 las repeticiones
daban textos idénticos. Para volver a un
modelo `.litertlm`, restaura su bloque comentado en `BenchmarkConfig.kt`.

## 4. API de LiteRT-LM usada (ya confirmada contra la documentación oficial)

`LlmEngineWrapper.kt` usa la API Kotlin estable de LiteRT-LM
(`com.google.ai.edge.litertlm`), verificada línea por línea contra la
[documentación oficial](https://github.com/google-ai-edge/LiteRT-LM/blob/main/docs/api/kotlin/getting_started.md)
después de que la primera versión de este archivo tuviera dos supuestos
incorrectos (detectados por el propio compilador, ver sección 4.1):
`Backend.CPU()` (es una clase que se instancia, no un valor estático),
`ConversationConfig(systemInstruction = Contents.of(texto))` (el parámetro
se llama `systemInstruction`, no `systemMessage`, y espera un `Contents`,
no un `String` plano), y `sendMessageAsync(...)` devuelve `Flow<Message>`
(no `Flow<String>`) — cada `Message` trae el fragmento en `.text`.

### 4.1. Si ves "Internal compiler error... source must not be null"

Ya corregido en este proyecto, pero documentado por si reaparece con otra
librería: Kotlin **2.0.20** tiene un bug real del compilador (K2/FIR),
[KT-83463](https://youtrack.jetbrains.com/issue/KT-83463), que hace
crashear la compilación con `IllegalArgumentException: source must not be
null` al analizar **cualquier** clase Kotlin que haga `override` de un
método de una clase Java de Android (`Application.onCreate()`,
`BroadcastReceiver.onReceive()`, etc.) — no es un error en el código del
proyecto. El fix llegó en Kotlin 2.2.0. Este proyecto ya está fijado en
Kotlin **2.4.20** (`build.gradle.kts` raíz) para evitarlo. Si de todas
formas te aparece:
1. Confirma en `build.gradle.kts` (raíz) que la versión del plugin de
   Kotlin sea >= 2.2.0.
2. `File > Invalidate Caches / Restart` en Android Studio (el compilador
   puede haber cacheado el estado del crash anterior).
3. Borra las carpetas `build/`, `app/build/` y `.gradle/` del proyecto y
   vuelve a sincronizar.

## 5. Limitaciones conocidas de este MVP (documentadas también en el código)

- **`tokens_generados` es una aproximación** (conteo de palabras por
  espacios en blanco), no un conteo real de tokens del tokenizador. Antes
  de reportar tokens/s en el estudio, confirma si la API expone un conteo
  exacto y reemplaza la aproximación en `LlmEngineWrapper.enviarYMedir`.
- **`temp_carcasa_c` queda vacío**: es intencional, ese campo es manual con
  termómetro infrarrojo externo (Paso 6 del protocolo), la app no puede
  medirlo por software.
- **`bateria_corriente_ua` puede venir vacío** en fabricantes que no
  exponen `BATTERY_PROPERTY_CURRENT_NOW` de forma confiable.
- **El orden de las celdas de la matriz no se aleatoriza** porque este MVP
  corre una sola celda por instalación; si extiendes la app para correr
  varios modelos/dispositivos en una sola sesión, implementa la
  aleatorización que pide la sección "Condiciones".
- Backend fijado en `Backend.CPU`. Usar `Backend.GPU` es una optimización
  razonable para Mid-Range, pero requiere una entrada adicional en el
  manifiesto que no confirmé con certeza — revisa la guía oficial de
  LiteRT-LM antes de activarla.

## 6. Qué pasa si el proceso se cierra por falta de RAM o incapacidad de cómputo

Hay tres formas distintas en que el proceso puede morir a mitad de la
recolección, y NO todas se pueden mitigar de la misma manera:

| Causa | ¿Se puede interceptar con código Kotlin/Java? | Mitigación en este proyecto |
| --- | --- | --- |
| `OutOfMemoryError` de la JVM (heap agotado) | Sí, con `try/catch` | `BenchmarkRunner` envuelve `engine.cargar()` y `engine.enviarYMedir()`; si ocurre, se registra una fila de fallo en el CSV en vez de perderse en silencio |
| Crash nativo del motor de inferencia (JNI, `SIGSEGV`/`SIGABRT`) al no caber en RAM | **No** — mata el proceso sin pasar por la JVM | `RamPreflightChecker` evita intentar la carga cuando la RAM disponible es predeciblemente insuficiente (comparando tamaño del modelo vs. `ActivityManager.MemoryInfo`) |
| El sistema operativo mata el proceso (`SIGKILL`) por presión de memoria general, o porque la Activity quedó en segundo plano durante una corrida larga | **No** | La recolección corre en `CollectionService` (Service en primer plano con notificación persistente), que tiene mucha más prioridad ante el *Low Memory Killer* que una Activity en background |

Y para que ninguna de las tres cause pérdida total de la sesión: cada
`RunRecord` se escribe a disco con `IncrementalCsvWriter` **inmediatamente**
después de cada corrida (con `flush()`), no se acumula en memoria hasta el
final. Si el proceso muere, se pierde como máximo la única corrida que
estaba en curso en ese instante exacto — todo lo anterior ya quedó a salvo
en el archivo `llmbench_*.csv` dentro de la carpeta `exports/` del teléfono.

**Qué revisar después de una corrida que se detuvo antes de tiempo:**

1. Abre el CSV parcial: si termina con una fila `categoria_prompt=preflight`
   o `prompt_id=excepcion_durante_carga`/`excepcion_durante_generación`
   (columna `respuesta_generada` empieza con `[FALLO]`), el motivo quedó
   registrado ahí mismo.
2. Si el CSV simplemente termina a mitad de una repetición sin ninguna fila
   de fallo, lo más probable es un crash nativo o un `SIGKILL` del sistema
   — revisa si apareció un archivo `crash_*.txt` en la misma carpeta
   `exports/` del teléfono (lo genera `BenchApplication` para excepciones Java no
   capturadas; **no** se genera para crashes nativos ni SIGKILL, por las
   razones de la tabla de arriba).
3. Revisa Logcat filtrado por el PID de la app en el momento del corte —
   para un crash nativo del motor, ahí sí aparece el stack trace nativo
   aunque la app no haya podido registrarlo por su cuenta.

**Lo que sigue siendo un límite real, no un bug a corregir:** en un
dispositivo Ultra-Budget con 4 GB de RAM, un modelo que efectivamente no
cabe simplemente no va a cargar, sin importar cuánta instrumentación se
agregue. Esto no es una falla del prototipo — es exactamente el resultado
que el documento define como válido para esa celda de la matriz ("los
modelos que no quepan en la RAM disponible... simplemente no se evalúan en
esa celda, y esa ausencia de resultado ya es en sí misma un dato relevante
para la conclusión de viabilidad"). Con estos cambios, esa ausencia queda
ahora *documentada* en el CSV (fila `preflight` o de excepción) en vez de
manifestarse como una app que simplemente desapareció sin dejar rastro.

## 7. Próximos pasos hacia el alcance "Completo"

- Selector de modelo/cuantización en la UI (en vez de `BenchmarkConfig`
  fijo), para no tener que recompilar por cada combinación.
- Persistir `gama`/`modalidad`/`chipset` como configuración editable desde
  la UI en vez de constantes de compilación.
- Ejecutar la segunda cuantización opcional (Q8_0/FP16) en Mid-Range.
- Automatizar el Paso 10 (envío a un modelo juez) como una segunda app o
  script separado que lea el CSV exportado — a propósito NO se integró en
  esta app, para no romper la separación "recolección offline / evaluación
  online" que pide el documento.

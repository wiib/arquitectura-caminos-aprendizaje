# Prototipo Gemma 4 E2B: retroalimentación local en el teléfono

Prototipo del **nivel EDGE** de la arquitectura de caminos de aprendizaje. Es una app Android que ejecuta **Gemma 4 E2B** (mediante **LiteRT-LM**) o **Ternary Bonsai 2 2B** (GGUF, mediante **llama.cpp**) en el propio teléfono, sin internet, y que sirve para:

1. **Probar el flujo del estudiante** con 15 ejercicios de Matemática (EGB Superior) tomados del banco de prompts de retroalimentación. Cada respuesta recibe retroalimentación: una plantilla aprobada por el docente o su reformulación con Gemma, siempre filtrada por guardrails.
2. **Medir la viabilidad de la inferencia local** con el mismo protocolo y las mismas métricas que la app [LLMBenchCollector](../llm_bench_collector/) (TTFT, tokens/s, RAM pico, batería y estado térmico) y exportarlas a CSV.

## Contenido de la carpeta

| Ruta | Qué contiene |
| :--- | :--- |
| [`android/`](android/) | Proyecto Android (Kotlin + Jetpack Compose). Su [README](android/README.md) detalla la implementación y el esquema del CSV. |
| `FINDINGS.md` | Hallazgos de la integración y medición de Ternary Bonsai 2 2B (GGUF ternario) con llama.cpp. |
| `FINDINGS-banco-v9-verificador.md` | Análisis del banco v7, del verificador determinista de pasos y del costo de los tokens forzados por la gramática. |
| `PLAN-banco-v9-verificador.md` | Plan del banco v9 (30 ítems, instrucción v9) y de la condición híbrida `T1-H`, con los ítems nuevos y su progreso. |
| `FINDINGS-latencia-calidad-slm.md` | Hallazgos preliminares de tiempo y calidad del SLM: caché de sistema de dos espacios y motivo v2 de `T1-H`, en el PC, el emulador y el Realme 7. |
| `PLAN-cache-motivo.md` | Plan de la caché de sistema de dos espacios y del motivo v2 (`t1h_comentario_v2`). |
| `PLAN-prompt-correccion.md` | Plan del prompt de corrección (`t1h_comentario_v3`–`v7`): el SLM recibe la línea con error, la anterior y una pista del verificador, y la corrige; el verificador comprueba la corrección. |
| `PLAN-t2-reformulacion.md` | Plan de la reformulación de plantillas en la app (`T2`, `VR9`): código, guardrails y la instrucción v4 aprobada (T2-D14). |
| `PLAN-t2-telefonos.md` | Plan del humo de `T2` en otros teléfonos (POCO X7 Pro y Realme 7), con los pasos para repetirlo. |
| `PLAN-t2-prompt.md` | Ajuste exploratorio del prompt de `T2` en el Galaxy Note 20 Ultra (`v6a`, tope de 60 tokens para Gemma); no se adopta (T2P-D9). Datos en `edge_t2_ajuste_prompt_note20_2026-11-09`, `edge_t2_comprobacion_v6a_note20_2026-11-09` y `edge_t2_tope60_gemma_note20_2026-11-09`. |
| `PLAN-retroalimentacion-servidor.md` | Plan de «Pedir ayuda al modelo»: con internet, el estudiante pide al servidor (BACK → NUBE) que corrija su resolución ([ADR-020](../../docs/08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md), extensión experimental). |
| `PLAN-reformulacion-servidor.md` | Plan de la reformulación en el servidor: con internet, si el modelo local no está listo o su reformulación no se acepta, la app pide la reformulación de la plantilla al servidor dentro de la ventana de 8 s (regla 7 de [ADR-017](../../docs/08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)). |
| `PLAN-preparacion-congelamiento.md` | Plan de lo que falta en la app para congelar el protocolo del teléfono (v0.15): muestreo de Qwen3-1.7B, `VR3`, `VR5` y `VR9`. |
| `PLAN-consumo-material.md` | Plan para que la app reciba los caminos que el docente aprueba en el portal: `.bundle` verificado e instalado en SQLite, código de clase y sincronización descendente; incluye la prueba de extremo a extremo. |
| [`docs/08_adrs/ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md`](../../docs/08_adrs/ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md) | Decisión no adoptada (2026-11-23): Gemma 4 E2B sobre LiteRT-LM como runtime en el dispositivo; no cumplió su criterio de aceptación en la muestra formal del teléfono. El adaptador `LiteRT-LM` queda como instrumento de evaluación (vive en la documentación central `docs/`). |
| [`docs/10_user_interfaces/`](../../docs/10_user_interfaces/) | Especificación de las interfaces del estudiante (app móvil) y del docente (portal web). |

---

## 1. Requisitos

**En la computadora**
- **JDK 17**. Gradle 8.14 no funciona con Java 25 (ver [Solución de problemas](#7-solución-de-problemas)).
- **Android SDK** con la plataforma 36 y *platform-tools* (`adb`). Lo más sencillo es instalar [Android Studio](https://developer.android.com/studio), que trae ambos.
- **NDK 26.1.10909125** y **CMake 3.22.1** (Android Studio → *SDK Manager → SDK Tools*), para compilar llama.cpp.
- **Internet en la primera compilación**: se descarga el fork de llama.cpp de PrismML (≈ 37 MB, versión fijada).
- Unos 3 GB libres para descargar Gemma 4 E2B, o 0,6 GB para Ternary Bonsai 2 2B.

**En el teléfono**
- Android 10 (API 29) o superior con procesador **arm64 ARMv8.2** (Cortex-A55/A75 o posterior); en CPU ARMv8.0 sin `dotprod` (HONOR X7b, Galaxy A21s) instala la variante `-PedgeCpu=armv80`, que carga Bonsai aunque mucho más lento. El emulador no sirve para medir: no da métricas fiables. Desde el 2026-11-23 `minSdk` es 29 (ADR-022: el cifrado del almacenamiento interno solo está garantizado desde Android 10); el Galaxy J4+ (Android 9) ya no instala la app.
- Para que la app active la IA: con Gemma 4 E2B, **RAM total ≥ 4 GB y disponible ≥ 2 GB**; con Ternary Bonsai 2 2B, **RAM total ≥ 3 GB y disponible ≥ 1,5 GB**. En equipos menores la app funciona igual, pero solo con plantillas (para medirlos de todos modos, usa *Cargar de todos modos*).
- Unos **2,6 GB libres** para Gemma 4 E2B o **0,6 GB** para Ternary Bonsai 2 2B.
- Cable USB y **depuración USB** activada.

## 2. Preparar el teléfono

1. Ve a *Ajustes → Acerca del teléfono* y toca 7 veces *Número de compilación* para activar las opciones de desarrollador. El nombre del menú cambia según el fabricante.
2. En *Opciones de desarrollador*, activa **Depuración USB**.
3. Conecta el teléfono y acepta el aviso de huella RSA.
4. Comprueba que la computadora lo detecta:
   ```powershell
   adb devices
   ```
   Debe aparecer el teléfono con el estado `device`. Si `adb` no se reconoce, está en `%LOCALAPPDATA%\Android\Sdk\platform-tools`.

## 3. Compilar e instalar

Desde la carpeta del proyecto Android:

```powershell
cd prototypes\edge_feedback_prototype\android
.\gradlew test          # pruebas de la lógica (modelo de decisión, guardrails, bancos, CSV)
.\gradlew installDebug  # compila e instala la app en el teléfono conectado
.\gradlew installDebug -PedgeCpu=armv80  # para CPU ARMv8.0 sin dotprod (Galaxy J4+, HONOR X7b)
```

En macOS o Linux usa `./gradlew`. La primera compilación descarga las dependencias y tarda varios minutos. Si `gradlew` no encuentra Java, define `JAVA_HOME` con la ruta del JDK 17.

También puedes abrir `prototypes/edge_feedback_prototype/android` en Android Studio y ejecutar la configuración `app`.

## 4. Copiar el modelo al teléfono

El modelo no viene dentro del APK porque pesa ≈ 2,58 GB.

1. Descarga `gemma-4-E2B-it.litertlm` desde [litert-community/gemma-4-E2B-it-litert-lm](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm). Usa el archivo principal, **no** la variante `-web`.
2. **Abre la app una vez**, para que se cree su carpeta en el teléfono.
3. Copia el modelo con adb:
   ```powershell
   adb push gemma-4-E2B-it.litertlm /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/models/
   ```
   La otra opción es copiar el archivo al teléfono y usar *Diagnóstico → Importar .litertlm / .gguf* en la app.
4. Cierra y vuelve a abrir la app. Si el teléfono cumple los umbrales, el modelo se carga solo en segundo plano: primero intenta la GPU y, si falla, usa la CPU. El indicador de la pantalla *Cursos* cambia de *Cargando IA…* a *IA local activa*.

> **La carga puede tardar varios minutos.** En un Realme 7 (MediaTek Helio G95, GPU Mali-G76) la carga en GPU tomó unos 3 min 20 s y el proceso llegó a ≈ 2,1 GB de RAM. No salgas de la app mientras carga.

**Ternary Bonsai 2 2B (opcional).** Descarga `Ternary-Bonsai-2-2B-Q2_0.gguf` (≈ 0,55 GB) de [prism-ml/Ternary-Bonsai-2-2B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-2B-gguf). No hace falta el archivo `mmproj` (visión).

```powershell
adb push Ternary-Bonsai-2-2B-Q2_0.gguf /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/models/
```

Si en la carpeta hay más de un modelo, elige el activo en *Diagnóstico → Modelo* y pulsa *Cargar*. Bonsai corre en CPU con llama.cpp; las filas del CSV llevan su nombre en la columna `modelo`.

## 5. Probar el flujo del estudiante

Las pantallas siguen la maqueta `docs/10_user_interfaces/03_interfaces_mockup.html`:

1. **Inicio de sesión.** Escribe un apodo (opcional) y pulsa **Ingresar**. Por ahora no se piden credenciales.
2. **Cursos.** Por ahora solo **Matemática**. La tarjeta oscura *Continuar* abre la última unidad.
3. **Unidades.** Cada unidad es un camino de aprendizaje. *Ecuaciones de primer grado* es el camino adaptativo de ejemplo (refuerzo y desafío); las otras cuatro agrupan los 15 ejercicios de prueba por tema (`assets/unidades_matematica.json`; la agrupación y los prerrequisitos son una propuesta que debe validar un docente).
4. **Grafo de la unidad.** Los nodos se ordenan de arriba abajo según sus prerrequisitos: hecho (azul con ✓ y estrellas de dominio), actual (anillo), bloqueado (candado), refuerzo (ámbar) y desafío (violeta), que aparecen cuando el motor de adaptación los activa. Toca un nodo para abrir su artefacto.
5. **Artefacto.** Muestra la lección del nodo, si la tiene, y la actividad: elige una opción, pide pistas y pulsa **Comprobar**. La retroalimentación indica su origen, por ejemplo `Gemma 4 E2B en el teléfono · 2310 ms · TTFT 640 ms · p=0.71`, y **Volver al camino** regresa al grafo con el siguiente paso desbloqueado.
6. **Configuración.** Ayuda inteligente en el teléfono, ahorro de batería (ambos fuerzan las plantillas del docente), tamaño de letra, espacio usado, **Desbloquear todos los nodos** (modo de prueba), **Diagnóstico de IA local** y cerrar sesión.

**Por qué a veces no responde Gemma.** El modelo de decisión solo usa Gemma cuando la personalización aporta (`p ≥ 0,60`). Una respuesta correcta a la primera da un `p` bajo y se muestra la plantilla directamente. Para ver a Gemma:
- **Responde mal a propósito.** Las opciones incorrectas tienen una concepción errónea diagnosticada y suelen superar el umbral.
- O ve a *Diagnóstico → Parámetros del experimento* y elige **Siempre inteligente (Gemma)**.
- Desactiva **Presupuesto de 2500 ms** si quieres ver la latencia real. Con el presupuesto activo, si Gemma tarda más, la app muestra la plantilla y la fila del CSV queda con `STATIC_TEMPLATE_FALLBACK` y la regla `R-GD04`.

## 6. Medir la viabilidad (benchmark)

Todo está en **Diagnóstico** (*Configuración → Diagnóstico de IA local*, o toca 7 veces la versión al pie de Configuración).

1. **Celda del experimento.** Elige la **gama** del teléfono (`ultra-budget`, `budget` o `mid-range`) y el número de **repeticiones** (2 por defecto). Modelo, modalidad y chipset se detectan solos.
2. **Precondiciones.** El protocolo exige **batería ≥ 95 %** y **modo avión activo**. Pulsa *Volver a verificar* después de ajustarlas. Si no puedes cumplirlas, *Ignorar precondiciones* corre igual y lo deja registrado en la columna `precondiciones_ok`.
3. **Banco de prompts (protocolo LLMBenchCollector).** Pulsa *Iniciar recolección*. La app hace un warm-up y luego recorre los 30 ítems del banco (36 turnos) por cada repetición: cada turno va en su propia conversación (el segundo turno de los multiturno lleva una línea de contexto) con la salida restringida por gramática, y entre turnos se espera a que el teléfono se enfríe. Con 2 repeticiones son 72 turnos más el warm-up.
4. **Reformulación de plantillas.** Mide el camino que usaría la app real (prompt acotado + guardrails) sobre los 45 casos: 15 ejercicios × 3 opciones.
5. La sección **Registro** muestra cada turno en vivo (TTFT, tokens/s, RAM, estado térmico) y al final aparece un resumen.

> **No salgas de la app ni bloquees el teléfono durante la recolección.** La pantalla queda encendida sola, pero si la app pasa a segundo plano Android puede congelarla o cerrarla. Cada fila se guarda al terminar su turno, así que lo ya medido no se pierde.

### Recuperar los resultados

Desde la raíz del repositorio (el `/.` copia el contenido de la carpeta, no la carpeta):

```powershell
adb pull /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/exports/. data\results\edge_feedback_prototype\
```

| Archivo | Contenido |
| :--- | :--- |
| `edge_bench_banco_<fecha>.csv` | Una sesión del banco de prompts, con una fila por turno. |
| `edge_bench_reformulacion_<fecha>.csv` | Una sesión de reformulación de plantillas. |
| `edge_interactivo.csv` | Cada respuesta dada en los ejercicios y en el camino. Solo en la compilación de depuración (ADR-022, punto 3). |
| `tts_d0_<teléfono>_<fecha-hora>_<sesión>/` | Una sesión de la medición del lector integrado (`D0`, protocolo de síntesis de voz): ficha TTS, CSV de latencia o de archivos, WAV con su `MANIFEST.csv`, bitácora y manifiesto. Ver la [sección 5.5 del README de Android](android/README.md#55-medición-de-voz-d0-lector-integrado). Los WAV no van a git. |

Las **31 primeras columnas son idénticas a las de LLMBenchCollector**, así que puedes juntar los CSV de ambas apps sin transformarlos. Las columnas siguientes agregan el backend, el resultado de los guardrails, el conteo real de tokens del motor, entre otros. El significado de cada una está en el [README del proyecto Android](android/README.md#53-archivos-y-columnas).

## 7. Solución de problemas

| Síntoma | Causa y solución |
| :--- | :--- |
| `Unsupported class file major version 69` en VS Code | La extensión de Gradle está usando Java 25. Indícale el JDK 17 en `.vscode/settings.json` con `"java.import.gradle.java.home": "C:\\Program Files\\Java\\jdk-17"` y recarga la ventana. Desde la terminal no pasa si `JAVA_HOME` apunta al JDK 17. |
| `adb devices` sale vacío | Revisa el cable (que sea de datos), que la depuración USB esté activa y que hayas aceptado el aviso RSA. Prueba `adb kill-server` y vuelve a conectar. |
| La app dice *Solo plantillas* o *IA local no disponible* | Revisa en *Diagnóstico* si el modelo está en la carpeta y si el equipo cumple los umbrales. Usa *Cargar* o *Cargar de todos modos*. Si aparece un error de carga, desactiva *Preferir GPU* para usar la CPU. |
| Tras salir de la app vuelve a *Solo plantillas* | Es el comportamiento diseñado (RF-21): ante presión de memoria en segundo plano la app libera el modelo. Vuelve a cargarlo desde *Diagnóstico*. Durante una recolección no se libera. |
| *Iniciar recolección* no arranca | El modelo no está cargado o fallan las precondiciones. El motivo aparece en un aviso al pie de la pantalla. |
| Las columnas `*_motor` salen vacías | `getBenchmarkInfo()` es una API experimental de LiteRT-LM. El resto de métricas se registra igual. Con un `.gguf` las calcula el puente de llama.cpp. |
| La app se cerraba al recibir retroalimentación con IA | Corregido. Al vencer el presupuesto de 2500 ms la app cerraba la conversación de LiteRT-LM mientras el motor seguía generando. Ahora cancela la generación y espera a que termine antes de liberarla. Además el contexto se fija en 1024 tokens y la salida en 384 por turno (160 en la reformulación). |
| Un turno del banco queda con `Contexto lleno` | La entrada más la salida máxima no caben en el contexto (1536 tokens desde la v7). Con el banco v9 no ocurre; si editas el banco, revisa la prueba `longestTurnFitsTheContext`. |
| La app se cierra al cargar un `.gguf` | El CPU no soporta ARMv8.2 con *dotprod* (requisito de los kernels ternarios). Usa otro teléfono o Gemma 4 E2B. |

## 8. Actualizar el banco de prompts

Los 30 ítems salen de `Banco_Prompts_Retroalimentacion_v9.xlsx`, en la carpeta `data/prompt_banks/`: los 15 de la v7 y 15 nuevos que rompen los atajos de comparar la respuesta final (plan del banco v9). Cada turno trae el enunciado, la respuesta correcta y el desarrollo del estudiante; la columna *Estructura* (`pasos:n` o `preguntas:n`) define la gramática de la salida. Las versiones anteriores quedan en la misma carpeta y no se modifican. Si cambia, regenera el asset, actualiza la copia de LLMBenchCollector (`data/PromptBank.kt`) y vuelve a instalar la app:

```powershell
pip install openpyxl
cd prototypes\edge_feedback_prototype\android
python tools\xlsx_a_banco_prompts.py ..\..\..\data\prompt_banks\Banco_Prompts_Retroalimentacion_v9.xlsx app\src\main\assets\banco_prompts_retroalimentacion.json
.\gradlew test installDebug
```

La instrucción de sistema (`PromptBank.INSTRUCCION_SISTEMA` en `data/TestBanks.kt`) es una copia literal de la hoja *Instrucción de sistema* del Excel y del `PromptBank.kt` de LLMBenchCollector. Si la cambias, cámbiala en los tres lugares y sube `VERSION_PROMPT`, porque TTFT y tokens/s no son comparables entre versiones.

Para medir la calidad del veredicto de una sesión (la tuya o una de LLMBenchCollector) contra el veredicto esperado de cada turno:

```powershell
python tools\evaluar_veredictos.py ..\..\..\data\results\edge_feedback_prototype\edge_bench_banco_<fecha>.csv --detalle
```

Los ejercicios resolubles (`app/src/main/assets/ejercicios_prueba.json`) se enlazan con el banco por el `id` de cada ítem. Si agregas un ítem, agrega también su ejercicio: las pruebas fallan si falta alguno. Las preguntas, distractores y pistas se redactaron para el prototipo y **deben validarlos un docente** antes de usarlos con estudiantes.

# Prototipo Edge: Retroalimentación Local con Gemma 4 E2B (Android)

Prototipo funcional del **nivel EDGE** de la arquitectura: una app Android (Kotlin + Jetpack Compose) que ejecuta **Gemma 4 E2B** en el teléfono mediante **LiteRT-LM**, o **Ternary Bonsai 2 2B** (GGUF) mediante **llama.cpp**, para verificar la respuesta del estudiante con el **mismo system prompt del banco de prompts** (un único prompt en todo el prototipo), con el **modelo de decisión**, los **guardrails deterministas** y la **degradación controlada** de la arquitectura. Sirve para dos fines:

1. **Demostrar** el flujo del estudiante sin internet con los **15 ejercicios de prueba** derivados de los 15 ítems originales del banco (los de la v7, que la `v9` conserva) (actividad → retroalimentación). El camino de ejemplo de ecuaciones se conserva, pero por ahora no se genera un camino completo por tema.
2. **Medir la viabilidad** de la inferencia local (Objetivo específico 1) con **las mismas métricas y el mismo protocolo que [LLMBenchCollector](../../llm_bench_collector/)** (TTFT, tokens/s, RAM pico, batería, estado térmico, warm-up, precondiciones), más el conteo real de tokens del motor y los resultados de guardrails.

---

## 1. Qué implementa

| Componente | Archivo | Requisitos |
| :--- | :--- | :--- |
| Modelos del bundle (espejo de `learning_path_bundle.json`) | `data/BundleModels.kt` | RF-06, RF-13 |
| Bundle de ejemplo (M.4.1.20, 5 nodos, valida contra el JSON Schema) | `assets/bundle_ecuaciones_9no.json` | RF-08 |
| Evaluador, Knowledge Tracing, navegación del DAG | `core/AdaptationCore.kt` | RF-11, RF-15, RF-16, RF-17 |
| Modelo de decisión (puerto 1:1 de `decision_model.py`) | `feedback/FeedbackDecisionModel.kt` | RF-27 |
| Guardrails de la reformulación de T2 (R-GD01 15–40 palabras, R-GD02, R-GD02b, R-GD03, R-GD04, R-GD05) | `feedback/ReformulationGuardrails.kt` | RF-10 |
| Contrato de la reformulación (`TemplateReformulationRequest`, tono, turno) | `feedback/Reformulation.kt` | RF-09, ADR-017 |
| Guardrails de la verificación del banco de T1 (R-GD01, R-GD03, R-GD04, R-GD06, R-GD07) | `feedback/VerificationGuardrails.kt` | RF-10 (solo T1) |
| Servicio de retroalimentación: plantilla inmediata, reformulación y fallback a plantilla | `feedback/FeedbackService.kt` | RF-09, RF-20, RF-26, ADR-017 |
| Perfilador de hardware con umbrales por modelo (Gemma 4 E2B / Bonsai) | `slm/HardwareProfiler.kt` | RF-18, RF-19 |
| Adaptador del modelo local (elige runtime por extensión, contexto y salida acotados, cancelación segura, métricas) | `slm/LocalSlmEngine.kt` | RF-09, RF-21, RNF-01, RNF-03 |
| Runtimes LiteRT-LM (`.litertlm`, GPU → CPU) y llama.cpp (`.gguf`, CPU) | `slm/InferenceRuntime.kt` | RF-09 |
| Gramática de salida del banco (GBNF, regex y JSON Schema por estructura) | `slm/OutputGrammar.kt` | Obj. específico 1 |
| Verificador determinista de pasos y líneas base sin SLM (condición `T1-H`, propuesta) | `verifier/StepVerifier.kt`, `verifier/Expressions.kt`, `verifier/Numbers.kt` | ADR-013, RF-11 |
| Condición `T1-H` en el banco: verificador, comentario del SLM en texto plano y respaldo a `T1` | `verifier/HybridTurn.kt`, `bench/BenchmarkRunner.kt`, `slm/LocalSlmEngine.comment` | ADR-013 |
| Avance rápido del texto forzado por la gramática (opcional, desactivado por defecto) | `src/main/cpp/llama_jni.cpp` (`nativeSetFastForward`) | Obj. específico 1 |
| Puente JNI a llama.cpp (fork de PrismML, tag `prism-b10777-e3de715`) y plantilla ChatML | `src/main/cpp/`, `slm/LlamaCpp.kt` | RF-09 |
| Selección e importación de modelos (`.litertlm` y `.gguf`) | `slm/ModelManager.kt` | — |
| System prompt único (v9) y formato de turno | `data/TestBanks.kt` (`PromptBank.INSTRUCCION_SISTEMA`, `PromptBank.turno`) | Desvía de ADR-003 (ver nota) |
| Banco de prompts del Excel (30 ítems, 5 categorías × 3 niveles × 2; 36 turnos) | `assets/banco_prompts_retroalimentacion.json`, `data/TestBanks.kt` | Obj. específico 1 |
| Ejercicios resolubles derivados de los 15 ítems de la v7 (error del Excel como distractor) | `assets/ejercicios_prueba.json` | RF-11, RF-20 |
| Generador del banco desde el Excel | `tools/xlsx_a_banco_prompts.py` | — |
| Exactitud del veredicto, localización del primer error y línea base textual contra el banco (CSV de ambas apps; `--bancos` evalúa cada versión con su banco) | `tools/evaluar_veredictos.py`, `tools/bancos.py` | Obj. específico 1 |
| Pruebas de las herramientas de evaluación (`python -m unittest discover -s tools -p "test_*.py"`) | `tools/test_*.py` | — |
| Calidad del comentario (rúbrica C1–C4) por corrida | `tools/evaluar_comentarios.py` | Obj. específico 1 |
| **Exploratorio.** Desempeño por ítem y tema: correcciones de `T1-H` v8 según la rúbrica de cinco niveles y reformulaciones aceptadas por ejercicio y tipo de respuesta (solo lee `data/`; fuente de `tab:t11c`) | `tools/desempeno_por_tema.py` | Obj. específico 1 |
| Consolidación y análisis del estudio de viabilidad (VR6): métricas de la §3, IC por *bootstrap*, veredictos de la §5 y `T-11` en una carpeta nueva | `tools/consolidar_viabilidad.py`, `tools/intervalos_viabilidad.py`, `tools/veredictos_viabilidad.py`, `tools/reporte_viabilidad.py`, `tools/umbrales_viabilidad.json` | Obj. específico 1 |
| Umbral mínimo de hardware (§5.2 y §5.3 del protocolo): umbral de activación, condiciones necesarias de CPU, RAM, almacenamiento y Android, y comparación con la puerta de `HardwareProfiler.kt`, desde un `analisis.json` ya generado y el perfil de hardware ([resultado](../../../data/results/edge_viability_2026-11-22/umbral_hardware/README.md)) | `tools/umbral_hardware.py` (pruebas: `tools/test_umbral_hardware.py`) | Obj. específico 1 |
| **Exploratorio.** Banco v9 en el PC con un `.litertlm` (LiteRT-LM de escritorio, requiere `litert-lm`), con el plan de corrida que exporta `StepVerifierTest`; relecturas del prompt de sistema con 1 o 2 espacios de caché; indicadores mecánicos de los comentarios de `T1-H` (`PLAN-cache-motivo.md`) | `tools/pc_banco_litertlm.py`, `tools/simular_cache_sistema.py`, `tools/comparar_comentarios_t1h.py` (pruebas: `tools/test_herramientas_pc.py`) | Obj. específico 1 |
| **Exploratorio.** Pruebas de la versión final del comentario (`t1h_comentario_v8`) en otros teléfonos: ficha, APK según `dotprod`, copia de los modelos con SHA-256, calibración y corrida con Bonsai 2 2B, Gemma y Bonsai 2 4B (`GUIA-pruebas-v8.md`) | `tools/correr_pruebas_v8.sh` | Obj. específico 1 |
| Esquema CSV de LLMBenchCollector (31 columnas) + columnas del prototipo | `metrics/RunRecord.kt` | Obj. específico 1 |
| Batería, estado térmico, metadatos, precondiciones, preflight y pico de RAM | `metrics/DeviceReaders.kt` | Protocolo LLMBenchCollector |
| Celda del experimento (gama, modalidad, chipset, modelo, repeticiones) | `metrics/ExperimentConfig.kt` | Protocolo LLMBenchCollector |
| Protocolo de recolección (warm-up, repeticiones, multiturno, enfriamiento) | `bench/BenchmarkRunner.kt` | Pasos 3–9 de LLMBenchCollector |
| Pantallas: inicio de sesión, cursos, unidades, grafo de la unidad (E-03), artefacto (E-04 a E-06), configuración (E-10) y diagnóstico (E-11) | `ui/Screens.kt` (navegación y componentes), `ui/StudentScreens.kt`, `ui/GraphScreen.kt`, `ui/GraphLayout.kt`, `ui/SettingsScreen.kt`, `ui/DiagnosticsScreen.kt` | `docs/10_user_interfaces/01_student_mobile_app_ui.md` y la maqueta `03_interfaces_mockup.html` |
| Curso de Matemática y sus unidades (caminos como grafo: el bundle de ejemplo y los ejercicios agrupados por tema) | `assets/unidades_matematica.json`, `data/Courses.kt` | RF-08, RF-15, RF-17 |
| Imágenes empaquetadas de los espacios `MEDIA`: lectura de `manifest.json` → `media_assets` y comprobación de tamaño y SHA-256 antes de mostrarlas sin conexión | `data/BundleMedia.kt`, `ui/BlockViews.kt` (`MediaView`) | RF-29, RNF-06, ADR-015 |
| Apertura del `.bundle` aprobado: suma de cada archivo de `manifest.json` → `file_checksums`, rutas seguras, tamaño acotado y reconstrucción del camino desde `graph.json` y `artifacts/` | `data/BundleArchive.kt` | RF-06, RF-14, ADR-002 |
| Instalación atómica en `filesDir/bundles/` (se verifica en un temporal; una versión igual o menor, o un paquete alterado, se rechaza y se conserva la anterior) | `data/BundleStore.kt` | RF-13, RF-14, ADR-002 |
| Índice de caminos instalados: tabla `installed_bundle` de `edge_local.db` (SQLite con `SQLiteOpenHelper`) | `data/InstalledBundleIndex.kt` | RF-13 |
| Sincronización descendente con el código de clase (OkHttp): valida el código, pide `sync/downstream`, descarga y comprueba la suma de cada paquete | `sync/DownstreamSync.kt` | RF-14, D-03, E-01 |
| Pantalla de sincronización (E-09), código de clase en el ingreso (E-01), URL del servidor y código de clase en Configuración (E-10) y camino de ejemplo solo en depuración o Diagnóstico | `ui/SyncScreen.kt`, `ui/StudentScreens.kt`, `ui/SettingsScreen.kt`, `ui/DiagnosticsScreen.kt` | RF-14, RNF-15 |
| Caminos del docente como unidades («De tu docente»), con el avance de cada uno | `data/CourseComposer.kt`, `AppViewModel.kt` | RF-08, RF-13 |
| Nodos de solo lectura (sin pregunta): «Continuar» avanza por el prerrequisito | `core/AdaptationCore.kt` (`advanceWithoutAssessment`), `ui/StudentScreens.kt` | RF-17 |
| HTTP sin cifrar solo en la compilación de depuración; la de entrega exige HTTPS | `res/xml/network_security_config.xml` (`src/main` y `src/debug`) | RNF-14 |
| Pruebas JVM de la lógica pura | `src/test/.../EdgeCoreTest.kt`, `TestBanksTest.kt`, `BundleModelsBlocksTest.kt`, `VisualMathTest.kt`, `BundleMediaTest.kt`, `ReformulationTest.kt`, `BundleArchiveTest.kt`, `BundleStoreTest.kt`, `DownstreamSyncTest.kt` (MockWebServer), `CourseComposerTest.kt`, `ReadingNodeTest.kt`, `AutoSyncPolicyTest.kt`, `PathUpdateTest.kt`, entre otras; 243 pruebas, 0 fallos (2026-11-21, en `main` al integrar `feature/sincronizacion-automatica`; `StepVerifierTest.checksPcHarnessCorrections` se omite si `build/pc/correcciones/` no existe). Instrumentada: `androidTest/.../InstalledBundleIndexTest.kt` (4) | Paridad con `tests/unit` |

**Flujo de una respuesta (desde el 2026-11-07, `VR9`, ADR-017):** evaluación por rúbrica → Knowledge Tracing → decisión del grafo → modelo de decisión (`p ≥ 0.60` → inteligente) → la plantilla del docente, interpolada, aparece de inmediato → en modo inteligente, el modelo local la reformula en segundo plano (`PromptBank.INSTRUCCION_REFORMULACION`, turno `Mensaje del docente / Tono / Intento`, texto plano restringido por gramática, `max_tokens` = 50, temperatura 0,2, presupuesto de 8000 ms) → guardrails de la reformulación → si pasan a tiempo, la reformulación reemplaza a la plantilla con un fundido; si no, la plantilla se queda. Desde el 2026-11-26, si el modelo local no está listo o su reformulación no se acepta y hay internet, la app pide la reformulación al servidor dentro de los mismos 8 s (§4.2). El estudiante nunca ve un texto que no haya pasado los guardrails ni espera al modelo. La plantilla elegida es la primera con valores para todos sus marcadores (`selectTemplate`). La instrucción es `t2_reformulacion_v4` (aprobada el 2026-11-13; hasta el 2026-11-21 se llamaba `t2_reformulacion_v4_borrador`, con el mismo texto), y su SHA-256 lo comprueba `ReformulationTest`.

> **Nota (v6 a v9, revertida el 2026-11-07).** De la v6 a la v9 este flujo *verificaba* la opción elegida con el system prompt del banco, con los guardrails R-GD06 y R-GD07 y un presupuesto de 2500 ms. `D-12` (ADR-017) devolvió la app a la reformulación de plantillas de ADR-003, con los guardrails de la v5 portados a `ReformulationGuardrails` y los límites del contrato. La verificación sigue en el banco de `T1`/`T1-H` (`VerificationGuardrails`, `VerificationInput`).

**Fuera del alcance de este prototipo:** niveles BACK y NUBE (sin internet la cadena real es EDGE → plantilla), la sincronización ascendente (intentos y bandeja de salida), la sincronización con la app cerrada (desviación del agente con Android WorkManager de las vistas C4: la app sincroniza sola solo mientras está a la vista, CM-D11), la base local del perfil y pila de remediación completa (se usa una versión simplificada con `D_max = 2`). La app sí recibe los caminos que el docente aprueba y asigna a su curso (sección 4.1).

---

## 2. Requisitos

- **Android Studio** (Narwhal o posterior) con JDK 17 y SDK 36, más **NDK 26.1.10909125** y **CMake 3.22.1** (*SDK Manager → SDK Tools*) para compilar llama.cpp.
- **Internet en la primera compilación**: CMake descarga el fork de llama.cpp de PrismML (≈ 37 MB, versión y SHA-256 fijados en `src/main/cpp/CMakeLists.txt`). Sin internet, descomprímelo y pasa `-DEDGE_LLAMA_SOURCE_DIR=<carpeta>` en `externalNativeBuild.cmake.arguments`.
- **Teléfono Android 10+ (API 29) arm64 con ARMv8.2 (dotprod)**: Cortex-A55/A75 o posterior. Un CPU ARMv8.0 cerraría la app al cargar un `.gguf`; para esos equipos compila con `-PedgeCpu=armv80` (§4). `minSdk` había bajado de 29 a 28 para medir el Galaxy J4+ (`G-07`), que quedó fuera de la muestra; volvió a 29 el 2026-11-23 porque ADR-022 se apoya en el cifrado del almacenamiento interno, garantizado desde Android 10 (CB-D3).
- Para que el perfilador habilite la IA: con **Gemma 4 E2B**, RAM total ≥ 4 GB y disponible ≥ 2 GB; con **Ternary Bonsai 2 2B**, RAM total ≥ 3 GB y disponible ≥ 1.5 GB (ver §5). En equipos menores la app funciona igual, solo con plantillas; para medirlos de todos modos usa *Cargar de todos modos* en Diagnóstico.
- Espacio libre: **~2.6 GB** para Gemma 4 E2B y **~0.6 GB** para Ternary Bonsai 2 2B.

## 3. Obtener el modelo

La app acepta dos formatos y elige el runtime por la extensión: `.litertlm` → LiteRT-LM y `.gguf` → llama.cpp.

**Gemma 4 E2B.** Modelo oficial (Apache 2.0): [`litert-community/gemma-4-E2B-it-litert-lm`](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm). Descarga el archivo `.litertlm` principal (≈ 2.58 GB; **no** la variante `-web`).

**Opción A — adb (recomendada en desarrollo):**
```bash
adb shell mkdir -p /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/models
adb push gemma-4-E2B-it.litertlm /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/models/
```
(Instala y abre la app una vez antes, para que exista la carpeta.)

**Opción B — en el teléfono:** copia el archivo al teléfono y en la app ve a *Diagnóstico → Importar .litertlm / .gguf*.

*Diagnóstico → Eliminar caché* libera el modelo y borra la caché de la app (archivos de LiteRT-LM, incluidos los `*.xnnpack_cache` que escribe junto al modelo —≈ 1.1 GB con Gemma 4 E2B—, y estado del prompt de sistema de llama.cpp); no borra modelos, CSV ni calibración. No cambia las respuestas: que un mismo turno dé la misma respuesta depende de la semilla, no de la caché.

**Ternary Bonsai 2 2B.** Modelo oficial (Apache 2.0): [`prism-ml/Ternary-Bonsai-2-2B-gguf`](https://huggingface.co/prism-ml/Ternary-Bonsai-2-2B-gguf). Descarga solo el archivo del modelo de lenguaje; el `mmproj` (visión) no se usa. Se recomienda `Ternary-Bonsai-2-2B-Q2_0.gguf` (≈ 0.55 GB), que también corre en llama.cpp upstream; `PQ2_0` (≈ 0.52 GB) y `PTQ1_0` (≈ 0.43 GB) tienen los mismos pesos con otro empaquetado y solo corren en el fork de PrismML (el que trae la app).
```bash
adb push Ternary-Bonsai-2-2B-Q2_0.gguf /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/models/
```
Corre en CPU con la plantilla ChatML de Qwen3.5 y el razonamiento (`<think>`) desactivado, con temperatura 0.4, top-p 0.8, top-k 20 y sin presence penalty. La ficha del modelo recomienda temperatura 0.7 y presence penalty 1.5, pero en el banco v7 el muestreo actual subió el veredicto de 72 % a 83 % y los comentarios completos de 22 % a 39 % (`FINDINGS.md`, F21); la columna `muestreo` del CSV dice con cuál se midió cada fila.

**Qwen3-1.7B.** [`unsloth/Qwen3-1.7B-GGUF`](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF), archivo `Qwen3-1.7B-Q4_0.gguf` (1 056 782 912 bytes, SHA-256 `c876f159…e81c5`; Qwen solo publica Q8_0). Usa la misma plantilla ChatML con el razonamiento desactivado. Cuando la conversación no fija otro muestreo, un archivo cuyo nombre empieza por `qwen3` usa el que recomienda su ficha para el modo sin razonamiento: temperatura 0.7, top-p 0.8, top-k 20 y min-p 0 (`GgufSampling` en `slm/InferenceRuntime.kt`; protocolo del teléfono v0.15, §2.4). La reformulación (`T2`) y la corrección v8 (`T1-H`) fijan su propio muestreo, igual para todos los modelos.

Si hay varios modelos en la carpeta, elige el activo en *Diagnóstico → Modelo* (por defecto, el más grande). Al abrir la app, si el equipo cumple los umbrales del modelo activo, se carga en segundo plano (`.litertlm`: intenta GPU y cae a CPU).

## 4. Compilar y ejecutar

```bash
./gradlew test            # pruebas JVM (modelo de decisión, guardrails, KT, grafo, prompt y calibración)
./gradlew installDebug    # instala en el teléfono conectado
./gradlew installDebug -PedgeCpu=armv80   # misma app con llama.cpp para CPU ARMv8.0 (J4+, HONOR X7b)
```
O abre la carpeta en Android Studio y ejecuta `app`.

> `-PedgeCpu=armv80` compila los kernels de llama.cpp para `armv8-a` sin `dotprod`, de modo que Bonsai cargue
> en CPU ARMv8.0 en lugar de cerrar la app con SIGILL; será mucho más lento (F5, F12). Sin la opción se usa
> `armv8.2-a+dotprod+fp16`, la compilación de todas las mediciones previas. La variante se reconoce en el CSV por
> `llama_system_info` (`DOTPROD = 0`) y en la app por la versión `0.1.0-armv80`. Gemma (LiteRT-LM) no cambia.

> La dependencia `litertlm-android` está fijada en `0.18.0` (compilada con Kotlin 2.4), por lo que el proyecto usa los plugins de Kotlin `2.4.20`. Si cambias la versión de LiteRT-LM, alinea la de Kotlin y registra ambas en la tesis.

### 4.1 Recibir los caminos del portal

1. Arranca el servicio con un host que el teléfono vea: en el emulador basta `--port 8000` (la app usa
   `http://10.0.2.2:8000` por omisión); en un teléfono real, `--host 0.0.0.0 --port 8000` y la IP del computador en
   **Configuración → Servidor**.
2. En el portal, aprueba el camino, crea un curso en **Cursos** y asígnaselo; el portal muestra el código de clase.
3. En la app, escribe ese código al ingresar (o en la pantalla de sincronización). La app sincroniza sola mientras
   está abierta: al abrirla, al volver el internet, al guardar el código y cada 15 minutos (CM-D11); **Sincronizar
   ahora** queda para no esperar. Si llega una versión nueva durante una actividad, la app avisa y la instala
   cuando el estudiante sale de ella. Cada
   camino nuevo aparece como «Verificado ✓» y en la lista de unidades con la etiqueta «De tu docente».

La compilación de depuración admite `http://`; la de entrega solo `https://` (`network_security_config.xml`). En un
teléfono conectado por USB, `adb reverse tcp:8000 tcp:8000` y la dirección `http://127.0.0.1:8000` en Configuración
evitan el firewall del computador; para sincronizar por Wi-Fi o datos móviles desde fuera de la red, ver la
guía del túnel de Cloudflare. Las pruebas completas, con capturas, están en
[`app_consumo_e2e_2026-11-14/`](../../../data/results/app_consumo_e2e_2026-11-14/README.md) (emulador),
`app_consumo_telefono_2026-11-16/` y
`app_consumo_telefono_2026-11-17/` (Realme 7, con
el portal y una imagen) y [`app_sincronizacion_automatica_2026-11-21/`](../../../data/results/app_sincronizacion_automatica_2026-11-21/README.md)
(sincronización automática y actualización durante una actividad); el plan, en `PLAN-consumo-material.md`. Para repetirlas sin
generar un camino con un LLM: `tools/sembrar_borrador_prueba.py` carga un camino ya generado como borrador (el de
prueba o, con un segundo argumento, otro de `data/results/`) y `tools/ui_adb.py` maneja la app por `adb`.

### 4.2 Reformulación en el servidor (regla 7 de ADR-017)

En modo inteligente, si el modelo local no está listo (teléfono no elegible, modelo sin cargar) o su reformulación
falla, vence o no supera los guardrails, y hay internet, código de clase y URL del servidor, la app pide sola la
reformulación de la plantilla a `POST /api/v1/feedback/reformulation`. La plantilla sigue en pantalla con el rótulo
«reformulando en el servidor» y solo se reemplaza si el texto llega dentro de los 8 s desde que se mostró y pasa
`ReformulationGuardrails` en el teléfono. Si el modelo local venció a los 8 s, quedan menos de 1,5 s o falta algo, no
se llama. Con la ayuda inteligente apagada o el ahorro de batería activo nunca se llama, y el benchmark de `T2` no usa
el servidor. Código en `feedback/ServerEscalation.kt`, `sync/ServerReformulationClient.kt` y `AppViewModel.submit`;
pruebas en `ServerReformulationTest.kt`; plan en `PLAN-reformulacion-servidor.md`.

### 4.3 Pedir ayuda al modelo del servidor (ADR-020, extensión experimental)

Tras responder, la retroalimentación muestra «¿Quieres que el modelo revise tu resolución?»: un campo opcional para
el desarrollo, «Usar desarrollo de ejemplo» (en los ejercicios de prueba, el desarrollo del ítem del banco con el mismo
`id`) y **Pedir ayuda al modelo**, que llama a `POST /api/v1/feedback/correction` con el código de clase vinculado.
El botón se habilita solo con una red validada con internet (`ConnectivityMonitor`, permiso `ACCESS_NETWORK_STATE`),
código de clase y URL del servidor; si falta algo, muestra el motivo. El texto recibido se vuelve a validar con
`CorrectionGuardrails` antes de mostrarse. Para probarlo, arranca el servicio como en §4.1 (por ejemplo con
`CLOUD_LLM_MODEL=openai:gpt-6-luna`) y vincula la app a un curso. Código en `sync/ModelHelpClient.kt`,
`sync/ConnectivityMonitor.kt` y `feedback/CorrectionGuardrails.kt`; pruebas en `ModelHelpTest.kt`; plan en
`PLAN-retroalimentacion-servidor.md`.

## 5. Uso para el experimento de viabilidad

### 5.1 Bancos de prueba

- **Banco de prompts** (`assets/banco_prompts_retroalimentacion.json`): los 30 ítems de `Banco_Prompts_Retroalimentacion_v9.xlsx` copiados tal cual: cada turno lleva el enunciado, la respuesta correcta y el desarrollo del estudiante en pasos `1)`, `2)`… o preguntas `a)`, `b)`…; el turno 2 de los multiturno empieza con una línea `Contexto: …`. Además trae *ground truth*, tema de origen, veredicto esperado, resultado correcto, la estructura de cada turno (`pasos:n` o `preguntas:n`) y, desde la v9, el tipo de caso, la forma requerida y los pasos donde se acepta el primer error (plan del banco v9). Las etiquetas de evaluación nunca se envían al modelo. Si cambias el Excel, regenéralo:
  ```bash
  python tools/xlsx_a_banco_prompts.py ../../../data/prompt_banks/Banco_Prompts_Retroalimentacion_v9.xlsx app/src/main/assets/banco_prompts_retroalimentacion.json
  ```
  LLMBenchCollector guarda los mismos ítems en `data/PromptBank.kt`; la prueba `itemsMatchLlmBenchCollector` falla si las copias difieren.
- **Ejercicios de prueba** (`assets/ejercicios_prueba.json`): un ejercicio de opción múltiple por ítem (mismo `id`). El procedimiento erróneo del Excel aparece como distractor con su concepción errónea; en los multiturno se usa el turno que contiene el error. Las preguntas, distractores, pistas y variables de retroalimentación se redactaron para el prototipo (`origin: PROTOTYPE_AUTHORED`): **un docente debe validarlos** antes de usarlos con estudiantes.

### 5.2 Calibración inicial (reparto en la CPU)

El mismo modelo rinde muy distinto según cuántos hilos use y en qué núcleos corran: en un big.LITTLE 4+4, 8 hilos dieron 0.14 t/s y 4 hilos 3.91 t/s (`FINDINGS.md`, F7). Por eso la **primera vez que se carga un modelo en un equipo** la app corre una prueba inicial (*Diagnóstico → Calibración*; también *Calibrar de nuevo*) y guarda la configuración más rápida para ese equipo y ese archivo de modelo (`slm/CpuCalibrator.kt`, `slm/RuntimeTuning.kt`):

1. **Warm-up** con la configuración de referencia (un hilo por núcleo de rendimiento): procesa el prompt de sistema del banco y lo guarda en caché, y trae los pesos del modelo a memoria. No se compara.
2. **Barrido** con el turno de longitud mediana del banco, salida greedy de 32 tokens y el prompt de sistema restaurado de la caché, así el prefill mide solo el turno. Con llama.cpp se prueban: la referencia, los grupos de núcleos más rápidos con los hilos fijados a ellos (y con un núcleo libre para Android y la interfaz) y 2/4/6/8 hilos sin fijar. El mejor prefill y la mejor generación se eligen por separado: cada fase tiene su propio pool de hilos.
3. **Espera activa** entre tokens (`poll` 0 y 100, frente a 50 por defecto) sobre la mejor generación.
4. **Confirmación intercalada** (elegida, referencia, elegida, referencia) para que la térmica no favorezca a quien corrió primero. Se queda la elegida solo si su turno estimado (prefill del turno + 250 tokens generados) es menor; si la referencia varía más de 15 % se avisa que conviene repetir.

Las pruebas que tardan más de 3× la más rápida se cortan. Con LiteRT-LM (Gemma) cada opción —GPU y CPU con distintos hilos— recarga el modelo, se calienta y se mide. Cada prueba queda en `edge_calibracion_<fecha>.csv`, y el banco registra con qué reparto se midió (`n_threads`, `n_threads_batch`, `config_cpu`).

Desde esta versión llama.cpp usa **pools de hilos persistentes** (`nativeConfigure`): antes ggml creaba y destruía los hilos en cada token. Para calibrar sin la interfaz:
```bash
adb shell am instrument -w -e modelo gguf -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#calibration ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
adb logcat -s OnDeviceInference edge_llama
```

### 5.3 Recolección (Diagnóstico)

1. *Celda del experimento*: elige la **gama** del teléfono y las **repeticiones** (por defecto 2, como LLMBenchCollector). Modalidad y chipset se detectan; modelo, parámetros y cuantización salen del nombre del `.litertlm`.
2. *Precondiciones*: batería ≥ 95 % y modo avión activo. Si fallan, *Ignorar precondiciones* corre igual y deja `precondiciones_ok = false` en cada fila.
3. *Banco de prompts*: carga el modelo y pulsa *Iniciar recolección*. Es el protocolo de LLMBenchCollector con la instrucción `v9_formas_equivalentes_sin_ejemplo` (el mismo system prompt que usa la app; banco `Banco_Prompts_Retroalimentacion_v9.xlsx`: los desarrollos por pasos terminan en la línea `Respuesta: …`, que cuenta como el último elemento de `pasos`): `calc` es la operación propia del modelo con su resultado (≤ 15 palabras), `ok` acepta formas equivalentes y métodos válidos salvo que el ejercicio pida una forma, y el `comentario` (≤ 40 palabras) indica, si hay error, el paso, qué hizo mal el estudiante y la forma correcta. La salida del modelo `{"pasos":[{"calc","ok"}],"comentario"}` se impone con una gramática por turno (`slm/OutputGrammar.kt`: GBNF en llama.cpp, regex en LiteRT-LM) que fija el número de elementos, se detiene en el primer paso incorrecto, limita `calc` a 240 caracteres y `comentario` a 500 (el doble de lo pedido, para no cortar frases; si un campo llega al tope la fila se marca en `salida_truncada` y la app muestra la plantilla), prohíbe `\`; el `veredicto` lo agrega el código a partir de los `ok` (`OutputGrammar.completeVerdict`, el mismo que la gramática imponía hasta la v6, con 7–10 tokens menos por turno) y el CSV guarda el JSON completo como antes. Si no hay errores, el comentario es una frase breve. Cada turno va en su propia conversación (contexto 1536, salida ≤ 768 tokens); con llama.cpp el prompt de sistema se procesa una vez y se restaura de la caché, y también el enunciado de los 2 últimos ejercicios (reintentos y otras opciones del mismo ejercicio solo procesan el desarrollo del estudiante; la calibración no lo usa). Semilla del muestreo: 42 + (repetición - 1) en el banco y una nueva en cada intento de la app (columna `semilla`), para que un error del modelo no se repita igual; Gemma usa temperatura 1.0, top-k 64, top-p 0.95. Warm-up (`es_warmup = true`), los 30 ítems (36 turnos) × repeticiones, sin presupuesto de tiempo y con espera de enfriamiento térmico entre turnos (máx. 5 min).
4. *Retroalimentación de los ejercicios*: el camino de producción de la app sobre los 45 casos (15 ejercicios × 3 opciones), como si el estudiante hubiera elegido cada opción. **T2** fuerza la reformulación (plantilla inmediata + reformulación + guardrails + presupuesto de 8000 ms; CSV `edge_bench_ejercicios_*`, `tipo_inferencia = reformulacion_plantilla`). **T0: 45 sin modelo** fuerza la plantilla con el módulo local desactivado y no necesita el modelo cargado (CSV `edge_bench_t0_*`, `tipo_inferencia = ninguna`).
5. **No salgas de la app mientras corre**: la pantalla queda encendida y el modelo no se libera durante la recolección, pero si la app pasa a segundo plano Android puede congelarla.

Cada respuesta interactiva del estudiante también queda registrada con el mismo esquema.

### 5.4 Archivos y columnas

```bash
adb pull /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/exports/
```
- `edge_bench_banco_<fecha>.csv`: una sesión del banco de prompts (una fila por turno).
- `edge_bench_ejercicios_<fecha>.csv`: una sesión de retroalimentación de los ejercicios (flujo de la app).
- `edge_interactivo.csv`: respuestas de los ejercicios y del camino. Solo en la compilación de depuración
  (`InteractionLogPolicy`, ADR-022 punto 3): la de entrega no escribe datos del estudiante fuera del almacenamiento interno.
- `edge_reformulacion_servidor.csv`: (solo en depuración, como el anterior): una fila por reformulación pedida al servidor (regla 7 de ADR-017): actividad,
  intento, fuente y motivo del intento local, presupuesto, resultado (`OK`, `FALLO` o `TARDE`), HTTP, nivel,
  `fuente_feedback`, latencias, modelo, tokens, costo, detalle y texto. `edge_interactivo.csv` sigue registrando el
  intento local.
- `edge_ayuda_modelo.csv` (solo en depuración, como el anterior): una fila por «Pedir ayuda al modelo» (ADR-020): actividad, intento, si hubo desarrollo y si
  era el de ejemplo, resultado, HTTP, nivel, `fuente_feedback`, latencias del servidor y total, modelo, tokens, costo,
  detalle del fallo y texto mostrado. No guarda el desarrollo que escribió el estudiante.
- `edge_calibracion_<fecha>.csv`: una fila por prueba de la calibración (etapa, configuración, hilos y núcleos de cada fase, `poll`, prefill y generación en t/s, turno estimado, estado térmico) y una fila final `elegida`.

Las **31 primeras columnas son idénticas a las de LLMBenchCollector** (`run_id … timestamp_exportacion`), así que los CSV se pueden consolidar directamente. Les siguen columnas propias: `backend, tipo_inferencia, origen, repeticion, opcion_id, respuesta_estudiante_correcta, categoria_feedback, modo_decision, p_score, fuente_feedback, guardrails_ok, regla_guardrail, timeout, texto_mostrado, plantilla_interpolada, tokens_prefill_motor, tokens_decode_motor, prefill_tokens_por_segundo_motor, decode_tokens_por_segundo_motor, ttft_motor_ms, fragmentos_stream, carga_modelo_ms, ram_pico_carga_mb, preflight_ram, precondiciones_ok, json_valido, veredicto_modelo, restriccion_salida, tokens_prefijo_cache, n_threads, llama_system_info, n_threads_batch, config_cpu, semilla, salida_truncada, muestreo, modo_t1, estado_verificador, paso_error_verificador, tokens_forzados_lote, temp_bateria_c, posicion_caso, conmutacion_plantilla_ms` (74 en total; las dos últimas desde el 2026-11-21, `VR5`: posición del caso o ítem en el orden de la sesión y milisegundos hasta que la plantilla estuvo lista).

- `modo_t1` (desde la v9): `T1` en el banco normal; en la condición híbrida `T1-H` (ADR-013), `T1-H_sin_slm` si el verificador dio el turno por correcto y no se llamó al SLM, `T1-H_comentario` si encontró un error y el SLM solo redactó el comentario (`tipo_inferencia = comentario_verificador`), y `T1-H_respaldo_T1` si no pudo decidir y el turno se evaluó como en `T1`. `estado_verificador` y `paso_error_verificador` son el veredicto y el primer error del verificador (`no_verificable` en el respaldo). En `T1-H`, `respuesta_generada` tiene el formato del banco con los pasos del verificador (el motivo en `calc`) y el comentario, así que las herramientas de evaluación la leen igual. Desde `t1h_comentario_v4` (la versión vigente es la v8), en las filas `T1-H_comentario` el verificador comprueba la corrección del SLM (`StepVerifier.checkCorrection`): `guardrails_ok` es `true`, `false` o vacío, y `regla_guardrail` es `correccion_verificada`, `correccion_falsa` o `correccion_no_comprobable`. `texto_mostrado` es lo que vería el estudiante: la corrección del SLM, o, si es falsa, un texto del verificador con la línea y el ancla. En ese caso, `fuente_feedback` es `STATIC_TEMPLATE_FALLBACK`; en los demás, `ON_DEVICE_SLM`. Con la v8, antes de esa comprobación se aplica el guardrail adaptado de `T2` (`HybridTurn.guardrail`): si el comentario sale cortado por el tope de tokens o niega el error, `regla_guardrail` es `R-GD04` o `R-GD03` y también se muestra el texto del verificador. Para comparar versiones, `bankAccuracy` acepta `-e comentario v4…v8`, `-e tokens N`, `-e gramatica sin_latex`, `-e archivo <parte del nombre del modelo>` y `-e temp_max <°C>`. Todas las pruebas del dispositivo aceptan `-e semilla_base N`, que cambia las semillas del banco y de `T2` de 42, 43… a N, N + 1… (`Seeds.base`; la calibración sigue con 42), para repetir una corrida con otras semillas. El comentario original del SLM sigue en `respuesta_generada`.
- `tokens_forzados_lote`: tokens del texto que fija la gramática procesados en un solo `llama_decode` (avance rápido de llama.cpp, desactivado por defecto); vacío sin avance rápido. Están incluidos en `tokens_decode_motor`, así que `decode_tokens_por_segundo_motor` sube con el avance rápido.
- **Columnas previstas** (aún no las escribe la app; las agregan `VR5` y `VR9` del protocolo Edge, para el análisis de `PLAN-edge-analysis.md`): `tarea` (`T0`, `T1`, `T2` o `T3`), `modo_puerta` (`PRODUCCION` o `FORZADA`), `runtime` (`llama.cpp` o `LiteRT-LM`), `bateria_voltaje_mv` y `conmutacion_plantilla_ms` (tiempo hasta mostrar la plantilla cuando el módulo local no responde). Los CSV anteriores se leen sin ellas: la tarea sale de `tipo_inferencia`.

Notas de medición:
- `tokens_generados` y `tokens_por_segundo` mantienen la **aproximación por palabras** de LLMBenchCollector (palabras / tiempo total) para comparar con sus datos. El conteo real del tokenizador va en `tokens_decode_motor` y `decode_tokens_por_segundo_motor` (`BenchmarkInfo` de LiteRT-LM, activado con `ExperimentalFlags.enableBenchmark`).
- `ram_pico_mb` es el PSS total del proceso muestreado cada 200 ms con `Debug.getPss()`. LLMBenchCollector usa `ActivityManager.getProcessMemoryInfo`, que desde Android 10 devuelve valores en caché si se consulta seguido.
- `preflight_ram` registra la estimación de LLMBenchCollector (modelo × 1.6 ≤ RAM disponible) **sin bloquear la carga**: en un Realme 7 la estimación da ≈ 3.9 GB, pero el PSS real con GPU fue ≈ 2.1 GB.
- `json_valido` indica si la respuesta es exactamente el JSON v5 (`pasos` con `calc` y `ok`, `comentario`, `veredicto`); `veredicto_modelo` se lee aunque haya texto alrededor. `restriccion_salida` dice cómo se impuso el formato (`gbnf`, `regex`, `json_schema` o `ninguna`) y `tokens_prefijo_cache` cuántos tokens del prompt de sistema se restauraron de la caché (llama.cpp); `tokens_prefill_motor` no los incluye. La calificación cualitativa contra `ground_truth` sigue siendo el paso 10 (modelo juez), fuera de la app.
- Exactitud del veredicto y % de JSON válido por `version_prompt`, para CSV de esta app o de LLMBenchCollector:
  ```bash
  python tools/evaluar_veredictos.py ../../../data/results/edge_feedback_prototype/edge_bench_banco_*.csv --detalle
  ```
  Línea base v2 (Gemma 4 E2B, Realme 7): 55.6 % de veredictos correctos, 66.7 % de JSON válido.
- Calidad del comentario: `tools/evaluar_comentarios.py` arma un Excel con la rúbrica C1–C4 (paso del error, explicación, forma correcta y sin falsedades) por corrida (`version_prompt` + `muestreo`). C1 y C3 se sugieren automáticamente con el «Comentario esperado» y el «Cálculo correcto esperado» del banco (en el JSON solo como etiquetas de evaluación); C2 y C4 se puntúan a mano en la repetición 1:
  ```bash
  python tools/evaluar_comentarios.py ../../../data/results/edge_feedback_prototype/edge_bench_banco_*.csv --salida evaluacion_comentarios.xlsx
  ```
- Estudio de viabilidad (VR6, `PLAN-edge-analysis.md`): `tools/consolidar_viabilidad.py` lee los CSV, la bitácora y las fichas, calcula las métricas, los IC y los veredictos con los umbrales de `tools/umbrales_viabilidad.json`, y con `--analisis` escribe `T-11` (CSV y Markdown) y `analisis.json` con la procedencia (commit, SHA-256 de cada entrada y de los umbrales). La carpeta no debe existir; un análisis nuevo nunca sobrescribe otro:
  ```bash
  python tools/consolidar_viabilidad.py ../../../data/results/edge_viability_<fecha>/<telefono>/*.csv \
      --bitacora ../../../data/results/edge_viability_<fecha>/<telefono>/bitacora.csv --ficha .../ficha_<device_id>.txt \
      --verificador <export de StepVerifierTest>.csv --analisis ../../../data/results/edge_viability_<fecha>/analisis
  ```
- **Prueba en el dispositivo** (`src/androidTest/.../OnDeviceInferenceTest.kt`): carga los modelos de `files/models` y verifica la gramática, el veredicto y la caché; `bankAccuracy` corre el banco como el botón de la app (warm-up + 36 turnos × `-e repeticiones`, 3 por defecto), escribe el CSV en `files/exports` y deja la exactitud en logcat (etiqueta `OnDeviceInference`). Para comparar variantes sin cambiar la app: `-e muestreo "temperatura,topK,topP,presencePenalty"` y, con otra instrucción copiada a `files/instruccion_prueba.txt`, `-e version <version_prompt>`. `-e modo t1h` corre la condición híbrida `T1-H` (verificador + comentario, `version_prompt = v9_…+t1h_comentario_v1`) y `-e avance true` activa el avance rápido del texto forzado en llama.cpp (`version_prompt` + `+avance_rapido`). Cada prueba abre una pantalla mínima (`DeviceTestActivity`, solo en debug) que mantiene la app en primer plano y la pantalla encendida: sin ella, ColorOS pasa la instrumentación a segundo plano a los ~20 s y la cierra por uso de CPU, y con la pantalla bloqueada congela la app. No uses `connectedAndroidTest`, que desinstala la app y borra los modelos:
  ```bash
  ./gradlew installDebug installDebugAndroidTest
  adb shell am instrument -w -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
  adb shell am instrument -w -e modelo gguf -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#bankAccuracy ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
  adb shell am instrument -w -e modelo gguf -e modo t1h -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#bankAccuracy ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
  ```
- **Humo de `T2`** (`exerciseFeedbackSmoke` y `bundleFeedbackSmoke`): reformula casos reales y deja el CSV en `files/exports`. Copia antes el bundle en `files/`. Argumentos: `-e n <casos>`, `-e t0 true` (sin modelo; solo en `exerciseFeedbackSmoke`), `-e modelo gemma|Bonsai-2-2B`, `-e presupuesto no` (sin el tope de 8 s), `-e gpu true` (LiteRT intenta GPU y, si no carga, CPU; el backend usado queda en el CSV) y `-e orden fijo` (casos en el orden del banco; por defecto, desde el 2026-11-21, aleatorio con la semilla de la sesión, `VR5`; `bankAccuracy` también lo acepta). Son corridas de diagnóstico y no entran en la muestra.
  ```bash
  adb shell am instrument -w -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#exerciseFeedbackSmoke -e n 10 -e modelo gemma -e presupuesto no ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
  adb shell am instrument -w -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#bundleFeedbackSmoke -e bundle <archivo en files/> -e modelo gemma -e presupuesto no ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
  ```
- Con un `.gguf`, `backend` es `CPU` y las columnas `*_motor` las calcula el puente nativo de llama.cpp (tokens reales de prefill y decode y su duración). El muestreo difiere del de Gemma (que usa el del modelo): repórtalo como condición distinta.
- `temp_carcasa_c` queda vacío (termómetro externo), igual que en LLMBenchCollector. `temp_bateria_c` es la temperatura de la batería al cerrar cada fila (`ACTION_BATTERY_CHANGED`, en °C con un decimal; vacío si el teléfono no la informa). No reemplaza a la de la carcasa. El estado térmico de Android (`estado_termico_android`) seguía en `NONE` con la batería a 38–39 °C en el Realme 7, así que esta columna es la que permite ver el calentamiento. `calibration` y `bankAccuracy` aceptan `-e temp_max <°C>`, que espera antes de cargar el modelo a que la batería baje a ese valor (tope de 45 min). Entre casos, la app espera a que el estado térmico vuelva a NONE; en Android < 10 (API < 29), donde no existe, espera a que la batería vuelva a la temperatura del inicio de la sesión + 1 °C, con el mismo tope de 5 min (`VR5`).

**Protocolo sugerido:** por dispositivo (gama baja, media y alta) y backend (GPU y CPU), una sesión del banco con 2–10 repeticiones; reportar mediana y p95 de TTFT, tokens/s del motor, RAM pico, % de JSON válido y, para los ejercicios, % de salidas aprobadas por guardrails.

### 5.5 Medición de voz (`D0`, lector integrado)

Prerrequisito `AR4a` del protocolo de síntesis de voz (§2.6, §8 y
Anexo A; plan en `PLAN-audio-d0-measurement.md`). La sección
*Medición de voz (D0, lector integrado)* de Diagnóstico usa el motor TTS por defecto del teléfono, sin tocar el
flujo del estudiante (código en `tts/` y `ui/TtsSection.kt`).

1. Copia el corpus congelado al teléfono:
   ```bash
   adb push data/results/audio_corpus_congelado_2026-11-04/corpus_congelado.json /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/tts/corpus_congelado.json
   ```
   La app comprueba el SHA-256 de cada texto verbalizado; si alguno no coincide, no deja empezar.
2. Si no hay voz `es-EC`, *Abrir datos de voz del motor* abre los ajustes del motor para intentar la descarga
   (`AU-D3`); al volver, la app registra el resultado.
3. Las candidatas son las voces sin red de la mejor variante de `AU-D3` (protocolo v0.8: `es-EC`; `es-ES`; `es-US` o
   `es-419`; otra `es-*`). Android no informa el género: escucha la frase de prueba con *Escuchar* y elige una voz femenina.
4. Condiciones de inicio (§2.6): modo avión, batería ≥ 50 % y cargador desconectado; fija a mano el volumen y el
   brillo. La app no deja empezar si falla alguna.
5. *Prueba corta* corre 3 síntesis, fuera de la muestra. *Latencia (108)* corre los 36 ítems `L1`, `L2` y `C` × 3
   con `speak()`; *Archivos (60)* sintetiza los 60 ítems con `synthesizeToFile()`. Las dos empiezan con una síntesis
   de calentamiento de la frase de prueba y siguen un orden barajado con la semilla `20261104` (`+1` en archivos).

Cada sesión queda en `exports/tts_d0_<teléfono>_<fecha-hora>_<sesión>[_prueba]/`:

| Archivo | Contenido |
| :--- | :--- |
| `ficha_tts_<teléfono>.json` | Ficha del Anexo A: motor por defecto y su versión, motores instalados, todas las voces (nombre, `locale`, red, instalada, calidad, latencia, características), `isLanguageAvailable()` de `es-EC`, `es-US`, `es-419` y `es-ES`, descarga de `es-EC`, candidatas, voz elegida y motivo, espacio libre en `/data` y `getMaxSpeechInputLength()`. |
| `latencia.csv` | Una fila por síntesis con `speak()`; la primera es el calentamiento (`calentamiento = si`). |
| `archivos.csv` | Una fila por síntesis con `synthesizeToFile()`, con el formato leído de la cabecera del WAV. |
| `audio/<ítem>_r1.wav` y `MANIFEST.csv` | Los WAV y su SHA-256 (`file`, `sha256`, `bytes`), con el formato de la corrida de `N`: `scripts/build_listening_test.py stage` los lee sin cambios. Los WAV no van a git (§8 del protocolo). |
| `bitacora.csv` | La fila de la bitácora del Anexo A (batería y volumen al inicio y al final, modo avión, incidencias). |
| `manifest.json` | Versión de la app, semilla, SHA-256 del corpus, conteo de resultados y SHA-256 de cada archivo salvo los WAV. |

Columnas comunes de los dos CSV: `telefono, motor, motor_version, voz, variante, red_requerida, calidad_declarada,
latencia_declarada, reglas`. Después, `item_id, categoria, repeticion, orden`, el SHA-256 y los caracteres del texto
enviado, `resultado` (`ok`, `error`, `timeout` tras 5 min o `too_long` si supera `getMaxSpeechInputLength()`),
`codigo_error` (el de `onError()`; `-1` sin motor, `-2` detenida con `onStop()`, `-100` `setVoice()` falló, `-101`
la llamada no se aceptó) y los milisegundos desde la llamada hasta `onBeginSynthesis()`, `onStart()` (solo en
latencia: es `AU-P7`) y `onDone()`, con la frecuencia, el formato y los canales de `onBeginSynthesis()`. En
`archivos.csv` siguen `archivo, sha256, bytes, wav_formato, wav_bits, wav_frecuencia_hz, wav_canales, duracion_s,
pcm16`; `build_listening_test.py stage` solo acepta `pcm16 = si`.

### 5.6 Kokoro-82M (`D1`)

Prerrequisito `AR4b` del protocolo de síntesis de voz (plan en
`PLAN-audio-kokoro-android.md`). Usa sherpa-onnx **1.13.8**, la
última versión que incluye espeak-ng (`AU-D10`), aprobada **solo para la evaluación**. La tarea `downloadSherpaOnnx`
descarga `app/libs/sherpa-onnx-1.13.8.aar` del release de GitHub y comprueba su SHA-256 antes de compilar; el AAR no
se versiona.

1. Descarga `kokoro-multi-lang-v1_0.tar.bz2` del release `tts-models` de sherpa-onnx, extráelo y prepara los pesos:
   ```bash
   python tools/preparar_kokoro.py --paquete <ruta>/kokoro-multi-lang-v1_0.tar.bz2 --dir <ruta>/kokoro-multi-lang-v1_0
   ```
   El script comprueba el SHA-256 del paquete, escribe `pesos.json` con el SHA-256 de cada archivo e imprime los
   `adb push` a `files/kokoro/` (`model.onnx`, `voices.bin`, `tokens.txt`, `espeak-ng-data/` y `pesos.json`).
2. En Diagnóstico, *Kokoro-82M (D1)*: *Verificar pesos y corpus* comprueba cada SHA-256 y lee el corpus congelado
   (el mismo de la sección 5.5).
3. Elige `es` o `es-419` y pulsa *Escuchar la frase de prueba* para decidir la variante (`AU-D11`).
4. Condiciones (§2.6): modo avión, batería ≥ 95 %, cargador desconectado.
5. *Factor (6)* sintetiza 2 ítems `L1`, 2 `L2` y 2 `C` y muestra la mediana del factor de tiempo real en `L1` y `L2`;
   si supera 1,0, se avisa al autor antes de seguir. *Archivos (3)* es la prueba corta de archivos. *Latencia (108)* y
   *Archivos (60)* son las sesiones de la muestra.

Cada sesión queda en `exports/tts_d1_<teléfono>_<fecha-hora>_<sesión>/`: `ficha_kokoro_<teléfono>.json` (versión de
sherpa-onnx, paquete y SHA-256, pesos verificados y su tamaño, `lang`, `sid` 28, hilos, división del texto, dos cargas
con su tiempo y RAM pico, estado térmico inicial), `kokoro.csv`, `audio/` y `MANIFEST.csv` en las de archivos,
`bitacora.csv` y `manifest.json`. Columnas de `kokoro.csv`: `telefono, motor, modelo, voz, lang, hilos, reglas,
division, item_id, categoria, repeticion, orden, calentamiento, texto_sha256, caracteres, fragmentos,
fragmento_mas_largo, resultado, error, ms_hasta_primera_muestra, ms_sintesis, duracion_audio_s, factor_tiempo_real,
ram_pico_mb, estado_termico, frecuencia_hz, archivo, sha256, bytes`. La latencia (`AU-P7`) es el tiempo hasta el primer
bloque de audio del primer fragmento; el factor de tiempo real (`AU-P11`) es `ms_sintesis` / duración del audio.

**Resultado en el Realme 7 (2026-11-05):** Kokoro se ejecuta, pero no cumple `AU-G6`: factor de tiempo real 1,609
(mediana en `L1` y `L2`) y RAM pico 1 466 MB. El autor decidió no evaluar la calidad de `D1`, así que *Latencia (108)*
y *Archivos (60)* no se corrieron (`audio_d1_prueba_2026-11-05/`).

## 6. Impacto en la arquitectura vigente (decisión cerrada: ADR-008 no adoptado)

Gemma 4 E2B **no cumple** varias metas definidas para llama.cpp + GGUF de ~1.1 GB:

| Meta vigente | Gemma 4 E2B (datos publicados por Google, Samsung S26 Ultra) |
| :--- | :--- |
| RNF-04: pesos ≤ 1.2 GB | Archivo de ≈ 2.58 GB |
| RNF-03: RAM pico ≤ 1.2 GB | ≈ 1.73 GB en CPU; ≈ 0.68 GB en GPU |
| ADR-003: RAM ≥ 3 GB, disponible ≥ 1.5 GB | Se recalibró a ≥ 4 GB / ≥ 2 GB como punto de partida |
| RNF-01 (hasta 2026-11-07): TTFT ≤ 1.5 s | 0.3 s GPU / 1.8 s CPU en un equipo tope de gama; en gama media será mayor. Desde ADR-017, RNF-01 pide la plantilla de inmediato y la reformulación completa en ≤ 8 s; la app aún usa 2 500 ms hasta `VR9`. |
| RF-09: runtime llama.cpp | LiteRT-LM (llama.cpp también admite Gemma 4 en GGUF) |

Ver `docs/08_adrs/ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md`: no adoptado el 2026-11-23, porque Gemma 4 E2B no cumplió su criterio de aceptación en la muestra formal del protocolo del teléfono v1.0 (`data/results/edge_viability_2026-11-22/analisis_consolidado_con_gpu/`), ni en CPU ni en GPU. Las metas de la tabla siguen vigentes y no se ajustaron con mediciones: ninguna celda activó el módulo.

## 7. Limitaciones conocidas

- El proyecto se escribió sin poder compilarse en el entorno de generación (sin acceso a Google Maven). La API de LiteRT-LM usada (`Engine`, `EngineConfig`, `Backend.GPU()/CPU()`, `ConversationConfig`, `Contents.of`, `SamplerConfig`, `sendMessageAsync`) sigue la guía oficial de Kotlin; si una versión cambia nombres o paquetes, los ajustes se concentran en `slm/LocalSlmEngine.kt`.
- El PSS se muestrea cada 200 ms con `Debug.getPss()`: es la memoria del proceso completo, no solo del modelo.
- `getBenchmarkInfo()` es API experimental de LiteRT-LM: si una versión la cambia, las columnas `*_motor` quedan vacías sin afectar al resto.
- A diferencia de LLMBenchCollector, la recolección no corre en un servicio en primer plano: hay que mantener la app abierta.
- Al expirar el presupuesto de tiempo se cancela la recolección y se cierra la conversación; conviene verificar en el dispositivo que el runtime nativo detiene la generación.
- En el prototipo la procedencia de cada mensaje (fuente, latencia, `p`) se muestra bajo la retroalimentación para la validación; en la app final solo aparece en modo diagnóstico.

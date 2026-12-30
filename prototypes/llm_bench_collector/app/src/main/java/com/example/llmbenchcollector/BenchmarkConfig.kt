package com.example.llmbenchcollector

/**
 * Parámetros que identifican la celda de la matriz "dispositivo x modelo x
 * cuantización x modalidad" que se está corriendo en ESTE dispositivo/AVD.
 *
 * El documento no automatiza la asignación de gama/modalidad (depende de en
 * qué equipo físico o AVD se instale la app), así que el investigador edita
 * estos campos a mano antes de instalar la APK en cada dispositivo, y vuelve
 * a compilar. Es deliberadamente explícito en vez de "mágico": cada archivo
 * exportado queda ya etiquetado con la celda correcta de la matriz.
 */
object BenchmarkConfig {

    // --- Identificación de la celda (ver "Diseño" y "Dispositivos Utilizados") ---
    // IMPORTANTE: GAMA/CHIPSET_REFERENCIA describen el DISPOSITIVO donde
    // corre la app, no el modelo — no los cambies solo porque cambiaste de
    // modelo. Sí actualízalos si al pasar a Gemma 4 E4B (~3.66 GB en disco,
    // notablemente más pesado que E2B) también cambiaste a un dispositivo
    // de otra gama para esta celda de la matriz.
    const val GAMA = "budget" // "ultra-budget" | "budget" | "mid-range"
    const val MODALIDAD = "emulador" // "real" | "emulador"
    const val CHIPSET_REFERENCIA = "POCO C85" // solo metadato descriptivo

    // --- Identificación del modelo evaluado ---
    // Llama 3.2 1B Instruct (litert-community/Llama-3.2-1B-Instruct),
    // candidato Ultra-Budget del documento ("Llama 3.2 1B/3B" →
    // Ultra-Budget/Budget). Se usa la variante -Instruct (no la base) porque
    // el caso de uso es retroalimentación conversacional, no completado de
    // texto libre.
    //
    // ADVERTENCIA — a diferencia de los modelos Gemma, el repositorio de
    // Llama en Hugging Face está BLOQUEADO POR LICENCIA (gated): no pude
    // leer su listado de archivos para confirmar el nombre exacto del
    // .litertlm ni su esquema de cuantización, porque el acceso exige haber
    // aceptado la Llama 3.2 Community License de Meta con una cuenta
    // autenticada. Ver README.md ("Cómo obtener el modelo — Llama") para
    // los pasos exactos de autenticación antes de descargar.
    // const val MODELO_NOMBRE = "Qwen3-1.7B_dynamic_wi4b32_afp32.litertlm"
    // const val MODELO_PARAMETROS = "1.7B" // confirmado por el nombre del modelo; Meta no publica un desglose "efectivo" distinto como en Gemma E2B/E4B
    // Esquema de cuantización SIN CONFIRMAR para este repositorio
    // específico — verifica el README/model card real de
    // litert-community/Llama-3.2-1B-Instruct una vez que puedas acceder
    // (tras autenticarte y aceptar la licencia) y ajusta este valor antes
    // de reportarlo en el estudio.
    // const val MODELO_CUANTIZACION = "INT4"

    // Ternary Bonsai 2 2B (prism-ml/Ternary-Bonsai-2-2B-gguf, Apache 2.0):
    // pesos ternarios {-1, 0, +1} sobre la arquitectura de Qwen3.5-2B. Es un
    // .gguf, así que LlmEngineWrapper lo corre con llama.cpp (fork de
    // PrismML) en CPU, no con LiteRT-LM. Los tres archivos de lenguaje tienen
    // los mismos pesos y solo cambia el empaquetado; si cambias de archivo,
    // ajusta también la cuantización (PQ2_0 ~2.20 bpw, PTQ1_0 ~1.83 bpw).
    const val MODELO_NOMBRE = "Ternary Bonsai 2 2B"
    const val MODELO_PARAMETROS = "1.88B (modelo de lenguaje; base Qwen3.5-2B)"
    const val MODELO_CUANTIZACION = "Ternario {-1,0,+1} Q2_0 (~2.33 bpw) GGUF (prism-ml, llama.cpp PrismML)"

    // const val MODELO_NOMBRE = "Gemma 4 E4B"
    // const val MODELO_PARAMETROS = "4B efectivos (ver ficha del modelo para el detalle de parámetros totales)"
    // const val MODELO_CUANTIZACION = "INT4 (verificar esquema exacto en la ficha del modelo)"

    // const val MODELO_NOMBRE = "Gemma 4 E2B"
    // const val MODELO_PARAMETROS = "2B efectivos (5.1B totales, PLE)"
    // const val MODELO_CUANTIZACION = "INT4 dynamic_wi4_afp32 (litert-community)"

    // Nombre del archivo .litertlm dentro de
    // context.getExternalFilesDir("models"). Ver README.md ("Cómo obtener
    // el modelo") para instrucciones de descarga/push con adb.
    //
    // NOMBRE DE ARCHIVO SIN CONFIRMAR: no pude ver el listado de archivos
    // del repositorio gated para verificar el nombre exacto. A diferencia
    // de lo que se pensó en un principio, el comando de descarga NO lo
    // resuelve solo: el argumento MODEL_REFERENCE de `litert-lm run
    // --from-huggingface-repo=...` debe coincidir exactamente con el
    // nombre real del archivo dentro del repo. Ver README.md ("Cambiar a
    // Llama 3.2 1B Instruct", paso 4) para cómo obtener ese nombre real
    // desde el listado de archivos en huggingface.co una vez autenticado,
    // y cambia este valor para que coincida exactamente con él.
    // const val MODEL_FILE_NAME = "Qwen3-1.7B_dynamic_wi4b32_afp32.litertlm"
    // .gguf → llama.cpp; .litertlm → LiteRT-LM (ver LlmEngineWrapper).
    const val MODEL_FILE_NAME = "Ternary-Bonsai-2-2B-Q2_0.gguf"
    // const val MODEL_FILE_NAME = "gemma-4-E4B-it.litertlm"
    // const val MODEL_FILE_NAME = "gemma-4-E2B-it.litertlm"

    // --- Repeticiones (ver "Número de Ejecuciones") ---
    // 10-20 en real; 3 alcanza en emulador según el documento. Se deja en 10
    // por defecto para que una primera corrida de prueba no tome horas;
    // súbelo a 15-20 para la recolección final aprovechando que es
    // desatendida.
    const val N_REPETICIONES = 2

    // Umbral de enfriamiento: además de esperar a "estado_termico_android ==
    // NONE", se limita la espera máxima para no bloquear la app
    // indefinidamente si el SO nunca reporta NONE.
    const val COOLDOWN_MAX_ESPERA_MS = 5 * 60 * 1000L // 5 minutos

    // Precondiciones (ver "Condiciones" > "Del dispositivo o AVD")
    const val BATERIA_MINIMA_PCT = 95

    // Hilos de CPU de llama.cpp (solo .gguf). 0 = uno por núcleo de
    // rendimiento (CpuInfo.performanceCores). Fíjalo solo para re-medir, p. ej.
    // 8 en el Poco X7 Pro (FINDINGS.md F13). El valor usado se exporta en la
    // columna n_threads.
    const val LLAMA_N_THREADS = 0
}

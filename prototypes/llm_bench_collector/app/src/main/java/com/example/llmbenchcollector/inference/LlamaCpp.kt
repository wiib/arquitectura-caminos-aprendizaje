package com.example.llmbenchcollector.inference

/**
 * Declaraciones JNI de app/src/main/cpp/llama_jni.cpp (llama.cpp, fork de PrismML, para modelos GGUF).
 * El mismo puente nativo existe en el prototipo (`prototypes/edge_feedback_prototype/android`); solo cambia el paquete de esta clase.
 */
internal object LlamaCpp {

    init {
        System.loadLibrary("edge_llama")
    }

    /** Recibe cada fragmento de texto como bytes UTF-8 completos. Devuelve false para detener la generación. */
    fun interface TokenCallback {
        fun onToken(utf8: ByteArray): Boolean
    }

    // Índices del arreglo que devuelve nativeSend.
    const val R_STATUS = 0
    const val R_PROMPT_TOKENS = 1
    const val R_GENERATED_TOKENS = 2
    const val R_PREFILL_US = 3
    const val R_DECODE_US = 4
    const val R_CACHED_TOKENS = 5

    // Valores de R_STATUS.
    const val STATUS_END_OF_TURN = 0L
    const val STATUS_MAX_TOKENS = 1L
    const val STATUS_CANCELLED = 2L
    const val STATUS_STOPPED = 3L
    const val STATUS_CONTEXT_FULL = -1L
    const val STATUS_DECODE_ERROR = -2L
    const val STATUS_TOKENIZE_ERROR = -3L
    const val STATUS_GRAMMAR_ERROR = -4L

    /** Carga el modelo y crea el contexto. Devuelve 0 si falla (ver [nativeLastError]). */
    @JvmStatic external fun nativeLoad(path: String, nCtx: Int, nThreads: Int): Long

    /**
     * Reparte la inferencia en la CPU con pools de hilos propios: [nThreads] hilos en los núcleos [mask] para la
     * generación y [nThreadsBatch] en [maskBatch] para el prefill (bit i = CPU i; 0 = sin restricción), con espera
     * activa [poll] (0–100) entre cálculos. Sin llamarla, ggml crea y destruye los hilos en cada token. Devuelve 0 si
     * aplicó (ver [nativeLastError]). La calibración del prototipo la usa; aquí se declara para que el puente nativo
     * siga siendo idéntico en ambas apps (RegisterNatives exige que exista).
     */
    @JvmStatic external fun nativeConfigure(handle: Long, nThreads: Int, nThreadsBatch: Int, mask: Long, maskBatch: Long, poll: Int): Int

    /**
     * Nueva conversación: arma el muestreo (temperature ≤ 0 = greedy) y deja pendiente el bloque de sistema
     * ([ChatMl.system]). Si es el mismo texto que la conversación anterior, el próximo envío lo restaura de la caché.
     */
    @JvmStatic external fun nativeReset(
        handle: Long, system: ByteArray, temperature: Float, topK: Int, topP: Float, minP: Float, presencePenalty: Float,
        seed: Int,
    ): Int

    /**
     * Agrega [utf8] (ya con la plantilla de chat) al contexto y genera hasta [maxTokens], restringido por la gramática
     * GBNF [grammar] (null = sin restricción). Los primeros [exerciseBytes] bytes son el enunciado del ejercicio
     * ([ChatMl.exercisePrefixBytes]; 0 = sin caché por ejercicio): si se procesó hace poco con el mismo sistema, se
     * restaura de la caché y solo se procesa el resto. Bloquea hasta terminar.
     */
    @JvmStatic external fun nativeSend(
        handle: Long, utf8: ByteArray, exerciseBytes: Int, maxTokens: Int, grammar: ByteArray?, callback: Any,
    ): LongArray

    /**
     * Avance rápido del texto forzado por la gramática (desactivado por defecto). Lo usa el prototipo; aquí se declara
     * para que el puente nativo siga siendo idéntico en ambas apps (RegisterNatives exige que exista). Con él activo,
     * nativeSend devuelve en el índice 6 los tokens forzados procesados en lote.
     */
    @JvmStatic external fun nativeSetFastForward(handle: Long, enabled: Boolean)

    /** Pide detener la generación o el prefill en curso; nativeSend retorna poco después. */
    @JvmStatic external fun nativeCancel(handle: Long)

    @JvmStatic external fun nativeFree(handle: Long)

    @JvmStatic external fun nativeLastError(): String

    /** Características de CPU que detectó ggml (NEON, DOTPROD…), útil para el registro del experimento. */
    @JvmStatic external fun nativeSystemInfo(): String
}

/**
 * Plantilla ChatML de Qwen3.5 (la que trae el GGUF de Ternary Bonsai 2 2B) con el razonamiento desactivado:
 * equivale a enable_thinking = false (bloque <think> vacío al inicio de cada respuesta). El bloque de sistema va
 * aparte para que el puente nativo lo guarde en caché: la parte fija siempre al inicio y la variable al final.
 */
object ChatMl {
    private const val ASSISTANT_NO_THINKING = "<|im_start|>assistant\n<think>\n\n</think>\n\n"

    fun system(text: String): String = "<|im_start|>system\n${text.trim()}<|im_end|>\n"

    fun firstTurn(user: String): String = "<|im_start|>user\n${user.trim()}<|im_end|>\n$ASSISTANT_NO_THINKING"

    /** El token de fin de turno del asistente no se decodifica al generar, por eso se agrega aquí. */
    fun nextTurn(user: String): String = "<|im_end|>\n" + firstTurn(user)

    /** Fin del enunciado en el formato de turno del banco (PromptBank.turno): lo que sigue es del estudiante. */
    const val EXERCISE_END = "Desarrollo del estudiante:\n"

    /**
     * Bytes UTF-8 del enunciado al inicio de [turn] (hasta [EXERCISE_END] inclusive), que el puente nativo guarda en
     * caché por ejercicio; 0 si el turno no tiene ese formato.
     */
    fun exercisePrefixBytes(turn: String): Int {
        val end = turn.indexOf(EXERCISE_END)
        return if (end < 0) 0 else turn.substring(0, end + EXERCISE_END.length).toByteArray(Charsets.UTF_8).size
    }
}

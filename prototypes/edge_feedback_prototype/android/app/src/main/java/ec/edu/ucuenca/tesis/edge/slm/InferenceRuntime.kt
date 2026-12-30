package ec.edu.ucuenca.tesis.edge.slm

import ec.edu.ucuenca.tesis.edge.BuildConfig
import android.util.Log
import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.Conversation
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import com.google.ai.edge.litertlm.ExperimentalApi
import com.google.ai.edge.litertlm.Message
import com.google.ai.edge.litertlm.MessageCallback
import com.google.ai.edge.litertlm.ResponseFormat
import com.google.ai.edge.litertlm.SamplerConfig
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

/** Muestreo común a ambos runtimes. presencePenalty solo lo aplica llama.cpp. */
data class Sampling(
    val temperature: Double,
    val topK: Int,
    val topP: Double,
    val presencePenalty: Double = 0.0,
) {
    /** Columna muestreo del CSV, p. ej. "t0.7 k20 p0.8 pp1.5" (pp solo si se aplica). */
    val label: String
        get() = "t$temperature k$topK p$topP" + if (presencePenalty > 0) " pp$presencePenalty" else ""
}

/**
 * Semilla del muestreo de cada conversación. Con una semilla fija, el mismo turno da siempre la misma respuesta (y el
 * mismo error); por eso la app usa una semilla nueva en cada intento y el banco una por repetición (reproducible, pero
 * cada repetición es una muestra distinta). La repetición 1 conserva la semilla anterior (42).
 * [base] solo cambia en las pruebas del dispositivo (-e semilla_base), para repetir una corrida con otras semillas; la
 * calibración sigue usando [BASE].
 */
object Seeds {
    const val BASE = 42

    @Volatile var base: Int = BASE

    fun forRepetition(repetition: Int): Int = base + maxOf(repetition - 1, 0)

    fun random(): Int = kotlin.random.Random.nextInt(1, Int.MAX_VALUE)
}

/** Cómo se restringió la salida de un turno (columna restriccion_salida del CSV). */
object ConstraintMode {
    const val GBNF = "gbnf"
    const val REGEX = "regex"
    const val JSON_SCHEMA = "json_schema"
    const val NONE = "ninguna"
}

internal data class SendResult(val error: String?, val engine: EngineBenchmark?, val constraintMode: String? = null)

/** Una conversación abierta en un runtime. */
internal interface RuntimeSession : AutoCloseable {
    /**
     * Bloquea hasta que el motor nativo termina de generar (nunca antes): así cerrar la sesión después es seguro.
     * [constraint] restringe el formato de la salida (null = texto libre). onDelta recibe cada fragmento nuevo y
     * devuelve false para detener la generación.
     */
    fun send(prompt: String, constraint: OutputConstraint?, onDelta: (String) -> Boolean): SendResult

    /** Pide detener la generación en curso (presupuesto de tiempo); [send] retorna poco después. */
    fun cancel()

    /** true si el motor nativo terminó: solo entonces se puede liberar. */
    fun awaitIdle(timeoutMs: Long): Boolean
}

internal interface InferenceRuntime : AutoCloseable {
    val backend: String
    /** Hilos de CPU de la inferencia; null si el runtime no los expone (LiteRT-LM). */
    val threads: Int? get() = null
    /** Características de CPU con que se compiló el motor (llama_print_system_info); null si no aplica. */
    val systemInfo: String? get() = null
    /** Reparto en la CPU para la UI y el CSV (CpuConfig.label / LiteRtChoice.label). */
    val configLabel: String
    /** Muestreo que se usa cuando la conversación no pide otro. */
    val defaultSampling: Sampling
    /**
     * [sampling] = null usa el muestreo por defecto del runtime; [seed] es la semilla de esta conversación;
     * [cacheExercise] guarda en caché el enunciado del ejercicio (solo llama.cpp; LiteRT-LM no lo permite).
     */
    fun openSession(systemInstruction: String, sampling: Sampling?, maxOutputTokens: Int, seed: Int, cacheExercise: Boolean): RuntimeSession
}

// ------------------------------------------------------------------------------------------- LiteRT-LM

/** Gemma 4 E2B (.litertlm) con LiteRT-LM. */
@OptIn(ExperimentalApi::class)
internal class LiteRtRuntime private constructor(
    private val engine: Engine,
    val choice: LiteRtChoice,
) : InferenceRuntime {

    override val backend: String get() = choice.backend
    override val threads: Int? get() = choice.threads
    override val configLabel: String get() = choice.label
    override val defaultSampling: Sampling get() = DEFAULT_SAMPLING

    /** Primer formato de restricción que aceptó el motor (se recuerda para no repetir intentos fallidos). */
    @Volatile var acceptedConstraint: String? = null

    companion object {
        /**
         * Muestreo recomendado por Google para Gemma. Se fija explícitamente porque el del modelo no admite semilla:
         * con él, el mismo turno daba siempre la misma respuesta.
         */
        val DEFAULT_SAMPLING = Sampling(temperature = 1.0, topK = 64, topP = 0.95)

        /** Cambiar el backend o los hilos exige crear el motor de nuevo (recargar el modelo). */
        fun load(model: File, choice: LiteRtChoice, cacheDir: String, maxNumTokens: Int): LiteRtRuntime {
            val backend = if (choice.isGpu) Backend.GPU() else Backend.CPU(threadCount = choice.threads)
            val engine = Engine(
                EngineConfig(modelPath = model.absolutePath, backend = backend, maxNumTokens = maxNumTokens, cacheDir = cacheDir)
            )
            engine.initialize()
            return LiteRtRuntime(engine, choice)
        }
    }

    override fun openSession(
        systemInstruction: String, sampling: Sampling?, maxOutputTokens: Int, seed: Int, cacheExercise: Boolean,
    ): RuntimeSession {
        val s = sampling ?: DEFAULT_SAMPLING
        return LiteRtSession(this) { structured ->
            engine.createConversation(
                ConversationConfig(
                    systemInstruction = Contents.of(systemInstruction),
                    samplerConfig = SamplerConfig(topK = s.topK, topP = s.topP, temperature = s.temperature, seed = seed),
                    maxOutputToken = maxOutputTokens,
                    enableResponseFormat = structured,
                )
            )
        }
    }

    override fun close() = engine.close()
}

/**
 * Usa el callback de LiteRT-LM y no el Flow: cancelar el Flow NO detiene la generación nativa (su awaitClose
 * está vacío), y cerrar la conversación mientras el motor sigue escribiendo en ella cerraba la app.
 * LiteRT-LM 0.18 no permite guardar el estado tras el prompt de sistema: cada conversación lo procesa de nuevo.
 */
@OptIn(ExperimentalApi::class)
private class LiteRtSession(
    private val runtime: LiteRtRuntime,
    private val newConversation: (structured: Boolean) -> Conversation,
) : RuntimeSession {
    private var conversation: Conversation? = null
    private var structured = false
    @Volatile private var idle = CountDownLatch(0)
    @Volatile private var stopRequested = false

    private class Attempt(val failure: Throwable?, val produced: Boolean)

    override fun send(prompt: String, constraint: OutputConstraint?, onDelta: (String) -> Boolean): SendResult {
        // Formatos a probar en orden: regex (equivale a la GBNF) y JSON Schema (sin parada en el primer error ni
        // veredicto coherente); si el motor rechaza ambos antes de generar, texto libre.
        val formats = if (constraint == null) listOf(ConstraintMode.NONE to null) else {
            val all = listOf(
                ConstraintMode.REGEX to ResponseFormat.regex(constraint.regex),
                ConstraintMode.JSON_SCHEMA to ResponseFormat.json(constraint.jsonSchema),
                ConstraintMode.NONE to null,
            )
            all.dropWhile { runtime.acceptedConstraint != null && it.first != runtime.acceptedConstraint }
        }
        var last: Attempt? = null
        for ((mode, format) in formats) {
            val wantStructured = format != null
            if (conversation == null || structured != wantStructured || last != null) {
                conversation?.close()
                conversation = newConversation(wantStructured)
                structured = wantStructured
            }
            val attempt = run(conversation!!, prompt, format, onDelta)
            last = attempt
            if (attempt.failure == null || attempt.produced || stopRequested) {
                if (constraint != null && attempt.failure == null) runtime.acceptedConstraint = mode
                return finish(attempt, mode.takeIf { constraint != null })
            }
        }
        return finish(last!!, ConstraintMode.NONE)
    }

    private fun run(c: Conversation, prompt: String, format: ResponseFormat?, onDelta: (String) -> Boolean): Attempt {
        val done = CountDownLatch(1)
        idle = done
        stopRequested = false
        var failure: Throwable? = null
        var produced = false
        val callback = object : MessageCallback {
            override fun onMessage(message: Message) {
                produced = true
                if (stopRequested || onDelta(message.toString())) return
                // Se cancela desde otro hilo: este es el hilo del motor y cancelProcess() podría esperarlo.
                stopRequested = true
                Thread({ runCatching { c.cancelProcess() } }, "litertlm-cancel").start()
            }
            override fun onDone() = done.countDown()
            override fun onError(throwable: Throwable) {
                failure = throwable
                done.countDown()
            }
        }
        try {
            if (format != null) c.sendMessageAsync(prompt, callback, emptyMap(), responseFormat = format)
            else c.sendMessageAsync(prompt, callback)
        } catch (t: Throwable) {
            failure = t
            done.countDown()
        }
        done.await()
        return Attempt(failure, produced)
    }

    private fun finish(attempt: Attempt, mode: String?): SendResult {
        if (stopRequested) return SendResult(null, null, mode) // detención pedida: no es un error
        val error = attempt.failure?.let { it.message ?: it.toString() }
        val bench = if (error == null) runCatching { conversation?.getBenchmarkInfo() }.getOrNull()?.let {
            EngineBenchmark(
                prefillTokens = it.lastPrefillTokenCount,
                decodeTokens = it.lastDecodeTokenCount,
                prefillTokensPerSecond = it.lastPrefillTokensPerSecond,
                decodeTokensPerSecond = it.lastDecodeTokensPerSecond,
                ttftMs = (it.timeToFirstTokenInSecond * 1000).toLong(),
            )
        } else null
        return SendResult(error, bench, mode)
    }

    override fun cancel() {
        stopRequested = true
        runCatching { conversation?.cancelProcess() }
    }

    override fun awaitIdle(timeoutMs: Long): Boolean = idle.await(timeoutMs, TimeUnit.MILLISECONDS)

    override fun close() {
        if (!awaitIdle(0)) {
            cancel()
            if (!awaitIdle(CLOSE_WAIT_MS)) return // sigue generando: no se libera (evita use-after-free)
        }
        conversation?.close()
    }

    private companion object { const val CLOSE_WAIT_MS = 10_000L }
}

// ------------------------------------------------------------------------------------------- llama.cpp

/**
 * Muestreo por defecto de cada GGUF, elegido por el nombre del archivo (protocolo del teléfono v0.15, §2.4). Solo se usa
 * cuando la conversación no pide otro: la reformulación (T2) y la corrección v8 (T1-H) fijan el suyo, igual para todos.
 */
object GgufSampling {
    /**
     * Ternary Bonsai 2 sin razonamiento. La ficha del modelo recomienda temperatura 0.7 y presence penalty 1.5, pero en el
     * banco v7 (corridas E0 y E1, FINDINGS.md F21) temperatura 0.4 sin presence penalty subió el veredicto de 72 % a 83 %
     * y los comentarios completos de 22 % a 39 %, con 3.5 % más de tiempo: la penalización castigaba repetir los números
     * que el comentario debe copiar y la gramática ya impide los bucles.
     */
    val BONSAI = Sampling(temperature = 0.4, topK = 20, topP = 0.8)

    /**
     * Qwen3 en modo sin razonamiento: temperatura 0.7, top-p 0.8, top-k 20 y min-p 0, los que recomienda su ficha
     * (huggingface.co/Qwen/Qwen3-1.7B, «Best Practices», consultada el 2026-11-21). min-p ya es 0 en [LlamaRuntime].
     */
    val QWEN3 = Sampling(temperature = 0.7, topK = 20, topP = 0.8)

    /** Qwen3 si el archivo empieza por «qwen3» (p. ej. Qwen3-1.7B-Q4_0.gguf); si no, el de Bonsai. */
    fun forModel(fileName: String): Sampling =
        if (fileName.trim().lowercase().startsWith("qwen3")) QWEN3 else BONSAI
}

/** GGUF (Ternary Bonsai 2, Qwen3) con llama.cpp (fork de PrismML) en CPU. */
internal class LlamaRuntime private constructor(
    private val handle: Long,
    private val nCtx: Int,
    override val systemInfo: String,
    override val defaultSampling: Sampling,
) : InferenceRuntime {

    override val backend = "CPU"
    private val sending = AtomicBoolean(false)
    private var closed = false

    /** Reparto vigente en la CPU; se cambia con [configure] sin recargar el modelo. */
    lateinit var config: CpuConfig
        private set

    override val threads: Int get() = config.threads
    override val configLabel: String get() = config.label

    /** Avance rápido del texto forzado por la gramática ([LlamaCpp.nativeSetFastForward]); solo entre conversaciones. */
    var fastForward = false
        set(value) {
            check(!sending.get()) { "No se puede cambiar durante una inferencia" }
            LlamaCpp.nativeSetFastForward(handle, value)
            field = value
        }

    /** Crea los pools de hilos de [c]. Solo entre conversaciones (LocalSlmEngine lo llama con el motor bloqueado). */
    fun configure(c: CpuConfig) {
        check(!sending.get()) { "No se puede reconfigurar durante una inferencia" }
        val rc = LlamaCpp.nativeConfigure(handle, c.threads, c.threadsBatch, c.mask, c.maskBatch, c.poll)
        check(rc == 0) { LlamaCpp.nativeLastError().ifBlank { "No se pudo aplicar ${c.label}" } }
        config = c
        Log.i(TAG, "Reparto en CPU: ${c.label}")
    }

    companion object {
        /** Muestreo de Ternary Bonsai 2 ([GgufSampling.BONSAI]); el de cada modelo cargado es [defaultSampling]. */
        val DEFAULT_SAMPLING = GgufSampling.BONSAI

        /** Hilos fijos para re-medir (p. ej. 8 en el Poco X7 Pro, FINDINGS.md F13); 0 = un hilo por núcleo de rendimiento. */
        const val THREADS_OVERRIDE = 0

        /** Reparto sin calibrar: un hilo por núcleo de rendimiento en ambas fases, sin fijar núcleos. */
        fun defaultConfig(): CpuConfig = CpuConfig.both(if (THREADS_OVERRIDE > 0) THREADS_OVERRIDE else CpuInfo.performanceCores())

        fun load(model: File, nCtx: Int, config: CpuConfig = defaultConfig()): LlamaRuntime {
            // Antes de tocar LlamaCpp: su init carga la biblioteca y en una CPU sin dotprod la app se cerraría.
            // La compilación -PedgeCpu=armv80 no usa dotprod (486bb37): ahí la comprobación no aplica.
            CpuInfo.ggufUnsupportedReason(BuildConfig.LLAMA_REQUIRES_DOTPROD)?.let { throw IllegalStateException(it) }
            val handle = LlamaCpp.nativeLoad(model.absolutePath, nCtx, config.threads)
            check(handle != 0L) { LlamaCpp.nativeLastError().ifBlank { "No se pudo cargar ${model.name}" } }
            val systemInfo = LlamaCpp.nativeSystemInfo().trim()
            Log.i(TAG, "${model.name}: ${Runtime.getRuntime().availableProcessors()} núcleos | $systemInfo")
            return LlamaRuntime(handle, nCtx, systemInfo, GgufSampling.forModel(model.name)).also { r ->
                runCatching { r.configure(config) }.onFailure { t ->
                    r.close()
                    throw t
                }
            }
        }

        private const val TAG = "edge_llama"
    }

    override fun openSession(
        systemInstruction: String, sampling: Sampling?, maxOutputTokens: Int, seed: Int, cacheExercise: Boolean,
    ): RuntimeSession {
        val s = sampling ?: defaultSampling
        LlamaCpp.nativeReset(
            handle, ChatMl.system(systemInstruction).toByteArray(Charsets.UTF_8), s.temperature.toFloat(), s.topK,
            s.topP.toFloat(), 0f, s.presencePenalty.toFloat(), seed,
        )
        return LlamaSession(maxOutputTokens, cacheExercise)
    }

    override fun close() {
        if (closed || sending.get()) return // LocalSlmEngine no libera durante una inferencia (mutex)
        closed = true
        LlamaCpp.nativeFree(handle)
    }

    private inner class LlamaSession(private val maxOutputTokens: Int, private val cacheExercise: Boolean) : RuntimeSession {
        private var firstTurn = true

        override fun send(prompt: String, constraint: OutputConstraint?, onDelta: (String) -> Boolean): SendResult {
            val text = if (firstTurn) ChatMl.firstTurn(prompt) else ChatMl.nextTurn(prompt)
            // Solo el primer turno de la conversación puede salir de la caché (después el contexto ya tiene historial).
            val exerciseBytes = if (firstTurn && cacheExercise) ChatMl.exercisePrefixBytes(text) else 0
            firstTurn = false
            sending.set(true)
            val r = try {
                LlamaCpp.nativeSend(
                    handle, text.toByteArray(Charsets.UTF_8), exerciseBytes, maxOutputTokens,
                    constraint?.gbnf?.toByteArray(Charsets.UTF_8),
                    LlamaCpp.TokenCallback { bytes -> runCatching { onDelta(String(bytes, Charsets.UTF_8)) }.getOrDefault(false) },
                )
            } finally {
                sending.set(false)
            }
            val error = when (r[LlamaCpp.R_STATUS]) {
                LlamaCpp.STATUS_CONTEXT_FULL ->
                    "Contexto lleno: ${r[LlamaCpp.R_PROMPT_TOKENS]} tokens de entrada + $maxOutputTokens de salida superan $nCtx"
                LlamaCpp.STATUS_DECODE_ERROR -> "llama_decode falló"
                LlamaCpp.STATUS_TOKENIZE_ERROR -> "No se pudo tokenizar el mensaje"
                LlamaCpp.STATUS_GRAMMAR_ERROR -> "La gramática GBNF no es válida"
                else -> null
            }
            val prefillUs = r[LlamaCpp.R_PREFILL_US]
            val decodeUs = r[LlamaCpp.R_DECODE_US]
            val bench = if (error == null) EngineBenchmark(
                prefillTokens = r[LlamaCpp.R_PROMPT_TOKENS].toInt(),
                decodeTokens = r[LlamaCpp.R_GENERATED_TOKENS].toInt(),
                prefillTokensPerSecond = if (prefillUs > 0) r[LlamaCpp.R_PROMPT_TOKENS] * 1e6 / prefillUs else 0.0,
                decodeTokensPerSecond = if (decodeUs > 0) r[LlamaCpp.R_GENERATED_TOKENS] * 1e6 / decodeUs else 0.0,
                ttftMs = prefillUs / 1000,
                cachedPrefixTokens = r[LlamaCpp.R_CACHED_TOKENS].toInt(),
                forcedTokens = if (fastForward) r.getOrNull(LlamaCpp.R_FORCED_TOKENS)?.toInt() else null,
            ) else null
            return SendResult(error, bench, if (constraint != null) ConstraintMode.GBNF else null)
        }

        override fun cancel() = LlamaCpp.nativeCancel(handle)

        override fun awaitIdle(timeoutMs: Long): Boolean {
            val deadline = System.currentTimeMillis() + timeoutMs
            while (sending.get()) {
                if (System.currentTimeMillis() >= deadline) return false
                Thread.sleep(20)
            }
            return true
        }

        override fun close() {} // el contexto se vacía al abrir la siguiente sesión (nativeReset)
    }
}

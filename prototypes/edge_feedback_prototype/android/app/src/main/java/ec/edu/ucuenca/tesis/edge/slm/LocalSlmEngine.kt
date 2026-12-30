package ec.edu.ucuenca.tesis.edge.slm

import android.content.Context
import android.os.Debug
import android.os.SystemClock
import com.google.ai.edge.litertlm.ExperimentalApi
import com.google.ai.edge.litertlm.ExperimentalFlags
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.metrics.RamPeakMonitor
import ec.edu.ucuenca.tesis.edge.metrics.RamPreflightChecker
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import java.io.File

/**
 * Adaptador del modelo local. Elige el runtime por la extensión del archivo:
 *  - .litertlm → LiteRT-LM (Gemma 4 E2B), intenta GPU (OpenCL) y cae a CPU.
 *  - .gguf     → llama.cpp, fork de PrismML (Ternary Bonsai 2 2B), en CPU.
 * La interfaz hacia el resto del motor es la misma: [verify] recibe un turno en el formato del banco (ejercicio,
 * respuesta correcta y desarrollo) y devuelve el JSON del único system prompt (PromptBank.INSTRUCCION_SISTEMA)
 * + métricas. La usan el banco de prompts, la calibración y la retroalimentación de la app.
 *
 * - Carga perezosa en background. Mide tiempo y pico de RAM de la carga.
 * - Una inferencia a la vez (Mutex). Cada [verify] abre una conversación nueva para no acumular contexto
 *   ([conversation] admite varios turnos si se necesitan).
 * - Contexto acotado a [CONTEXT_TOKENS] y salida a [MAX_OUTPUT_TOKENS]: cada turno cabe por construcción y un
 *   modelo que no cierra su JSON no crece sin límite.
 * - Salida del banco restringida por gramática ([OutputConstraint]): GBNF en llama.cpp, regex o JSON Schema en
 *   LiteRT-LM. En llama.cpp el prompt de sistema se procesa una vez y se restaura de la caché en cada conversación.
 * - Presupuesto de tiempo opcional (RNF-01 / R-GD04) y tope de palabras. Al vencer, se cancela la generación
 *   nativa y se ESPERA a que termine antes de cerrar la conversación (cerrarla mientras el motor seguía
 *   escribiendo cerraba la app).
 * - Activa ExperimentalFlags.enableBenchmark para leer el conteo real de tokens de prefill/decode en LiteRT-LM;
 *   llama.cpp los cuenta en el puente nativo.
 * - release() se invoca ante presión de memoria (RF-21) y deja el motor en modo degradado.
 * - Al cargar aplica la calibración guardada para este equipo y este modelo ([TuningStore], [CpuCalibrator]): el
 *   reparto en la CPU en llama.cpp; el backend y los hilos en LiteRT-LM. Sin calibración usa los valores por defecto.
 */
@OptIn(ExperimentalApi::class)
class LocalSlmEngine(private val context: Context) {

    companion object {
        /**
         * Contexto total. Desde la v5 cada turno va en su propia conversación: instrucción (~300 tokens en la v7) +
         * turno (≤ ~140) + salida máxima caben con holgura (prueba longestTurnFitsTheContext). v6: 1024.
         */
        const val CONTEXT_TOKENS = 1536
        /**
         * Salida máxima por turno: cubre el JSON más largo que permite la gramática v7 (4 elementos con calc ≤ 240
         * y comentario ≤ 500 caracteres ≈ 1 600 caracteres ≈ 650 tokens), así nunca corta antes que la gramática.
         * v6: 512.
         */
        const val MAX_OUTPUT_TOKENS = 768
        /** Salida máxima del comentario de T1-H: ~500 caracteres (tope de la gramática) son ~200 tokens. */
        const val COMMENT_MAX_TOKENS = 256
        /**
         * Muestreo de T2, igual para todos los modelos (protocolo Edge §2.4): la temperatura la fija el contrato
         * (0,2 por defecto, ≤ 0,4); top-k 40 y top-p 0,95 son los mismos en ambos runtimes.
         */
        val REFORMULATION_SAMPLING = Sampling(temperature = 0.2, topK = 40, topP = 0.95)
        /** Espera máxima a que el motor confirme una cancelación antes de declararlo inutilizable. */
        private const val CANCEL_WAIT_MS = 15_000L

        fun isGguf(file: File) = file.name.endsWith(".gguf", ignoreCase = true)
    }

    enum class Status { NOT_LOADED, LOADING, READY, FAILED, RELEASED }

    data class EngineState(
        val status: Status = Status.NOT_LOADED,
        val backend: String? = null,
        val loadTimeMs: Long? = null,
        val loadPeakRamMb: Long? = null,
        val preflight: String? = null,
        val error: String? = null,
        val modelPath: String? = null,
        /** Hilos de CPU de llama.cpp (null en LiteRT-LM: su API no los expone ni permite fijarlos). */
        val threads: Int? = null,
        /** llama_print_system_info: características de CPU con que se compiló el motor (null en LiteRT-LM). */
        val systemInfo: String? = null,
        /** Hilos del prefill de llama.cpp (pueden diferir de [threads], que son los de la generación). */
        val threadsBatch: Int? = null,
        /** Reparto vigente en la CPU (CpuConfig.label o LiteRtChoice.label). */
        val cpuConfig: String? = null,
        /** true si [cpuConfig] viene de una calibración guardada; false si son los valores por defecto. */
        val tuned: Boolean = false,
    )

    data class Generation(
        val text: String,
        val timedOut: Boolean,
        val truncated: Boolean,
        val error: String?,
        val metrics: InferenceMetrics,
        /** Restricción de formato que aplicó el motor (ConstraintMode), null si se pidió texto libre. */
        val constraintMode: String? = null,
    )

    /** Turnos dentro de una misma conversación (mismo contexto / KV-cache). [constraint] = gramática de la salida. */
    fun interface Turns {
        suspend fun send(
            prompt: String, timeoutMs: Long?, maxWords: Int?, constraint: OutputConstraint?, onPartial: (String) -> Unit,
        ): Generation
    }

    private val _state = MutableStateFlow(EngineState())
    val state: StateFlow<EngineState> = _state

    private var runtime: InferenceRuntime? = null
    private val mutex = Mutex()
    private val tunings = TuningStore(context)

    /** true si el modelo cargado corre en llama.cpp (reparto en CPU configurable sin recargar). */
    val isLlama: Boolean get() = runtime is LlamaRuntime

    /** Backend e hilos de LiteRT-LM del modelo cargado; null si es un GGUF o no hay modelo. */
    val liteRtChoice: LiteRtChoice? get() = (runtime as? LiteRtRuntime)?.choice
    /** Hilos donde corre el código nativo (bloqueante): no se cancelan con la corrutina que espera. */
    private val nativeScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    val isReady: Boolean get() = _state.value.status == Status.READY && runtime != null

    /**
     * Carga el modelo. [liteRt] fuerza el backend y los hilos de LiteRT-LM (la calibración prueba cada opción); null
     * usa la calibración guardada o, sin ella, GPU si [preferGpu] y si no CPU con los hilos por defecto del motor.
     */
    suspend fun load(modelFile: File, preferGpu: Boolean, liteRt: LiteRtChoice? = null) = withContext(Dispatchers.IO) {
        mutex.withLock {
            if (isReady) return@withLock
            val preflight = RamPreflightChecker.evaluate(context, modelFile).detail
            _state.value = EngineState(Status.LOADING, modelPath = modelFile.path, preflight = preflight)
            ExperimentalFlags.enableBenchmark = true
            val tuning = if (liteRt == null) tunings.get(modelFile) else null
            val candidates = buildList<Pair<String, () -> InferenceRuntime>> {
                if (isGguf(modelFile)) {
                    val cpu = tuning?.cpu ?: LlamaRuntime.defaultConfig()
                    add("CPU" to { LlamaRuntime.load(modelFile, CONTEXT_TOKENS, cpu) })
                } else {
                    val cache = context.cacheDir.path
                    val choices = when {
                        liteRt != null -> listOf(liteRt)
                        tuning?.liteRt != null -> listOf(tuning.liteRt, LiteRtChoice(LiteRtChoice.CPU))
                        preferGpu -> listOf(LiteRtChoice(LiteRtChoice.GPU), LiteRtChoice(LiteRtChoice.CPU))
                        else -> listOf(LiteRtChoice(LiteRtChoice.CPU))
                    }.distinct()
                    choices.forEach { c -> add(c.backend to { LiteRtRuntime.load(modelFile, c, cache, CONTEXT_TOKENS) }) }
                }
            }
            var lastError: Throwable? = null
            val ram = RamPeakMonitor().start()
            for ((name, factory) in candidates) {
                val start = SystemClock.elapsedRealtime()
                try {
                    val loaded = factory()
                    runtime = loaded
                    _state.value = describe(loaded, EngineState(
                        Status.READY, backend = name,
                        loadTimeMs = SystemClock.elapsedRealtime() - start, loadPeakRamMb = ram.stopAndGetPeakMb(),
                        preflight = preflight, modelPath = modelFile.path,
                        tuned = tuning != null && (isGguf(modelFile) || (loaded as? LiteRtRuntime)?.choice == tuning.liteRt),
                    ))
                    return@withLock
                } catch (t: Throwable) {
                    lastError = t
                }
            }
            _state.value = EngineState(
                Status.FAILED, error = lastError?.message ?: lastError.toString(),
                loadPeakRamMb = ram.stopAndGetPeakMb(), preflight = preflight, modelPath = modelFile.path,
            )
        }
    }

    /** Reparte llama.cpp en la CPU según [c] (sin recargar el modelo). No hace nada si el modelo no es un GGUF. */
    suspend fun configureCpu(c: CpuConfig, tuned: Boolean = false) = withContext(Dispatchers.IO) {
        mutex.withLock {
            val r = runtime as? LlamaRuntime ?: return@withLock
            r.configure(c)
            _state.value = describe(r, _state.value.copy(tuned = tuned))
        }
    }

    /**
     * Avance rápido del texto forzado por la gramática en llama.cpp (PLAN-banco-v9-verificador.md F4). Devuelve false
     * si el modelo cargado no es un GGUF (LiteRT-LM aplica la restricción dentro del motor y no lo permite).
     */
    suspend fun setFastForward(enabled: Boolean): Boolean = mutex.withLock {
        val r = runtime as? LlamaRuntime ?: return@withLock false
        r.fastForward = enabled
        true
    }

    /** Vuelve a cargar el modelo con otro backend o número de hilos de LiteRT-LM (calibración). */
    suspend fun reloadLiteRt(modelFile: File, choice: LiteRtChoice) {
        release()
        load(modelFile, preferGpu = false, liteRt = choice)
    }

    /** Copia en el estado lo que el runtime informa de su reparto en la CPU. */
    private fun describe(r: InferenceRuntime, base: EngineState) = base.copy(
        threads = r.threads,
        threadsBatch = (r as? LlamaRuntime)?.config?.threadsBatch,
        systemInfo = r.systemInfo,
        cpuConfig = r.configLabel,
    )

    /** Libera el modelo (presión de memoria, ahorro de batería). Espera a que termine la inferencia en curso. */
    suspend fun release() = mutex.withLock {
        runCatching { runtime?.close() }
        runtime = null
        _state.value = _state.value.copy(status = Status.RELEASED, backend = null)
    }

    /**
     * Verifica [turn] (formato PromptBank.turno) con el único system prompt y la gramática de [estructura], en una
     * conversación nueva. timeoutMs = null desactiva el presupuesto (mide la latencia real); sampling = null usa el
     * muestreo por defecto del runtime; seed = null usa una semilla nueva ([Seeds.random]). [systemInstruction] solo
     * cambia en los experimentos del banco (variantes de la instrucción antes de adoptarlas). onPartial recibe el texto
     * acumulado. Los errores vuelven en Generation.error.
     */
    suspend fun verify(
        turn: String,
        estructura: Estructura?,
        timeoutMs: Long?,
        sampling: Sampling? = null,
        maxOutputTokens: Int = MAX_OUTPUT_TOKENS,
        seed: Int? = null,
        cacheExercise: Boolean = true,
        systemInstruction: String = PromptBank.INSTRUCCION_SISTEMA,
        calcMaxChars: Int = OutputGrammar.CALC_MAX_CHARS,
        onPartial: (String) -> Unit = {},
    ): Generation = runCatching {
        conversation(systemInstruction, sampling, maxOutputTokens, seed, cacheExercise) { turns ->
            turns.send(turn, timeoutMs, null, estructura?.let { OutputGrammar.forEstructura(it, calcMaxChars) }, onPartial)
        }
    }.getOrElse { t ->
        if (t is kotlinx.coroutines.CancellationException) throw t
        Generation("", false, false, t.message ?: t.toString(), InferenceMetrics.empty(_state.value.backend))
    }

    /**
     * Comentario de T1-H (ADR-013): [turn] trae el paso con error que ubicó el verificador (desde la v3,
     * PromptBank.turnoCorreccion)
     * y la salida es texto plano con la instrucción PromptBank.INSTRUCCION_COMENTARIO. Sin caché por ejercicio (el
     * turno no tiene el formato del banco).
     */
    suspend fun comment(
        turn: String,
        timeoutMs: Long?,
        sampling: Sampling? = null,
        seed: Int? = null,
        instruction: String = PromptBank.INSTRUCCION_COMENTARIO,
        maxTokens: Int = COMMENT_MAX_TOKENS,
        constraint: OutputConstraint = OutputGrammar.forComment(),
    ): Generation = runCatching {
        conversation(instruction, sampling, maxTokens, seed, cacheExercise = false) { turns ->
            turns.send(turn, timeoutMs, null, constraint) {}
        }
    }.getOrElse { t ->
        if (t is kotlinx.coroutines.CancellationException) throw t
        Generation("", false, false, t.message ?: t.toString(), InferenceMetrics.empty(_state.value.backend))
    }

    /**
     * Reformulación de T2 (VR9, ADR-017): [turn] es TemplateReformulationRequest.turn y la salida, texto plano con
     * [OutputGrammar.forReformulation]. El muestreo es el mismo para todos los modelos ([REFORMULATION_SAMPLING],
     * protocolo Edge §2.4) y [maxOutputTokens] es max_tokens del contrato. La instrucción es una sola, así llama.cpp la
     * restaura de la caché de sistema; sin caché por ejercicio (el turno no tiene el formato del banco).
     */
    suspend fun reformulate(
        turn: String,
        timeoutMs: Long?,
        maxOutputTokens: Int,
        temperature: Double,
        seed: Int? = null,
        onPartial: (String) -> Unit = {},
    ): Generation = runCatching {
        val sampling = REFORMULATION_SAMPLING.copy(temperature = temperature)
        conversation(PromptBank.instruccionReformulacion, sampling, maxOutputTokens, seed, cacheExercise = false) { turns ->
            turns.send(turn, timeoutMs, null, OutputGrammar.forReformulation(), onPartial)
        }
    }.getOrElse { t ->
        if (t is kotlinx.coroutines.CancellationException) throw t
        Generation("", false, false, t.message ?: t.toString(), InferenceMetrics.empty(_state.value.backend))
    }

    /**
     * Abre una conversación y ejecuta [block] con el motor bloqueado (ninguna otra inferencia se intercala).
     * sampling = null usa el muestreo por defecto del runtime (LiteRT-LM: el recomendado para Gemma, como
     * LLMBenchCollector; llama.cpp: el recomendado para Ternary Bonsai sin razonamiento). seed = null usa una semilla
     * nueva: con una fija, el mismo turno repite la misma respuesta. cacheExercise = true reutiliza en llama.cpp el
     * enunciado de un ejercicio reciente (reintentos y otras opciones solo procesan el desarrollo del estudiante).
     * Lanza IllegalStateException si el motor no está cargado.
     */
    suspend fun <T> conversation(
        systemInstruction: String,
        sampling: Sampling?,
        maxOutputTokens: Int = MAX_OUTPUT_TOKENS,
        seed: Int? = null,
        cacheExercise: Boolean = true,
        block: suspend (Turns) -> T,
    ): T = withContext(Dispatchers.Default) {
        mutex.withLock {
            val r = runtime ?: throw IllegalStateException("Motor no cargado")
            val s = seed ?: Seeds.random()
            val muestreo = sampling ?: r.defaultSampling
            val session = r.openSession(systemInstruction, muestreo, maxOutputTokens, s, cacheExercise)
            try {
                block(Turns { prompt, timeoutMs, maxWords, constraint, onPartial ->
                    measure(session, prompt, timeoutMs, maxWords, constraint, onPartial).let {
                        it.copy(metrics = it.metrics.copy(seed = s, sampling = muestreo.label))
                    }
                })
            } finally {
                runCatching { session.close() }
            }
        }
    }

    private suspend fun measure(
        session: RuntimeSession,
        prompt: String,
        timeoutMs: Long?,
        maxWords: Int?,
        constraint: OutputConstraint?,
        onPartial: (String) -> Unit,
    ): Generation {
        val sb = StringBuilder()
        var firstTokenAt = -1L
        var chunks = 0
        var truncated = false
        var timedOut = false
        var error: String? = null
        val pssStartMb = Debug.getPss() / 1024
        val ram = RamPeakMonitor().start()
        val startEpoch = System.currentTimeMillis()
        val start = SystemClock.elapsedRealtime()

        // El código nativo bloquea su hilo; esta corrutina solo espera y, si vence el presupuesto, lo cancela.
        val job = nativeScope.async {
            session.send(prompt, constraint) { delta ->
                if (firstTokenAt < 0) firstTokenAt = SystemClock.elapsedRealtime()
                chunks++
                sb.append(delta)
                onPartial(sb.toString())
                if (maxWords != null && sb.split(Regex("\\s+")).size > maxWords) {
                    truncated = true
                    false
                } else true
            }
        }
        var result: SendResult? = try {
            if (timeoutMs != null) withTimeoutOrNull(timeoutMs) { job.await() } else job.await()
        } catch (c: kotlinx.coroutines.CancellationException) {
            session.cancel()
            withContext(NonCancellable) { withTimeoutOrNull(CANCEL_WAIT_MS) { job.await() } }
            ram.stopAndGetPeakMb()
            throw c
        }
        if (result == null) {
            timedOut = true
            session.cancel()
            result = withTimeoutOrNull(CANCEL_WAIT_MS) { job.await() }
            if (result == null) {
                // El motor no respondió a la cancelación: no se vuelve a usar (cerrarlo podría cerrar la app).
                runtime = null
                _state.value = _state.value.copy(status = Status.FAILED, error = "El motor no respondió a la cancelación; recarga el modelo")
                error = "El motor no respondió a la cancelación"
            }
        }
        if (result?.error != null) error = result.error

        val end = SystemClock.elapsedRealtime()
        val endEpoch = System.currentTimeMillis()
        val peakMb = ram.stopAndGetPeakMb()
        // Desde la v7 el modelo no escribe el veredicto: se agrega el que se deduce de sus "ok" (OutputGrammar).
        val text = constraint?.let { OutputGrammar.completeVerdict(it.estructura, sb.toString()) } ?: sb.toString()
        val totalMs = end - start
        val decodeMs = if (firstTokenAt > 0) end - firstTokenAt else 0L
        // Aproximación de LLMBenchCollector: palabras (separadas por espacios) / tiempo total.
        val words = text.trim().split(Regex("\\s+")).count { it.isNotBlank() }
        return Generation(
            text = text,
            timedOut = timedOut,
            truncated = truncated,
            error = error,
            metrics = InferenceMetrics(
                backend = _state.value.backend,
                timeToFirstTokenMs = if (firstTokenAt > 0) firstTokenAt - start else null,
                totalInferenceMs = totalMs,
                chunks = chunks,
                tokensPerSecond = if (decodeMs > 0 && chunks > 1) (chunks - 1) * 1000.0 / decodeMs else null,
                peakPssMb = peakMb.toDouble(),
                deltaPssMb = (peakMb - pssStartMb).toDouble(),
                startEpochMs = startEpoch,
                endEpochMs = endEpoch,
                approxTokens = words,
                approxTokensPerSecond = if (totalMs > 0) words / (totalMs / 1000.0) else 0.0,
                engine = if (timedOut || truncated) null else result?.engine,
            ),
            constraintMode = result?.constraintMode,
        )
    }
}

/** Métricas del runtime para el último turno: conteo real del tokenizador. */
data class EngineBenchmark(
    val prefillTokens: Int,
    val decodeTokens: Int,
    val prefillTokensPerSecond: Double,
    val decodeTokensPerSecond: Double,
    val ttftMs: Long,
    /** Tokens del prompt de sistema restaurados de la caché (no se procesaron en este turno). */
    val cachedPrefixTokens: Int = 0,
    /** Tokens del texto forzado por la gramática procesados en lote (null sin avance rápido; incluidos en decodeTokens). */
    val forcedTokens: Int? = null,
)

/** Métricas por inferencia exigidas por TemplateReformulationResponse.execution_metrics (+ PSS y esquema LLMBench). */
data class InferenceMetrics(
    val backend: String?,
    val timeToFirstTokenMs: Long?,
    val totalInferenceMs: Long,
    val chunks: Int,
    val tokensPerSecond: Double?,
    val peakPssMb: Double,
    val deltaPssMb: Double,
    val startEpochMs: Long = 0,
    val endEpochMs: Long = 0,
    val approxTokens: Int = 0,
    val approxTokensPerSecond: Double = 0.0,
    val engine: EngineBenchmark? = null,
    /** Semilla del muestreo de la conversación (columna semilla del CSV). */
    val seed: Int? = null,
    /** Muestreo efectivo de la conversación (columna muestreo del CSV, [Sampling.label]). */
    val sampling: String? = null,
) {
    companion object {
        fun empty(backend: String?) = InferenceMetrics(backend, null, 0, 0, null, 0.0, 0.0)
    }
}

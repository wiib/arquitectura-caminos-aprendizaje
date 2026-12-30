package ec.edu.ucuenca.tesis.edge.metrics

import android.content.Context
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackOutcome
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource
import ec.edu.ucuenca.tesis.edge.slm.InferenceMetrics
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import ec.edu.ucuenca.tesis.edge.verifier.HybridTurn
import ec.edu.ucuenca.tesis.edge.verifier.Verification
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID

/** Identifica la prueba a la que pertenece una fila (columnas categoria_prompt, nivel_dificultad, prompt_id…). */
data class RunTarget(
    val category: String,
    val level: Int,
    val promptId: String,
    val versionPrompt: String,
    val turn: Int = 1,
    val groundTruth: String = "",
    val origin: String,
    val repetition: Int? = null,
    val warmup: Boolean = false,
)

/** Construye las filas del CSV con el esquema de LLMBenchCollector (+ columnas del prototipo) y las guarda. */
class ExperimentRecorder(private val context: Context) {

    companion object {
        const val ORIGIN_BANK = "benchmark_banco"
        const val ORIGIN_EXERCISES = "benchmark_ejercicios"
        const val ORIGIN_INTERACTIVE = "interactivo"
        /** Desde la v6 el banco y la app hacen la misma tarea con el mismo system prompt. */
        const val TYPE_VERIFICATION = "verificacion_procedimiento"
        /** T2 (VR9): reformulación de la plantilla del docente. */
        const val TYPE_REFORMULATION = "reformulacion_plantilla"
        const val TYPE_NONE = "ninguna"
        /** T1-H: el SLM solo redacta el comentario del error que ubicó el verificador. */
        const val TYPE_COMMENT = "comentario_verificador"
        const val NOT_VERIFIABLE = "no_verificable"
    }

    val exportsDir: File get() = File(context.getExternalFilesDir(null) ?: context.filesDir, "exports").apply { mkdirs() }
    val interactiveWriter: IncrementalCsvWriter by lazy { IncrementalCsvWriter(File(exportsDir, "edge_interactivo.csv")) }

    private val deviceId by lazy { DeviceMetadata.deviceId(context) }
    private val ramTotalMb by lazy { DeviceMetadata.ramTotalMb(context) }

    /** Un archivo nuevo por sesión de benchmark, como llmbench_<fecha>.csv en LLMBenchCollector. */
    fun newSessionWriter(prefix: String): IncrementalCsvWriter {
        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        return IncrementalCsvWriter(File(exportsDir, "${prefix}_$stamp.csv"))
    }

    fun preconditionsOk(config: ExperimentConfig) = PreconditionChecker.check(context, config).passed
    fun batteryPct() = BatteryReader.levelPct(context)

    private fun base(
        config: ExperimentConfig,
        engine: LocalSlmEngine.EngineState,
        t: RunTarget,
        m: InferenceMetrics?,
        batteryStart: Int?,
        response: String,
        startEpoch: Long,
        endEpoch: Long,
    ) = RunRecord(
        runId = UUID.randomUUID().toString(),
        deviceId = deviceId,
        modalidad = config.modalidad,
        gama = config.gama,
        chipset = config.chipset,
        ramTotalMb = ramTotalMb,
        soVersion = DeviceMetadata.soVersion(),
        modelo = config.model.name,
        parametros = config.model.parameters,
        cuantizacion = config.model.quantization,
        categoriaPrompt = t.category,
        nivelDificultad = t.level,
        promptId = t.promptId,
        versionPrompt = t.versionPrompt,
        turnoNumero = t.turn,
        timestampInicio = startEpoch,
        timestampPrimerToken = m?.timeToFirstTokenMs?.let { startEpoch + it },
        timestampFin = endEpoch,
        ttftMs = m?.timeToFirstTokenMs,
        tokensGenerados = m?.approxTokens ?: 0,
        tokensPorSegundo = m?.approxTokensPerSecond ?: 0.0,
        ramPicoMb = m?.peakPssMb?.toLong() ?: 0,
        bateriaPctInicio = batteryStart,
        bateriaPctFin = BatteryReader.levelPct(context),
        bateriaCorrienteUa = BatteryReader.currentNowUa(context),
        tempBateriaC = BatteryReader.temperatureC(context),
        estadoTermicoAndroid = ThermalReader.status(context),
        respuestaGenerada = response,
        groundTruth = t.groundTruth,
        esWarmup = t.warmup,
        timestampExportacion = System.currentTimeMillis(),
        backend = m?.backend ?: engine.backend.orEmpty(),
        origen = t.origin,
        repeticion = t.repetition,
        tokensPrefillMotor = m?.engine?.prefillTokens,
        tokensDecodeMotor = m?.engine?.decodeTokens,
        prefillTokensPorSegundoMotor = m?.engine?.prefillTokensPerSecond,
        decodeTokensPorSegundoMotor = m?.engine?.decodeTokensPerSecond,
        ttftMotorMs = m?.engine?.ttftMs,
        tokensPrefijoCache = m?.engine?.cachedPrefixTokens,
        fragmentosStream = m?.chunks,
        cargaModeloMs = engine.loadTimeMs,
        ramPicoCargaMb = engine.loadPeakRamMb,
        preflightRam = engine.preflight.orEmpty(),
        precondicionesOk = preconditionsOk(config),
        nThreads = engine.threads,
        llamaSystemInfo = engine.systemInfo.orEmpty(),
        nThreadsBatch = engine.threadsBatch,
        configCpu = engine.cpuConfig?.let { if (engine.tuned) "$it (calibrada)" else it }.orEmpty(),
        semilla = m?.seed,
        muestreo = m?.sampling,
        tokensForzadosLote = m?.engine?.forcedTokens,
    )

    /**
     * Fila de un turno de T1-H (ADR-013) que resolvió el verificador: sin SLM ([gen] = null) o con el comentario del
     * SLM. [response] es la respuesta en el formato del banco (HybridTurn.response).
     */
    fun hybrid(
        config: ExperimentConfig,
        engine: LocalSlmEngine.EngineState,
        t: RunTarget,
        v: Verification,
        mode: HybridTurn.Mode,
        gen: LocalSlmEngine.Generation?,
        response: String,
        batteryStart: Int?,
        startEpoch: Long,
        endEpoch: Long,
        check: HybridTurn.Check? = null,
        shown: String = "",
    ): RunRecord {
        val m = gen?.metrics
        return base(config, engine, t, m, batteryStart, gen?.error?.let { "[FALLO] $it" } ?: response,
            m?.startEpochMs ?: startEpoch, m?.endEpochMs ?: endEpoch)
            .copy(
                // Comprobación de la corrección del SLM (t1h_comentario_v4): solo en las filas T1-H_comentario.
                guardrailsOk = check?.ok,
                reglaGuardrail = check?.rule.orEmpty(),
                textoMostrado = if (check != null) shown else "",
                fuenteFeedback = when (check) {
                    null -> ""
                    HybridTurn.Check.FALSA, HybridTurn.Check.RGD03, HybridTurn.Check.RGD04 ->
                        ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource.STATIC_TEMPLATE_FALLBACK.name
                    else -> ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource.ON_DEVICE_SLM.name
                },
                tipoInferencia = if (gen == null) TYPE_NONE else TYPE_COMMENT,
                timeout = gen?.timedOut,
                salidaTruncada = gen?.let { it.text.length >= OutputGrammar.COMENTARIO_MAX_CHARS },
                veredictoModelo = v.verdict.orEmpty(),
                restriccionSalida = gen?.constraintMode.orEmpty(),
                modoT1 = mode.label,
                estadoVerificador = v.verdict ?: NOT_VERIFIABLE,
                pasoErrorVerificador = v.firstError.orEmpty(),
            )
    }

    /** Fila de una inferencia del banco de prompts (verificación de procedimiento). */
    fun verification(
        config: ExperimentConfig,
        engine: LocalSlmEngine.EngineState,
        t: RunTarget,
        gen: LocalSlmEngine.Generation,
        batteryStart: Int?,
    ): RunRecord {
        val verdict = VerdictParser.parse(gen.text)
        val response = gen.error?.let { "[FALLO] $it" } ?: gen.text
        return base(config, engine, t, gen.metrics, batteryStart, response, gen.metrics.startEpochMs, gen.metrics.endEpochMs)
            .copy(
                tipoInferencia = TYPE_VERIFICATION,
                timeout = gen.timedOut,
                jsonValido = if (t.warmup) null else verdict.strictJsonValid,
                salidaTruncada = if (t.warmup) null else verdict.truncated,
                veredictoModelo = verdict.verdict,
                restriccionSalida = gen.constraintMode.orEmpty(),
                modoT1 = if (t.warmup) "" else HybridTurn.Mode.T1.label,
            )
    }

    /** Fila de una retroalimentación (interactiva o del benchmark de ejercicios). */
    fun feedback(
        config: ExperimentConfig,
        engine: LocalSlmEngine.EngineState,
        t: RunTarget,
        outcome: FeedbackOutcome,
        optionId: String,
        studentCorrect: Boolean,
        batteryStart: Int?,
        startEpoch: Long,
        position: Int? = null,
    ): RunRecord {
        val m = outcome.metrics
        val inferred = m != null && outcome.source != FeedbackSource.STATIC_TEMPLATE_DETERMINISTIC &&
            outcome.source != FeedbackSource.STATIC_TEMPLATE_OFFLINE
        val start = if (inferred) m!!.startEpochMs else startEpoch
        val end = if (inferred) m!!.endEpochMs else startEpoch + outcome.latencyMs
        return base(config, engine, t, if (inferred) m else null, batteryStart, outcome.rawModelOutput ?: outcome.text, start, end)
            .copy(
                tipoInferencia = if (inferred) TYPE_REFORMULATION else TYPE_NONE,
                versionPrompt = if (inferred) t.versionPrompt else "",
                // T2 produce texto plano: no hay JSON que validar. Cortada = terminó sin agotar el tiempo, pero sin punto
                // ni signo final (el tope de max_tokens o de la gramática la cortó; R-GD04 la rechaza).
                jsonValido = null,
                salidaTruncada = if (inferred && !outcome.timedOut) outcome.rawModelOutput?.trim()?.let { it.isNotEmpty() && !Regex("[.!?»\"]$").containsMatchIn(it) } else null,
                veredictoModelo = outcome.verdict.orEmpty(),
                restriccionSalida = outcome.constraintMode.orEmpty(),
                opcionId = optionId,
                respuestaEstudianteCorrecta = studentCorrect,
                categoriaFeedback = outcome.decision.category.name,
                modoDecision = outcome.decision.mode.name,
                pScore = outcome.decision.personalizationScore,
                fuenteFeedback = outcome.source.name,
                guardrailsOk = outcome.guardrail?.passed,
                reglaGuardrail = outcome.guardrail?.rule.orEmpty(),
                timeout = outcome.timedOut,
                textoMostrado = outcome.text,
                plantillaInterpolada = outcome.interpolatedTemplate,
                posicionCaso = position,
                conmutacionPlantillaMs = outcome.templateMs,
            )
    }

    /** Fila de fallo (carga, generación o precondiciones), con el formato "[FALLO] …" de LLMBenchCollector. */
    fun failure(config: ExperimentConfig, engine: LocalSlmEngine.EngineState, t: RunTarget, detail: String): RunRecord {
        val now = System.currentTimeMillis()
        return base(config, engine, t, null, BatteryReader.levelPct(context), "[FALLO] $detail", now, now)
    }
}

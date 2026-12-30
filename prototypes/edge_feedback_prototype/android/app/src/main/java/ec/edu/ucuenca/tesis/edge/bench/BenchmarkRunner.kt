package ec.edu.ucuenca.tesis.edge.bench

import android.content.Context
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.data.PromptItem
import ec.edu.ucuenca.tesis.edge.data.TestExercise
import ec.edu.ucuenca.tesis.edge.feedback.DecisionOverride
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackContext
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackOutcome
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackService
import ec.edu.ucuenca.tesis.edge.metrics.BatteryReader
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentConfig
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentRecorder
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentRecorder.Companion.ORIGIN_BANK
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentRecorder.Companion.ORIGIN_EXERCISES
import ec.edu.ucuenca.tesis.edge.metrics.IncrementalCsvWriter
import ec.edu.ucuenca.tesis.edge.metrics.PreconditionChecker
import ec.edu.ucuenca.tesis.edge.metrics.RunRecord
import ec.edu.ucuenca.tesis.edge.metrics.RunTarget
import ec.edu.ucuenca.tesis.edge.metrics.ThermalReader
import ec.edu.ucuenca.tesis.edge.slm.Estructura
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import ec.edu.ucuenca.tesis.edge.slm.Sampling
import ec.edu.ucuenca.tesis.edge.slm.Seeds
import ec.edu.ucuenca.tesis.edge.verifier.HybridTurn
import ec.edu.ucuenca.tesis.edge.verifier.StepVerifier
import java.io.File
import java.util.Locale

/** Resumen de una corrida del banco para la pantalla de Diagnóstico. */
data class BankRunResult(
    val promptId: String,
    val turn: Int,
    val ttftMs: Long?,
    val approxTokensPerSecond: Double,
    val decodeTokensPerSecond: Double?,
    val peakRamMb: Long,
    val jsonValid: Boolean?,
    val verdict: String,
    val failed: Boolean,
)

/**
 * Protocolo de LLMBenchCollector (pasos 3 a 9) sobre Gemma 4 E2B en el prototipo:
 * precondiciones → warm-up (es_warmup = true) → banco de prompts × repeticiones (desde la v5, una conversación
 * por turno) → enfriamiento térmico entre turnos → una fila por turno escrita de inmediato.
 * El modelo ya está cargado por la app; su tiempo y pico de RAM de carga van en cada fila.
 * La evaluación de calidad (paso 10, modelo juez en la nube) queda fuera, como en LLMBenchCollector.
 */
/**
 * Orden de los casos de una sesión (VR5; protocolo del teléfono §2.4): aleatorio con la semilla de la sesión, para que
 * el calentamiento acumulado no favorezca siempre a los mismos casos y el orden se pueda reproducir. [random] = false
 * conserva el orden del banco (corridas anteriores al 2026-11-21, `-e orden fijo`).
 */
object CaseOrder {
    fun <T> of(cases: List<T>, sessionSeed: Int, random: Boolean = true): List<T> =
        if (random) cases.shuffled(kotlin.random.Random(sessionSeed)) else cases
}

class BenchmarkRunner(
    private val context: Context,
    private val engine: LocalSlmEngine,
    private val feedbackService: FeedbackService,
    private val recorder: ExperimentRecorder,
) {

    /**
     * Variante de un experimento del banco: muestreo e instrucción distintos de los de la app (null = los de la app).
     * [hybrid] corre la condición T1-H (ADR-013): verificador determinista y SLM solo para el comentario.
     * [fastForward] activa el avance rápido del texto forzado por la gramática en llama.cpp (sin efecto en LiteRT-LM).
     */
    data class Variant(
        val sampling: Sampling? = null,
        val instruction: String = PromptBank.INSTRUCCION_SISTEMA,
        val versionPrompt: String = PromptBank.VERSION_PROMPT,
        val calcMaxChars: Int = OutputGrammar.CALC_MAX_CHARS,
        val hybrid: Boolean = false,
        val fastForward: Boolean = false,
        /** T1-H: versión del comentario (instrucción, ancla y rótulo); por defecto, la vigente. */
        val comentario: PromptBank.VersionComentario = PromptBank.COMENTARIO,
        /** T1-H: tope de tokens del comentario; null usa el de [comentario] (F5 del plan del prompt de corrección). */
        val commentMaxTokens: Int? = null,
        /** T1-H: fuerza la gramática sin LaTeX ([OutputGrammar.forCommentNoLatex]); si no, la de [comentario]. */
        val commentNoLatex: Boolean = false,
        /** Orden de los ítems de cada repetición ([CaseOrder]); false = el del banco. */
        val randomOrder: Boolean = true,
    )

    /**
     * @param enforcePreconditions si es true, aborta cuando fallan las precondiciones (antes de empezar y
     *  antes de cada ítem); si es false, corre igual y deja precondiciones_ok = false en las filas.
     * @param variant muestreo e instrucción de un experimento (por defecto, los de la app); quedan en las columnas
     *  muestreo y version_prompt.
     */
    suspend fun runPromptBank(
        items: List<PromptItem>,
        config: ExperimentConfig,
        enforcePreconditions: Boolean,
        onLog: (String) -> Unit,
        onProgress: (done: Int, total: Int) -> Unit,
        onResult: (BankRunResult) -> Unit,
        variant: Variant = Variant(),
    ): File {
        val writer = recorder.newSessionWriter("edge_bench_banco")
        onLog("CSV de la sesión: ${writer.file.absolutePath}")
        if (enforcePreconditions && !checkPreconditions(config, onLog, "inicio")) return writer.file
        if (!engine.isReady) {
            writer.append(recorder.failure(config, engine.state.value,
                RunTarget("carga_modelo", 0, "motor_no_cargado", variant.versionPrompt, turn = 0, origin = ORIGIN_BANK),
                engine.state.value.error ?: "El modelo no está cargado (estado ${engine.state.value.status})"))
            onLog("El modelo no está cargado: se registró la fila de fallo.")
            return writer.file
        }

        if (variant.fastForward && !engine.setFastForward(true)) onLog("Avance rápido: solo en llama.cpp; se ignora.")
        try {
            val batteryStartC = BatteryReader.temperatureC(context)
            onLog("Calentamiento (warm-up)…")
            runItem(PromptBank.warmup, repetition = 0, warmup = true, config, writer, onLog, onResult, variant, null, batteryStartC)

            val total = config.repetitions * items.sumOf { it.turnos.size }
            var done = 0
            for (rep in 1..config.repetitions) {
                CaseOrder.of(items, Seeds.forRepetition(rep), variant.randomOrder).forEachIndexed { position, item ->
                    if (enforcePreconditions && !checkPreconditions(config, onLog, "repetición $rep, ${item.id}")) return writer.file
                    done += runItem(item, rep, warmup = false, config, writer, onLog, onResult, variant, position + 1, batteryStartC)
                    onProgress(done, total)
                }
                onLog("Repetición $rep/${config.repetitions} completada.")
            }
            onLog("Recolección completa: ${writer.file.name}")
            return writer.file
        } finally {
            if (variant.fastForward) engine.setFastForward(false)
        }
    }

    /**
     * Turno de T1-H: el verificador decide; si da el turno por correcto no se llama al SLM, si encuentra un error el
     * SLM solo redacta el comentario y si no puede decidir el turno se evalúa como en T1 ([HybridTurn]).
     */
    private suspend fun runHybridTurn(
        item: PromptItem, index: Int, message: String, target: RunTarget, repetition: Int, config: ExperimentConfig,
        variant: Variant,
    ): Pair<RunRecord, String?> {
        val estructura = Estructura.parse(item.estructuras[index])
        val batteryStart = recorder.batteryPct()
        val start = System.currentTimeMillis()
        val forma = item.formasRequeridas.getOrElse(index) { "" }
        val v = StepVerifier.verify(message, estructura, forma)
        return when (val mode = HybridTurn.mode(v)) {
            HybridTurn.Mode.SIN_SLM -> recorder.hybrid(config, engine.state.value, target, v, mode, null,
                HybridTurn.response(v, HybridTurn.COMENTARIO_CORRECTO), batteryStart, start, System.currentTimeMillis()) to null
            HybridTurn.Mode.COMENTARIO -> {
                val maxTokens = variant.commentMaxTokens ?: variant.comentario.maxTokens
                val gen = engine.comment(HybridTurn.correctionTurn(message, estructura.preguntas, v, variant.comentario),
                    // El muestreo de la variante manda; si no hay, el de la versión del comentario (v8: el del contrato).
                    timeoutMs = null, sampling = variant.sampling ?: variant.comentario.muestreo, seed = Seeds.forRepetition(repetition),
                    instruction = variant.comentario.instruccion,
                    maxTokens = maxTokens,
                    constraint = if (variant.commentNoLatex || variant.comentario.gramaticaSinLatex) OutputGrammar.forCommentNoLatex()
                    else OutputGrammar.forComment())
                val comment = gen.text.trim()
                // La respuesta guarda el comentario del SLM; texto_mostrado, el que vería el estudiante tras la comprobación.
                val truncated = (gen.metrics.engine?.decodeTokens ?: 0) >= maxTokens
                val (check, shown) = HybridTurn.checkedComment(message, estructura, forma, v, comment,
                    applyGuardrail = variant.comentario.guardrail, truncated = truncated)
                recorder.hybrid(config, engine.state.value, target, v, mode, gen, HybridTurn.response(v, comment),
                    batteryStart, start, System.currentTimeMillis(), check, shown) to gen.error
            }
            else -> {
                val gen = engine.verify(message, estructura, timeoutMs = null, sampling = variant.sampling,
                    seed = Seeds.forRepetition(repetition), systemInstruction = variant.instruction,
                    calcMaxChars = variant.calcMaxChars)
                recorder.verification(config, engine.state.value, target, gen, batteryStart).copy(
                    modoT1 = HybridTurn.Mode.RESPALDO_T1.label, estadoVerificador = ExperimentRecorder.NOT_VERIFIABLE,
                ) to gen.error
            }
        }
    }

    private suspend fun runItem(
        item: PromptItem,
        repetition: Int,
        warmup: Boolean,
        config: ExperimentConfig,
        writer: IncrementalCsvWriter,
        onLog: (String) -> Unit,
        onResult: (BankRunResult) -> Unit,
        variant: Variant,
        position: Int?,
        batteryStartC: Double?,
    ): Int {
        item.turnos.forEachIndexed { index, message ->
            val target = RunTarget(
                category = item.categoria, level = item.nivel, promptId = item.id,
                versionPrompt = variant.versionPrompt, turn = index + 1, groundTruth = item.groundTruth,
                origin = ORIGIN_BANK, repetition = repetition, warmup = warmup,
            )
            try {
                // Desde la v5 cada turno va en su propia conversación (el turno 2 trae una línea de contexto en lugar
                // del historial) y su salida se restringe con la gramática de su estructura. Mismo system prompt y
                // misma llamada que la app (LocalSlmEngine.verify); muestreo del runtime con una semilla por repetición
                // y sin presupuesto de tiempo (la salida se acota a LocalSlmEngine.MAX_OUTPUT_TOKENS).
                val (produced, error) = if (variant.hybrid && !warmup) {
                    runHybridTurn(item, index, message, target, repetition, config, variant)
                } else {
                    val batteryStart = recorder.batteryPct()
                    val gen = engine.verify(
                        message, item.estructuras.getOrNull(index)?.let(Estructura::parse), timeoutMs = null,
                        sampling = variant.sampling, seed = Seeds.forRepetition(repetition), systemInstruction = variant.instruction,
                        calcMaxChars = variant.calcMaxChars,
                    )
                    recorder.verification(config, engine.state.value, target, gen, batteryStart) to gen.error
                }
                val record = produced.copy(posicionCaso = position)
                writer.append(record)
                onResult(
                    BankRunResult(
                        item.id, index + 1, record.ttftMs, record.tokensPorSegundo, record.decodeTokensPorSegundoMotor,
                        record.ramPicoMb, record.jsonValido, record.veredictoModelo, error != null,
                    )
                )
                onLog(
                    "[$repetition] ${item.id} t${index + 1} → TTFT=${record.ttftMs} ms, " +
                        "tok/s≈${fmt(record.tokensPorSegundo)} (motor ${record.decodeTokensPorSegundoMotor?.let(::fmt) ?: "–"}), " +
                        "RAM=${record.ramPicoMb} MB, térmico=${record.estadoTermicoAndroid}" +
                        record.restriccionSalida.takeIf { it.isNotEmpty() }?.let { ", formato=$it" }.orEmpty() +
                        (record.tokensPrefijoCache?.takeIf { it > 0 }?.let { ", sistema en caché=$it tok" } ?: "") +
                        record.modoT1.takeIf { variant.hybrid && it.isNotEmpty() }?.let { ", $it" }.orEmpty() +
                        (record.tokensForzadosLote?.let { ", forzados en lote=$it" } ?: "") +
                        (error?.let { ", error: $it" } ?: "")
                )
            } catch (t: Throwable) {
                if (t is kotlinx.coroutines.CancellationException) throw t
                // Excepciones capturables (p. ej. OutOfMemoryError antes del código nativo). Un crash nativo o un
                // SIGKILL no llega aquí: solo se pierde la fila en curso porque las anteriores ya están en disco.
                writer.append(recorder.failure(config, engine.state.value, target, "${t.javaClass.simpleName}: ${t.message}"))
                onLog("Excepción en ${item.id} t${index + 1}: ${t.javaClass.simpleName}: ${t.message}")
            }
            ThermalReader.waitForCooldown(context, config, onLog, batteryStartC)
        }
        return item.turnos.size
    }

    /**
     * Retroalimentación de la app (FeedbackService, camino de producción) sobre todos los ejercicios de prueba y sus
     * opciones, forzando el modo inteligente: cada opción se verifica como el desarrollo del estudiante con el mismo
     * system prompt del banco. Una fila por inferencia.
     */
    suspend fun runExerciseFeedback(
        exercises: List<TestExercise>,
        n: Int,
        config: ExperimentConfig,
        modelOff: Boolean = false,
        onLog: (String) -> Unit,
        onProgress: (done: Int, total: Int) -> Unit,
        onResult: (FeedbackOutcome) -> Unit,
        randomOrder: Boolean = true,
    ): File {
        val writer = recorder.newSessionWriter(if (modelOff) "edge_bench_t0" else "edge_bench_ejercicios")
        onLog("CSV de la sesión: ${writer.file.absolutePath}")
        val cases = exercises.flatMap { ex -> ex.artifact.payload.rubric?.options.orEmpty().map { ex to it } }
        if (cases.isEmpty()) return writer.file
        val previous = feedbackService.override
        // T2 fuerza la reformulación; T0 fuerza la plantilla (módulo local desactivado, tipo_inferencia "ninguna").
        feedbackService.override = if (modelOff) DecisionOverride.ALWAYS_TEMPLATE else DecisionOverride.ALWAYS_INTELLIGENT
        val batteryStartC = BatteryReader.temperatureC(context)
        val orders = HashMap<Int, List<Pair<TestExercise, ec.edu.ucuenca.tesis.edge.data.AssessmentOption>>>()
        try {
            repeat(n) { i ->
                val repetitionOfCase = 1 + i / cases.size
                val position = i % cases.size + 1
                val (ex, opt) = orders.getOrPut(repetitionOfCase) { CaseOrder.of(cases, Seeds.forRepetition(repetitionOfCase), randomOrder) }[position - 1]
                val ctx = FeedbackContext(
                    isCorrect = opt.isCorrect, mastery = if (opt.isCorrect) 0.74 else 0.39,
                    attemptNumber = 1 + (i % 3), diagnosedMisconception = opt.misconceptionType,
                )
                val vars = buildMap {
                    put("concept", ex.title.lowercase())
                    putAll(ex.artifact.payload.feedbackVariables)
                    put("student_error", opt.errorSummary ?: "acierto")
                }
                val batteryStart = recorder.batteryPct()
                val startEpoch = System.currentTimeMillis()
                val repetition = 1 + i / cases.size
                val correct = ex.artifact.payload.rubric?.options?.firstOrNull { it.isCorrect }?.text
                val outcome = feedbackService.provide(ctx, ex.templates, vars, correct, seed = Seeds.forRepetition(repetition))
                val target = RunTarget(
                    category = ex.category, level = ex.level, promptId = ex.id, versionPrompt = PromptBank.versionReformulacion,
                    origin = ORIGIN_EXERCISES, repetition = repetition,
                )
                writer.append(recorder.feedback(config, engine.state.value, target, outcome, opt.optionId, opt.isCorrect, batteryStart, startEpoch, position))
                onResult(outcome)
                onProgress(i + 1, n)
                onLog("${ex.id}/${opt.optionId} → ${outcome.source.name}, ${outcome.latencyMs} ms" +
                    (outcome.guardrail?.takeIf { !it.passed }?.let { ", ${it.rule}" } ?: ""))
                if (!modelOff) ThermalReader.waitForCooldown(context, config, onLog, batteryStartC)
            }
        } finally {
            feedbackService.override = previous
        }
        onLog("Retroalimentación de ejercicios completa: ${writer.file.name}")
        return writer.file
    }

    private fun checkPreconditions(config: ExperimentConfig, onLog: (String) -> Unit, where: String): Boolean {
        val check = PreconditionChecker.check(context, config)
        if (!check.passed) onLog("Precondiciones fallidas ($where): ${check.reasons.joinToString("; ")}. Recolección detenida.")
        return check.passed
    }

    private fun fmt(d: Double) = String.format(Locale.US, "%.1f", d)
}

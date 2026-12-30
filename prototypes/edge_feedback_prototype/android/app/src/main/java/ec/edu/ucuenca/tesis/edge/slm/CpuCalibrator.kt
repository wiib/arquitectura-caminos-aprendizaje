package ec.edu.ucuenca.tesis.edge.slm

import android.content.Context
import android.os.Build
import ec.edu.ucuenca.tesis.edge.data.PromptItem
import ec.edu.ucuenca.tesis.edge.metrics.BatteryReader
import ec.edu.ucuenca.tesis.edge.metrics.DeviceMetadata
import ec.edu.ucuenca.tesis.edge.metrics.RunRecord
import ec.edu.ucuenca.tesis.edge.metrics.ThermalReader
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max

/**
 * Prueba inicial que busca el reparto más rápido de la inferencia en ESTE dispositivo y lo guarda ([TuningStore]):
 * el mismo modelo rinde muy distinto según cuántos hilos use y en qué núcleos corran (FINDINGS.md F7: 0.14 frente a
 * 3.91 t/s en el mismo teléfono). Con un turno del banco, salida greedy y [TRIAL_OUTPUT_TOKENS] tokens:
 *
 *  1. Warm-up con la configuración de referencia (la que se usa sin calibrar): procesa y guarda en caché el prompt de
 *     sistema y trae los pesos del modelo a memoria. No se compara.
 *  2. Barrido: cada configuración candidata ([candidates]) procesa el mismo turno; el prompt de sistema sale de la
 *     caché, así el prefill mide solo el turno. Prefill y generación se eligen por separado (cada uno con su pool).
 *  3. Espera activa entre tokens (poll 0 y 100) sobre la mejor generación.
 *  4. Confirmación intercalada (elegida, referencia, elegida, referencia) para que la térmica no favorezca a quien
 *     corrió primero. Se queda la elegida solo si su turno estimado es menor que el de la referencia.
 *
 * Las pruebas que tardan más de [TIMEOUT_FACTOR] veces la más rápida se cortan: son configuraciones patológicas.
 * En LiteRT-LM los hilos no se pueden cambiar sin recargar el modelo, así que cada candidata (GPU, CPU con distintos
 * hilos) se carga, se calienta y se mide una vez. Cada prueba queda en edge_calibracion_<fecha>.csv.
 */
class CpuCalibrator(
    private val context: Context,
    private val engine: LocalSlmEngine,
    private val exportsDir: File,
) {

    companion object {
        /** Sube si cambia el método: invalida las calibraciones guardadas. */
        const val VERSION = 1
        /** Tokens generados por prueba: bastan para medir la velocidad de generación estable. */
        const val TRIAL_OUTPUT_TOKENS = 32
        /** Salida típica de un turno del banco (v6: mediana ~120 tokens), para estimar el turno. */
        const val TYPICAL_OUTPUT_TOKENS = 300
        private const val FIRST_TRIAL_TIMEOUT_MS = 300_000L
        private const val MIN_TRIAL_TIMEOUT_MS = 20_000L
        private const val TIMEOUT_FACTOR = 3.0
        private const val UNSTABLE_DRIFT = 0.15
        private val POLL_LEVELS = listOf(0, 100)

        /** Greedy: todas las configuraciones generan el mismo texto y la misma cantidad de tokens. */
        private val LLAMA_GREEDY = Sampling(temperature = 0.0, topK = 1, topP = 1.0)
        private val LITERT_GREEDY = Sampling(temperature = 1.0, topK = 1, topP = 1.0)

        const val CSV_HEADER = "timestamp,dispositivo,chipset,modelo,runtime,etapa,configuracion,hilos_tg,hilos_pp," +
            "nucleos_tg,nucleos_pp,poll,backend,carga_ms,tokens_prefill,prefill_tps,tokens_decode,decode_tps," +
            "tokens_cache,ttft_ms,total_ms,turno_estimado_ms,timeout,error,estado_termico,bateria_pct"

        /**
         * Configuraciones de llama.cpp a probar para una CPU con estos grupos de núcleos (del más rápido al más
         * lento). Cada una aplica lo mismo a prefill y generación; la mejor de cada fase se combina después.
         */
        internal fun candidates(clusters: List<List<Int>>, available: Int): List<CpuConfig> {
            val all = clusters.flatten().ifEmpty { (0 until available).toList() }
            val n = all.size
            val perf = if (clusters.size > 1) clusters.dropLast(1).flatten() else all
            return buildList {
                add(CpuConfig.both(perf.size)) // la heurística sin calibrar
                for (j in 1 until clusters.size) {
                    val cores = clusters.take(j).flatten().sorted()
                    add(CpuConfig.both(cores.size, cores)) // solo los grupos más rápidos
                    if (cores.size >= 3) add(CpuConfig.both(cores.size - 1, cores)) // deja un núcleo para el SO y la UI
                }
                listOf(2, 4, 6, 8, n).filter { it in 1..n }.forEach { add(CpuConfig.both(it)) }
            }.distinct()
        }

        /** Turno de longitud mediana del banco, con su estructura de salida (representa un turno típico). */
        internal fun testTurn(items: List<PromptItem>): Pair<String, String?> {
            val turns = items.flatMap { item -> item.turnos.mapIndexed { i, t -> t to item.estructuras.getOrNull(i) } }
            require(turns.isNotEmpty()) { "El banco de prompts está vacío" }
            return turns.sortedBy { it.first.length }[turns.size / 2]
        }

        /** Duración estimada de un turno típico: prefill del turno + [TYPICAL_OUTPUT_TOKENS] generados. */
        internal fun estimateTurnMs(prefillTokens: Int, prefillTps: Double, decodeTps: Double): Long =
            (prefillTokens / prefillTps * 1000 + TYPICAL_OUTPUT_TOKENS / decodeTps * 1000).toLong()
    }

    data class Trial(
        val stage: String,
        val label: String,
        val cpu: CpuConfig? = null,
        val liteRt: LiteRtChoice? = null,
        val loadMs: Long? = null,
        val prefillTokens: Int? = null,
        val prefillTps: Double? = null,
        val decodeTokens: Int? = null,
        val decodeTps: Double? = null,
        val cachedTokens: Int? = null,
        val ttftMs: Long? = null,
        val totalMs: Long = 0,
        val timedOut: Boolean = false,
        val error: String? = null,
        val thermal: String = "",
        val batteryPct: Int? = null,
    ) {
        val ok: Boolean get() = error == null && !timedOut && (prefillTps ?: 0.0) > 0 && (decodeTps ?: 0.0) > 0
        val estTurnMs: Long? get() = if (ok) estimateTurnMs(prefillTokens ?: 0, prefillTps!!, decodeTps!!) else null
    }

    private lateinit var turn: String
    private var estructura: Estructura? = null
    private lateinit var csv: File
    private lateinit var modelName: String
    private var fastestMs: Long? = null
    private var done = 0
    private var total = 0

    /** Calibra el modelo cargado en [engine] y deja aplicada la configuración elegida. Devuelve el resultado guardado. */
    suspend fun run(
        model: File,
        items: List<PromptItem>,
        onLog: (String) -> Unit,
        onProgress: (String) -> Unit,
    ): RuntimeTuning {
        check(engine.isReady) { "Carga el modelo antes de calibrar" }
        val (text, estructura) = testTurn(items)
        turn = text
        this.estructura = estructura?.let(Estructura::parse)
        modelName = model.name
        fastestMs = null
        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        csv = File(exportsDir.apply { mkdirs() }, "edge_calibracion_$stamp.csv").apply { writeText(CSV_HEADER + "\n") }
        onLog("Calibración de ${model.name} en ${Build.MANUFACTURER} ${Build.MODEL} (${DeviceMetadata.detectedChipset()})")
        onLog("Turno de prueba (${turn.length} caracteres), salida greedy de $TRIAL_OUTPUT_TOKENS tokens")
        ThermalReader.status(context).takeIf { it != "NONE" }?.let { onLog("Aviso: estado térmico $it al iniciar; los resultados pueden variar") }

        val tuning = if (engine.isLlama) runLlama(onLog, onProgress) else runLiteRt(model, onLog, onProgress)
        TuningStore(context).put(model, tuning)
        append(Trial("elegida", tuning.label, totalMs = tuning.estTurnMs))
        onLog("Elegida: ${tuning.label} → turno estimado ${tuning.estTurnMs} ms (referencia ${tuning.baselineEstTurnMs} ms, ×${fmt(tuning.speedup)})")
        if (tuning.unstable) onLog("Aviso: la referencia varió más de ${(UNSTABLE_DRIFT * 100).toInt()} % durante la prueba (térmica o procesos en segundo plano); conviene repetirla")
        return tuning
    }

    // ------------------------------------------------------------------------------------------ llama.cpp
    private suspend fun runLlama(onLog: (String) -> Unit, onProgress: (String) -> Unit): RuntimeTuning {
        val clusters = CpuInfo.clusters()
        val baseline = LlamaRuntime.defaultConfig()
        val candidates = (listOf(baseline) + candidates(clusters, Runtime.getRuntime().availableProcessors())).distinct()
        onLog("Núcleos por frecuencia (rápidos → lentos): " + clusters.joinToString(" | ") { CpuConfig.ranges(it) }.ifEmpty { "no legibles" })
        total = 1 + candidates.size + POLL_LEVELS.size + 4
        done = 0

        // 1. Warm-up: genera la caché del prompt de sistema y carga los pesos en memoria.
        val warm = llamaTrial("warmup", baseline, onProgress, timed = false)
        onLog("Warm-up: ${warm.prefillTokens ?: 0} tokens de prefill (prompt de sistema + turno) en ${warm.totalMs} ms")
        check(warm.error == null && !warm.timedOut) { "El warm-up falló: ${warm.error ?: "superó el tiempo"}" }

        // 2. Barrido.
        val sweep = candidates.map { c -> llamaTrial("barrido", c, onProgress).also { log(onLog, it) } }
        val ok = sweep.filter { it.ok }
        check(ok.isNotEmpty()) { "Ninguna configuración completó la prueba" }
        if (ok.none { (it.cachedTokens ?: 0) > 0 }) onLog("Aviso: el prompt de sistema no salió de la caché; el prefill incluye el sistema")
        val bestDecode = ok.maxBy { it.decodeTps!! }
        val bestBatch = ok.maxBy { it.prefillTps!! }
        var tuned = CpuConfig(
            threads = bestDecode.cpu!!.threads, threadsBatch = bestBatch.cpu!!.threadsBatch,
            cores = bestDecode.cpu.cores, coresBatch = bestBatch.cpu.coresBatch, poll = bestDecode.cpu.poll,
        )
        onLog("Mejor generación: ${bestDecode.label} (${fmt(bestDecode.decodeTps!!)} t/s) · mejor prefill: ${bestBatch.label} (${fmt(bestBatch.prefillTps!!)} t/s)")

        // 3. Espera activa entre tokens.
        var bestTps: Double = bestDecode.decodeTps
        for (poll in POLL_LEVELS.filter { it != tuned.poll }) {
            val t = llamaTrial("poll", tuned.copy(poll = poll), onProgress).also { log(onLog, it) }
            val tps = t.decodeTps
            if (t.ok && tps != null && tps > bestTps) {
                bestTps = tps
                tuned = tuned.copy(poll = poll)
            }
        }

        // 4. Confirmación intercalada.
        val order = if (tuned == baseline) listOf(baseline, baseline) else listOf(tuned, baseline, tuned, baseline)
        total = done + order.size
        val confirm = order.map { c -> llamaTrial("confirmacion", c, onProgress).also { log(onLog, it) } }
        val tunedEst = confirm.filter { it.cpu == tuned }.mapNotNull { it.estTurnMs }.averageOrNull()
        val baseEst = confirm.filter { it.cpu == baseline }.mapNotNull { it.estTurnMs }.averageOrNull()
            ?: sweep.first().estTurnMs?.toDouble()
        val chosen = if (tunedEst != null && (baseEst == null || tunedEst < baseEst)) tuned else baseline
        val chosenEst = (if (chosen == tuned) tunedEst else baseEst) ?: 0.0
        engine.configureCpu(chosen, tuned = true)
        return RuntimeTuning(
            cpu = chosen, label = chosen.label, baselineLabel = baseline.label,
            estTurnMs = chosenEst.toLong(), baselineEstTurnMs = (baseEst ?: chosenEst).toLong(),
            unstable = drift(sweep.first(), confirm.filter { it.cpu == baseline }),
            timestamp = System.currentTimeMillis(), csv = csv.name,
        )
    }

    private suspend fun llamaTrial(stage: String, c: CpuConfig, onProgress: (String) -> Unit, timed: Boolean = true): Trial {
        onProgress("Calibración: prueba ${++done} de $total · $stage · ${c.label}")
        val applied = runCatching { engine.configureCpu(c) }
        if (applied.isFailure) return Trial(stage, c.label, cpu = c, error = applied.exceptionOrNull()?.message).also(::append)
        return measure(stage, c.label, timed, LLAMA_GREEDY).copy(cpu = c).also(::append)
    }

    // ------------------------------------------------------------------------------------------ LiteRT-LM
    private suspend fun runLiteRt(model: File, onLog: (String) -> Unit, onProgress: (String) -> Unit): RuntimeTuning {
        val baseline = engine.liteRtChoice ?: LiteRtChoice(LiteRtChoice.CPU)
        val perf = CpuInfo.performanceCores()
        val n = Runtime.getRuntime().availableProcessors()
        val choices = listOf(
            baseline, LiteRtChoice(LiteRtChoice.GPU), LiteRtChoice(LiteRtChoice.CPU), LiteRtChoice(LiteRtChoice.CPU, perf),
            LiteRtChoice(LiteRtChoice.CPU, perf - 1).takeIf { perf >= 3 }, LiteRtChoice(LiteRtChoice.CPU, n),
            LiteRtChoice(LiteRtChoice.CPU, 2).takeIf { n > 2 },
        ).filterNotNull().distinct()
        onLog("LiteRT-LM: ${choices.size} opciones; cada una recarga el modelo, se calienta y se mide")
        total = choices.size * 2 + 2
        done = 0

        val sweep = choices.map { c -> liteRtTrial(model, c, "barrido", onLog, onProgress) }
        val ok = sweep.filter { it.ok }
        check(ok.isNotEmpty()) { "Ninguna opción de LiteRT-LM completó la prueba" }
        val best = ok.minBy { it.estTurnMs!! }

        // Confirmación: la referencia al final (detecta deriva térmica) y la elegida, que queda cargada.
        val baseAgain = if (best.liteRt != baseline) liteRtTrial(model, baseline, "confirmacion", onLog, onProgress) else null
        val final = liteRtTrial(model, best.liteRt!!, "confirmacion", onLog, onProgress)
        val baseEst = listOfNotNull(sweep.first().estTurnMs, baseAgain?.estTurnMs).averageOrNull()
        val bestEst = listOfNotNull(best.estTurnMs, final.estTurnMs).averageOrNull() ?: 0.0
        // Con los promedios, la referencia puede quedar por delante: entonces se vuelve a ella.
        val keepBaseline = best.liteRt != baseline && baseEst != null && baseEst <= bestEst
        if (keepBaseline) engine.reloadLiteRt(model, baseline)
        val chosen = if (keepBaseline) baseline else best.liteRt
        val chosenEst = if (keepBaseline) baseEst!! else bestEst
        check(engine.isReady) { "No se pudo dejar cargada la opción elegida (${chosen.label})" }
        return RuntimeTuning(
            liteRt = chosen, label = chosen.label, baselineLabel = baseline.label,
            estTurnMs = chosenEst.toLong(), baselineEstTurnMs = (baseEst ?: chosenEst).toLong(),
            unstable = drift(sweep.first(), listOfNotNull(baseAgain)),
            timestamp = System.currentTimeMillis(), csv = csv.name,
        )
    }

    private suspend fun liteRtTrial(
        model: File, c: LiteRtChoice, stage: String, onLog: (String) -> Unit, onProgress: (String) -> Unit,
    ): Trial {
        onProgress("Calibración: carga ${++done} de $total · ${c.label}")
        engine.reloadLiteRt(model, c)
        val state = engine.state.value
        if (!engine.isReady || engine.liteRtChoice != c) {
            return Trial(stage, c.label, liteRt = c, loadMs = state.loadTimeMs, error = state.error ?: "No cargó con ${c.label}")
                .also(::append).also { log(onLog, it) }
        }
        onProgress("Calibración: prueba ${++done} de $total · ${c.label}")
        measure("warmup", c.label, timed = false, LITERT_GREEDY).copy(liteRt = c, loadMs = state.loadTimeMs).also(::append)
        return measure(stage, c.label, timed = true, LITERT_GREEDY).copy(liteRt = c, loadMs = state.loadTimeMs)
            .also(::append).also { log(onLog, it) }
    }

    // ------------------------------------------------------------------------------------------ común
    private suspend fun measure(stage: String, label: String, timed: Boolean, sampling: Sampling): Trial {
        val timeout = if (!timed) FIRST_TRIAL_TIMEOUT_MS
        else fastestMs?.let { max(MIN_TRIAL_TIMEOUT_MS, (it * TIMEOUT_FACTOR).toLong()) } ?: FIRST_TRIAL_TIMEOUT_MS
        // Muestreo voraz y semilla fija: cada configuración genera la misma salida y solo cambia el tiempo. Sin caché
        // por ejercicio: cada prueba procesa el turno completo (si no, desde la segunda solo mediría el desarrollo).
        val gen = engine.verify(
            turn, estructura, timeout, sampling, TRIAL_OUTPUT_TOKENS, seed = Seeds.BASE, cacheExercise = false,
        )
        val e = gen.metrics.engine
        val trial = Trial(
            stage = stage, label = label,
            prefillTokens = e?.prefillTokens, prefillTps = e?.prefillTokensPerSecond,
            decodeTokens = e?.decodeTokens, decodeTps = e?.decodeTokensPerSecond, cachedTokens = e?.cachedPrefixTokens,
            ttftMs = gen.metrics.timeToFirstTokenMs, totalMs = gen.metrics.totalInferenceMs,
            timedOut = gen.timedOut, error = gen.error,
            thermal = ThermalReader.status(context), batteryPct = BatteryReader.levelPct(context),
        )
        if (timed && trial.ok) fastestMs = minOf(fastestMs ?: Long.MAX_VALUE, trial.totalMs)
        return trial
    }

    /** true si la referencia del final se alejó más de [UNSTABLE_DRIFT] de la del inicio (en velocidad de generación). */
    private fun drift(first: Trial, later: List<Trial>): Boolean {
        val a = first.decodeTps ?: return false
        val b = later.mapNotNull { it.decodeTps }.averageOrNull() ?: return false
        return abs(b - a) / a > UNSTABLE_DRIFT
    }

    private fun log(onLog: (String) -> Unit, t: Trial) = onLog(
        "[${t.stage}] ${t.label}: " + when {
            t.error != null -> "error: ${t.error}"
            t.timedOut -> "cortada (más de ${TIMEOUT_FACTOR}× la más rápida)"
            else -> "pp ${fmt(t.prefillTps ?: 0.0)} t/s · tg ${fmt(t.decodeTps ?: 0.0)} t/s · turno ≈ ${t.estTurnMs} ms · ${t.thermal}"
        }
    )

    private fun append(t: Trial) {
        val fields = listOf(
            System.currentTimeMillis().toString(), "${Build.MANUFACTURER} ${Build.MODEL}", DeviceMetadata.detectedChipset(),
            modelName, if (t.liteRt != null) "litert-lm" else "llama.cpp", t.stage, t.label,
            t.cpu?.threads?.toString().orEmpty(), t.cpu?.threadsBatch?.toString().orEmpty(),
            t.cpu?.cores?.let(CpuConfig::ranges).orEmpty(), t.cpu?.coresBatch?.let(CpuConfig::ranges).orEmpty(),
            t.cpu?.poll?.toString().orEmpty(), t.liteRt?.backend ?: if (t.cpu != null) "CPU" else "",
            t.loadMs?.toString().orEmpty(), t.prefillTokens?.toString().orEmpty(), t.prefillTps?.let(::fmt).orEmpty(),
            t.decodeTokens?.toString().orEmpty(), t.decodeTps?.let(::fmt).orEmpty(), t.cachedTokens?.toString().orEmpty(),
            t.ttftMs?.toString().orEmpty(), t.totalMs.toString(), (t.estTurnMs ?: if (t.stage == "elegida") t.totalMs else null)?.toString().orEmpty(),
            t.timedOut.toString(), t.error.orEmpty(), t.thermal, t.batteryPct?.toString().orEmpty(),
        )
        csv.appendText(fields.joinToString(",") { RunRecord.csvEscape(it) } + "\n", Charsets.UTF_8)
    }

    private fun fmt(v: Double) = String.format(Locale.US, "%.2f", v)
}

private fun List<Number>.averageOrNull(): Double? = if (isEmpty()) null else map { it.toDouble() }.average()

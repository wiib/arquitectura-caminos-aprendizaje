package ec.edu.ucuenca.tesis.edge.tts

import android.content.Context
import android.os.Build
import android.os.Environment
import android.os.StatFs
import ec.edu.ucuenca.tesis.edge.metrics.DeviceMetadata
import ec.edu.ucuenca.tesis.edge.metrics.ThermalReader
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonObject
import java.io.File
import java.time.LocalDateTime
import java.time.OffsetDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

/** Sesiones de `D1` (decisiones 6 y 10 de PLAN-audio-kokoro-android.md). */
enum class KokoroSessionKind(val label: String, val sample: Boolean) {
    RTF("factor", false),            // 6 ítems: 2 L1, 2 L2, 2 C (decisión 6)
    FILES_SHORT("archivos_prueba", false),
    LATENCY("latencia", true),       // 36 ítems × 3 (§2.5)
    FILES("archivos", true),         // 60 ítems × 1 (§7.3, teléfono de AU-D12)
}

/** Condiciones de inicio de `D1` (§2.6, punto 2): las de `D0` con batería ≥ 95 %, como en el protocolo de viabilidad. */
object D1Preconditions {
    const val MIN_BATTERY_PCT = 95

    fun reasons(airplaneMode: Boolean, batteryPct: Int?, charging: Boolean): List<String> = buildList {
        if (!airplaneMode) add("Modo avión desactivado")
        if (batteryPct == null) add("No se pudo leer la batería")
        else if (batteryPct < MIN_BATTERY_PCT) add("Batería al $batteryPct % (se requiere ≥ $MIN_BATTERY_PCT %)")
        if (charging) add("Cargador conectado")
    }

    /** Calendario de la sesión del factor de tiempo real: las 2 primeras apariciones de cada categoría en la latencia. */
    fun rtfJobs(items: List<TtsCorpusItem>): List<TtsJob> =
        TtsSchedule.latency(items).filter { it.repetition == 1 }
            .groupBy { it.category }.let { groups -> listOf("L1", "L2", "C").flatMap { groups[it].orEmpty().take(2) } }
            .mapIndexed { index, job -> job.copy(order = index + 1) }
}

/** Una fila del CSV de `D1`: las mismas columnas en todas las sesiones; las del archivo quedan vacías en latencia. */
data class KokoroRecord(
    val phone: String,
    val lang: String,
    val rulesVersion: String,
    val job: TtsJob,
    val warmup: Boolean,
    val textSha256: String,
    val characters: Int,
    val result: String,
    val error: String?,
    val synthesis: KokoroSynthesis?,
    val thermal: String,
    val file: String? = null,
    val sha256: String? = null,
    val bytes: Long? = null,
) {
    fun values(): List<Any?> {
        val s = synthesis
        val rtf = s?.let { realTimeFactor(it.totalMs, it.audioSeconds) }
        return listOf(
            phone, "sherpa-onnx ${KokoroEngine.SHERPA_ONNX_VERSION}", "kokoro-multi-lang-v1_0",
            "${KokoroEngine.SPEAKER} (${KokoroEngine.SPEAKER_ID})", lang, KokoroEngine.THREADS, rulesVersion, KokoroText.PATTERN,
            job.itemId, job.category, job.repetition, job.order, if (warmup) "si" else "no", textSha256, characters,
            s?.fragments, s?.longestFragment, result, error,
            s?.firstSamplesMs?.let(::fmt1), s?.totalMs?.let(::fmt1), s?.audioSeconds?.let { "%.3f".format(Locale.US, it) },
            rtf?.let { "%.3f".format(Locale.US, it) }, s?.peakRamMb, thermal, s?.sampleRate, file, sha256, bytes,
        )
    }

    companion object {
        val HEADER = listOf(
            "telefono", "motor", "modelo", "voz", "lang", "hilos", "reglas", "division",
            "item_id", "categoria", "repeticion", "orden", "calentamiento", "texto_sha256", "caracteres",
            "fragmentos", "fragmento_mas_largo", "resultado", "error",
            "ms_hasta_primera_muestra", "ms_sintesis", "duracion_audio_s", "factor_tiempo_real", "ram_pico_mb",
            "estado_termico", "frecuencia_hz", "archivo", "sha256", "bytes",
        )
        private fun fmt1(value: Double) = "%.1f".format(Locale.US, value)
    }
}

/**
 * Corre una sesión de `D1` en un directorio nuevo de `exports/`: verifica los pesos, carga Kokoro dos veces (la
 * primera carga del proceso y otra en caliente, `AU-S3`), hace un calentamiento con la frase de prueba y sintetiza el
 * calendario. Bloqueante: se llama fuera del hilo principal.
 */
class KokoroSessionRunner(private val context: Context, private val measurement: TtsMeasurement, private val exportsRoot: File) {

    companion object {
        private val pretty = Json { prettyPrint = true }
    }

    fun run(
        kind: KokoroSessionKind,
        weightsDir: File,
        weights: KokoroWeights,
        lang: String,
        corpus: TtsCorpus,
        corpusFile: File,
        onProgress: (String) -> Unit,
    ): File {
        val phone = TtsMeasurement.phoneName()
        val stamp = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"))
        val dir = File(exportsRoot, "tts_d1_${phone}_${stamp}_${kind.label}")
        check(!dir.exists()) { "Ya existe ${dir.name}" }
        dir.mkdirs()
        val startedAt = OffsetDateTime.now().toString()
        val batteryStart = measurement.batteryPct()
        val volumeStart = measurement.musicVolume()
        val airplane = measurement.airplaneMode()
        val thermalStart = ThermalReader.status(context)

        val engine = KokoroEngine(weightsDir, lang)
        onProgress("Carga 1 (primera del proceso)")
        val first = engine.load()
        engine.release()
        onProgress("Carga 2 (en caliente)")
        val warm = engine.load()

        val weightsMb = weights.archivos.keys.sumOf { File(weightsDir, it).length() } / (1024.0 * 1024.0)
        val ficha = buildJsonObject {
            put("telefono", phone)
            put("fabricante_modelo", "${Build.MANUFACTURER} ${Build.MODEL}")
            put("android", DeviceMetadata.soVersion())
            put("ram_total_mb", DeviceMetadata.ramTotalMb(context))
            put("motor", "sherpa-onnx ${KokoroEngine.SHERPA_ONNX_VERSION}")
            put("modelo", "kokoro-multi-lang-v1_0")
            put("paquete", weights.paquete)
            put("paquete_sha256", weights.packageSha256)
            put("archivos_verificados", weights.archivos.size)
            put("pesos_mb", "%.1f".format(Locale.US, weightsMb))
            put("voz", KokoroEngine.SPEAKER)
            put("sid", KokoroEngine.SPEAKER_ID)
            put("lang", lang)
            put("hilos", KokoroEngine.THREADS)
            put("velocidad", KokoroEngine.SPEED.toDouble())
            put("division", KokoroText.PATTERN)
            put("frecuencia_hz", warm.sampleRate)
            put("voces_del_modelo", warm.speakers)
            putJsonObject("carga_1") { put("ms", first.ms); put("ram_pico_mb", first.peakRamMb) }
            putJsonObject("carga_2") { put("ms", warm.ms); put("ram_pico_mb", warm.peakRamMb) }
            put("nota_carga", "La carga 1 ocurre después de verificar el SHA-256 de los pesos, que los deja en la caché de archivos del sistema; no es una carga en frío tras reiniciar.")
            put("estado_termico_inicial", thermalStart)
            put("espacio_libre_data_mb", StatFs(Environment.getDataDirectory().path).availableBytes / (1024 * 1024))
        }
        File(dir, "ficha_kokoro_$phone.json").writeText(pretty.encodeToString(JsonObject.serializer(), ficha) + "\n")

        val csv = File(dir, "kokoro.csv")
        csv.writeText(TtsCsv.row(KokoroRecord.HEADER) + "\n")
        val items = corpus.items.associateBy { it.itemId }
        val jobs = when (kind) {
            KokoroSessionKind.RTF -> D1Preconditions.rtfJobs(corpus.items)
            KokoroSessionKind.LATENCY -> TtsSchedule.latency(corpus.items)
            KokoroSessionKind.FILES -> TtsSchedule.files(corpus.items)
            KokoroSessionKind.FILES_SHORT -> TtsSchedule.files(corpus.items).take(TtsSessionRunner.SHORT_TEST_JOBS)
        }
        val writesFiles = kind == KokoroSessionKind.FILES || kind == KokoroSessionKind.FILES_SHORT
        val results = mutableListOf<String>()
        val manifestRows = mutableListOf<List<Any?>>()

        fun synthesizeRow(job: TtsJob, text: String, warmup: Boolean): KokoroRecord {
            val textSha = sha256Hex(text.toByteArray(Charsets.UTF_8))
            return try {
                val s = engine.synthesize(text)
                var record = KokoroRecord(phone, lang, corpus.rulesVersion, job, warmup, textSha, text.length, "ok", null, s, ThermalReader.status(context))
                if (writesFiles && !warmup) {
                    val name = TtsManifestCsv.audioName(job)
                    val bytes = PcmWav.encode(s.samples, s.sampleRate)
                    File(dir, name).apply { parentFile?.mkdirs(); writeBytes(bytes) }
                    val sha = sha256Hex(bytes)
                    manifestRows += listOf(name, sha, bytes.size)
                    record = record.copy(file = name, sha256 = sha, bytes = bytes.size.toLong())
                }
                record
            } catch (e: Throwable) {
                KokoroRecord(phone, lang, corpus.rulesVersion, job, warmup, textSha, text.length, "error",
                    "${e.javaClass.simpleName}: ${e.message}", null, ThermalReader.status(context))
            }
        }

        onProgress("Calentamiento")
        csv.appendText(TtsCsv.row(synthesizeRow(TtsJob("calentamiento", "-", 0, 0), TtsMeasurement.TEST_PHRASE, true).values()) + "\n")
        for (job in jobs) {
            onProgress("${kind.label}: ${job.order}/${jobs.size} · ${job.itemId} r${job.repetition}")
            val record = synthesizeRow(job, items.getValue(job.itemId).verbalized, false)
            results += record.result
            csv.appendText(TtsCsv.row(record.values()) + "\n")
        }
        engine.release()

        if (writesFiles) File(dir, "MANIFEST.csv").writeText(TtsCsv.document(TtsManifestCsv.HEADER, manifestRows))
        val counts = results.groupingBy { it }.eachCount()
        val logbook = LogbookRow(
            startedAt, OffsetDateTime.now().toString(), phone, kind.label, "${KokoroEngine.SPEAKER} (lang $lang)",
            batteryStart, measurement.batteryPct(), airplane, volumeStart, measurement.musicVolume(),
            counts.filterKeys { it != "ok" }.entries.joinToString("; ") { "${it.value} ${it.key}" }, "kokoro.csv",
            condition = "D1",
        )
        File(dir, "bitacora.csv").writeText(TtsCsv.document(LogbookRow.HEADER, listOf(logbook.values())))
        val manifest = buildJsonObject {
            put("condicion", "D1")
            put("sesion", kind.label)
            put("muestra", kind.sample)
            put("telefono", phone)
            put("semilla", TtsSchedule.DEFAULT_SEED)
            put("inicio", startedAt)
            put("fin", logbook.finishedAt)
            putJsonObject("corpus") {
                put("archivo", corpusFile.name)
                put("sha256", sha256Hex(corpusFile.readBytes()))
                put("reglas", corpus.rulesVersion)
            }
            put("lang", lang)
            put("trabajos", jobs.size)
            putJsonObject("resultados") { counts.forEach { (result, count) -> put(result, count) } }
            putJsonObject("archivos") {
                dir.walkTopDown().filter { it.isFile && it.parentFile?.name != "audio" }.sortedBy { it.name }
                    .forEach { put(it.relativeTo(dir).invariantSeparatorsPath, sha256Hex(it.readBytes())) }
            }
        }
        File(dir, "manifest.json").writeText(pretty.encodeToString(JsonObject.serializer(), manifest) + "\n")
        onProgress("Terminado: ${dir.name} (${counts.entries.joinToString { "${it.key} ${it.value}" }})")
        return dir
    }
}

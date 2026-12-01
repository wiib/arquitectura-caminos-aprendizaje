package ec.edu.ucuenca.tesis.edge.tts

import android.content.Context
import android.speech.tts.Voice
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonObject
import java.io.File
import java.time.LocalDateTime
import java.time.OffsetDateTime
import java.time.format.DateTimeFormatter

/** Las dos sesiones de `D0` (§2.5 y §7.3): latencia con `speak()` y archivos con `synthesizeToFile()`. */
enum class TtsSessionKind(val label: String, val csvName: String) {
    LATENCY("latencia", "latencia.csv"),
    FILES("archivos", "archivos.csv"),
}

/**
 * Corre una sesión completa y deja todo en un directorio nuevo de `exports/` (decisión 9 del plan): ficha, CSV de la
 * sesión (escrito fila a fila, para que un cierre conserve lo hecho), `audio/` y `MANIFEST.csv` en la de archivos,
 * bitácora y `manifest.json`. Con [shortTest] solo corre los 3 primeros trabajos y la marca como prueba, no muestra.
 */
class TtsSessionRunner(private val context: Context, private val measurement: TtsMeasurement, private val exportsRoot: File) {

    companion object {
        const val SHORT_TEST_JOBS = 3
        private val pretty = Json { prettyPrint = true }
    }

    suspend fun run(
        kind: TtsSessionKind,
        voice: Voice,
        reason: String,
        esEcDownload: String,
        corpus: TtsCorpus,
        corpusFile: File,
        shortTest: Boolean,
        onProgress: (String) -> Unit,
    ): File {
        val phone = TtsMeasurement.phoneName()
        val stamp = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"))
        val dir = File(exportsRoot, "tts_d0_${phone}_${stamp}_${kind.label}${if (shortTest) "_prueba" else ""}")
        check(!dir.exists()) { "Ya existe ${dir.name}" }
        dir.mkdirs()

        val info = measurement.voiceInfo(voice)
        val ficha = measurement.ficha(info, reason, esEcDownload)
        File(dir, "ficha_tts_$phone.json").writeText(pretty.encodeToString(JsonObject.serializer(), ficha) + "\n")
        val voiceContext = TtsVoiceContext(phone, measurement.defaultEngine, measurement.engineVersion(), info, corpus.rulesVersion)

        val startedAt = OffsetDateTime.now().toString()
        val batteryStart = measurement.batteryPct()
        val volumeStart = measurement.musicVolume()
        val airplane = measurement.airplaneMode()
        val items = corpus.items.associateBy { it.itemId }
        val allJobs = if (kind == TtsSessionKind.LATENCY) TtsSchedule.latency(corpus.items) else TtsSchedule.files(corpus.items)
        val jobs = if (shortTest) allJobs.take(SHORT_TEST_JOBS) else allJobs
        val results = mutableListOf<String>()

        val csv = File(dir, kind.csvName)
        val header = if (kind == TtsSessionKind.LATENCY) LatencyRecord.HEADER else FileRecord.HEADER
        csv.writeText(TtsCsv.row(header) + "\n")
        val fileRecords = mutableListOf<FileRecord>()

        // Calentamiento fuera de la muestra con la frase de prueba (§2.6, punto 3); queda en el CSV como primera fila.
        onProgress("Calentamiento")
        val warmText = TtsMeasurement.TEST_PHRASE
        val warmJob = TtsJob("calentamiento", "-", 0, 0)
        val warmSha = sha256Hex(warmText.toByteArray(Charsets.UTF_8))
        if (kind == TtsSessionKind.LATENCY) {
            val timing = measurement.speak(voice, warmText)
            csv.appendText(TtsCsv.row(LatencyRecord(voiceContext, warmJob, warmSha, warmText.length, true, timing).values()) + "\n")
        } else {
            val scratch = File(context.cacheDir, "tts_calentamiento.wav")
            val timing = measurement.synthesizeToFile(voice, warmText, scratch)
            val wav = scratch.takeIf { it.exists() }?.readBytes()?.let(WavInfo::parse)
            scratch.delete()
            csv.appendText(TtsCsv.row(FileRecord(voiceContext, warmJob, warmSha, warmText.length, timing, null, null, null, wav).values()) + "\n")
        }

        for (job in jobs) {
            onProgress("${kind.label}: ${job.order}/${jobs.size} · ${job.itemId} r${job.repetition}")
            val text = items.getValue(job.itemId).verbalized
            val textSha = sha256Hex(text.toByteArray(Charsets.UTF_8))
            if (kind == TtsSessionKind.LATENCY) {
                val timing = measurement.speak(voice, text)
                results += timing.result
                csv.appendText(TtsCsv.row(LatencyRecord(voiceContext, job, textSha, text.length, false, timing).values()) + "\n")
            } else {
                val name = TtsManifestCsv.audioName(job)
                val target = File(dir, name)
                val timing = measurement.synthesizeToFile(voice, text, target)
                val bytes = target.takeIf { timing.result == "ok" && it.exists() }?.readBytes()
                val record = FileRecord(
                    voiceContext, job, textSha, text.length, timing,
                    file = bytes?.let { name }, sha256 = bytes?.let(::sha256Hex), bytes = bytes?.size?.toLong(),
                    wav = bytes?.let(WavInfo::parse),
                )
                results += if (timing.result == "ok" && bytes == null) "error" else timing.result
                fileRecords += record
                csv.appendText(TtsCsv.row(record.values()) + "\n")
            }
        }

        if (kind == TtsSessionKind.FILES) File(dir, "MANIFEST.csv").writeText(TtsManifestCsv.document(fileRecords))
        val counts = results.groupingBy { it }.eachCount()
        val incidents = counts.filterKeys { it != "ok" }.entries.joinToString("; ") { "${it.value} ${it.key}" }
        val logbook = LogbookRow(
            startedAt, OffsetDateTime.now().toString(), phone, kind.label + if (shortTest) " (prueba)" else "",
            "${info.name} (${info.localeTag})", batteryStart, measurement.batteryPct(), airplane, volumeStart,
            measurement.musicVolume(), incidents, kind.csvName,
        )
        File(dir, "bitacora.csv").writeText(TtsCsv.document(LogbookRow.HEADER, listOf(logbook.values())))

        val manifest = buildJsonObject {
            put("condicion", "D0")
            put("sesion", kind.label)
            put("muestra", !shortTest)
            put("app", appVersion())
            put("telefono", phone)
            put("semilla", TtsSchedule.DEFAULT_SEED)
            put("inicio", startedAt)
            put("fin", logbook.finishedAt)
            putJsonObject("corpus") {
                put("archivo", corpusFile.name)
                put("sha256", sha256Hex(corpusFile.readBytes()))
                put("reglas", corpus.rulesVersion)
            }
            put("voz", info.name)
            put("motor", measurement.defaultEngine)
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

    private fun appVersion(): String = try {
        context.packageManager.getPackageInfo(context.packageName, 0).versionName.orEmpty()
    } catch (e: Exception) {
        "desconocida"
    }
}

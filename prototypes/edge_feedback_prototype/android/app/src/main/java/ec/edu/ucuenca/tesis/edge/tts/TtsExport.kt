package ec.edu.ucuenca.tesis.edge.tts

/**
 * Filas y archivos que exporta la medición de `D0` (§8 y Anexo A del protocolo; decisión 9 del plan). Las columnas
 * están en español como en los otros CSV de la app; los valores de Android se guardan tal cual.
 */
object TtsCsv {
    fun escape(value: Any?): String {
        val text = value?.toString().orEmpty()
        return if (text.any { it == ',' || it == '"' || it == '\n' || it == '\r' }) "\"" + text.replace("\"", "\"\"") + "\"" else text
    }

    fun row(values: List<Any?>): String = values.joinToString(",") { escape(it) }

    fun document(header: List<String>, rows: List<List<Any?>>): String =
        (listOf(row(header)) + rows.map(::row)).joinToString("\n") + "\n"
}

/** Motor y voz con que se sintetiza, repetidos en cada fila como pide la §8. */
data class TtsVoiceContext(
    val phone: String,
    val engine: String,
    val engineVersion: String,
    val voice: VoiceInfo,
    val rulesVersion: String,
)

/** Resultado de una síntesis: `ok`, `error` (onError), `timeout` o `too_long` (más que getMaxSpeechInputLength). */
data class SynthesisTiming(
    val result: String,
    val errorCode: Int? = null,
    val beginSynthesisMs: Double? = null,
    val startMs: Double? = null,
    val doneMs: Double? = null,
    val sampleRate: Int? = null,
    val audioFormat: Int? = null,
    val channels: Int? = null,
)

data class LatencyRecord(
    val context: TtsVoiceContext,
    val job: TtsJob,
    val textSha256: String,
    val characters: Int,
    val warmup: Boolean,
    val timing: SynthesisTiming,
) {
    fun values(): List<Any?> = common(context) + listOf(
        job.itemId, job.category, job.repetition, job.order, if (warmup) "si" else "no", textSha256, characters,
        timing.result, timing.errorCode, ms(timing.beginSynthesisMs), ms(timing.startMs), ms(timing.doneMs),
        timing.sampleRate, timing.audioFormat, timing.channels,
    )

    companion object {
        val HEADER = COMMON_HEADER + listOf(
            "item_id", "categoria", "repeticion", "orden", "calentamiento", "texto_sha256", "caracteres",
            "resultado", "codigo_error", "ms_hasta_onBeginSynthesis", "ms_hasta_onStart", "ms_hasta_onDone",
            "frecuencia_hz", "formato_audio", "canales",
        )
    }
}

data class FileRecord(
    val context: TtsVoiceContext,
    val job: TtsJob,
    val textSha256: String,
    val characters: Int,
    val timing: SynthesisTiming,
    val file: String?,
    val sha256: String?,
    val bytes: Long?,
    val wav: WavInfo?,
) {
    fun values(): List<Any?> = common(context) + listOf(
        job.itemId, job.category, job.repetition, job.order, textSha256, characters,
        timing.result, timing.errorCode, ms(timing.beginSynthesisMs), ms(timing.doneMs),
        timing.sampleRate, timing.audioFormat, timing.channels,
        file, sha256, bytes, wav?.formatCode, wav?.bitsPerSample, wav?.sampleRate, wav?.channels,
        wav?.let { "%.3f".format(java.util.Locale.US, it.durationSeconds) }, wav?.let { if (it.isPcm16) "si" else "no" },
    )

    companion object {
        val HEADER = COMMON_HEADER + listOf(
            "item_id", "categoria", "repeticion", "orden", "texto_sha256", "caracteres",
            "resultado", "codigo_error", "ms_hasta_onBeginSynthesis", "ms_hasta_onDone",
            "frecuencia_hz", "formato_audio", "canales",
            "archivo", "sha256", "bytes", "wav_formato", "wav_bits", "wav_frecuencia_hz", "wav_canales", "duracion_s", "pcm16",
        )
    }
}

private val COMMON_HEADER = listOf(
    "telefono", "motor", "motor_version", "voz", "variante", "red_requerida", "calidad_declarada", "latencia_declarada", "reglas",
)

private fun common(c: TtsVoiceContext): List<Any?> = listOf(
    c.phone, c.engine, c.engineVersion, c.voice.name, c.voice.localeTag, if (c.voice.networkRequired) "si" else "no",
    c.voice.quality, c.voice.latency, c.rulesVersion,
)

private fun ms(value: Double?): String? = value?.let { "%.1f".format(java.util.Locale.US, it) }

/** `MANIFEST.csv` con el mismo formato que la corrida de `N` (`file`, `sha256`, `bytes`), que lee `AR7`. */
object TtsManifestCsv {
    val HEADER = listOf("file", "sha256", "bytes")

    fun document(records: List<FileRecord>): String =
        TtsCsv.document(HEADER, records.filter { it.timing.result == "ok" && it.file != null }.map { listOf(it.file, it.sha256, it.bytes) })

    fun audioName(job: TtsJob): String = "audio/${job.itemId}_r${job.repetition}.wav"
}

/** Una fila de la bitácora del Anexo A por sesión; las incidencias manuales se agregan al pasar los datos al PC. */
data class LogbookRow(
    val startedAt: String,
    val finishedAt: String,
    val phone: String,
    val session: String,
    val voice: String,
    val batteryStart: Int?,
    val batteryEnd: Int?,
    val airplaneMode: Boolean,
    val volumeStart: Int?,
    val volumeEnd: Int?,
    val incidents: String,
    val csv: String,
    val condition: String = "D0",
) {
    fun values(): List<Any?> = listOf(
        startedAt, finishedAt, phone, condition, session, voice, batteryStart, batteryEnd, if (airplaneMode) "si" else "no",
        volumeStart, volumeEnd, incidents, csv,
    )

    companion object {
        val HEADER = listOf(
            "inicio", "fin", "telefono", "condicion", "sesion", "variante", "bateria_inicial", "bateria_final", "modo_avion",
            "volumen_inicial", "volumen_final", "incidencias", "csv",
        )
    }
}

/** Condiciones de inicio de `D0` (§2.6, punto 2; decisión 5 del plan): modo avión, batería ≥ 50 % y sin cargador. */
object D0Preconditions {
    const val MIN_BATTERY_PCT = 50

    fun reasons(airplaneMode: Boolean, batteryPct: Int?, charging: Boolean): List<String> = buildList {
        if (!airplaneMode) add("Modo avión desactivado")
        if (batteryPct == null) add("No se pudo leer la batería")
        else if (batteryPct < MIN_BATTERY_PCT) add("Batería al $batteryPct % (se requiere ≥ $MIN_BATTERY_PCT %)")
        if (charging) add("Cargador conectado")
    }
}

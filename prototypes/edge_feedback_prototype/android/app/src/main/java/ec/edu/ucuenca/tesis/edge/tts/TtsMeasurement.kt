package ec.edu.ucuenca.tesis.edge.tts

import android.content.Context
import android.content.pm.PackageManager
import android.media.AudioManager
import android.os.BatteryManager
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.StatFs
import android.os.SystemClock
import android.provider.Settings
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.speech.tts.Voice
import ec.edu.ucuenca.tesis.edge.metrics.BatteryReader
import ec.edu.ucuenca.tesis.edge.metrics.DeviceMetadata
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withTimeoutOrNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import kotlinx.serialization.json.putJsonObject
import java.io.File
import java.util.Locale
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap
import kotlin.coroutines.resume

/**
 * Lector integrado de Android (`D0`) para la medición del protocolo de síntesis de voz (AR4a): motor por defecto,
 * ficha del Anexo A, latencia de `speak()` a `onStart()` (§2.6, punto 4) y archivos de `synthesizeToFile()`.
 * Las síntesis van una tras otra: la siguiente empieza cuando la anterior termina, falla o agota el tiempo.
 */
class TtsMeasurement(private val context: Context) {

    companion object {
        const val TIMEOUT_MS = 5 * 60 * 1000L  // decisión 8 del plan
        const val TEST_PHRASE =
            "Ayer llegó el niño por la calle; ya lleva un año estudiando y resuelve la ecuación 4x menos 3 igual a 9."

        /** Identificador legible del teléfono para los nombres de archivo (p. ej. `RMX2151`). */
        fun phoneName(): String = Build.MODEL.replace(Regex("[^A-Za-z0-9_-]"), "_").ifBlank { "telefono" }
    }

    /** Tiempos de una síntesis en curso, en milisegundos desde la llamada. */
    private class Pending(val startedNs: Long) {
        val done = CompletableDeferred<SynthesisTiming>()
        @Volatile var beginMs: Double? = null
        @Volatile var startMs: Double? = null
        @Volatile var sampleRate: Int? = null
        @Volatile var audioFormat: Int? = null
        @Volatile var channels: Int? = null

        fun elapsedMs() = (SystemClock.elapsedRealtimeNanos() - startedNs) / 1e6
        fun finish(result: String, errorCode: Int? = null) {
            done.complete(SynthesisTiming(result, errorCode, beginMs, startMs, elapsedMs(), sampleRate, audioFormat, channels))
        }
    }

    private var tts: TextToSpeech? = null
    private val pending = ConcurrentHashMap<String, Pending>()

    var defaultEngine: String = ""
        private set

    /** Conecta con el motor por defecto del teléfono, tal como lo tendría el estudiante (`AU-D3`). */
    suspend fun open(): Boolean {
        if (tts != null) return true
        lateinit var engine: TextToSpeech
        val status = suspendCancellableCoroutine { continuation ->
            engine = TextToSpeech(context) { code -> if (continuation.isActive) continuation.resume(code) }
        }
        if (status != TextToSpeech.SUCCESS) {
            engine.shutdown()
            return false
        }
        engine.setOnUtteranceProgressListener(listener)
        defaultEngine = engine.defaultEngine.orEmpty()
        tts = engine
        return true
    }

    fun close() {
        tts?.stop()
        tts?.shutdown()
        tts = null
        pending.values.forEach { it.finish("error", -1) }
        pending.clear()
    }

    private val listener = object : UtteranceProgressListener() {
        override fun onBeginSynthesis(utteranceId: String, sampleRateInHz: Int, audioFormat: Int, channelCount: Int) {
            pending[utteranceId]?.let {
                it.beginMs = it.elapsedMs(); it.sampleRate = sampleRateInHz; it.audioFormat = audioFormat; it.channels = channelCount
            }
        }

        override fun onStart(utteranceId: String) {
            pending[utteranceId]?.let { if (it.startMs == null) it.startMs = it.elapsedMs() }
        }

        override fun onDone(utteranceId: String) {
            pending.remove(utteranceId)?.finish("ok")
        }

        override fun onError(utteranceId: String, errorCode: Int) {
            pending.remove(utteranceId)?.finish("error", errorCode)
        }

        @Deprecated("Deprecated in Java")
        override fun onError(utteranceId: String) {
            pending.remove(utteranceId)?.finish("error")
        }

        override fun onStop(utteranceId: String, interrupted: Boolean) {
            pending.remove(utteranceId)?.finish("error", -2)
        }
    }

    // ------------------------------------------------------------------------------------------- voces y ficha

    fun androidVoices(): List<Voice> = tts?.voices?.toList().orEmpty().sortedBy { it.name }

    fun voiceInfo(voice: Voice): VoiceInfo = VoiceInfo(
        name = voice.name,
        localeTag = voice.locale.toLanguageTag(),
        networkRequired = voice.isNetworkConnectionRequired,
        notInstalled = TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED in voice.features.orEmpty(),
        quality = voice.quality,
        latency = voice.latency,
        features = voice.features.orEmpty().sorted(),
    )

    fun voices(): List<VoiceInfo> = androidVoices().map(::voiceInfo)

    fun engineVersion(): String = try {
        val info = context.packageManager.getPackageInfo(defaultEngine, 0)
        val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) info.longVersionCode else @Suppress("DEPRECATION") info.versionCode.toLong()
        "${info.versionName} ($code)"
    } catch (e: PackageManager.NameNotFoundException) {
        "desconocida"
    }

    /** Resultado de `isLanguageAvailable()` para las variantes del Anexo A, con su nombre. */
    fun languageAvailability(): Map<String, String> = VoiceRanking.LANGUAGE_TAGS.associateWith { tag ->
        when (tts?.isLanguageAvailable(Locale.forLanguageTag(tag))) {
            TextToSpeech.LANG_COUNTRY_VAR_AVAILABLE -> "LANG_COUNTRY_VAR_AVAILABLE"
            TextToSpeech.LANG_COUNTRY_AVAILABLE -> "LANG_COUNTRY_AVAILABLE"
            TextToSpeech.LANG_AVAILABLE -> "LANG_AVAILABLE"
            TextToSpeech.LANG_MISSING_DATA -> "LANG_MISSING_DATA"
            TextToSpeech.LANG_NOT_SUPPORTED -> "LANG_NOT_SUPPORTED"
            null -> "sin motor"
            else -> "desconocido"
        }
    }

    /** Ficha TTS del teléfono (Anexo A). */
    fun ficha(chosen: VoiceInfo?, reason: String?, esEcDownload: String): JsonObject {
        val voices = voices()
        return buildJsonObject {
            put("telefono", phoneName())
            put("fabricante_modelo", "${Build.MANUFACTURER} ${Build.MODEL}")
            put("android_id", DeviceMetadata.deviceId(context))
            put("android", DeviceMetadata.soVersion())
            put("motor_por_defecto", defaultEngine)
            // Ajuste del sistema tal como está; puede apuntar a un motor no instalado, y entonces Android usa otro.
            put("ajuste_motor_por_defecto", Settings.Secure.getString(context.contentResolver, "tts_default_synth"))
            put("version_motor", engineVersion())
            putJsonArray("motores_instalados") {
                tts?.engines.orEmpty().forEach { engine ->
                    add(buildJsonObject { put("paquete", engine.name); put("nombre", engine.label) })
                }
            }
            putJsonArray("voces") {
                voices.forEach { v ->
                    add(buildJsonObject {
                        put("nombre", v.name); put("locale", v.localeTag); put("red_requerida", v.networkRequired)
                        put("no_instalada", v.notInstalled); put("calidad", v.quality); put("latencia", v.latency)
                        put("caracteristicas", buildJsonArray { v.features.forEach { add(kotlinx.serialization.json.JsonPrimitive(it)) } })
                    })
                }
            }
            putJsonObject("isLanguageAvailable") { languageAvailability().forEach { (tag, result) -> put(tag, result) } }
            put("descarga_es_EC", esEcDownload)
            putJsonArray("candidatas_AU_D3") { VoiceRanking.candidates(voices).forEach { add(kotlinx.serialization.json.JsonPrimitive(it.name)) } }
            put("voz_elegida", chosen?.name)
            put("motivo", reason)
            put("espacio_libre_data_mb", StatFs(Environment.getDataDirectory().path).availableBytes / (1024 * 1024))
            put("max_longitud_texto", TextToSpeech.getMaxSpeechInputLength())
        }
    }

    // ------------------------------------------------------------------------------------------- condiciones

    fun airplaneMode(): Boolean = Settings.Global.getInt(context.contentResolver, Settings.Global.AIRPLANE_MODE_ON, 0) != 0
    fun batteryPct(): Int? = BatteryReader.levelPct(context)
    fun charging(): Boolean = (context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager).isCharging
    fun musicVolume(): Int? = (context.getSystemService(Context.AUDIO_SERVICE) as? AudioManager)?.getStreamVolume(AudioManager.STREAM_MUSIC)
    fun startProblems(): List<String> = D0Preconditions.reasons(airplaneMode(), batteryPct(), charging())

    // ------------------------------------------------------------------------------------------- síntesis

    private fun useVoice(voice: Voice): Boolean = tts?.setVoice(voice) == TextToSpeech.SUCCESS

    /** `speak()` con `QUEUE_FLUSH`; espera a `onDone()`, `onError()` o el tiempo máximo. */
    suspend fun speak(voice: Voice, text: String): SynthesisTiming =
        synthesize(voice, text) { engine, id -> engine.speak(text, TextToSpeech.QUEUE_FLUSH, Bundle(), id) }

    /** `synthesizeToFile()` al archivo dado; espera igual que [speak]. */
    suspend fun synthesizeToFile(voice: Voice, text: String, file: File): SynthesisTiming {
        file.parentFile?.mkdirs()
        return synthesize(voice, text) { engine, id -> engine.synthesizeToFile(text, Bundle(), file, id) }
    }

    private suspend fun synthesize(voice: Voice, text: String, call: (TextToSpeech, String) -> Int): SynthesisTiming {
        val engine = tts ?: return SynthesisTiming("error", -1)
        if (text.length > TextToSpeech.getMaxSpeechInputLength()) return SynthesisTiming("too_long")
        if (!useVoice(voice)) return SynthesisTiming("error", -100)
        val id = UUID.randomUUID().toString()
        val entry = Pending(SystemClock.elapsedRealtimeNanos())
        pending[id] = entry
        if (call(engine, id) != TextToSpeech.SUCCESS) {
            pending.remove(id)
            return SynthesisTiming("error", -101)
        }
        return withTimeoutOrNull(TIMEOUT_MS) { entry.done.await() } ?: run {
            pending.remove(id)
            engine.stop()
            SynthesisTiming("timeout", null, entry.beginMs, entry.startMs, entry.elapsedMs(), entry.sampleRate, entry.audioFormat, entry.channels)
        }
    }
}

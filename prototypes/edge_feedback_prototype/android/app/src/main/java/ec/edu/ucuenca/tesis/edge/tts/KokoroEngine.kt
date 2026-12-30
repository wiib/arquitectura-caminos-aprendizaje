package ec.edu.ucuenca.tesis.edge.tts

import android.os.SystemClock
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsKokoroModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import ec.edu.ucuenca.tesis.edge.metrics.RamPeakMonitor
import java.io.File

/** Resultado de una síntesis de Kokoro: audio concatenado de los fragmentos y sus tiempos (§2.6, punto 4; §3). */
data class KokoroSynthesis(
    val samples: FloatArray,
    val sampleRate: Int,
    val fragments: Int,
    val longestFragment: Int,
    val firstSamplesMs: Double?,
    val totalMs: Double,
    val peakRamMb: Long,
) {
    val audioSeconds: Double get() = if (sampleRate > 0) samples.size.toDouble() / sampleRate else 0.0
}

/**
 * Kokoro-82M (`kokoro-multi-lang-v1_0`) con sherpa-onnx 1.13.8 (`AU-D10`, ruta A; decisiones 3–8 de
 * PLAN-audio-kokoro-android.md). El idioma de espeak-ng (`lang`) se fija al crear el motor, así que cambiar entre
 * `es` y `es-419` exige cargarlo de nuevo. Las llamadas son bloqueantes: se hacen fuera del hilo principal.
 */
class KokoroEngine(private val dir: File, val lang: String) {

    companion object {
        const val SHERPA_ONNX_VERSION = "1.13.8"
        const val SPEAKER_ID = 28  // ef_dora
        const val SPEAKER = "ef_dora"
        const val THREADS = 4
        const val SPEED = 1.0f
    }

    private var tts: OfflineTts? = null

    /** Tiempo de carga en ms y RAM pico (PSS) durante la carga. */
    data class Load(val ms: Double, val peakRamMb: Long, val sampleRate: Int, val speakers: Int)

    fun load(): Load {
        release()
        val config = OfflineTtsConfig(
            model = OfflineTtsModelConfig(
                kokoro = OfflineTtsKokoroModelConfig(
                    model = File(dir, KokoroWeightsReader.MODEL).path,
                    voices = File(dir, KokoroWeightsReader.VOICES).path,
                    tokens = File(dir, KokoroWeightsReader.TOKENS).path,
                    dataDir = File(dir, KokoroWeightsReader.ESPEAK).path,
                    lang = lang,
                ),
                numThreads = THREADS,
                provider = "cpu",
            ),
            maxNumSentences = 1,
        )
        val monitor = RamPeakMonitor().start()
        val started = SystemClock.elapsedRealtimeNanos()
        val engine = OfflineTts(assetManager = null, config = config)
        val ms = (SystemClock.elapsedRealtimeNanos() - started) / 1e6
        tts = engine
        return Load(ms, monitor.stopAndGetPeakMb(), engine.sampleRate(), engine.numSpeakers())
    }

    /** Sintetiza fragmento por fragmento ([KokoroText.split]); la latencia es la primera muestra del primer fragmento. */
    fun synthesize(text: String): KokoroSynthesis {
        val engine = checkNotNull(tts) { "Kokoro no está cargado" }
        val fragments = KokoroText.split(text)
        val monitor = RamPeakMonitor().start()
        val started = SystemClock.elapsedRealtimeNanos()
        val callback = FirstSamples(started)
        val parts = ArrayList<FloatArray>(fragments.size)
        for (fragment in fragments) {
            parts += engine.generateWithCallback(fragment, SPEAKER_ID, SPEED, callback).samples
        }
        val firstMs = callback.firstMs
        val totalMs = (SystemClock.elapsedRealtimeNanos() - started) / 1e6
        val samples = FloatArray(parts.sumOf { it.size }).also { out ->
            var offset = 0
            for (part in parts) { part.copyInto(out, offset); offset += part.size }
        }
        return KokoroSynthesis(
            samples, engine.sampleRate(), fragments.size, fragments.maxOfOrNull { it.length } ?: 0,
            firstMs, totalMs, monitor.stopAndGetPeakMb(),
        )
    }

    fun release() {
        tts?.release()
        tts = null
    }

    /**
     * Callback de `generateWithCallback`. Es una clase con nombre a propósito: el código nativo de sherpa-onnx busca el
     * método `invoke([F)Ljava/lang/Integer;`, que una lambda de Kotlin 2 (compilada con invokedynamic) no tiene, y la
     * app aborta con `NoSuchMethodError`.
     */
    private class FirstSamples(private val startedNs: Long) : (FloatArray) -> Int {
        @Volatile var firstMs: Double? = null

        override fun invoke(samples: FloatArray): Int {
            if (firstMs == null) firstMs = (SystemClock.elapsedRealtimeNanos() - startedNs) / 1e6
            return 1
        }
    }
}

package ec.edu.ucuenca.tesis.edge.tts

import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.roundToInt

/**
 * División del texto para Kokoro (protocolo §2.2 y decisión 5 de PLAN-audio-kokoro-android.md): con espeak-ng, Kokoro
 * no divide los párrafos y corta cada fragmento en 510 fonemas, así que el texto verbalizado se divide por líneas y,
 * dentro de cada línea, después de `.`, `?`, `!`, `;` o `:` seguidos de espacio.
 */
object KokoroText {
    const val PATTERN = "líneas; después de . ? ! ; : seguidos de espacio"
    private val SENTENCE_END = Regex("(?<=[.?!;:])\\s+")

    fun split(text: String): List<String> =
        text.split('\n').flatMap { line -> line.split(SENTENCE_END) }.map { it.trim() }.filter { it.isNotEmpty() }
}

/** WAV PCM de 16 bits, mono, a partir de las muestras en coma flotante que devuelve sherpa-onnx. */
object PcmWav {
    fun encode(samples: FloatArray, sampleRate: Int): ByteArray {
        val data = ByteBuffer.allocate(samples.size * 2).order(ByteOrder.LITTLE_ENDIAN)
        for (sample in samples) data.putShort((sample.coerceIn(-1f, 1f) * 32767f).roundToInt().toShort())
        val header = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN)
        header.put("RIFF".toByteArray(Charsets.US_ASCII)).putInt(36 + data.capacity()).put("WAVE".toByteArray(Charsets.US_ASCII))
        header.put("fmt ".toByteArray(Charsets.US_ASCII)).putInt(16).putShort(1).putShort(1).putInt(sampleRate)
            .putInt(sampleRate * 2).putShort(2).putShort(16)
        header.put("data".toByteArray(Charsets.US_ASCII)).putInt(data.capacity())
        return ByteArrayOutputStream(44 + data.capacity()).apply { write(header.array()); write(data.array()) }.toByteArray()
    }
}

/** Factor de tiempo real (`AU-P11`): tiempo de síntesis / duración del audio; > 1 sintetiza más lento de lo que suena. */
fun realTimeFactor(synthesisMs: Double, audioSeconds: Double): Double? =
    if (audioSeconds > 0) synthesisMs / 1000.0 / audioSeconds else null

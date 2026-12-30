package ec.edu.ucuenca.tesis.edge.tts

import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Formato de un WAV leído de su cabecera RIFF. `synthesizeToFile()` no garantiza el formato: depende del motor
 * (§8), y la prueba de escucha (`AR7`) solo acepta PCM de 16 bits, así que se registra lo que salió.
 */
data class WavInfo(
    val formatCode: Int,
    val channels: Int,
    val sampleRate: Int,
    val bitsPerSample: Int,
    val dataBytes: Long,
) {
    val isPcm16: Boolean get() = formatCode == 1 && bitsPerSample == 16
    val durationSeconds: Double
        get() = if (sampleRate > 0 && channels > 0 && bitsPerSample > 0) dataBytes.toDouble() / (sampleRate.toLong() * channels * (bitsPerSample / 8)) else 0.0

    companion object {
        /** Lee `fmt ` y `data` saltando otros bloques (`LIST`, `fact`); null si no es un WAV válido. */
        fun parse(bytes: ByteArray): WavInfo? {
            if (bytes.size < 12) return null
            val buffer = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
            if (String(bytes, 0, 4, Charsets.US_ASCII) != "RIFF" || String(bytes, 8, 4, Charsets.US_ASCII) != "WAVE") return null
            var offset = 12
            var format: IntArray? = null
            var dataBytes: Long? = null
            while (offset + 8 <= bytes.size) {
                val id = String(bytes, offset, 4, Charsets.US_ASCII)
                val size = buffer.getInt(offset + 4).toLong() and 0xFFFFFFFFL
                val body = offset + 8
                when (id) {
                    "fmt " -> if (body + 16 <= bytes.size) {
                        format = intArrayOf(
                            buffer.getShort(body).toInt() and 0xFFFF,
                            buffer.getShort(body + 2).toInt() and 0xFFFF,
                            buffer.getInt(body + 4),
                            buffer.getShort(body + 14).toInt() and 0xFFFF,
                        )
                    }
                    // Algunos motores dejan el tamaño en 0 o mayor que el archivo: se usa lo que hay.
                    "data" -> dataBytes = (bytes.size - body).toLong().let { available -> if (size in 1..available) size else available }
                }
                if (id == "data") break
                offset = body + size.toInt() + (size.toInt() and 1)
            }
            val f = format ?: return null
            return WavInfo(f[0], f[1], f[2], f[3], dataBytes ?: return null)
        }
    }
}

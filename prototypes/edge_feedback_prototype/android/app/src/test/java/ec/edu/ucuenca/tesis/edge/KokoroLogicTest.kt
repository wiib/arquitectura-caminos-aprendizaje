package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.tts.KokoroText
import ec.edu.ucuenca.tesis.edge.tts.KokoroWeightsReader
import ec.edu.ucuenca.tesis.edge.tts.PcmWav
import ec.edu.ucuenca.tesis.edge.tts.WavInfo
import ec.edu.ucuenca.tesis.edge.tts.realTimeFactor
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Lógica de Kokoro en el teléfono (`D1`, AR4b; AUDIO_SYNTHESIS_PROTOCOL.md §2.2, §2.6 y §3): división del texto, WAV
 * PCM de 16 bits, factor de tiempo real y verificación de los pesos. Las llamadas a sherpa-onnx se prueban en el
 * teléfono (decisión 11 de PLAN-audio-kokoro-android.md).
 */
class KokoroLogicTest {

    @Test
    fun textIsSplitByLinesAndSentenceEnds() {
        val text = "Primero: suma 2 más 3. ¿Cuánto da? ¡Cinco!\n\nLuego; resta 1.\nx igual a 4,5 y 3.14 queda"
        assertEquals(
            listOf("Primero:", "suma 2 más 3.", "¿Cuánto da?", "¡Cinco!", "Luego;", "resta 1.", "x igual a 4,5 y 3.14 queda"),
            KokoroText.split(text),
        )
        assertEquals(emptyList<String>(), KokoroText.split(" \n \n"))
    }

    @Test
    fun wavIsPcm16MonoWithClippedSamples() {
        val bytes = PcmWav.encode(floatArrayOf(0f, 0.5f, -1f, 2f, -3f), 24000)
        val info = WavInfo.parse(bytes)!!
        assertTrue(info.isPcm16)
        assertEquals(1, info.channels)
        assertEquals(24000, info.sampleRate)
        assertEquals(10L, info.dataBytes)
        val data = ByteBuffer.wrap(bytes, 44, 10).order(ByteOrder.LITTLE_ENDIAN)
        assertEquals(listOf<Short>(0, 16384, -32767, 32767, -32767), List(5) { data.short })
    }

    @Test
    fun realTimeFactorIsSynthesisOverAudio() {
        assertEquals(0.5, realTimeFactor(2000.0, 4.0)!!, 1e-9)
        assertEquals(1.25, realTimeFactor(5000.0, 4.0)!!, 1e-9)
        assertNull(realTimeFactor(100.0, 0.0))
    }

    @Test
    fun weightsAreCheckedFileByFile() {
        val weights = KokoroWeightsReader.parse(
            """
            {"paquete": "kokoro-multi-lang-v1_0.tar.bz2", "paquete_sha256": "6070", "otro": 1,
             "archivos": {"model.onnx": "aa", "voices.bin": "bb", "tokens.txt": "cc", "espeak-ng-data/es_dict": "dd"}}
            """.trimIndent()
        )
        val good = mapOf("model.onnx" to "aa", "voices.bin" to "bb", "tokens.txt" to "cc", "espeak-ng-data/es_dict" to "dd")
        assertTrue(KokoroWeightsReader.problems(weights) { good[it] }.isEmpty())
        val bad = good + ("voices.bin" to "zz") - "tokens.txt"
        assertEquals(
            listOf("Falta tokens.txt", "voices.bin no coincide con su SHA-256"),
            KokoroWeightsReader.problems(weights) { bad[it] }.sorted(),
        )
        val incomplete = weights.copy(archivos = mapOf("model.onnx" to "aa"))
        assertEquals(
            listOf("pesos.json no lista voices.bin", "pesos.json no lista tokens.txt", "pesos.json no lista espeak-ng-data/"),
            KokoroWeightsReader.problems(incomplete) { good[it] },
        )
    }
}

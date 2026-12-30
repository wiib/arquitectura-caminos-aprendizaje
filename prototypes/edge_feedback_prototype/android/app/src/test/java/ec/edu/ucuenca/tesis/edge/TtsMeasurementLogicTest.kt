package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.tts.D0Preconditions
import ec.edu.ucuenca.tesis.edge.tts.FileRecord
import ec.edu.ucuenca.tesis.edge.tts.LatencyRecord
import ec.edu.ucuenca.tesis.edge.tts.SynthesisTiming
import ec.edu.ucuenca.tesis.edge.tts.TtsCorpusItem
import ec.edu.ucuenca.tesis.edge.tts.TtsCorpusReader
import ec.edu.ucuenca.tesis.edge.tts.TtsCsv
import ec.edu.ucuenca.tesis.edge.tts.TtsJob
import ec.edu.ucuenca.tesis.edge.tts.TtsManifestCsv
import ec.edu.ucuenca.tesis.edge.tts.TtsSchedule
import ec.edu.ucuenca.tesis.edge.tts.TtsVoiceContext
import ec.edu.ucuenca.tesis.edge.tts.VoiceInfo
import ec.edu.ucuenca.tesis.edge.tts.VoiceRanking
import ec.edu.ucuenca.tesis.edge.tts.WavInfo
import ec.edu.ucuenca.tesis.edge.tts.sha256Hex
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Lógica de la medición del lector integrado (`D0`, AR4a; AUDIO_SYNTHESIS_PROTOCOL.md §2.5–§2.7, §8 y Anexo A):
 * voz según AU-D3, calendario determinista, integridad del corpus, cabecera WAV, CSV y condiciones de inicio.
 * Las llamadas a la API de TTS se prueban en el teléfono (decisión 10 de PLAN-audio-d0-measurement.md).
 */
class TtsMeasurementLogicTest {

    private fun voice(name: String, tag: String, network: Boolean = false, notInstalled: Boolean = false, quality: Int = 300) =
        VoiceInfo(name, tag, network, notInstalled, quality, 300)

    private fun item(id: String, category: String, text: String = "Texto $id.") =
        TtsCorpusItem(id, category, text, sha256Hex(text.toByteArray(Charsets.UTF_8)))

    private fun corpus(): List<TtsCorpusItem> =
        listOf("L1", "L2", "C").flatMap { c -> (1..12).map { item("$c-%02d".format(it), c) } } +
            (1..24).map { item("N%02d".format(it), "N") }

    // --------------------------------------------------------------------------------------------- AU-D3

    @Test
    fun tiersFollowTheOrderOfAuD3() {
        assertEquals(0, VoiceRanking.tier("es-EC"))
        assertEquals(1, VoiceRanking.tier("es-ES"))
        assertEquals(2, VoiceRanking.tier("es-US"))
        assertEquals(2, VoiceRanking.tier("es_419"))
        assertEquals(3, VoiceRanking.tier("es-MX"))
        assertEquals(3, VoiceRanking.tier("es"))
        assertNull(VoiceRanking.tier("en-US"))
    }

    @Test
    fun rankingDropsNetworkAndMissingVoicesAndSortsByVariantThenQuality() {
        val voices = listOf(
            voice("es-es-local", "es-ES"),
            voice("es-us-network", "es-US", network = true),
            voice("es-us-low", "es-US", quality = 200),
            voice("es-us-high", "es-US", quality = 400),
            voice("es-mx", "es-MX"),
            voice("es-us-missing", "es-US", notInstalled = true),
            voice("en-us", "en-US"),
        )
        assertEquals(listOf("es-es-local", "es-us-high", "es-us-low", "es-mx"), VoiceRanking.rank(voices).map { it.name })
        assertEquals(listOf("es-es-local"), VoiceRanking.candidates(voices).map { it.name })
        assertTrue(VoiceRanking.reason(voices[0], voices).contains("es-ES"))
        val noSpain = voices.filter { it.localeTag != "es-ES" }
        assertEquals(listOf("es-us-high", "es-us-low"), VoiceRanking.candidates(noSpain).map { it.name })
        assertTrue(VoiceRanking.reason(noSpain[2], noSpain).contains("es-US"))
    }

    @Test
    fun esEcWinsAndNoSpanishOfflineVoiceGivesNoCandidates() {
        assertEquals(listOf("ec"), VoiceRanking.candidates(listOf(voice("es", "es-ES"), voice("us", "es-US"), voice("ec", "es-EC"))).map { it.name })
        assertTrue(VoiceRanking.candidates(listOf(voice("us", "es-US", network = true), voice("en", "en-US"))).isEmpty())
    }

    // --------------------------------------------------------------------------------------------- calendario

    @Test
    fun latencyScheduleUsesLongAndShortItemsThreeTimesInAFixedOrder() {
        val jobs = TtsSchedule.latency(corpus())
        assertEquals(108, jobs.size)
        assertTrue(jobs.none { it.category == "N" })
        assertEquals((1..108).toList(), jobs.map { it.order })
        assertEquals(36, jobs.map { it.itemId }.toSet().size)
        assertTrue(jobs.groupingBy { it.itemId }.eachCount().values.all { it == 3 })
        assertEquals(jobs, TtsSchedule.latency(corpus()))
        assertNotEquals(jobs, TtsSchedule.latency(corpus(), seed = 1))
        assertNotEquals(jobs.map { it.itemId }.take(36), corpus().filter { it.category != "N" }.map { it.itemId })
    }

    @Test
    fun fileScheduleUsesEveryItemOnceWithRepetitionOne() {
        val jobs = TtsSchedule.files(corpus())
        assertEquals(60, jobs.size)
        assertEquals(60, jobs.map { it.itemId }.toSet().size)
        assertTrue(jobs.all { it.repetition == 1 })
        assertEquals(jobs, TtsSchedule.files(corpus()))
    }

    // --------------------------------------------------------------------------------------------- corpus

    @Test
    fun corpusIsParsedAndItsHashesAreChecked() {
        val text = "Calcula, abre paréntesis, menos 2, cierra paréntesis."
        val json = """
            {"protocol": "thesis/AUDIO_SYNTHESIS_PROTOCOL.md", "rules_version": "3", "items": [
              {"item_id": "N24", "category": "N", "text": "Calcula (-2).", "verbalized": "$text",
               "verbalized_sha256": "${sha256Hex(text.toByteArray(Charsets.UTF_8))}", "expected_reading": "x"},
              {"item_id": "C-01", "category": "C", "verbalized": "Hola.", "verbalized_sha256": "00"}
            ]}
        """.trimIndent()
        val corpus = TtsCorpusReader.parse(json)
        assertEquals("3", corpus.rulesVersion)
        assertEquals(listOf("C-01: el texto verbalizado no coincide con su SHA-256"), TtsCorpusReader.problems(corpus))
        val repeated = corpus.copy(items = listOf(corpus.items[0], corpus.items[0]))
        assertEquals(listOf("Identificadores repetidos: N24"), TtsCorpusReader.problems(repeated))
    }

    // --------------------------------------------------------------------------------------------- WAV

    private fun wav(format: Int = 1, channels: Int = 1, rate: Int = 24000, bits: Int = 16, data: Int = 48000, extraChunk: Boolean = false, dataSize: Int = data): ByteArray {
        val extra = if (extraChunk) 8 + 4 else 0
        val buffer = ByteBuffer.allocate(12 + 24 + extra + 8 + data).order(ByteOrder.LITTLE_ENDIAN)
        buffer.put("RIFF".toByteArray()).putInt(4 + 24 + extra + 8 + data).put("WAVE".toByteArray())
        buffer.put("fmt ".toByteArray()).putInt(16).putShort(format.toShort()).putShort(channels.toShort()).putInt(rate)
            .putInt(rate * channels * bits / 8).putShort((channels * bits / 8).toShort()).putShort(bits.toShort())
        if (extraChunk) buffer.put("LIST".toByteArray()).putInt(4).put("INFO".toByteArray())
        buffer.put("data".toByteArray()).putInt(dataSize)
        return buffer.array()
    }

    @Test
    fun wavHeaderGivesFormatAndDuration() {
        val info = WavInfo.parse(wav(extraChunk = true))!!
        assertEquals(24000, info.sampleRate)
        assertEquals(1, info.channels)
        assertTrue(info.isPcm16)
        assertEquals(1.0, info.durationSeconds, 1e-9)
        assertFalse(WavInfo.parse(wav(format = 3, bits = 32))!!.isPcm16)
        assertEquals(48000L, WavInfo.parse(wav(dataSize = 0))!!.dataBytes)  // tamaño 0: se usa lo que hay
        assertNull(WavInfo.parse("no es un wav".toByteArray()))
    }

    // --------------------------------------------------------------------------------------------- CSV

    private val context = TtsVoiceContext("realme7", "com.google.android.tts", "1.2", VoiceInfo("es-us-x-sfb-local", "es-US", false, false, 400, 200), "3")

    @Test
    fun csvEscapesAndRowsMatchTheirHeaders() {
        assertEquals("\"a,b\",\"di \"\"x\"\"\",c", TtsCsv.row(listOf("a,b", "di \"x\"", "c")))
        val job = TtsJob("L1-01", "L1", 2, 5)
        val latency = LatencyRecord(context, job, "abc", 120, false, SynthesisTiming("ok", beginSynthesisMs = 80.25, startMs = 95.0, doneMs = 4000.0, sampleRate = 24000, audioFormat = 2, channels = 1))
        assertEquals(LatencyRecord.HEADER.size, latency.values().size)
        assertTrue(TtsCsv.row(latency.values()).contains("95.0"))
        val file = FileRecord(context, job, "abc", 120, SynthesisTiming("ok", doneMs = 900.0), "audio/L1-01_r2.wav", "ff", 1000, WavInfo.parse(wav()))
        assertEquals(FileRecord.HEADER.size, file.values().size)
    }

    @Test
    fun manifestCsvListsOnlySuccessfulFilesInTheCloudRunFormat() {
        val ok = FileRecord(context, TtsJob("C-01", "C", 1, 1), "a", 10, SynthesisTiming("ok"), "audio/C-01_r1.wav", "aa", 100, null)
        val failed = FileRecord(context, TtsJob("C-02", "C", 1, 2), "b", 10, SynthesisTiming("error", errorCode = -3), null, null, null, null)
        assertEquals("file,sha256,bytes\naudio/C-01_r1.wav,aa,100\n", TtsManifestCsv.document(listOf(ok, failed)))
        assertEquals("audio/N03_r1.wav", TtsManifestCsv.audioName(TtsJob("N03", "N", 1, 7)))
    }

    // --------------------------------------------------------------------------------------------- condiciones

    @Test
    fun startConditionsRequireAirplaneModeBatteryAndNoCharger() {
        assertTrue(D0Preconditions.reasons(airplaneMode = true, batteryPct = 50, charging = false).isEmpty())
        assertEquals(
            listOf("Modo avión desactivado", "Batería al 49 % (se requiere ≥ 50 %)", "Cargador conectado"),
            D0Preconditions.reasons(airplaneMode = false, batteryPct = 49, charging = true),
        )
        assertEquals(listOf("No se pudo leer la batería"), D0Preconditions.reasons(true, null, false))
    }
}

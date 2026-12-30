package ec.edu.ucuenca.tesis.edge.tts

import android.app.Application
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.util.Locale
import kotlin.math.roundToInt

/** Estado de la sección «Kokoro (D1)» de la pantalla de diagnóstico. */
data class KokoroUi(
    val weightsDir: String = "",
    val weightsStatus: String = "Sin verificar",
    val weightsOk: Boolean = false,
    val corpusStatus: String = "Sin leer",
    val corpusOk: Boolean = false,
    val lang: String = "es",
    val startProblems: List<String> = emptyList(),
    val running: Boolean = false,
    val progress: String? = null,
    val lastDir: String? = null,
    val summary: String? = null,
    val error: String? = null,
)

/** Medición de Kokoro-82M (AR4b), separada de la de `D0`; decisiones de PLAN-audio-kokoro-android.md. */
class KokoroViewModel(app: Application) : AndroidViewModel(app) {

    companion object {
        val LANGS = listOf("es", "es-419")
    }

    private val baseDir = app.getExternalFilesDir(null) ?: app.filesDir
    private val weightsDir = File(baseDir, "kokoro")
    private val corpusFile = File(baseDir, "tts/corpus_congelado.json")
    private val exportsDir: File get() = File(baseDir, "exports").apply { mkdirs() }
    private val measurement = TtsMeasurement(app)
    private var weights: KokoroWeights? = null
    private var corpus: TtsCorpus? = null

    private val _ui = MutableStateFlow(KokoroUi(weightsDir = weightsDir.path))
    val ui: StateFlow<KokoroUi> = _ui

    fun setLang(lang: String) = _ui.update { it.copy(lang = lang) }

    /** Verifica el SHA-256 de cada archivo de `pesos.json` y lee el corpus congelado. */
    fun verify() = work("Verificando pesos y corpus…") {
        val manifest = File(weightsDir, "pesos.json")
        val (ok, status) = if (!manifest.exists()) {
            weights = null
            false to "Falta pesos.json: copie los archivos con adb push (tools/preparar_kokoro.py)"
        } else {
            val parsed = KokoroWeightsReader.parse(manifest.readText())
            val problems = KokoroWeightsReader.problems(parsed) { KokoroWeightsReader.fileSha256(File(weightsDir, it)) }
            weights = parsed.takeIf { problems.isEmpty() }
            val mb = parsed.archivos.keys.sumOf { File(weightsDir, it).length() } / (1024.0 * 1024.0)
            problems.isEmpty() to if (problems.isEmpty()) "${parsed.archivos.size} archivos verificados, %.1f MB".format(Locale.US, mb)
            else problems.take(3).joinToString("; ")
        }
        val corpusResult = runCatching { TtsCorpusReader.parse(corpusFile.readText()) }
        val corpusProblems = corpusResult.map(TtsCorpusReader::problems).getOrElse { listOf("No se pudo leer ${corpusFile.name}") }
        corpus = corpusResult.getOrNull()?.takeIf { corpusProblems.isEmpty() }
        _ui.update {
            it.copy(
                weightsOk = ok, weightsStatus = status,
                corpusOk = corpusProblems.isEmpty(),
                corpusStatus = if (corpusProblems.isEmpty()) "${corpus!!.items.size} ítems, reglas ${corpus!!.rulesVersion}" else corpusProblems.joinToString("; "),
                startProblems = startProblems(),
            )
        }
    }

    private fun startProblems() = D1Preconditions.reasons(measurement.airplaneMode(), measurement.batteryPct(), measurement.charging())

    /** Frase de prueba con el `lang` elegido (decisión 4): carga Kokoro, sintetiza y reproduce. */
    fun playTestPhrase() = work("Frase de prueba con lang ${_ui.value.lang}…") {
        check(weights != null) { "Verifique los pesos primero" }
        val engine = KokoroEngine(weightsDir, _ui.value.lang)
        try {
            engine.load()
            val s = engine.synthesize(TtsMeasurement.TEST_PHRASE)
            _ui.update { it.copy(summary = "Frase de prueba (${engine.lang}): %.1f s de audio en %.0f ms".format(Locale.US, s.audioSeconds, s.totalMs)) }
            play(s.samples, s.sampleRate)
        } finally {
            engine.release()
        }
    }

    fun run(kind: KokoroSessionKind) {
        val state = _ui.value
        val problems = startProblems()
        when {
            state.running -> return
            weights == null || corpus == null -> { _ui.update { it.copy(error = "Verifique los pesos y el corpus primero") }; return }
            problems.isNotEmpty() -> { _ui.update { it.copy(startProblems = problems, error = "No se cumplen las condiciones de inicio") }; return }
        }
        work(null) {
            val dir = KokoroSessionRunner(getApplication(), measurement, exportsDir)
                .run(kind, weightsDir, weights!!, state.lang, corpus!!, corpusFile) { line -> _ui.update { it.copy(progress = line) } }
            _ui.update { it.copy(lastDir = dir.path, summary = summarize(File(dir, "kokoro.csv"))) }
        }
    }

    /** Mediana del factor de tiempo real en `L1` y `L2` y de la latencia, para avisar si supera 1,0 (decisión 6). */
    private fun summarize(csv: File): String {
        val lines = csv.readLines()
        val header = lines.first().split(',')
        val rows = lines.drop(1).map { it.split(',') }.filter { it.size == header.size && it[header.indexOf("calentamiento")] == "no" }
        fun column(name: String, categories: Set<String>) = rows.filter { it[header.indexOf("categoria")] in categories }
            .mapNotNull { it[header.indexOf(name)].toDoubleOrNull() }.sorted()
        fun median(values: List<Double>) = if (values.isEmpty()) null else values[values.size / 2].takeIf { values.size % 2 == 1 }
            ?: (values[values.size / 2 - 1] + values[values.size / 2]) / 2
        val rtf = median(column("factor_tiempo_real", setOf("L1", "L2")))
        val latency = median(column("ms_hasta_primera_muestra", setOf("L1", "L2", "C")))
        val rtfText = rtf?.let { "%.2f".format(Locale.US, it) + if (it > 1.0) " (supera 1,0: avise al autor antes de seguir)" else "" } ?: "—"
        return "Factor de tiempo real (mediana L1/L2): $rtfText · primera muestra (mediana): ${latency?.roundToInt() ?: "—"} ms"
    }

    private fun play(samples: FloatArray, sampleRate: Int) {
        val pcm = ShortArray(samples.size) { (samples[it].coerceIn(-1f, 1f) * 32767f).roundToInt().toShort() }
        val track = AudioTrack.Builder()
            .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
            .setAudioFormat(AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(sampleRate).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
            .setTransferMode(AudioTrack.MODE_STATIC)
            .setBufferSizeInBytes(pcm.size * 2)
            .build()
        track.write(pcm, 0, pcm.size)
        track.play()
        Thread.sleep((samples.size * 1000L / sampleRate) + 300)
        track.release()
    }

    private fun work(label: String?, block: suspend () -> Unit) {
        if (_ui.value.running) return
        _ui.update { it.copy(running = true, error = null, progress = label) }
        viewModelScope.launch {
            try {
                withContext(Dispatchers.Default) { block() }
            } catch (e: Throwable) {
                _ui.update { it.copy(error = "${e.javaClass.simpleName}: ${e.message}") }
            } finally {
                _ui.update { it.copy(running = false, progress = it.progress?.takeIf { p -> p.startsWith("Terminado") }) }
            }
        }
    }
}

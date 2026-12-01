package ec.edu.ucuenca.tesis.edge.tts

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.io.File

/** Estado de la sección «Medición de voz (D0)» de la pantalla de diagnóstico. */
data class TtsUi(
    val ready: Boolean = false,
    val engine: String = "",
    val engineVersion: String = "",
    val availability: Map<String, String> = emptyMap(),
    val candidates: List<VoiceInfo> = emptyList(),
    val usableCount: Int = 0,
    val chosen: String? = null,
    val corpusPath: String = "",
    val corpusStatus: String = "Sin leer",
    val corpusOk: Boolean = false,
    val startProblems: List<String> = emptyList(),
    val esEcDownload: String = "no intentada",
    val running: Boolean = false,
    val progress: String? = null,
    val lastDir: String? = null,
    val error: String? = null,
)

/**
 * Medición del lector integrado (AR4a), separada de [ec.edu.ucuenca.tesis.edge.AppViewModel] para no tocar el
 * flujo del estudiante (decisión 1 del plan).
 */
class TtsViewModel(app: Application) : AndroidViewModel(app) {

    private val measurement = TtsMeasurement(app)
    private val baseDir = app.getExternalFilesDir(null) ?: app.filesDir
    val exportsDir: File get() = File(baseDir, "exports").apply { mkdirs() }
    val corpusFile: File get() = File(baseDir, "tts/corpus_congelado.json")

    private val _ui = MutableStateFlow(TtsUi(corpusPath = corpusFile.path))
    val ui: StateFlow<TtsUi> = _ui
    private var corpus: TtsCorpus? = null

    fun start() = viewModelScope.launch {
        if (!measurement.open()) {
            _ui.update { it.copy(error = "No se pudo conectar con el motor TTS por defecto") }
            return@launch
        }
        refresh()
    }

    /** Vuelve a leer voces, disponibilidad, corpus y condiciones de inicio. */
    fun refresh() {
        val voices = measurement.voices()
        val candidates = VoiceRanking.candidates(voices)
        loadCorpus()
        _ui.update { state ->
            state.copy(
                ready = true,
                engine = measurement.defaultEngine,
                engineVersion = measurement.engineVersion(),
                availability = measurement.languageAvailability(),
                candidates = candidates,
                usableCount = VoiceRanking.rank(voices).size,
                chosen = state.chosen?.takeIf { name -> candidates.any { it.name == name } },
                startProblems = measurement.startProblems(),
                error = null,
            )
        }
    }

    private fun loadCorpus() {
        val file = corpusFile
        if (!file.exists()) {
            corpus = null
            _ui.update { it.copy(corpusOk = false, corpusStatus = "No está: cópielo con adb push") }
            return
        }
        try {
            val parsed = TtsCorpusReader.parse(file.readText())
            val problems = TtsCorpusReader.problems(parsed)
            corpus = parsed.takeIf { problems.isEmpty() }
            _ui.update {
                it.copy(
                    corpusOk = problems.isEmpty(),
                    corpusStatus = if (problems.isEmpty()) "${parsed.items.size} ítems, reglas ${parsed.rulesVersion}, SHA-256 ${sha256Hex(file.readBytes()).take(12)}…"
                    else problems.take(3).joinToString("; "),
                )
            }
        } catch (e: Exception) {
            corpus = null
            _ui.update { it.copy(corpusOk = false, corpusStatus = "No se pudo leer: ${e.message}") }
        }
    }

    fun play(voiceName: String) = viewModelScope.launch {
        val voice = measurement.androidVoices().firstOrNull { it.name == voiceName } ?: return@launch
        _ui.update { it.copy(progress = "Frase de prueba: $voiceName") }
        val timing = measurement.speak(voice, TtsMeasurement.TEST_PHRASE)
        _ui.update { it.copy(progress = null, error = if (timing.result == "ok") null else "Frase de prueba: ${timing.result} ${timing.errorCode ?: ""}") }
    }

    fun choose(voiceName: String) = _ui.update { it.copy(chosen = voiceName) }

    /** Al volver de los ajustes del motor (decisión 4): se registra si `es-EC` quedó disponible. */
    fun afterInstallAttempt() {
        refresh()
        val result = _ui.value.availability["es-EC"].orEmpty()
        val offline = measurement.voices().any { VoiceRanking.tier(it.localeTag) == 0 && VoiceRanking.isUsable(it) }
        _ui.update { it.copy(esEcDownload = "intentada desde los ajustes del motor; después: isLanguageAvailable=$result, voz es-EC sin red=${if (offline) "sí" else "no"}") }
    }

    fun run(kind: TtsSessionKind, shortTest: Boolean) {
        val state = _ui.value
        val loaded = corpus
        val voice = measurement.androidVoices().firstOrNull { it.name == state.chosen }
        val problems = measurement.startProblems()
        when {
            state.running -> return
            loaded == null -> { _ui.update { it.copy(error = "Falta el corpus congelado válido") }; return }
            voice == null -> { _ui.update { it.copy(error = "Elija una voz después de escuchar la frase de prueba") }; return }
            problems.isNotEmpty() -> { _ui.update { it.copy(startProblems = problems, error = "No se cumplen las condiciones de inicio") }; return }
        }
        val reason = VoiceRanking.reason(measurement.voiceInfo(voice!!), measurement.voices())
        _ui.update { it.copy(running = true, error = null, startProblems = emptyList()) }
        viewModelScope.launch {
            try {
                val dir = TtsSessionRunner(getApplication(), measurement, exportsDir)
                    .run(kind, voice, reason, state.esEcDownload, loaded!!, corpusFile, shortTest) { line -> _ui.update { it.copy(progress = line) } }
                _ui.update { it.copy(lastDir = dir.path) }
            } catch (e: Exception) {
                _ui.update { it.copy(error = "La sesión se detuvo: ${e.message}") }
            } finally {
                _ui.update { it.copy(running = false) }
            }
        }
    }

    override fun onCleared() {
        measurement.close()
    }
}

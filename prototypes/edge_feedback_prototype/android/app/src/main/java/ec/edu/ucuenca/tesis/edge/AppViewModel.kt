package ec.edu.ucuenca.tesis.edge

import android.app.Application
import android.content.ComponentCallbacks2
import android.net.Uri
import android.os.SystemClock
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import ec.edu.ucuenca.tesis.edge.bench.BankRunResult
import ec.edu.ucuenca.tesis.edge.bench.BenchmarkRunner
import ec.edu.ucuenca.tesis.edge.core.AssessmentEvaluator
import ec.edu.ucuenca.tesis.edge.core.GraphNavigator
import ec.edu.ucuenca.tesis.edge.core.KnowledgeTracing
import ec.edu.ucuenca.tesis.edge.core.TransitionType
import ec.edu.ucuenca.tesis.edge.data.BundleArchive
import ec.edu.ucuenca.tesis.edge.data.BundleMedia
import ec.edu.ucuenca.tesis.edge.data.BundleRepository
import ec.edu.ucuenca.tesis.edge.data.BundleStore
import ec.edu.ucuenca.tesis.edge.data.Course
import ec.edu.ucuenca.tesis.edge.data.CourseCatalog
import ec.edu.ucuenca.tesis.edge.data.CourseComposer
import ec.edu.ucuenca.tesis.edge.data.InstalledBundle
import ec.edu.ucuenca.tesis.edge.data.PathProgress
import ec.edu.ucuenca.tesis.edge.sync.AutoSyncPolicy
import ec.edu.ucuenca.tesis.edge.sync.DownstreamSync
import ec.edu.ucuenca.tesis.edge.data.EducationalArtifact
import ec.edu.ucuenca.tesis.edge.data.ExerciseBank
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import ec.edu.ucuenca.tesis.edge.data.NodeKind
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.data.PromptItem
import ec.edu.ucuenca.tesis.edge.data.StaticFeedbackTemplate
import ec.edu.ucuenca.tesis.edge.data.TestExercise
import ec.edu.ucuenca.tesis.edge.data.UnitProgress
import ec.edu.ucuenca.tesis.edge.feedback.DecisionOverride
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackContext
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackOutcome
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackService
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource
import ec.edu.ucuenca.tesis.edge.metrics.InteractionLogPolicy
import ec.edu.ucuenca.tesis.edge.feedback.ServerEscalation
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentConfig
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentRecorder
import ec.edu.ucuenca.tesis.edge.metrics.PreconditionChecker
import ec.edu.ucuenca.tesis.edge.metrics.PreconditionResult
import ec.edu.ucuenca.tesis.edge.metrics.ModelHelpLog
import ec.edu.ucuenca.tesis.edge.metrics.ModelHelpRow
import ec.edu.ucuenca.tesis.edge.metrics.RunTarget
import ec.edu.ucuenca.tesis.edge.metrics.ServerReformulationLog
import ec.edu.ucuenca.tesis.edge.metrics.ServerReformulationRow
import ec.edu.ucuenca.tesis.edge.slm.CpuCalibrator
import ec.edu.ucuenca.tesis.edge.slm.Eligibility
import ec.edu.ucuenca.tesis.edge.slm.HardwareProfiler
import ec.edu.ucuenca.tesis.edge.slm.HardwareSpecs
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.slm.ModelManager
import ec.edu.ucuenca.tesis.edge.slm.RuntimeTuning
import ec.edu.ucuenca.tesis.edge.slm.TuningStore
import ec.edu.ucuenca.tesis.edge.feedback.TargetTone
import ec.edu.ucuenca.tesis.edge.sync.ConnectivityMonitor
import ec.edu.ucuenca.tesis.edge.sync.ModelHelpAvailability
import ec.edu.ucuenca.tesis.edge.sync.ModelHelpClient
import ec.edu.ucuenca.tesis.edge.sync.ServerReformulationClient
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/**
 * Pantallas del estudiante (docs/10_user_interfaces/01_student_mobile_app_ui.md): inicio de sesión, cursos, unidades,
 * grafo de la unidad (E-03), artefacto del nodo (E-04 a E-06), configuración (E-10) y diagnóstico (E-11).
 */
enum class Screen { LOGIN, COURSES, UNITS, GRAPH, ARTIFACT, SETTINGS, DIAGNOSTICS, SYNC }

/** Pantalla a la que vuelve el botón Atrás. */
fun Screen.parent(): Screen? = when (this) {
    Screen.LOGIN, Screen.COURSES -> null
    Screen.UNITS, Screen.SETTINGS, Screen.SYNC -> Screen.COURSES
    Screen.GRAPH -> Screen.UNITS
    Screen.ARTIFACT -> Screen.GRAPH
    Screen.DIAGNOSTICS -> Screen.SETTINGS
}

enum class ActivityKind { EXERCISE, PATH }

/** Actividad en pantalla: un ejercicio de prueba del banco o un nodo del camino de ejemplo. */
data class ActivityContent(
    val kind: ActivityKind,
    val id: String,
    val title: String,
    val label: String,
    val conceptKey: String,
    val artifact: EducationalArtifact,
    val templates: List<StaticFeedbackTemplate>,
    val category: String,
    val level: Int,
    /** Nodo del camino sin evaluación: se lee y se continúa, sin pregunta ni retroalimentación. */
    val readingOnly: Boolean = false,
    /** Desarrollo de ejemplo del ítem del banco (solo ejercicios de prueba), para «Usar desarrollo de ejemplo». */
    val exampleWork: String? = null,
)

data class FeedbackUi(
    val outcome: FeedbackOutcome,
    val isCorrect: Boolean,
    val selectedText: String,
    val explanation: String,
    /** null en los ejercicios de prueba: no hay camino que recorrer. */
    val transition: TransitionType?,
    val nextNodeId: String?,
    val masteryAfter: Double,
    /** true mientras el modelo reformula: la plantilla ya está en pantalla y puede ser reemplazada (ADR-017). */
    val refining: Boolean = false,
    /** true si la reformulación en curso es la del servidor (regla 7 de ADR-017), no la del modelo local. */
    val refiningOnServer: Boolean = false,
    /** Lo que se envía al servidor si el estudiante pide ayuda al modelo (ADR-020). */
    val helpAttempt: ModelHelpClient.Attempt? = null,
)

/** Estado de «Pedir ayuda al modelo» en la retroalimentación en pantalla (ADR-020). */
sealed interface ModelHelpState {
    data object Idle : ModelHelpState
    data object Loading : ModelHelpState
    data class Done(val text: String) : ModelHelpState
    data class Failed(val message: String) : ModelHelpState
}

/** Resultado de la última sincronización, para la pantalla E-09. */
data class SyncSummary(
    val atMs: Long,
    val installedTitles: List<String>,
    val rejected: List<String>,
    val error: String?,
)

data class UiState(
    val screen: Screen = Screen.LOGIN,
    /** Camino abierto (el de [activePathUnitId]); sus imágenes están en [media]. */
    val bundle: LearningPathBundle? = null,
    val media: BundleMedia = BundleMedia.EMPTY,
    val course: Course? = null,
    /** Caminos de cada unidad adaptativa del curso, por id de unidad. */
    val pathBundles: Map<String, LearningPathBundle> = emptyMap(),
    /** Unidad cuyo camino está en [bundle], [currentNodeId] y [completed]. */
    val activePathUnitId: String? = null,
    /** Avance guardado de los demás caminos, por id de unidad. */
    val paths: Map<String, PathProgress> = emptyMap(),
    // Vinculación y sincronización (E-01, E-09; PLAN-consumo-material.md)
    val classCode: String = "",
    /** Nombre del curso del código, cuando el servidor lo confirmó. */
    val courseName: String? = null,
    val serverUrl: String = DownstreamSync.DEFAULT_SERVER_URL,
    val installedBundles: List<InstalledBundle> = emptyList(),
    val syncing: Boolean = false,
    val lastSync: SyncSummary? = null,
    /** Llegaron caminos durante una actividad: aviso que pide salir de ella para actualizar (CM-D11). */
    val pathUpdateNotice: String? = null,
    /** Camino de ejemplo de `assets` visible (compilación de depuración o Diagnóstico, CM-D8). */
    val showSamplePath: Boolean = false,
    /** Unidad abierta en el grafo. */
    val unitId: String? = null,
    // Sesión y configuración del estudiante (se guardan en el teléfono)
    val nickname: String = "",
    /** Ayuda inteligente en el teléfono (E-10); apagada = siempre plantillas del docente. */
    val intelligentEnabled: Boolean = true,
    /** Ahorro de batería (E-10): fuerza las plantillas. */
    val batterySaver: Boolean = false,
    val fontScale: Float = 1f,
    /** Modo de prueba del prototipo: abrir cualquier nodo del grafo. */
    val unlockAll: Boolean = false,
    val exercises: List<TestExercise> = emptyList(),
    val prompts: List<PromptItem> = emptyList(),
    val completedExercises: Set<String> = emptySet(),
    /** Nodo actual del camino; se fija al nodo de entrada del paquete al cargarlo (U6). */
    val currentNodeId: String = "",
    val completed: Set<String> = emptySet(),
    val mastery: Map<String, Double> = emptyMap(),
    val activity: ActivityContent? = null,
    val selectedOption: String? = null,
    val hintsShown: Int = 0,
    val attemptNumber: Int = 1,
    val evaluating: Boolean = false,
    val partialText: String = "",
    val feedback: FeedbackUi? = null,
    // Ayuda del modelo del servidor (ADR-020)
    /** Red validada con internet (ConnectivityMonitor). */
    val online: Boolean = false,
    /** Lo que escribió el estudiante en «¿Cómo lo resolviste?». */
    val helpWork: String = "",
    /** true si el campo se llenó con el desarrollo de ejemplo del banco (y no se editó). */
    val helpUsedExample: Boolean = false,
    val modelHelp: ModelHelpState = ModelHelpState.Idle,
    // IA local
    val specs: HardwareSpecs? = null,
    val eligibility: Eligibility? = null,
    val modelPath: String? = null,
    val availableModels: List<String> = emptyList(),
    val engine: LocalSlmEngine.EngineState = LocalSlmEngine.EngineState(),
    val preferGpu: Boolean = true,
    val override: DecisionOverride = DecisionOverride.AUTO,
    val timeoutEnabled: Boolean = true,
    val showStreaming: Boolean = false,
    val importProgress: Float? = null,
    /** Calibración guardada para este equipo y el modelo activo; null = sin calibrar (valores por defecto). */
    val tuning: RuntimeTuning? = null,
    /** Calibrar automáticamente la primera vez que se carga un modelo en este equipo (prueba inicial). */
    val autoCalibrate: Boolean = true,
    // Experimento
    val config: ExperimentConfig? = null,
    val preconditions: PreconditionResult? = null,
    val collecting: Boolean = false,
    val benchmarkProgress: String? = null,
    val benchmarkLog: List<String> = emptyList(),
    val bankResults: List<BankRunResult> = emptyList(),
    val benchmarkResults: List<FeedbackOutcome> = emptyList(),
    val lastCsv: String? = null,
    val message: String? = null,
)

class AppViewModel(app: Application) : AndroidViewModel(app) {

    companion object {
        private const val PREFS = "estudiante"
        private const val KEY_NICKNAME = "apodo"
        private const val KEY_INTELLIGENT = "ayuda_inteligente"
        private const val KEY_SAVER = "ahorro_bateria"
        private const val KEY_FONT = "tamano_letra"
        private const val KEY_UNLOCK = "desbloquear_nodos"
        private const val KEY_CLASS_CODE = "codigo_clase"
        private const val KEY_COURSE_NAME = "nombre_curso"
        private const val KEY_SERVER = "url_servidor"
        private const val KEY_CLIENT_ID = "client_id"
        private const val KEY_SHOW_SAMPLE = "camino_ejemplo"
        /** Dominio inicial por concepto (prior). Calibrado para que un acierto a la primera supere 0.7. */
        const val MASTERY_PRIOR = 0.6
        /** Presupuesto de la reformulación (ADR-017; antes 2 500 ms). */
        const val TIMEOUT_MS = 8000L
        private const val MAX_LOG_LINES = 60
    }

    private val profiler = HardwareProfiler(app)
    private val models = ModelManager(app)
    private val engine = LocalSlmEngine(app)
    private val feedbackService = FeedbackService(engine)
    private val recorder = ExperimentRecorder(app)
    private val runner = BenchmarkRunner(app, engine, feedbackService, recorder)
    private val connectivity = ConnectivityMonitor(app)
    private val helpLog by lazy { ModelHelpLog(java.io.File(recorder.exportsDir, "edge_ayuda_modelo.csv")) }
    private val reformulationLog by lazy {
        ServerReformulationLog(java.io.File(recorder.exportsDir, "edge_reformulacion_servidor.csv"))
    }
    private val tunings = TuningStore(app)
    private val calibrator = CpuCalibrator(app, engine, recorder.exportsDir)
    private var navigator: GraphNavigator? = null
    /** Caminos aprobados instalados en el teléfono (`filesDir/bundles/` + tabla `installed_bundle`). */
    private val store = BundleStore.forApp(app)
    private lateinit var catalog: Course
    private lateinit var sample: LearningPathBundle
    private val misconceptionCounts = mutableMapOf<String, Int>()
    private val attemptsPerActivity = mutableMapOf<String, Int>()
    private var activityStartedAt = 0L
    // Sincronización automática (CM-D11)
    private var foreground = false
    private var lastAutoSyncAtMs: Long? = null
    private var autoSyncLoop: Job? = null
    /** Llegaron caminos durante una actividad: el curso se rearma al salir de ella, no a mitad de una respuesta. */
    private var rebuildPending = false

    private val _ui = MutableStateFlow(UiState())
    val ui: StateFlow<UiState> = _ui

    private val prefs = app.getSharedPreferences(PREFS, android.content.Context.MODE_PRIVATE)
    /** Modo elegido en Diagnóstico; la configuración del estudiante puede forzar las plantillas por encima. */
    private var baseOverride = DecisionOverride.AUTO

    val exportsDirPath: String get() = recorder.exportsDir.path
    val modelsDirPath: String get() = models.modelsDir.path

    init {
        sample = BundleRepository.loadSample(app)
        val prompts = PromptBank.load(app)
        val exercises = ExerciseBank.load(app, prompts)
        catalog = CourseCatalog.load(app, sample, exercises)
        val nickname = prefs.getString(KEY_NICKNAME, null)
        _ui.update {
            it.copy(
                prompts = prompts, exercises = exercises,
                screen = if (nickname == null) Screen.LOGIN else Screen.COURSES, nickname = nickname.orEmpty(),
                intelligentEnabled = prefs.getBoolean(KEY_INTELLIGENT, true), batterySaver = prefs.getBoolean(KEY_SAVER, false),
                fontScale = prefs.getFloat(KEY_FONT, 1f), unlockAll = prefs.getBoolean(KEY_UNLOCK, false),
                classCode = prefs.getString(KEY_CLASS_CODE, null).orEmpty(),
                courseName = prefs.getString(KEY_COURSE_NAME, null),
                serverUrl = prefs.getString(KEY_SERVER, null) ?: DownstreamSync.DEFAULT_SERVER_URL,
                showSamplePath = prefs.getBoolean(KEY_SHOW_SAMPLE, BuildConfig.DEBUG),
            )
        }
        rebuildCourse()
        applyOverride()
        viewModelScope.launch { engine.state.collect { s -> _ui.update { it.copy(engine = s) } } }
        viewModelScope.launch {
            connectivity.online.collect { on ->
                _ui.update { it.copy(online = on) }
                if (on) autoSync()
            }
        }
        viewModelScope.launch {
            _ui.map { it.screen }.distinctUntilChanged().collect { screen ->
                if (screen != Screen.ARTIFACT && rebuildPending) {
                    rebuildPending = false
                    _ui.update { it.copy(pathUpdateNotice = null) }
                    rebuildCourse()
                    toast("Tus caminos se actualizaron")
                }
            }
        }
        refreshHardware(autoLoad = true)
    }

    // ------------------------------------------------------------------ IA local
    fun refreshHardware(autoLoad: Boolean = false) {
        val specs = profiler.read()
        val model = models.findModel()
        val elig = profiler.evaluate(specs, model)
        val config = ExperimentConfig.load(getApplication(), model)
        _ui.update {
            it.copy(specs = specs, eligibility = elig, modelPath = model?.path, config = config,
                availableModels = models.listModels().map { f -> f.name }, tuning = model?.let(tunings::get),
                preconditions = PreconditionChecker.check(getApplication(), config))
        }
        if (autoLoad && elig.eligible && model != null) loadModel(force = false)
    }

    /** force = true permite cargar en equipos que no cumplen el umbral (solo para medir en el experimento). */
    fun loadModel(force: Boolean) {
        val model = models.findModel() ?: run { toast("No hay ningún .litertlm ni .gguf en $modelsDirPath"); return }
        if (!force && _ui.value.eligibility?.eligible == false) { toast("El equipo no cumple el umbral; usa 'Cargar de todos modos'"); return }
        viewModelScope.launch {
            engine.load(model, _ui.value.preferGpu)
            val tuning = tunings.get(model)
            _ui.update { it.copy(tuning = tuning) }
            // Prueba inicial: la primera vez que este modelo corre en este equipo se busca su mejor configuración.
            if (engine.isReady && tuning == null && _ui.value.autoCalibrate && !_ui.value.collecting) calibrate()
        }
    }

    /**
     * Calibración: warm-up con generación de la caché del prompt de sistema y pruebas de cada reparto en la CPU
     * (hilos, núcleos, espera activa; en LiteRT-LM backend e hilos). Deja aplicada y guardada la configuración más
     * rápida y escribe edge_calibracion_<fecha>.csv.
     */
    fun calibrate() {
        val model = models.findModel() ?: return
        if (!engine.isReady) { toast("Carga el modelo primero"); return }
        if (_ui.value.collecting) return
        collect {
            val tuning = calibrator.run(model, _ui.value.prompts, ::log) { p -> _ui.update { it.copy(benchmarkProgress = p) } }
            _ui.update { it.copy(tuning = tuning) }
            java.io.File(recorder.exportsDir, tuning.csv)
        }
    }

    fun setAutoCalibrate(v: Boolean) = _ui.update { it.copy(autoCalibrate = v) }

    fun releaseModel() = viewModelScope.launch { engine.release() }

    /**
     * Elimina la caché: libera el modelo (LiteRT-LM mantiene abiertos sus archivos de caché y llama.cpp guarda en
     * memoria el estado del prompt de sistema) y borra el contenido de cacheDir y externalCacheDir, y los
     * *.xnnpack_cache que LiteRT-LM escribe junto al modelo (≈ 1.1 GB con Gemma 4 E2B). No toca los modelos, los CSV
     * exportados ni la calibración guardada. La próxima carga regenera la caché (es más lenta).
     */
    fun clearCache() = viewModelScope.launch {
        if (_ui.value.collecting || _ui.value.engine.status == LocalSlmEngine.Status.LOADING) return@launch
        engine.release()
        val app = getApplication<Application>()
        val freedBytes = withContext(Dispatchers.IO) {
            val cacheEntries = listOfNotNull(app.cacheDir, app.externalCacheDir).flatMap { it.listFiles().orEmpty().toList() }
            val engineCaches = models.modelsDir.listFiles { f -> f.isFile && f.name.endsWith(".xnnpack_cache") }.orEmpty().toList()
            (cacheEntries + engineCaches).sumOf { f ->
                val size = f.walkBottomUp().filter { it.isFile }.sumOf { it.length() }
                if (f.deleteRecursively()) size else 0L
            }
        }
        toast("Caché eliminada (${freedBytes / (1024 * 1024)} MB). Pulsa Cargar para volver a usar la IA local.")
    }

    /** Cambia el modelo activo (Gemma .litertlm o Bonsai .gguf): libera el actual y hay que volver a cargar. */
    fun selectModel(fileName: String) = viewModelScope.launch {
        if (_ui.value.collecting) return@launch
        models.select(fileName)
        engine.release()
        refreshHardware(autoLoad = false)
    }

    fun importModel(uri: Uri) = viewModelScope.launch {
        _ui.update { it.copy(importProgress = 0f) }
        runCatching { models.importFrom(uri) { p -> _ui.update { s -> s.copy(importProgress = p) } } }
            .onSuccess { toast("Modelo copiado: ${it.name}") }
            .onFailure { toast("Error al importar: ${it.message}") }
        _ui.update { it.copy(importProgress = null) }
        refreshHardware(autoLoad = false)
    }

    /**
     * RF-21: ante presión de memoria se libera el modelo y la app sigue con plantillas.
     * Durante una recolección no se libera, para no cortar el benchmark (la pantalla queda encendida).
     */
    fun onTrimMemory(level: Int) {
        @Suppress("DEPRECATION")
        val critical = level == ComponentCallbacks2.TRIM_MEMORY_RUNNING_CRITICAL || level >= ComponentCallbacks2.TRIM_MEMORY_BACKGROUND
        if (critical && engine.isReady && !_ui.value.collecting) {
            releaseModel()
            toast("Memoria baja: se pausó la IA local (se usarán plantillas)")
        }
    }

    fun setPreferGpu(v: Boolean) = _ui.update { it.copy(preferGpu = v) }
    fun setOverride(v: DecisionOverride) { baseOverride = v; _ui.update { it.copy(override = v) }; applyOverride() }

    /** Ayuda inteligente apagada o ahorro de batería → siempre plantillas (RF-27, E-10); si no, el modo de Diagnóstico. */
    private fun applyOverride() {
        val s = _ui.value
        feedbackService.override = if (!s.intelligentEnabled || s.batterySaver) DecisionOverride.ALWAYS_TEMPLATE else baseOverride
    }

    // ------------------------------------------------------------------ sesión y configuración del estudiante
    /**
     * Inicio de sesión del prototipo (E-01): sin credenciales, con un apodo opcional que no sale del teléfono y el
     * código de clase que entrega el docente, que se valida si hay red y si no se guarda para la sincronización.
     */
    fun login(nickname: String, classCode: String = "") {
        val name = nickname.trim().take(15).ifBlank { "Estudiante" }
        prefs.edit().putString(KEY_NICKNAME, name).apply()
        _ui.update { it.copy(nickname = name, screen = Screen.COURSES) }
        if (classCode.isNotBlank()) setClassCode(classCode)
    }

    fun logout() {
        prefs.edit().remove(KEY_NICKNAME).apply()
        _ui.update { it.copy(nickname = "", screen = Screen.LOGIN, unitId = null) }
    }

    fun setIntelligentEnabled(v: Boolean) { prefs.edit().putBoolean(KEY_INTELLIGENT, v).apply(); _ui.update { it.copy(intelligentEnabled = v) }; applyOverride() }
    fun setBatterySaver(v: Boolean) { prefs.edit().putBoolean(KEY_SAVER, v).apply(); _ui.update { it.copy(batterySaver = v) }; applyOverride() }
    fun setFontScale(v: Float) { prefs.edit().putFloat(KEY_FONT, v).apply(); _ui.update { it.copy(fontScale = v) } }
    fun setUnlockAll(v: Boolean) { prefs.edit().putBoolean(KEY_UNLOCK, v).apply(); _ui.update { it.copy(unlockAll = v) } }

    /** Tamaño del modelo activo en MB (Configuración → espacio usado). */
    fun modelSizeMb(): Long? = _ui.value.modelPath?.let { java.io.File(it).length() / (1024 * 1024) }
    fun setTimeoutEnabled(v: Boolean) { feedbackService.timeoutMs = if (v) TIMEOUT_MS else null; _ui.update { it.copy(timeoutEnabled = v) } }
    fun setShowStreaming(v: Boolean) = _ui.update { it.copy(showStreaming = v) }

    fun setGama(gama: String) = updateConfig { it.copy(gama = gama) }
    fun setRepetitions(n: Int) = updateConfig { it.copy(repetitions = n) }

    private fun updateConfig(change: (ExperimentConfig) -> ExperimentConfig) {
        val config = _ui.value.config?.let(change) ?: return
        ExperimentConfig.save(getApplication(), config)
        _ui.update { it.copy(config = config) }
    }

    fun refreshPreconditions() {
        val config = _ui.value.config ?: return
        _ui.update { it.copy(preconditions = PreconditionChecker.check(getApplication(), config)) }
    }

    // ------------------------------------------------------------------ caminos instalados (PLAN-consumo-material.md, F4)
    /**
     * Arma el curso con los caminos instalados (cada uno verificado de nuevo al abrirlo), las unidades de ejercicios y,
     * si corresponde, el camino de ejemplo. Conserva el avance de cada camino y deja activo el que estaba abierto.
     */
    private fun rebuildCourse() {
        val opened = store.installed().mapNotNull { entry ->
            when (val r = store.open(entry.bundleId)) {
                is BundleArchive.Result.Ok -> r.bundle
                is BundleArchive.Result.Rejected -> { toast("No se pudo abrir «${entry.title}»: ${r.reason}"); null }
            }
        }
        val s = _ui.value
        val course = CourseComposer.compose(catalog, opened, s.showSamplePath)
        val pathBundles = course.units.filter { it.isBundle }.associate { unit ->
            unit.id to (opened.firstOrNull { it.bundleId == unit.bundleId } ?: sample)
        }
        _ui.update { it.copy(course = course, pathBundles = pathBundles, installedBundles = store.installed()) }
        val keep = s.activePathUnitId?.takeIf { it in pathBundles }
        val first = keep ?: course.units.firstOrNull { it.isBundle }?.id
        if (first == null) {
            navigator = null
            _ui.update { it.copy(bundle = null, media = BundleMedia.EMPTY, activePathUnitId = null, currentNodeId = "", completed = emptySet()) }
        } else if (first != keep || pathBundles[first] != s.bundle) {
            activatePath(first)
        }
    }

    /** Deja [unitId] como camino activo: guarda el avance del anterior y recupera el suyo (o empieza por la entrada). */
    private fun activatePath(unitId: String) {
        val s = _ui.value
        val bundle = s.pathBundles[unitId] ?: return
        val unit = s.course?.units?.firstOrNull { it.id == unitId }
        val saved = s.activePathUnitId?.let { s.paths + (it to PathProgress(s.currentNodeId, s.completed)) } ?: s.paths
        val entry = GraphNavigator.entryNodeId(bundle)
        val progress = saved[unitId]?.alignedTo(bundle, entry) ?: PathProgress(entry)
        navigator = GraphNavigator(bundle)
        val media = unit?.bundleId?.let { store.media(it) } ?: BundleMedia.EMPTY
        _ui.update {
            it.copy(
                bundle = bundle, media = media, activePathUnitId = unitId, paths = saved,
                currentNodeId = progress.currentNodeId, completed = progress.completed,
            )
        }
    }

    // ------------------------------------------------------------------ vinculación y sincronización (E-01, E-09)
    private fun clientId(): String = prefs.getString(KEY_CLIENT_ID, null)
        ?: java.util.UUID.randomUUID().toString().also { prefs.edit().putString(KEY_CLIENT_ID, it).apply() }

    private fun syncClient(): DownstreamSync? = DownstreamSync.parseServerUrl(_ui.value.serverUrl)?.let { DownstreamSync(it, store) }

    /** Guarda el código de clase; si hay servidor, lo valida en segundo plano (sin red queda para la sincronización). */
    fun setClassCode(code: String) {
        val clean = code.trim().uppercase()
        prefs.edit().putString(KEY_CLASS_CODE, clean).remove(KEY_COURSE_NAME).apply()
        _ui.update { it.copy(classCode = clean, courseName = null) }
        if (clean.isNotEmpty()) validateClassCode()
    }

    fun validateClassCode() {
        val code = _ui.value.classCode.takeIf { it.isNotEmpty() } ?: return
        val client = syncClient() ?: return toast("Revisa la dirección del servidor en Configuración")
        viewModelScope.launch {
            when (val r = withContext(Dispatchers.IO) { client.validate(code) }) {
                is DownstreamSync.LinkResult.Linked -> {
                    prefs.edit().putString(KEY_CLASS_CODE, r.classCode).putString(KEY_COURSE_NAME, r.courseName).apply()
                    _ui.update { it.copy(classCode = r.classCode, courseName = r.courseName) }
                    toast("Vinculado a «${r.courseName}»")
                    autoSync(force = true)
                }
                is DownstreamSync.LinkResult.Rejected -> toast(r.message)
                is DownstreamSync.LinkResult.Offline -> toast("Código guardado; se validará y recibirás tus caminos cuando haya internet")
            }
        }
    }

    fun setServerUrl(text: String): Boolean {
        val url = DownstreamSync.parseServerUrl(text) ?: return false.also { toast("La dirección debe empezar con http:// o https://") }
        val value = url.toString().trimEnd('/')
        prefs.edit().putString(KEY_SERVER, value).apply()
        _ui.update { it.copy(serverUrl = value) }
        autoSync(force = true)
        return true
    }

    /** La app pasó a primer plano (MainActivity.onStart): sincroniza ya y luego cada [AutoSyncPolicy.PERIOD_MS]. */
    fun onAppForeground() {
        foreground = true
        autoSyncLoop?.cancel()
        autoSyncLoop = viewModelScope.launch {
            while (true) {
                autoSync()
                delay(AutoSyncPolicy.PERIOD_MS)
            }
        }
    }

    /** La app dejó de verse (MainActivity.onStop): no se sincroniza en segundo plano. */
    fun onAppBackground() {
        foreground = false
        autoSyncLoop?.cancel()
        autoSyncLoop = null
    }

    /**
     * Sincronización automática (CM-D11): sin botón, cuando [AutoSyncPolicy] lo permite. Es silenciosa salvo cuando
     * llegan caminos nuevos; el resultado queda en E-09 como el de «Sincronizar ahora».
     */
    private fun autoSync(force: Boolean = false) {
        val s = _ui.value
        val now = System.currentTimeMillis()
        if (!AutoSyncPolicy.shouldSync(foreground, s.online, s.classCode, s.syncing, lastAutoSyncAtMs, now, force)) return
        if (syncClient() == null) return
        lastAutoSyncAtMs = now
        runSync(auto = true)
    }

    /** «Sincronizar ahora» (E-09): recibe los caminos aprobados asignados al curso del código de clase. */
    fun syncNow() = runSync(auto = false)

    private fun runSync(auto: Boolean) {
        if (_ui.value.syncing) return
        val client = syncClient() ?: return toast("Revisa la dirección del servidor en Configuración")
        val code = _ui.value.classCode.takeIf { it.isNotEmpty() }
        _ui.update { it.copy(syncing = true) }
        viewModelScope.launch {
            val link = code?.let { withContext(Dispatchers.IO) { client.validate(it) } }
            if (link is DownstreamSync.LinkResult.Linked) {
                prefs.edit().putString(KEY_COURSE_NAME, link.courseName).apply()
                _ui.update { it.copy(courseName = link.courseName) }
            }
            val report = if (link is DownstreamSync.LinkResult.Rejected) {
                DownstreamSync.Report(error = link.message)
            } else {
                withContext(Dispatchers.IO) { client.sync(clientId(), code) }
            }
            val summary = SyncSummary(
                atMs = System.currentTimeMillis(),
                installedTitles = report.installed.map { it.title },
                rejected = report.rejected.map { r -> "${r.bundleId} v${r.version}: ${r.reason}" },
                error = report.error,
            )
            _ui.update { it.copy(syncing = false, lastSync = summary, installedBundles = store.installed()) }
            // Durante una actividad no se cambia el camino: se avisa y se actualiza cuando el estudiante sale (CM-D11).
            val inActivity = report.installed.isNotEmpty() && _ui.value.screen == Screen.ARTIFACT
            if (inActivity) {
                rebuildPending = true
                val activeUpdated = report.installed.any { it.bundleId == _ui.value.bundle?.bundleId }
                _ui.update {
                    it.copy(pathUpdateNotice = if (activeUpdated) {
                        "Tu docente actualizó este camino. Sal de la actividad para recibir la nueva versión."
                    } else {
                        "Llegaron caminos nuevos de tu docente. Sal de la actividad para verlos."
                    })
                }
            } else if (report.installed.isNotEmpty()) {
                rebuildCourse()
            }
            val received = when (report.installed.size) {
                0 -> null
                1 -> "Recibiste 1 camino nuevo"
                else -> "Recibiste ${report.installed.size} caminos nuevos"
            }
            // Durante una actividad el aviso reemplaza al mensaje emergente; la sincronización automática solo avisa si
            // llegaron caminos.
            when {
                inActivity -> Unit
                auto -> received?.let(::toast)
                else -> toast(
                    report.error ?: received
                        ?: if (report.rejected.isEmpty()) "Ya tienes todos tus caminos" else "Algunos caminos no se pudieron instalar",
                )
            }
        }
    }

    /** Diagnóstico: muestra u oculta el camino de ejemplo de `assets` (CM-D8). */
    fun setShowSamplePath(v: Boolean) {
        prefs.edit().putBoolean(KEY_SHOW_SAMPLE, v).apply()
        _ui.update { it.copy(showSamplePath = v) }
        rebuildCourse()
    }

    // ------------------------------------------------------------------ navegación
    fun goTo(screen: Screen) = _ui.update { it.copy(screen = screen, message = null) }

    fun back() { _ui.value.screen.parent()?.let(::goTo) }

    fun openUnit(id: String) {
        val unit = _ui.value.course?.units?.firstOrNull { it.id == id } ?: return
        if (unit.isBundle && id != _ui.value.activePathUnitId) activatePath(id)
        _ui.update { it.copy(unitId = id, screen = Screen.GRAPH, message = null) }
    }

    /** Abre el artefacto de un nodo del grafo (si su estado lo permite). */
    fun openNode(nodeId: String) {
        val s = _ui.value
        val unit = s.course?.units?.firstOrNull { it.id == s.unitId } ?: return
        val state = UnitProgress.states(unit, s.completedExercises, s.completed, s.currentNodeId, s.unlockAll)[nodeId] ?: return
        if (!UnitProgress.canOpen(state)) {
            val optional = unit.node(nodeId).kind == NodeKind.REMEDIATION || unit.node(nodeId).kind == NodeKind.ACCELERATION
            toast(if (optional) "Este paso aparece si el camino lo necesita" else "Completa el paso anterior para abrirlo")
            return
        }
        if (unit.isBundle) {
            if (nodeId != s.currentNodeId) attemptsPerActivity.remove(nodeId)
            _ui.update { it.copy(currentNodeId = nodeId) }
            openCurrentNode()
        } else {
            openExercise(nodeId)
        }
    }

    fun openExercise(id: String) {
        val ex = _ui.value.exercises.firstOrNull { it.id == id } ?: return
        val content = ActivityContent(
            kind = ActivityKind.EXERCISE, id = ex.id, title = ex.title,
            label = "${categoryEs(ex.category)} · ${ex.source.nivelEtiqueta}",
            conceptKey = ex.conceptKey, artifact = ex.artifact, templates = ex.templates,
            category = ex.category, level = ex.level, exampleWork = PromptBank.ejemploDesarrollo(ex.source),
        )
        _ui.update { it.copy(activity = content) }
        startActivity()
    }

    fun openCurrentNode() {
        val node = _ui.value.bundle?.node(_ui.value.currentNodeId) ?: return
        // Un nodo sin evaluación (solo lectura) se muestra con sus lecturas y un «Continuar» (PLAN-consumo-material.md, F5).
        val art = node.assessment ?: node.readings.firstOrNull() ?: return
        _ui.update {
            it.copy(activity = ActivityContent(
                kind = ActivityKind.PATH, id = node.nodeId, title = node.title, label = node.bloomLevel,
                conceptKey = node.conceptKey, artifact = art, templates = art.payload.templates,
                category = "camino", level = 0, readingOnly = node.assessment == null,
            ))
        }
        startActivity()
    }

    /** «Continuar» en un nodo de solo lectura: lo marca hecho y avanza por el grafo como tras un acierto. */
    fun completeReading() {
        val s = _ui.value
        val activity = s.activity?.takeIf { it.readingOnly && it.kind == ActivityKind.PATH } ?: return
        val nav = navigator?.advanceWithoutAssessment(activity.id) ?: return
        val current = s.currentNodeId
        when (nav.transition) {
            TransitionType.PATH_COMPLETED ->
                _ui.update { it.copy(completed = it.completed + current, screen = Screen.GRAPH, message = "¡Completaste el camino!") }
            else -> {
                val next = nav.nextNodeId ?: current
                if (next != current) attemptsPerActivity.remove(next)
                _ui.update { it.copy(completed = it.completed + current, currentNodeId = next, screen = Screen.GRAPH) }
            }
        }
    }

    fun startActivity() {
        activityStartedAt = SystemClock.elapsedRealtime()
        _ui.update {
            it.copy(screen = Screen.ARTIFACT, selectedOption = null, hintsShown = 0, feedback = null, partialText = "",
                helpWork = "", helpUsedExample = false, modelHelp = ModelHelpState.Idle)
        }
    }

    fun selectOption(id: String) = _ui.update { if (it.feedback == null) it.copy(selectedOption = id) else it }

    fun showHint() {
        val hints = _ui.value.activity?.artifact?.payload?.hints ?: return
        _ui.update { it.copy(hintsShown = minOf(hints.size, it.hintsShown + 1)) }
    }

    // ------------------------------------------------------------------ ciclo de adaptación + retroalimentación
    fun submit() {
        val s = _ui.value
        val activity = s.activity ?: return
        val selected = s.selectedOption ?: return
        val artifact = activity.artifact
        val rubric = artifact.payload.rubric ?: return

        val eval = AssessmentEvaluator.evaluate(rubric, selected)
        val prev = s.mastery[activity.conceptKey] ?: MASTERY_PRIOR
        val newMastery = KnowledgeTracing.newMastery(prev, eval.rawScore, s.hintsShown)
        val attempt = (attemptsPerActivity[activity.id] ?: 0) + 1
        attemptsPerActivity[activity.id] = attempt
        val recurrence = eval.diagnosedMisconception?.let { m ->
            val key = "${activity.conceptKey}:$m"
            (misconceptionCounts[key] ?: 0).plus(1).also { misconceptionCounts[key] = it }
        } ?: 0
        val nav = if (activity.kind == ActivityKind.PATH) navigator!!.decide(activity.id, newMastery, eval.isCorrect) else null
        val seconds = ((SystemClock.elapsedRealtime() - activityStartedAt) / 1000).toInt()

        val ctx = FeedbackContext(
            isCorrect = eval.isCorrect, mastery = newMastery, attemptNumber = attempt, hintsUsed = s.hintsShown,
            diagnosedMisconception = eval.diagnosedMisconception, misconceptionRecurrence = recurrence,
            timeSpentSeconds = seconds, recommendedCategory = nav?.recommendedCategory,
        )
        val variables = buildMap {
            put("concept", activity.title.lowercase())
            putAll(artifact.payload.feedbackVariables)
            put("student_error", eval.errorSummary ?: "acierto")
        }
        val selectedOption = rubric.options.first { it.optionId == selected }
        val selectedText = selectedOption.text
        val correctText = rubric.options.firstOrNull { it.isCorrect }?.text

        // ADR-017: la plantilla interpolada se muestra de inmediato; la reformulación la reemplaza si llega a tiempo,
        // del modelo local o, si este no está listo o no se acepta, del servidor (reglas 7 y 8 de la enmienda).
        val prepared = feedbackService.prepare(ctx, activity.templates, variables)
        val serverAvailable = ModelHelpAvailability.of(s.online, s.classCode, s.serverUrl) == ModelHelpAvailability.Available
        val localRefines = feedbackService.willReformulate(prepared)
        val refining = localRefines || ServerEscalation.mayEscalate(prepared.decision.mode, serverAvailable)
        val tone = TargetTone.of(prepared.decision.category, attempt)
        val provisional = FeedbackOutcome(
            prepared.interpolated, FeedbackSource.STATIC_TEMPLATE_DETERMINISTIC, prepared.decision, prepared.templateId,
            prepared.interpolated, prepared.templateMs, null, null, null, false, templateMs = prepared.templateMs,
        )
        val helpAttempt = correctText?.let {
            ModelHelpClient.Attempt(
                exerciseText = "${artifact.payload.textContent} ${rubric.questionPrompt}".trim(),
                correctAnswer = it, studentAnswer = selectedText, diagnosedError = selectedOption.errorSummary,
                templateId = prepared.templateId, teacherMessage = prepared.interpolated, isCorrect = eval.isCorrect,
                attemptNumber = attempt, tone = tone,
            )
        }
        val shown = FeedbackUi(provisional, eval.isCorrect, selectedText, eval.explanation, nav?.transition, nav?.nextNodeId,
            newMastery, refining, refining && !localRefines, helpAttempt)
        _ui.update {
            it.copy(evaluating = false, partialText = "", feedback = shown,
                mastery = it.mastery + (activity.conceptKey to newMastery), attemptNumber = attempt)
        }
        viewModelScope.launch {
            val batteryStart = recorder.batteryPct()
            val startEpoch = System.currentTimeMillis()
            val outcome = feedbackService.refine(prepared, ctx, variables, correctText) { partial ->
                if (_ui.value.showStreaming) _ui.update { it.copy(partialText = partial) }
            }
            // ADR-022, punto 3: el registro de interacciones solo se escribe en la compilación de depuración.
            _ui.value.config?.takeIf { InteractionLogPolicy.enabled() }?.let { config ->
                val target = RunTarget(
                    category = activity.category, level = activity.level, promptId = activity.id,
                    versionPrompt = PromptBank.VERSION_REFORMULACION, origin = ExperimentRecorder.ORIGIN_INTERACTIVE,
                )
                withContext(Dispatchers.IO) {
                    recorder.interactiveWriter.append(
                        recorder.feedback(config, engine.state.value, target, outcome, selected, eval.isCorrect, batteryStart, startEpoch)
                    )
                }
            }
            val final = ServerEscalation.callTimeoutMs(outcome.source, serverAvailable)?.let { timeout ->
                _ui.update { st ->
                    val fb = st.feedback
                    if (fb != null && fb.outcome === provisional) st.copy(feedback = fb.copy(refiningOnServer = true)) else st
                }
                val request = ServerReformulationClient.Attempt(
                    templateId = prepared.templateId, teacherMessage = prepared.interpolated, variables = variables,
                    correctAnswer = correctText, isCorrect = eval.isCorrect, attemptNumber = attempt, tone = tone,
                )
                reformulateOnServer(activity, s, request, outcome, prepared.startMs, timeout)
            } ?: outcome
            // Solo se reemplaza si el estudiante sigue viendo esta misma retroalimentación.
            _ui.update { st ->
                val fb = st.feedback
                if (fb != null && fb.outcome === provisional) {
                    st.copy(feedback = fb.copy(outcome = final, refining = false, refiningOnServer = false), partialText = "")
                } else st
            }
        }
    }

    /**
     * Reformulación en el servidor (regla 7 de la enmienda de ADR-017): [local] es el intento del teléfono que no se
     * aceptó. Devuelve el texto remoto si pasó los guardrails del teléfono, aunque llegue después de los 8 s (RN-D10); si
     * no, [local], con la plantilla. Cada intento queda en `edge_reformulacion_servidor.csv`, con si llegó en 8 s.
     */
    private suspend fun reformulateOnServer(
        activity: ActivityContent,
        s: UiState,
        request: ServerReformulationClient.Attempt,
        local: FeedbackOutcome,
        templateShownAt: Long,
        timeoutMs: Long,
    ): FeedbackOutcome {
        val url = DownstreamSync.parseServerUrl(s.serverUrl) ?: return local
        val start = SystemClock.elapsedRealtime()
        val result = withContext(Dispatchers.IO) { ServerReformulationClient(url).request(s.classCode, request, timeoutMs) }
        val now = SystemClock.elapsedRealtime()
        val inWindow = ServerEscalation.inWindow(now - templateShownAt)
        val localReason = local.guardrail?.let { listOfNotNull(it.rule, it.reason).joinToString(" ") } ?: "modelo local no disponible"
        val row = when (result) {
            is ServerReformulationClient.Result.Ok -> ServerReformulationRow(
                activity.id, activity.kind.name, request.attemptNumber, request.isCorrect, local.source.name, localReason,
                timeoutMs, ServerReformulationRow.RESULT_OK, inWindow, 200,
                result.tier, result.source, result.latencyMs, now - start, result.model, result.promptTokens,
                result.completionTokens, result.costUsd, "", result.text,
            )
            is ServerReformulationClient.Result.Failed -> ServerReformulationRow(
                activity.id, activity.kind.name, request.attemptNumber, request.isCorrect, local.source.name, localReason,
                timeoutMs, ServerReformulationRow.RESULT_FAILED, false, result.httpStatus, "", "", null, now - start, "", null, null,
                null, result.detail, "",
            )
        }
        if (InteractionLogPolicy.enabled()) withContext(Dispatchers.IO) { runCatching { reformulationLog.append(row) } }
        if (result !is ServerReformulationClient.Result.Ok) return local
        return local.copy(
            text = result.text, source = ServerEscalation.sourceOf(result.source), latencyMs = now - templateShownAt,
            guardrail = result.guardrail,
        )
    }

    fun retry() = startActivity()

    // ------------------------------------------------------------------ ayuda del modelo del servidor (ADR-020)
    override fun onCleared() {
        connectivity.close()
        super.onCleared()
    }

    fun setHelpWork(text: String) =
        _ui.update { it.copy(helpWork = text.take(ModelHelpClient.MAX_WORK_CHARS), helpUsedExample = false) }

    fun useExampleWork() {
        val example = _ui.value.activity?.exampleWork ?: return
        _ui.update { it.copy(helpWork = example.take(ModelHelpClient.MAX_WORK_CHARS), helpUsedExample = true) }
    }

    /** Solo a pedido del estudiante y con internet, código de clase y servidor (RS-D1, RS-D2). */
    fun requestModelHelp() {
        val s = _ui.value
        val fb = s.feedback ?: return
        val attempt = fb.helpAttempt ?: return
        val activity = s.activity ?: return
        if (s.modelHelp == ModelHelpState.Loading || s.modelHelp is ModelHelpState.Done) return
        val availability = ModelHelpAvailability.of(s.online, s.classCode, s.serverUrl)
        if (availability is ModelHelpAvailability.Unavailable) return toast(availability.reason)
        val url = DownstreamSync.parseServerUrl(s.serverUrl) ?: return
        val work = s.helpWork.trim().takeIf { it.isNotEmpty() }
        val usedExample = s.helpUsedExample
        _ui.update { it.copy(modelHelp = ModelHelpState.Loading) }
        viewModelScope.launch {
            val start = SystemClock.elapsedRealtime()
            val result = withContext(Dispatchers.IO) { ModelHelpClient(url).request(s.classCode, attempt, work) }
            val total = SystemClock.elapsedRealtime() - start
            val row = when (result) {
                is ModelHelpClient.Result.Ok -> ModelHelpRow(
                    activity.id, activity.kind.name, attempt.attemptNumber, attempt.isCorrect, work != null, usedExample,
                    ok = true, httpStatus = 200, tier = result.tier, source = result.source, serverLatencyMs = result.latencyMs,
                    totalLatencyMs = total, model = result.model, promptTokens = result.promptTokens,
                    completionTokens = result.completionTokens, costUsd = result.costUsd, detail = "", text = result.text,
                )
                is ModelHelpClient.Result.Failed -> ModelHelpRow(
                    activity.id, activity.kind.name, attempt.attemptNumber, attempt.isCorrect, work != null, usedExample,
                    ok = false, httpStatus = result.httpStatus, tier = "", source = "", serverLatencyMs = null,
                    totalLatencyMs = total, model = "", promptTokens = null, completionTokens = null, costUsd = null,
                    detail = result.detail, text = "",
                )
            }
            if (InteractionLogPolicy.enabled()) withContext(Dispatchers.IO) { runCatching { helpLog.append(row) } }
            val state = when (result) {
                is ModelHelpClient.Result.Ok -> ModelHelpState.Done(result.text)
                is ModelHelpClient.Result.Failed -> ModelHelpState.Failed(result.message)
            }
            // Solo si el estudiante sigue en esta misma retroalimentación.
            _ui.update { if (it.feedback?.helpAttempt === attempt) it.copy(modelHelp = state) else it }
        }
    }

    fun continueAfterFeedback() {
        val fb = _ui.value.feedback ?: return
        val activity = _ui.value.activity ?: return
        if (activity.kind == ActivityKind.EXERCISE) {
            _ui.update {
                it.copy(
                    completedExercises = if (fb.isCorrect) it.completedExercises + activity.id else it.completedExercises,
                    feedback = null, screen = Screen.GRAPH,
                )
            }
            return
        }
        val current = _ui.value.currentNodeId
        when (fb.transition) {
            TransitionType.RETRY -> startActivity()
            TransitionType.PATH_COMPLETED -> _ui.update { it.copy(completed = it.completed + current, feedback = null, screen = Screen.GRAPH, message = "¡Completaste el camino!") }
            else -> {
                // De vuelta al grafo (E-07 → E-03), con el siguiente nodo que decidió el motor como actual.
                val next = fb.nextNodeId ?: return
                if (next != current) attemptsPerActivity.remove(next)
                _ui.update {
                    it.copy(
                        completed = if (fb.isCorrect) it.completed + current else it.completed,
                        currentNodeId = next, feedback = null, selectedOption = null, hintsShown = 0, screen = Screen.GRAPH,
                    )
                }
            }
        }
    }

    // ------------------------------------------------------------------ benchmark de viabilidad
    /**
     * Banco de prompts del Excel con el protocolo de LLMBenchCollector (prompt v2, warm-up, repeticiones).
     * force = true corre aunque fallen las precondiciones (quedan registradas en precondiciones_ok).
     */
    fun runPromptBank(force: Boolean) {
        val s = _ui.value
        val config = s.config ?: return
        if (!engine.isReady) { toast("Carga el modelo primero"); return }
        val pre = PreconditionChecker.check(getApplication(), config)
        _ui.update { it.copy(preconditions = pre) }
        if (!force && !pre.passed) { toast("Precondiciones: ${pre.reasons.joinToString("; ")}"); return }
        collect(clearBank = true) {
            runner.runPromptBank(
                items = s.prompts, config = config, enforcePreconditions = !force,
                onLog = ::log,
                onProgress = { done, total -> _ui.update { it.copy(benchmarkProgress = "Banco de prompts: $done de $total turnos") } },
                onResult = { r -> _ui.update { it.copy(bankResults = it.bankResults + r) } },
            )
        }
    }

    /**
     * Retroalimentación de la app sobre los ejercicios de prueba y sus opciones: T2 (reformulación, VR9) o, con
     * [modelOff], T0 (plantillas sin modelo, EV-G6), que no necesita el modelo cargado.
     */
    fun runExerciseBenchmark(n: Int, modelOff: Boolean = false) {
        val config = _ui.value.config ?: return
        if (!modelOff && !engine.isReady) { toast("Carga el modelo primero"); return }
        collect(clearReformulation = true) {
            runner.runExerciseFeedback(
                exercises = _ui.value.exercises, n = n, config = config, modelOff = modelOff, onLog = ::log,
                onProgress = { done, total -> _ui.update { it.copy(benchmarkProgress = "Ejercicios: $done de $total") } },
                onResult = { o -> _ui.update { it.copy(benchmarkResults = it.benchmarkResults + o) } },
            )
        }
    }

    private fun collect(clearBank: Boolean = false, clearReformulation: Boolean = false, block: suspend () -> java.io.File) {
        _ui.update {
            it.copy(collecting = true, benchmarkLog = emptyList(), benchmarkProgress = "Iniciando…",
                bankResults = if (clearBank) emptyList() else it.bankResults,
                benchmarkResults = if (clearReformulation) emptyList() else it.benchmarkResults)
        }
        viewModelScope.launch {
            try {
                val file = block()
                _ui.update { it.copy(lastCsv = file.path) }
            } catch (t: Throwable) {
                if (t is kotlinx.coroutines.CancellationException) throw t
                log("Error: ${t.javaClass.simpleName}: ${t.message}")
            } finally {
                _ui.update { it.copy(collecting = false, benchmarkProgress = null) }
            }
        }
    }

    private fun log(line: String) = _ui.update { it.copy(benchmarkLog = (it.benchmarkLog + line).takeLast(MAX_LOG_LINES)) }

    private fun toast(msg: String) = _ui.update { it.copy(message = msg) }
    fun dismissMessage() = _ui.update { it.copy(message = null) }
}

fun categoryEs(category: String) = when (category) {
    "corta" -> "Corta"; "media" -> "Media"; "extensa" -> "Extensa"
    "razonamiento" -> "Razonamiento"; "multiturno" -> "Multiturno"; else -> category
}

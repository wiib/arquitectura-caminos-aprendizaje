package ec.edu.ucuenca.tesis.edge

import android.content.Intent
import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import ec.edu.ucuenca.tesis.edge.bench.BenchmarkRunner
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackService
import ec.edu.ucuenca.tesis.edge.metrics.BatteryReader
import ec.edu.ucuenca.tesis.edge.metrics.VerdictParser
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentConfig
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentRecorder
import ec.edu.ucuenca.tesis.edge.slm.ConstraintMode
import ec.edu.ucuenca.tesis.edge.slm.CpuCalibrator
import ec.edu.ucuenca.tesis.edge.slm.Estructura
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.slm.ModelManager
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import ec.edu.ucuenca.tesis.edge.slm.Sampling
import ec.edu.ucuenca.tesis.edge.slm.Seeds
import ec.edu.ucuenca.tesis.edge.verifier.HybridTurn
import ec.edu.ucuenca.tesis.edge.verifier.StepVerifier
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.After
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 * Prueba en el dispositivo con los modelos copiados en files/models (no se ejecuta con ./gradlew test).
 * Corre tres turnos del banco v5 —pasos con error, preguntas con resultado parcial y un turno 2 con contexto— y
 * comprueba que la salida respete la gramática, que el veredicto sea coherente y, en llama.cpp, que el prompt de
 * sistema se restaure de la caché desde la segunda conversación. Cada modelo ausente se omite.
 *
 * Instalar y ejecutar sin desinstalar la app (connectedAndroidTest la desinstala y borra los modelos):
 *   ./gradlew installDebug installDebugAndroidTest
 *   adb shell am instrument -w -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest \
 *       ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
 * El detalle de cada turno queda en logcat con la etiqueta OnDeviceInference.
 */
@RunWith(AndroidJUnit4::class)
class OnDeviceInferenceTest {

    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val models = ModelManager(context).listModels()
    private val bank = PromptBank.load(context).associateBy { it.id }
    private var screen: android.app.Activity? = null

    /** Mantiene el proceso en primer plano y la pantalla encendida durante la prueba ([DeviceTestActivity]). */
    /** -e semilla_base N: el banco y T2 usan N, N + 1… en lugar de 42, 43… (Seeds.base); sin el argumento, 42. */
    @Before fun setSeedBase() {
        Seeds.base = InstrumentationRegistry.getArguments().getString("semilla_base")?.toInt() ?: Seeds.BASE
        // Ajuste del prompt de T2: la instrucción viene de un archivo y la corrida queda rotulada con su propia versión.
        InstrumentationRegistry.getArguments().let { args ->
            val archivo = args.getString("instruccion_t2")
            val version = args.getString("version_t2")
            require((archivo == null) == (version == null)) { "instruccion_t2 y version_t2 van juntos" }
            PromptBank.instruccionReformulacionAjuste = archivo?.let { File(context.getExternalFilesDir(null), it).readText().trim() }
            PromptBank.versionReformulacionAjuste = version
            PromptBank.turnoConReglaAjuste = args.getString("turno_t2") == "regla"
        }
    }

    @Before fun showTestScreen() {
        val intent = Intent(context, DeviceTestActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        screen = InstrumentationRegistry.getInstrumentation().startActivitySync(intent)
    }

    @After fun closeTestScreen() {
        screen?.finish()
    }

    /**
     * Modelo de la prueba: el que contiene -e archivo en el nombre; si no se da, Bonsai 2 2B para .gguf (en el teléfono
     * puede haber otros GGUF, como Bonsai 2 4B) o el primero de la extensión.
     */
    /**
     * Con -e temp_max <°C> (calibración y banco), espera antes de cargar el modelo a que la batería baje a ese valor,
     * con un tope de [COOL_MAX_WAIT_MS]. Sin el argumento no espera. La temperatura de cada fila queda en temp_bateria_c.
     */
    private suspend fun coolBattery() {
        val maxC = InstrumentationRegistry.getArguments().getString("temp_max")?.toDouble() ?: return
        BatteryReader.waitForTemperature(context, maxC, COOL_MAX_WAIT_MS) { Log.i(TAG, it) }
    }

    private fun pickModel(ext: String): File? {
        val archivo = InstrumentationRegistry.getArguments().getString("archivo")
        return models.filter { it.name.endsWith(".$ext") }.firstOrNull {
            if (archivo != null) it.name.contains(archivo) else ext != "gguf" || it.name.contains("Bonsai-2-2B")
        }
    }

    /** (ítem, turno) que cubren las tres formas de la gramática. */
    private val cases = listOf(
        "corta_propiedad_distributiva" to 0,
        "media_semejanza_thales" to 0,
        "multiturno_funcion_cuadratica" to 1,
    )

    @Test fun ternaryBonsaiFollowsTheGrammarAndReusesTheSystemPrompt() =
        runCases(models.firstOrNull { it.name.endsWith(".gguf") && it.name.contains("Bonsai-2-2B") }, expectCache = true)

    /**
     * v7: caché por ejercicio. El mismo enunciado con otra respuesta del estudiante (como dos opciones de un mismo
     * ejercicio en la app) restaura sistema + enunciado y solo procesa el desarrollo.
     */
    @Test fun ternaryBonsaiReusesTheExerciseStatement() = runBlocking {
        val model = models.firstOrNull { it.name.endsWith(".gguf") && it.name.contains("Bonsai-2-2B") }
        assumeTrue("Modelo ausente en ${ModelManager(context).modelsDir}", model != null)
        val engine = LocalSlmEngine(context)
        engine.load(model!!, preferGpu = false)
        assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        try {
            val ej = "Escribe 7/8 como número decimal."
            val estructura = Estructura(preguntas = false, n = 1)
            val runs = listOf("0.78", "0.875", "1.14").map { opcion ->
                engine.verify(PromptBank.turno(ej, "0.875", emptyList(), respuestaFinal = opcion), estructura, timeoutMs = null)
            }
            runs.forEach { g ->
                val b = g.metrics.engine
                Log.i(TAG, "caché=${b?.cachedPrefixTokens} prefill=${b?.prefillTokens} ttft=${g.metrics.timeToFirstTokenMs} ms\n${g.text}")
                assertEquals(null, g.error)
            }
            val primero = runs.first().metrics.engine!!
            runs.drop(1).forEach { g ->
                val b = g.metrics.engine!!
                assertTrue("Sin caché del ejercicio: ${b.cachedPrefixTokens}", b.cachedPrefixTokens > primero.cachedPrefixTokens)
                assertTrue("El prefill no bajó: ${b.prefillTokens} vs ${primero.prefillTokens}", b.prefillTokens < primero.prefillTokens)
            }
        } finally {
            engine.release()
        }
    }

    @Test fun gemmaFollowsTheConstraint() =
        runCases(models.firstOrNull { it.name.endsWith(".litertlm") }, expectCache = false)

    /** T1-H: el comentario del error que ubicó el verificador sale en texto plano dentro del tope de la gramática. */
    @Test fun hybridCommentIsPlainText() = runBlocking {
        val model = models.firstOrNull { it.name.endsWith(".gguf") && it.name.contains("Bonsai-2-2B") } ?: models.firstOrNull { it.name.endsWith(".litertlm") }
        assumeTrue("Modelo ausente en ${ModelManager(context).modelsDir}", model != null)
        val engine = LocalSlmEngine(context)
        engine.load(model!!, preferGpu = false)
        assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        try {
            listOf("corta_propiedad_distributiva" to 0, "media_inecuaciones" to 0, "multiturno_pendiente_recta" to 1).forEach { (id, t) ->
                val item = bank.getValue(id)
                val estructura = Estructura.parse(item.estructuras[t])
                val v = StepVerifier.verify(item.turnos[t], estructura, item.formasRequeridas[t])
                assertEquals(id, HybridTurn.Mode.COMENTARIO, HybridTurn.mode(v))
                val turn = HybridTurn.correctionTurn(item.turnos[t], estructura.preguntas, v)
                val gen = engine.comment(turn, timeoutMs = null)
                Log.i(TAG, "${model.name} $id comentario formato=${gen.constraintMode} ttft=${gen.metrics.timeToFirstTokenMs} ms " +
                    "decode=${gen.metrics.engine?.decodeTokens} total=${gen.metrics.totalInferenceMs} ms\n$turn\n→ ${gen.text}")
                assertEquals("error en $id", null, gen.error)
                assertTrue("vacío en $id", gen.text.isNotBlank())
                assertTrue("tope en $id", gen.text.length < OutputGrammar.COMENTARIO_MAX_CHARS)
                assertTrue("no es texto plano en $id: ${gen.text}", Regex(OutputGrammar.forComment().regex).matches(gen.text))
            }
        } finally {
            engine.release()
        }
    }

    /**
     * Avance rápido del texto forzado (llama.cpp): con muestreo voraz, los mismos turnos con y sin el cambio. Ambas
     * salidas respetan la gramática; con el cambio se cuentan los tokens forzados procesados en lote. El texto puede
     * diferir (tokenización canónica del texto forzado): se registra en logcat, no se exige.
     */
    @Test fun fastForwardKeepsTheGrammarAndCountsForcedTokens() = runBlocking {
        val model = models.firstOrNull { it.name.endsWith(".gguf") && it.name.contains("Bonsai-2-2B") }
        assumeTrue("Modelo ausente en ${ModelManager(context).modelsDir}", model != null)
        val engine = LocalSlmEngine(context)
        engine.load(model!!, preferGpu = false)
        assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        val greedy = Sampling(temperature = 0.0, topK = 1, topP = 1.0)
        try {
            cases.forEach { (id, turn) ->
                val item = bank.getValue(id)
                val estructura = Estructura.parse(item.estructuras[turn])
                val runs = listOf(false, true).map { on ->
                    assertTrue(engine.setFastForward(on))
                    engine.verify(item.turnos[turn], estructura, timeoutMs = null, sampling = greedy, seed = 42, cacheExercise = false)
                }
                runs.zip(listOf("sin", "con")).forEach { (g, label) ->
                    val b = g.metrics.engine
                    Log.i(TAG, "$id $label avance: decode=${b?.decodeTokens} forzados=${b?.forcedTokens} " +
                        "generación=${g.metrics.totalInferenceMs - (g.metrics.timeToFirstTokenMs ?: 0)} ms total=${g.metrics.totalInferenceMs} ms\n${g.text}")
                    assertEquals("error en $id ($label)", null, g.error)
                    assertTrue("No respeta la gramática en $id ($label): ${g.text}",
                        Regex(OutputGrammar.forEstructura(estructura).regex).matches(OutputGrammar.modelOutput(g.text)))
                }
                assertEquals(null, runs[0].metrics.engine?.forcedTokens)
                assertTrue("Sin tokens forzados en $id", (runs[1].metrics.engine?.forcedTokens ?: 0) > 0)
                Log.i(TAG, "$id mismo texto con y sin avance: ${runs[0].text == runs[1].text}")
            }
        } finally {
            engine.setFastForward(false)
            engine.release()
        }
    }

    /**
     * Calibración completa (warm-up con caché del prompt de sistema + pruebas) sin pasar por la interfaz: útil para
     * diagnosticar un equipo lento. Argumentos -e modelo gguf|litertlm (por defecto gguf) y
     * temp_max (°C; espera a que la batería se enfríe, ver coolBattery). El resultado queda guardado
     * para la app, el CSV en files/exports/edge_calibracion_<fecha>.csv y cada prueba en logcat (etiqueta
     * OnDeviceInference).
     */
    @Test fun calibration() = runBlocking<Unit> {
        val ext = InstrumentationRegistry.getArguments().getString("modelo") ?: "gguf"
        val model = pickModel(ext)
        assumeTrue("Modelo .$ext ausente", model != null)
        coolBattery()
        val engine = LocalSlmEngine(context)
        engine.load(model!!, preferGpu = true)
        assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        try {
            val tuning = CpuCalibrator(context, engine, ExperimentRecorder(context).exportsDir)
                .run(model, bank.values.toList(), onLog = { Log.i(TAG, it) }, onProgress = { Log.i(TAG, it) })
            Log.i(TAG, "Calibración: ${tuning.label} · turno ${tuning.estTurnMs} ms (referencia ${tuning.baselineEstTurnMs} ms) · ${tuning.csv}")
            assertTrue(tuning.estTurnMs > 0)
            assertTrue("La elegida no puede ser más lenta que la referencia", tuning.estTurnMs <= tuning.baselineEstTurnMs)
        } finally {
            engine.release()
        }
    }

    /**
     * Corrida del banco (warm-up + 18 turnos × repeticiones) por BenchmarkRunner, el mismo camino que el botón del
     * banco: escribe files/exports/edge_bench_banco_<fecha>.csv y registra en logcat la exactitud del veredicto.
     * Sirve para comparar variantes sin cambiar la app (tools/evaluar_comentarios.py). Argumentos (-e):
     *  - modelo gguf|litertlm (por defecto litertlm)
     *  - repeticiones (por defecto 3)
     *  - muestreo "temperatura,topK,topP,presencePenalty" (por defecto, el del runtime)
     *  - version: version_prompt del CSV; obligatorio si existe files/instruccion_prueba.txt (adb push), que reemplaza
     *    a PromptBank.INSTRUCCION_SISTEMA, o si se usa banco o calc
     *  - banco: otro banco en JSON copiado a files/ (p. ej. el de una versión anterior); por defecto, el de la app
     *  - calc: tope de caracteres de "calc" en la gramática (por defecto OutputGrammar.CALC_MAX_CHARS)
     *  - modo: t1 (por defecto) o t1h, la condición híbrida de ADR-013 (version_prompt = HybridTurn.VERSION_PROMPT)
     *  - avance: true activa el avance rápido del texto forzado en llama.cpp (version_prompt + "+avance_rapido")
     *  - archivo: parte del nombre del modelo en files/models (p. ej. Bonsai-2-4B); por defecto, Bonsai 2 2B o el .litertlm
     *  - comentario (T1-H): versión del comentario, v4 a v7 (por defecto, PromptBank.COMENTARIO)
     *  - tokens (T1-H): tope de tokens del comentario (version_prompt + "+tokens<N>")
     *  - gramatica (T1-H): sin_latex usa OutputGrammar.forCommentNoLatex (version_prompt + "+gramatica_sin_latex")
     *  - temp_max: espera, antes de cargar el modelo, a que la batería baje a esa temperatura en °C (p. ej. 29)
     * El muestreo de una variante queda en la columna muestreo, no en version_prompt.
     */
    @Test fun bankAccuracy() = runBlocking<Unit> {
        val args = InstrumentationRegistry.getArguments()
        val ext = args.getString("modelo") ?: "litertlm"
        val model = pickModel(ext)
        assumeTrue("Modelo .$ext ausente", model != null)
        val override = File(context.getExternalFilesDir(null), "instruccion_prueba.txt").takeIf { it.exists() }
        val hybrid = args.getString("modo") == "t1h"
        val fastForward = args.getString("avance") == "true"
        val comentario = args.getString("comentario")?.let { PromptBank.VersionComentario.of(it) } ?: PromptBank.COMENTARIO
        val commentTokens = args.getString("tokens")?.toInt()
        val noLatex = when (args.getString("gramatica")) {
            null -> false
            "sin_latex" -> true
            else -> error("gramatica: solo sin_latex")
        }
        val hybridVersion = "${PromptBank.VERSION_PROMPT}+${comentario.etiqueta}" +
            commentTokens?.let { "+tokens$it" }.orEmpty() + if (noLatex) "+gramatica_sin_latex" else ""
        val version = args.getString("version")
            ?: if (override == null && args.getString("banco") == null && args.getString("calc") == null) {
                if (hybrid) hybridVersion else PromptBank.VERSION_PROMPT
            } else error("Falta -e version para instruccion_prueba.txt, banco o calc")
        val variant = BenchmarkRunner.Variant(
            sampling = args.getString("muestreo")?.split(",")?.map { it.trim().toDouble() }?.let { v ->
                Sampling(temperature = v[0], topK = v[1].toInt(), topP = v[2], presencePenalty = v.getOrElse(3) { 0.0 })
            },
            instruction = override?.readText()?.trim() ?: PromptBank.INSTRUCCION_SISTEMA,
            versionPrompt = if (fastForward) "$version+avance_rapido" else version,
            calcMaxChars = args.getString("calc")?.toInt() ?: OutputGrammar.CALC_MAX_CHARS,
            hybrid = hybrid,
            fastForward = fastForward,
            comentario = comentario,
            commentMaxTokens = commentTokens,
            commentNoLatex = noLatex,
            randomOrder = args.getString("orden") != "fijo",
        )
        val items = args.getString("banco")?.let { PromptBank.parse(File(context.getExternalFilesDir(null), it).readText()) }
            ?: bank.values.toList()
        coolBattery()
        val engine = LocalSlmEngine(context)
        engine.load(model!!, preferGpu = false)
        assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        val config = ExperimentConfig.load(context, model).copy(repetitions = args.getString("repeticiones")?.toInt() ?: 3)
        val expected = items.associate { it.id to it.veredictosEsperados }
        var hits = 0
        var total = 0
        try {
            val csv = BenchmarkRunner(context, engine, FeedbackService(engine), ExperimentRecorder(context)).runPromptBank(
                items, config, enforcePreconditions = false,
                onLog = { Log.i(TAG, it) }, onProgress = { _, _ -> },
                onResult = { r ->
                    if (r.promptId != PromptBank.warmup.id) {
                        total++
                        if (r.verdict == expected[r.promptId]?.getOrNull(r.turn - 1)) hits++
                    }
                },
                variant = variant,
            )
            Log.i(TAG, "RESUMEN ${model.name} ${variant.versionPrompt} muestreo=${variant.sampling?.label ?: "por defecto"} " +
                "exactitud=$hits/$total csv=${csv.absolutePath}")
        } finally {
            engine.release()
        }
    }

    /**
     * Humo de T2/T0 (VR9): el flujo de la app sobre los ejercicios de prueba, con el mismo BenchmarkRunner que el botón
     * de Diagnóstico. Argumentos: -e n <casos> (10 por defecto), -e t0 true (módulo desactivado, sin cargar el modelo),
     * -e modelo <parte del nombre> (Bonsai-2-2B por defecto), -e presupuesto no (sin el tope de 8 s, para medir la
     * latencia real; diagnóstico, no es el flujo de la app), -e gpu true (LiteRT intenta GPU y, si falla, CPU; el backend
     * usado queda en el CSV), -e orden fijo (casos en el orden del banco, como antes del 2026-11-21; por defecto, aleatorio
     * con la semilla de la sesión, VR5). El CSV queda en la carpeta de exportación de la app y
     * el resumen en logcat (OnDeviceInference). No entra en la muestra (VR4).
     */
    @Test fun exerciseFeedbackSmoke() = runBlocking {
        val args = InstrumentationRegistry.getArguments()
        val n = args.getString("n")?.toInt() ?: 10
        val t0 = args.getString("t0") == "true"
        val name = args.getString("modelo") ?: "Bonsai-2-2B"
        val model = models.firstOrNull { it.name.contains(name) }
        assumeTrue("Modelo ausente en ${ModelManager(context).modelsDir}", t0 || model != null)
        val engine = LocalSlmEngine(context)
        if (!t0) {
            engine.load(model!!, preferGpu = args.getString("gpu") == "true")
            assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        }
        val exercises = ec.edu.ucuenca.tesis.edge.data.ExerciseBank.parse(
            context.assets.open(ec.edu.ucuenca.tesis.edge.data.ExerciseBank.ASSET).bufferedReader().readText(), bank.values.toList(),
        )
        val config = ExperimentConfig.load(context, model)
        val outcomes = mutableListOf<ec.edu.ucuenca.tesis.edge.feedback.FeedbackOutcome>()
        try {
            val service = FeedbackService(engine).apply { if (args.getString("presupuesto") == "no") timeoutMs = null }
            val csv = BenchmarkRunner(context, engine, service, ExperimentRecorder(context)).runExerciseFeedback(
                exercises, n, config, modelOff = t0, onLog = { Log.i(TAG, it) }, onProgress = { _, _ -> },
                onResult = { o ->
                    outcomes += o
                    Log.i(TAG, "CASO ${outcomes.size} ${o.source} regla=${o.guardrail?.rule} timeout=${o.timedOut} " +
                        "plantilla=${o.templateMs} ms total=${o.latencyMs} ms ttft=${o.metrics?.timeToFirstTokenMs} " +
                        "decode=${o.metrics?.engine?.decodeTokens} cache=${o.metrics?.engine?.cachedPrefixTokens}\n" +
                        "  plantilla: ${o.interpolatedTemplate}\n  modelo: ${o.rawModelOutput}")
                },
                randomOrder = args.getString("orden") != "fijo",
            )
            val totals = outcomes.map { it.latencyMs }.sorted()
            Log.i(TAG, "RESUMEN ${if (t0) "T0" else "T2 ${model!!.name}"} casos=${outcomes.size} " +
                "fuentes=${outcomes.groupingBy { it.source }.eachCount()} reglas=${outcomes.mapNotNull { it.guardrail?.rule }.groupingBy { it }.eachCount()} " +
                "a_tiempo=${outcomes.count { !it.timedOut }} mediana_total_ms=${totals.getOrNull(totals.size / 2)} " +
                "plantilla_max_ms=${outcomes.mapNotNull { it.templateMs }.maxOrNull()} csv=${csv.absolutePath}")
            assertEquals(n, outcomes.size)
        } finally {
            engine.release()
        }
    }

    /**
     * T2 con plantillas generadas por el servidor (ADR-018): lee un LearningPathBundle copiado en files/ (-e bundle
     * <archivo>) y reformula, para cada artefacto con rúbrica y plantillas, una vez por opción, con los valores de
     * feedback_variables y error_summary del propio bundle. Argumentos: -e modelo, -e presupuesto no, -e gpu true (como en
     * [exerciseFeedbackSmoke]). CSV edge_bench_bundle_* en files/exports. Diagnóstico; no entra en la muestra.
     */
    @Test fun bundleFeedbackSmoke() = runBlocking {
        val args = InstrumentationRegistry.getArguments()
        val bundleName = args.getString("bundle")
        assumeTrue("Falta -e bundle <archivo en files/>", bundleName != null)
        val bundle = ec.edu.ucuenca.tesis.edge.data.BundleJson.decodeFromString(
            ec.edu.ucuenca.tesis.edge.data.LearningPathBundle.serializer(),
            File(context.getExternalFilesDir(null), bundleName!!).readText(),
        )
        val model = models.firstOrNull { it.name.contains(args.getString("modelo") ?: "Bonsai-2-2B") }
        assumeTrue("Modelo ausente en ${ModelManager(context).modelsDir}", model != null)
        val engine = LocalSlmEngine(context)
        engine.load(model!!, preferGpu = args.getString("gpu") == "true")
        assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        val service = FeedbackService(engine).apply {
            override = ec.edu.ucuenca.tesis.edge.feedback.DecisionOverride.ALWAYS_INTELLIGENT
            if (args.getString("presupuesto") == "no") timeoutMs = null
        }
        val recorder = ExperimentRecorder(context)
        val config = ExperimentConfig.load(context, model)
        val writer = recorder.newSessionWriter("edge_bench_bundle")
        var i = 0
        try {
            for (node in bundle.nodes) for (artifact in node.artifacts) {
                val payload = artifact.payload
                val rubric = payload.rubric ?: continue
                if (payload.templates.isEmpty()) continue
                val correct = rubric.options.firstOrNull { it.isCorrect }?.text
                for (opt in rubric.options) {
                    val ctx = ec.edu.ucuenca.tesis.edge.feedback.FeedbackContext(
                        isCorrect = opt.isCorrect, mastery = if (opt.isCorrect) 0.74 else 0.39,
                        attemptNumber = 1 + (i % 3), diagnosedMisconception = opt.misconceptionType,
                    )
                    val vars = buildMap {
                        put("concept", node.title.lowercase())
                        putAll(payload.feedbackVariables)
                        put("student_error", opt.errorSummary ?: "acierto")
                    }
                    val batteryStart = recorder.batteryPct()
                    val startEpoch = System.currentTimeMillis()
                    val outcome = service.provide(ctx, payload.templates, vars, correct, seed = Seeds.base + i)
                    val target = ec.edu.ucuenca.tesis.edge.metrics.RunTarget(
                        category = artifact.artifactType, level = 0, promptId = artifact.artifactId,
                        versionPrompt = PromptBank.versionReformulacion, origin = "benchmark_bundle",
                    )
                    writer.append(recorder.feedback(config, engine.state.value, target, outcome, opt.optionId, opt.isCorrect, batteryStart, startEpoch))
                    i++
                }
            }
            assertTrue("El bundle no tiene artefactos con rúbrica y plantillas", i > 0)
        } finally {
            engine.release()
        }
    }

    private fun runCases(model: File?, expectCache: Boolean) = runBlocking {
        assumeTrue("Modelo ausente en ${ModelManager(context).modelsDir}", model != null)
        val engine = LocalSlmEngine(context)
        engine.load(model!!, preferGpu = false)
        assertTrue("No cargó: ${engine.state.value.error}", engine.isReady)
        try {
            cases.forEachIndexed { i, (id, turn) ->
                val item = bank.getValue(id)
                val estructura = Estructura.parse(item.estructuras[turn])
                val constraint = OutputGrammar.forEstructura(estructura)
                val gen = engine.conversation(PromptBank.INSTRUCCION_SISTEMA, sampling = null) { turns ->
                    turns.send(item.turnos[turn], timeoutMs = null, maxWords = null, constraint = constraint) {}
                }
                val bench = gen.metrics.engine
                Log.i(TAG, "${model.name} $id t${turn + 1} formato=${gen.constraintMode} ttft=${gen.metrics.timeToFirstTokenMs} ms " +
                    "prefill=${bench?.prefillTokens} cache=${bench?.cachedPrefixTokens} decode=${bench?.decodeTokens} " +
                    "esperado=${item.veredictosEsperados[turn]}\n${gen.text}")
                assertEquals("error en $id", null, gen.error)
                assertTrue("JSON inválido en $id: ${gen.text}", VerdictParser.parse(gen.text).strictJsonValid)
                if (gen.constraintMode == ConstraintMode.GBNF || gen.constraintMode == ConstraintMode.REGEX) {
                    assertTrue("No respeta la gramática en $id: ${gen.text}", Regex(constraint.regex).matches(OutputGrammar.modelOutput(gen.text)))
                }
                if (expectCache && i > 0) assertTrue("Sin caché del sistema en $id", (bench?.cachedPrefixTokens ?: 0) > 0)
            }
        } finally {
            engine.release()
        }
    }

    private companion object {
        const val TAG = "OnDeviceInference"
        /** Tope de la espera de -e temp_max: de 39 °C a 29 °C tomó ~25 min en el Realme 7. */
        const val COOL_MAX_WAIT_MS = 45 * 60_000L
    }
}

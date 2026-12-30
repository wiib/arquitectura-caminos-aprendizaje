package ec.edu.ucuenca.tesis.edge

import android.content.Intent
import android.os.SystemClock
import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import ec.edu.ucuenca.tesis.edge.bench.CaseOrder
import ec.edu.ucuenca.tesis.edge.data.ExerciseBank
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.feedback.DecisionOverride
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackContext
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackService
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource
import ec.edu.ucuenca.tesis.edge.feedback.ServerEscalation
import ec.edu.ucuenca.tesis.edge.feedback.TargetTone
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentRecorder
import ec.edu.ucuenca.tesis.edge.metrics.RunRecord
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import ec.edu.ucuenca.tesis.edge.sync.DownstreamSync
import ec.edu.ucuenca.tesis.edge.sync.ServerReformulationClient
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.text.SimpleDateFormat
import java.time.Instant
import java.util.Date
import java.util.Locale

/**
 * Instrumento de la medición de la reformulación en el servidor desde el teléfono
 * (thesis/SERVER_REFORMULATION_PROTOCOL.md, §4). Recorre los 45 casos del flujo de la app (15 ejercicios × 3 opciones),
 * en el orden de la semilla de la sesión, con la misma secuencia que AppViewModel.submit: el modelo de decisión forzado
 * a modo inteligente prepara e interpola la plantilla (que se mostraría de inmediato), el modelo local no está cargado
 * (STATIC_TEMPLATE_OFFLINE) y la app escala a `POST /api/v1/feedback/reformulation` con [ServerReformulationClient] y
 * la cota de [ServerEscalation] (RN-D10: sin corte a los 8 s). El teléfono vuelve a validar el texto con sus
 * guardrails. No pasa por la pantalla del estudiante.
 *
 * Argumentos: -e servidor <URL> (obligatorio), -e codigo <código de clase> (obligatorio), -e semilla_base <N> (orden de
 * los casos; 42 por defecto), -e n <casos> (45 por defecto), -e etiqueta <texto para el nombre del CSV>.
 * CSV en files/exports/edge_reformulacion_servidor_sesion_<etiqueta>_<fecha>.csv; resumen en logcat (ServerReformulation).
 *
 *   ./gradlew installDebug installDebugAndroidTest
 *   adb shell am instrument -w -e class ec.edu.ucuenca.tesis.edge.ServerReformulationDeviceTest \
 *       -e servidor http://192.168.0.10:8000 -e codigo K7MP2Q -e semilla_base 42 \
 *       ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
 */
@RunWith(AndroidJUnit4::class)
class ServerReformulationDeviceTest {

    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private var screen: android.app.Activity? = null

    @Before fun showTestScreen() {
        val intent = Intent(context, DeviceTestActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        screen = InstrumentationRegistry.getInstrumentation().startActivitySync(intent)
    }

    @After fun closeTestScreen() {
        screen?.finish()
    }

    @Test fun serverReformulationSession() = runBlocking {
        val args = InstrumentationRegistry.getArguments()
        val url = args.getString("servidor")?.let { DownstreamSync.parseServerUrl(it) }
        val code = args.getString("codigo")
        assumeTrue("Faltan -e servidor <URL> y -e codigo <código de clase>", url != null && !code.isNullOrBlank())
        val seed = args.getString("semilla_base")?.toInt() ?: 42
        val label = args.getString("etiqueta") ?: "semilla$seed"

        val bank = PromptBank.load(context)
        val exercises = ExerciseBank.parse(context.assets.open(ExerciseBank.ASSET).bufferedReader().readText(), bank)
        val cases = exercises.flatMap { ex -> ex.artifact.payload.rubric?.options.orEmpty().map { ex to it } }
        val n = args.getString("n")?.toInt() ?: cases.size
        val ordered = CaseOrder.of(cases, seed)

        // Modelo local sin cargar: la reformulación local no está disponible y la app escala (regla 7).
        val engine = LocalSlmEngine(context)
        val service = FeedbackService(engine).apply { override = DecisionOverride.ALWAYS_INTELLIGENT }
        val client = ServerReformulationClient(url!!)

        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        val csv = File(ExperimentRecorder(context).exportsDir, "edge_reformulacion_servidor_sesion_${label}_$stamp.csv")
        csv.writeText(HEADER + "\n", Charsets.UTF_8)
        Log.i(TAG, "Sesión semilla=$seed casos=$n servidor=$url csv=${csv.absolutePath}")

        val totals = mutableListOf<Long>()
        var accepted = 0
        var acceptedIn8s = 0
        try {
            for (i in 0 until n) {
                val (ex, opt) = ordered[i]
                val attempt = 1 + (i % 3)
                val ctx = FeedbackContext(
                    isCorrect = opt.isCorrect, mastery = if (opt.isCorrect) 0.74 else 0.39,
                    attemptNumber = attempt, diagnosedMisconception = opt.misconceptionType,
                )
                val vars = buildMap {
                    put("concept", ex.title.lowercase())
                    putAll(ex.artifact.payload.feedbackVariables)
                    put("student_error", opt.errorSummary ?: "acierto")
                }
                val correct = ex.artifact.payload.rubric?.options?.firstOrNull { it.isCorrect }?.text
                val prepared = service.prepare(ctx, ex.templates, vars)
                val local = service.refine(prepared, ctx, vars, correct)
                val tone = TargetTone.of(prepared.decision.category, attempt)
                val timeout = ServerEscalation.callTimeoutMs(local.source, serverAvailable = true)
                val callStart = SystemClock.elapsedRealtime()
                val result = if (timeout == null) {
                    ServerReformulationClient.Result.Failed("No escaló: fuente local ${local.source}")
                } else {
                    client.request(
                        code!!,
                        ServerReformulationClient.Attempt(
                            templateId = prepared.templateId, teacherMessage = prepared.interpolated, variables = vars,
                            correctAnswer = correct, isCorrect = opt.isCorrect, attemptNumber = attempt, tone = tone,
                        ),
                        timeout,
                    )
                }
                val end = SystemClock.elapsedRealtime()
                val total = end - prepared.startMs
                val ok = result as? ServerReformulationClient.Result.Ok
                val in8s = ok != null && ServerEscalation.inWindow(total)
                if (ok != null) accepted++
                if (in8s) acceptedIn8s++
                totals += total
                val row = listOf(
                    Instant.now().toString(), seed.toString(), (i + 1).toString(), ex.id, opt.optionId,
                    opt.isCorrect.toString(), attempt.toString(), tone.name, prepared.decision.category.name,
                    prepared.templateId.orEmpty(), prepared.templateMs.toString(), local.source.name,
                    (timeout ?: 0L).toString(), if (ok != null) "OK" else "FALLO", in8s.toString(),
                    (if (ok != null) 200 else (result as ServerReformulationClient.Result.Failed).httpStatus)?.toString().orEmpty(),
                    ok?.tier.orEmpty(), ok?.source.orEmpty(), ok?.latencyMs?.toString().orEmpty(), (end - callStart).toString(),
                    total.toString(), ok?.model.orEmpty(), ok?.promptTokens?.toString().orEmpty(),
                    ok?.completionTokens?.toString().orEmpty(), ok?.costUsd?.let { String.format(Locale.US, "%.6f", it) }.orEmpty(),
                    ok?.text?.split(Regex("\\s+"))?.count { it.isNotBlank() }?.toString().orEmpty(),
                    (result as? ServerReformulationClient.Result.Failed)?.detail.orEmpty(), ok?.text.orEmpty(),
                    prepared.interpolated,
                ).joinToString(",") { RunRecord.csvEscape(it) }
                csv.appendText(row + "\n", Charsets.UTF_8)
                Log.i(TAG, "CASO ${i + 1} ${ex.id}/${opt.optionId} ${if (ok != null) "OK" else "FALLO"} total=$total ms " +
                    "servidor=${ok?.latencyMs} ms en8s=$in8s ${(result as? ServerReformulationClient.Result.Failed)?.detail.orEmpty()}")
            }
        } finally {
            engine.release()
        }
        val sorted = totals.sorted()
        Log.i(TAG, "RESUMEN semilla=$seed casos=${totals.size} aceptadas=$accepted aceptadas_en_8s=$acceptedIn8s " +
            "mediana_total_ms=${sorted.getOrNull(sorted.size / 2)} max_total_ms=${sorted.lastOrNull()} csv=${csv.absolutePath}")
        assertEquals(n, totals.size)
    }

    companion object {
        private const val TAG = "ServerReformulation"
        const val HEADER = "fecha_utc,semilla_sesion,posicion,ejercicio_id,opcion_id,respuesta_estudiante_correcta,intento,tono," +
            "categoria,plantilla_id,plantilla_ms,fuente_local,cota_ms,resultado,aceptada_en_8s,http,nivel,fuente_feedback," +
            "latencia_servidor_ms,llamada_ms,latencia_total_ms,modelo,tokens_entrada,tokens_salida,costo_usd,palabras,detalle," +
            "texto,plantilla_interpolada"
    }
}

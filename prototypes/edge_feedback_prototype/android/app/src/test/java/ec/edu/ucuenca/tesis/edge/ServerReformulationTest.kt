package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackMode
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource
import ec.edu.ucuenca.tesis.edge.feedback.ReformulationGuardrails
import ec.edu.ucuenca.tesis.edge.feedback.ServerEscalation
import ec.edu.ucuenca.tesis.edge.feedback.TargetTone
import ec.edu.ucuenca.tesis.edge.metrics.ServerReformulationRow
import ec.edu.ucuenca.tesis.edge.sync.ServerReformulationClient
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.util.concurrent.TimeUnit

/**
 * Reformulación de la plantilla en el servidor (regla 7 de la enmienda de ADR-017; PLAN-reformulacion-servidor.md, F2):
 * cuándo escala la app (sin corte a los 8 s, RN-D10), cliente de `POST /api/v1/feedback/reformulation` contra un servidor falso y
 * revalidación con los guardrails del modelo local. Los textos son los de `test_feedback_reformulation.py`.
 */
class ServerReformulationTest {

    private val template = "Revisemos algo: escribiste juntas las cifras 7 y 8. Recuerda que una fracción es una división. " +
        "¿Qué cambia si revisas qué operación indica la raya de la fracción?"
    private val rule = "una fracción es una división"
    private val good = "Mira de nuevo tu respuesta: juntaste las cifras 7 y 8. Una fracción es una división, así que piensa qué " +
        "operación indica la raya antes de elegir otra opción."

    // ------------------------------------------------------------------ cuándo escala (regla 7 y RN-D10)
    @Test
    fun `escala si el modelo local no esta o no se acepto, con la cota de seguridad y no con la ventana`() {
        assertEquals(70_000L, ServerEscalation.callTimeoutMs(FeedbackSource.STATIC_TEMPLATE_OFFLINE, serverAvailable = true))
        // RN-D10: aunque el modelo local haya vencido a los 8 s, se pide al servidor y no se corta.
        assertEquals(70_000L, ServerEscalation.callTimeoutMs(FeedbackSource.STATIC_TEMPLATE_FALLBACK, serverAvailable = true))
    }

    @Test
    fun `no escala sin servidor, en modo determinista ni si el modelo local acerto`() {
        assertNull(ServerEscalation.callTimeoutMs(FeedbackSource.STATIC_TEMPLATE_OFFLINE, serverAvailable = false))
        assertNull(ServerEscalation.callTimeoutMs(FeedbackSource.STATIC_TEMPLATE_DETERMINISTIC, serverAvailable = true))
        assertNull(ServerEscalation.callTimeoutMs(FeedbackSource.ON_DEVICE_SLM, serverAvailable = true))
    }

    @Test
    fun `solo el modo inteligente puede escalar y la ventana de 8 s solo se registra`() {
        assertTrue(ServerEscalation.mayEscalate(FeedbackMode.INTELLIGENT, serverAvailable = true))
        assertFalse(ServerEscalation.mayEscalate(FeedbackMode.DETERMINISTIC_TEMPLATE, serverAvailable = true))
        assertFalse(ServerEscalation.mayEscalate(FeedbackMode.INTELLIGENT, serverAvailable = false))
        assertEquals(8_000L, ServerEscalation.WINDOW_MS)
        assertTrue(ServerEscalation.inWindow(8_000))
        assertFalse(ServerEscalation.inWindow(8_001))
        assertTrue(ServerEscalation.CALL_CEILING_MS > ServerEscalation.WINDOW_MS)
    }

    @Test
    fun `la fuente del texto remoto es la que dice el servidor`() {
        assertEquals(FeedbackSource.BACK_SERVER, ServerEscalation.sourceOf("BACK_SERVER"))
        assertEquals(FeedbackSource.CLOUD_FALLBACK, ServerEscalation.sourceOf("CLOUD_FALLBACK"))
    }

    // ------------------------------------------------------------------ guardrails: los mismos casos que el servidor
    @Test
    fun `los guardrails locales aceptan y rechazan los mismos textos que el servidor`() {
        val vars = mapOf("rule" to rule)
        fun check(text: String) = ReformulationGuardrails.validate(text, vars, template, "0.875", incorrectAttempt = true)
        assertTrue(check(good).passed)
        assertEquals("R-GD02b", check(good.replace("las cifras 7 y 8", "las cifras 7 y 9")).rule)
        assertEquals("R-GD02", check(good.replace("Una fracción es una división", "Una raya indica una operación")).rule)
        assertEquals("R-GD03", check("¡Muy bien! $good").rule)
        assertEquals("R-GD01", check("Una fracción es una división.").rule)
    }

    // ------------------------------------------------------------------ cliente
    private lateinit var server: MockWebServer

    @Before
    fun setUp() {
        server = MockWebServer()
        server.start()
    }

    @After
    fun tearDown() {
        runCatching { server.shutdown() }
    }

    private fun attempt(isCorrect: Boolean = false) = ServerReformulationClient.Attempt(
        templateId = "tpl_1", teacherMessage = template, variables = mapOf("rule" to rule, "concept" to "fracciones"),
        correctAnswer = "0.875", isCorrect = isCorrect, attemptNumber = 1, tone = TargetTone.ENCOURAGING,
    )

    private fun okBody(text: String, source: String = "CLOUD_FALLBACK") = BundleJson.encodeToString(
        JsonObject.serializer(),
        buildJsonObject {
            put("text", JsonPrimitive(text))
            put("tier", JsonPrimitive(if (source == "BACK_SERVER") "BACK" else "CLOUD"))
            put("source", JsonPrimitive(source))
            put("prompt_id", JsonPrimitive("cloud.feedback_reformulation"))
            put("prompt_version", JsonPrimitive("feedback-reformulation-v1"))
            put("latency_ms", JsonPrimitive(1450))
            put("tier_trace", kotlinx.serialization.json.JsonArray(emptyList()))
            put("usage", buildJsonObject {
                put("model", JsonPrimitive("modelo-x"))
                put("prompt_tokens", JsonPrimitive(140))
                put("completion_tokens", JsonPrimitive(45))
                put("estimated_cost_usd", JsonPrimitive(0.00004))
            })
        },
    )

    private fun respond(status: Int, body: String) = server.enqueue(
        MockResponse().setResponseCode(status).setHeader("Content-Type", "application/json").setBody(body),
    )

    private fun client() = ServerReformulationClient(server.url("/"))

    @Test
    fun `una reformulacion valida llega con su nivel y uso y no envia identificadores`() {
        respond(200, okBody(good))
        val r = client().request(" K7MP2Q ", attempt(), timeoutMs = 5_000) as ServerReformulationClient.Result.Ok
        assertEquals(good, r.text)
        assertEquals("CLOUD_FALLBACK", r.source)
        assertEquals(45, r.completionTokens)
        assertTrue(r.guardrail.passed)

        val sent = server.takeRequest()
        assertEquals("/api/v1/feedback/reformulation", sent.path)
        val body = BundleJson.parseToJsonElement(sent.body.readUtf8()).jsonObject
        assertEquals(
            setOf("class_code", "template_id", "teacher_message", "rule", "correct_answer", "is_correct", "attempt_number", "target_tone"),
            body.keys,
        )
        assertEquals("K7MP2Q", body["class_code"]!!.jsonPrimitive.content)
        assertEquals(template, body["teacher_message"]!!.jsonPrimitive.content)
        assertEquals(rule, body["rule"]!!.jsonPrimitive.content)
        assertEquals("0.875", body["correct_answer"]!!.jsonPrimitive.content)
        assertFalse(body["is_correct"]!!.jsonPrimitive.boolean)
        assertEquals(1, body["attempt_number"]!!.jsonPrimitive.int)
        assertEquals("ENCOURAGING", body["target_tone"]!!.jsonPrimitive.content)
    }

    @Test
    fun `si el intento es correcto la respuesta no viaja`() {
        respond(200, okBody(good, source = "BACK_SERVER"))
        val r = client().request("K7MP2Q", attempt(isCorrect = true), timeoutMs = 5_000)
        assertTrue(r.toString(), r is ServerReformulationClient.Result.Ok)
        val body = BundleJson.parseToJsonElement(server.takeRequest().body.readUtf8()).jsonObject
        assertEquals(JsonNull, body["correct_answer"])
    }

    @Test
    fun `el telefono vuelve a validar y descarta un texto con cifras nuevas`() {
        respond(200, okBody(good.replace("las cifras 7 y 8", "las cifras 7 y 9")))
        val r = client().request("K7MP2Q", attempt(), timeoutMs = 5_000) as ServerReformulationClient.Result.Failed
        assertTrue(r.detail, r.detail.startsWith("Guardrails del teléfono: R-GD02b"))
    }

    @Test
    fun `un 403 o un 503 dejan la plantilla con el motivo en el registro`() {
        respond(403, """{"detail": "El código de clase no es válido. Revisa el código con tu docente."}""")
        val forbidden = client().request("ZZZZZZ", attempt(), timeoutMs = 5_000) as ServerReformulationClient.Result.Failed
        assertEquals(403, forbidden.httpStatus)
        respond(503, """{"detail": {"message": "No se pudo reformular el mensaje", "tier_trace": []}}""")
        val unavailable = client().request("K7MP2Q", attempt(), timeoutMs = 5_000) as ServerReformulationClient.Result.Failed
        assertEquals(503, unavailable.httpStatus)
    }

    @Test
    fun `una respuesta lenta se espera y se acepta dentro de la cota`() {
        server.enqueue(
            MockResponse().setResponseCode(200).setHeader("Content-Type", "application/json")
                .setBody(okBody(good)).setHeadersDelay(1, TimeUnit.SECONDS),
        )
        val r = client().request("K7MP2Q", attempt(), timeoutMs = 5_000)
        assertTrue(r.toString(), r is ServerReformulationClient.Result.Ok)
    }

    @Test
    fun `el cliente por defecto no corta la lectura a los 10 s y solo aplica la cota de la llamada`() {
        val http = ServerReformulationClient.defaultClient()
        assertEquals(0, http.readTimeoutMillis)
        assertEquals(0, http.writeTimeoutMillis)
        assertEquals(3_000, http.connectTimeoutMillis)
    }

    @Test
    fun `la cota de seguridad corta una conexion colgada`() {
        server.enqueue(
            MockResponse().setResponseCode(200).setHeader("Content-Type", "application/json")
                .setBody(okBody(good)).setHeadersDelay(3, TimeUnit.SECONDS),
        )
        val start = System.nanoTime()
        val r = client().request("K7MP2Q", attempt(), timeoutMs = 400)
        val elapsedMs = (System.nanoTime() - start) / 1_000_000
        assertTrue(r.toString(), r is ServerReformulationClient.Result.Failed)
        assertTrue("tardó $elapsedMs ms", elapsedMs < 2_000)
    }

    // ------------------------------------------------------------------ registro
    @Test
    fun `la fila del registro tiene tantas columnas como la cabecera`() {
        val row = ServerReformulationRow(
            "act_1", "PATH", 1, false, "STATIC_TEMPLATE_OFFLINE", "modelo local no disponible", 70_000,
            ServerReformulationRow.RESULT_OK, false, 200, "CLOUD", "CLOUD_FALLBACK", 1_450, 1_620, "modelo-x", 140, 45, 0.00004,
            "", "Texto, con coma.",
        )
        val columns = ServerReformulationRow.CSV_HEADER.split(",").size
        assertEquals(columns, row.toCsvRow().split(Regex(""",(?=(?:[^"]*"[^"]*")*[^"]*$)""")).size)
    }
}

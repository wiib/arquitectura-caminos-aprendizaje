package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.ExerciseBank
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.feedback.CorrectionGuardrails
import ec.edu.ucuenca.tesis.edge.feedback.TargetTone
import ec.edu.ucuenca.tesis.edge.sync.ModelHelpAvailability
import ec.edu.ucuenca.tesis.edge.sync.ModelHelpClient
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.SocketPolicy
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.File
import java.util.concurrent.TimeUnit

/**
 * «Pedir ayuda al modelo» (ADR-020; PLAN-retroalimentacion-servidor.md, F2): guardrails de la corrección (los mismos
 * casos que `test_feedback_correction.py`), cliente de `POST /api/v1/feedback/correction` contra un servidor falso,
 * disponibilidad del botón y desarrollo de ejemplo del banco.
 */
class ModelHelpTest {

    private val good = "Revisa tu primer paso: escribiste juntas las cifras 7 y 8 después del punto. Una fracción es una división, " +
        "así que divide el numerador para el denominador y compara tu resultado con las opciones."
    private val reveals = "Revisa tu primer paso: una fracción es una división, así que al dividir el numerador para el denominador " +
        "obtienes 0.875 y no las cifras juntas que escribiste en tu respuesta."

    private fun check(text: String, mayReveal: Boolean = false, teacher: String = "Recuerda que una fracción es una división.") =
        CorrectionGuardrails.validate(text, isCorrect = false, mayRevealAnswer = mayReveal, correctAnswer = "0.875", teacherMessage = teacher)

    // ------------------------------------------------------------------ guardrails
    @Test
    fun `acepta una correccion con la regla y un ejemplo (v3)`() {
        val text = "El primer error está en tu paso 1: multiplicaste por 3 solo 1/4 y dejaste 1/5 igual. La regla es " +
            "a × (b + c) = a × b + a × c. Por ejemplo, 2 × (3 + 7) = 2 × 3 + 2 × 7. Aplica lo mismo a cada " +
            "fracción de tu ejercicio y revisa el resultado."
        assertTrue(CorrectionGuardrails.validate(text, isCorrect = false, mayRevealAnswer = false,
            correctAnswer = "3/4 + 3/5", teacherMessage = "Recuerda que se multiplica cada término.").passed)
        assertTrue(CorrectionGuardrails.validate(List(75) { "palabra" }.joinToString(" ") + ".", isCorrect = true,
            mayRevealAnswer = true, correctAnswer = "x", teacherMessage = "").passed)
    }

    @Test
    fun `acepta una correccion con cifras y simbolos`() {
        assertTrue(check(good).passed)
        assertTrue(check("Revisa el segundo paso: al pasar 3 al otro lado cambia su signo, entonces queda x > 2 y no " +
            "x < 2. Vuelve a escribir la desigualdad con cuidado y compara.").passed)
    }

    @Test
    fun `rechaza lo mismo que el servidor`() {
        val cases = listOf(
            "Revisa tu primer paso con calma." to "R-GD01",
            (List(76) { "palabra" }.joinToString(" ") + ".") to "R-GD01",
            good.replace("Revisa", "**Revisa**") to "R-GD03",
            good.replace("Revisa", "Como modelo de lenguaje, revisa") to "R-GD03",
            "¡Muy bien! $good" to "R-GD03",
            good.dropLast(1) + " y" to "R-GD04",
            reveals to "R-GD05",
        )
        cases.forEach { (text, rule) ->
            val r = check(text)
            assertFalse(text, r.passed)
            assertEquals(text, rule, r.rule)
        }
    }

    @Test
    fun `la respuesta se permite desde el tercer intento o si el docente ya la dio`() {
        assertTrue(check(reveals, mayReveal = true).passed)
        assertTrue(check(reveals, teacher = "Recuerda que 7/8 es 0.875.").passed)
        assertFalse(CorrectionGuardrails.mayRevealAnswer(isCorrect = false, attempt = 2))
        assertTrue(CorrectionGuardrails.mayRevealAnswer(isCorrect = false, attempt = 3))
        assertTrue(CorrectionGuardrails.mayRevealAnswer(isCorrect = true, attempt = 1))
    }

    @Test
    fun `citar el desarrollo del estudiante no es revelar la respuesta`() {
        val quoting = "En tu paso 1 escribiste 7/8 = 0.875, que está bien, pero luego elegiste otra opción. Revisa que la " +
            "respuesta que marcas sea la misma que obtuviste al dividir."
        assertFalse(check(quoting).passed)
        assertTrue(CorrectionGuardrails.validate(quoting, isCorrect = false, mayRevealAnswer = false, correctAnswer = "0.875",
            teacherMessage = "Recuerda.", studentWork = "1) 7/8 = 7 ÷ 8 = 0.875\nRespuesta: 0.875").passed)
    }

    @Test
    fun `el cliente revalida con el desarrollo que envio`() {
        val quoting = "En tu paso 1 escribiste 7/8 = 0.875, que está bien, pero luego elegiste otra opción. Revisa que la " +
            "respuesta que marcas sea la misma que obtuviste al dividir."
        respond(200, okBody(quoting))
        val r = client().request("K7MP2Q", attempt, "1) 7/8 = 0.875\nRespuesta: 0.78")
        assertTrue(r.toString(), r is ModelHelpClient.Result.Ok)
    }

    @Test
    fun `la respuesta se busca como termino aislado`() {
        assertTrue(CorrectionGuardrails.containsAnswer("obtienes 0.875.", "0.875"))
        assertFalse(CorrectionGuardrails.containsAnswer("el 40 no es la respuesta", "4"))
        assertFalse(CorrectionGuardrails.containsAnswer("x = 4.5", "4"))
        assertTrue(CorrectionGuardrails.containsAnswer("la respuesta es x < -3, revisa", "x < -3"))
    }

    @Test
    fun `la primera oracion no se corta en un decimal`() {
        assertEquals("Obtuviste 0.78", CorrectionGuardrails.firstSentence("Obtuviste 0.78. Correcto sería dividir."))
    }

    // ------------------------------------------------------------------ disponibilidad del botón
    @Test
    fun `el boton se deshabilita con el motivo`() {
        val url = "http://10.0.2.2:8000"
        assertEquals(ModelHelpAvailability.Available, ModelHelpAvailability.of(true, "K7MP2Q", url))
        assertEquals(ModelHelpAvailability.Unavailable(ModelHelpAvailability.NO_INTERNET), ModelHelpAvailability.of(false, "K7MP2Q", url))
        assertEquals(ModelHelpAvailability.Unavailable(ModelHelpAvailability.NO_CLASS), ModelHelpAvailability.of(true, " ", url))
        assertEquals(ModelHelpAvailability.Unavailable(ModelHelpAvailability.NO_SERVER), ModelHelpAvailability.of(true, "K7MP2Q", "servidor"))
    }

    // ------------------------------------------------------------------ desarrollo de ejemplo
    @Test
    fun `cada ejercicio de prueba tiene un desarrollo de ejemplo del banco`() {
        val prompts = PromptBank.parse(File("src/main/assets/${PromptBank.ASSET}").readText())
        val exercises = ExerciseBank.parse(File("src/main/assets/${ExerciseBank.ASSET}").readText(), prompts)
        exercises.forEach { ex ->
            val work = PromptBank.ejemploDesarrollo(ex.source)
            assertNotNull(ex.id, work)
            assertTrue(ex.id, work!!.lines().first().startsWith("1)") || work.lines().first().startsWith("a)"))
            assertFalse(ex.id, work.contains("Ejercicio:") || work.contains("Respuesta correcta:"))
        }
        val first = exercises.first { it.id == "corta_racionales_decimal" }
        assertEquals("1) 7/8 = 7 ÷ 8\nRespuesta: 0.875", PromptBank.ejemploDesarrollo(first.source))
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

    private val attempt = ModelHelpClient.Attempt(
        exerciseText = "Convierte la fracción a número decimal. ¿Cuál es la expresión decimal de 7/8?",
        correctAnswer = "0.875", studentAnswer = "0.78",
        diagnosedError = "escribiste juntas las cifras del numerador y del denominador en lugar de dividir",
        templateId = "tpl_1", teacherMessage = "Revisemos algo. Recuerda que una fracción es una división.",
        isCorrect = false, attemptNumber = 1, tone = TargetTone.ENCOURAGING,
    )

    private fun respond(status: Int, body: String) = server.enqueue(
        MockResponse().setResponseCode(status).setHeader("Content-Type", "application/json").setBody(body),
    )

    private fun okBody(text: String) = BundleJson.encodeToString(
        kotlinx.serialization.json.JsonObject.serializer(),
        kotlinx.serialization.json.buildJsonObject {
            put("text", kotlinx.serialization.json.JsonPrimitive(text))
            put("tier", kotlinx.serialization.json.JsonPrimitive("CLOUD"))
            put("source", kotlinx.serialization.json.JsonPrimitive("CLOUD_FALLBACK"))
            put("prompt_id", kotlinx.serialization.json.JsonPrimitive("cloud.feedback_correction"))
            put("prompt_version", kotlinx.serialization.json.JsonPrimitive("feedback-correction-v1"))
            put("latency_ms", kotlinx.serialization.json.JsonPrimitive(3837))
            put("usage", kotlinx.serialization.json.buildJsonObject {
                put("model", kotlinx.serialization.json.JsonPrimitive("modelo-x"))
                put("prompt_tokens", kotlinx.serialization.json.JsonPrimitive(326))
                put("completion_tokens", kotlinx.serialization.json.JsonPrimitive(117))
                put("estimated_cost_usd", kotlinx.serialization.json.JsonPrimitive(0.000091))
            })
        },
    )

    private fun client(http: OkHttpClient = ModelHelpClient.defaultClient()) = ModelHelpClient(server.url("/"), http)

    @Test
    fun `la ayuda que pide el estudiante no tiene limite de tiempo`() {
        val http = ModelHelpClient.defaultClient()
        assertEquals(0, http.callTimeoutMillis)
        assertEquals(0, http.readTimeoutMillis)
        assertEquals(0, http.writeTimeoutMillis)
        assertEquals(10_000, http.connectTimeoutMillis)
    }

    @Test
    fun `una correccion valida llega con su nivel y su uso`() {
        respond(200, okBody(good))
        val r = client().request("K7MP2Q", attempt, "1) 7/8 = 0.78\nRespuesta: 0.78") as ModelHelpClient.Result.Ok
        assertEquals(good, r.text)
        assertEquals("CLOUD_FALLBACK", r.source)
        assertEquals(117, r.completionTokens)

        val sent = server.takeRequest()
        assertEquals("/api/v1/feedback/correction", sent.path)
        val body = BundleJson.parseToJsonElement(sent.body.readUtf8()).jsonObject
        assertEquals("K7MP2Q", body["class_code"]!!.jsonPrimitive.content)
        assertEquals("1) 7/8 = 0.78\nRespuesta: 0.78", body["student_work"]!!.jsonPrimitive.content)
        assertEquals("0.78", body["student_answer"]!!.jsonPrimitive.content)
        assertEquals(1, body["attempt_number"]!!.jsonPrimitive.int)
        assertFalse(body["is_correct"]!!.jsonPrimitive.boolean)
        assertEquals("ENCOURAGING", body["target_tone"]!!.jsonPrimitive.content)
        // Sin identificadores del estudiante ni del teléfono (RNF-14).
        assertEquals(
            setOf("class_code", "exercise_text", "correct_answer", "student_answer", "student_work", "diagnosed_error",
                "template_id", "teacher_message", "is_correct", "attempt_number", "target_tone"),
            body.keys,
        )
    }

    @Test
    fun `sin desarrollo se envia null`() {
        respond(200, okBody(good))
        client().request("K7MP2Q", attempt, "   ")
        val body = BundleJson.parseToJsonElement(server.takeRequest().body.readUtf8()).jsonObject
        assertEquals("null", body["student_work"].toString())
    }

    @Test
    fun `un texto que no pasa los guardrails del telefono no se muestra`() {
        respond(200, okBody(reveals))
        val r = client().request("K7MP2Q", attempt, null) as ModelHelpClient.Result.Failed
        assertEquals(ModelHelpClient.UNAVAILABLE, r.message)
        assertTrue(r.detail.contains("R-GD05"))
    }

    @Test
    fun `un codigo rechazado muestra el mensaje del servidor`() {
        respond(403, """{"detail": "El código de clase no es válido. Revisa el código con tu docente."}""")
        val r = client().request("ZZZZZZ", attempt, null) as ModelHelpClient.Result.Failed
        assertEquals(403, r.httpStatus)
        assertTrue(r.message.contains("código de clase"))
    }

    @Test
    fun `un 503 del servidor deja el mensaje de reintento`() {
        respond(503, """{"detail": {"message": "No se pudo obtener la ayuda del modelo.", "tier_trace": []}}""")
        val r = client().request("K7MP2Q", attempt, null) as ModelHelpClient.Result.Failed
        assertEquals(503, r.httpStatus)
        assertEquals(ModelHelpClient.UNAVAILABLE, r.message)
    }

    @Test
    fun `sin respuesta a tiempo falla sin colgarse`() {
        server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.NO_RESPONSE))
        val http = OkHttpClient.Builder().callTimeout(1, TimeUnit.SECONDS).build()
        val r = client(http).request("K7MP2Q", attempt, null) as ModelHelpClient.Result.Failed
        assertEquals(ModelHelpClient.UNAVAILABLE, r.message)
        assertTrue(r.detail, r.detail.contains("IOException") || r.detail.contains("Timeout") || r.detail.contains("Interrupted"))
    }

    @Test
    fun `una respuesta ilegible no rompe la app`() {
        respond(200, "<html>proxy</html>")
        val r = client().request("K7MP2Q", attempt, null)
        assertTrue(r is ModelHelpClient.Result.Failed)
    }
}

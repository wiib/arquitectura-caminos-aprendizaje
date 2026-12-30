package ec.edu.ucuenca.tesis.edge.sync

import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.feedback.CorrectionGuardrails
import ec.edu.ucuenca.tesis.edge.feedback.GuardrailResult
import ec.edu.ucuenca.tesis.edge.feedback.TargetTone
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.HttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.util.concurrent.TimeUnit

/**
 * «Pedir ayuda al modelo» (ADR-020; PLAN-retroalimentacion-servidor.md, F2): envía el ejercicio, la respuesta y el
 * desarrollo del estudiante a `POST /api/v1/feedback/correction` y vuelve a validar el texto recibido con
 * [CorrectionGuardrails] antes de mostrarlo. No envía el apodo ni el `client_id` (RNF-14). Bloquea: la app lo llama
 * fuera del hilo principal.
 */
class ModelHelpClient(
    private val baseUrl: HttpUrl,
    private val http: OkHttpClient = defaultClient(),
) {
    /** Lo que la app sabe del intento, sin el código de clase ni el desarrollo (se agregan al pedir). */
    data class Attempt(
        val exerciseText: String,
        val correctAnswer: String,
        val studentAnswer: String,
        val diagnosedError: String?,
        val templateId: String?,
        val teacherMessage: String,
        val isCorrect: Boolean,
        val attemptNumber: Int,
        val tone: TargetTone,
    )

    sealed interface Result {
        data class Ok(
            val text: String,
            val tier: String,
            val source: String,
            val latencyMs: Long,
            val model: String,
            val promptTokens: Int,
            val completionTokens: Int,
            val costUsd: Double?,
        ) : Result

        /** No se muestra nada del modelo; [message] es para el estudiante y [detail], para el registro. */
        data class Failed(val message: String, val detail: String, val httpStatus: Int? = null) : Result
    }

    fun request(classCode: String, attempt: Attempt, studentWork: String?): Result {
        val body = CorrectionRequestDto(
            classCode = classCode.trim(),
            exerciseText = attempt.exerciseText.take(2000),
            correctAnswer = attempt.correctAnswer.take(300),
            studentAnswer = attempt.studentAnswer.take(300),
            studentWork = studentWork?.trim()?.takeIf { it.isNotEmpty() }?.take(MAX_WORK_CHARS),
            diagnosedError = attempt.diagnosedError?.take(500),
            templateId = attempt.templateId,
            teacherMessage = attempt.teacherMessage.take(1000),
            isCorrect = attempt.isCorrect,
            attemptNumber = attempt.attemptNumber,
            targetTone = attempt.tone.name,
        )
        val url = baseUrl.newBuilder().addPathSegments("api/v1/feedback/correction").build()
        val json = BundleJson.encodeToString(CorrectionRequestDto.serializer(), body).toRequestBody(JSON)
        val response = try {
            http.newCall(Request.Builder().url(url).post(json).build()).execute().use { r ->
                val text = r.body?.string().orEmpty()
                when {
                    r.isSuccessful -> BundleJson.decodeFromString(CorrectionResponseDto.serializer(), text)
                    r.code == 403 -> return Result.Failed(detail(text) ?: INVALID_CODE, "HTTP 403", 403)
                    else -> return Result.Failed(UNAVAILABLE, "HTTP ${r.code}: ${text.take(300)}", r.code)
                }
            }
        } catch (e: IOException) {
            return Result.Failed(UNAVAILABLE, "${e.javaClass.simpleName}: ${e.message}")
        } catch (e: kotlinx.serialization.SerializationException) {
            return Result.Failed(UNAVAILABLE, "Respuesta ilegible: ${e.message}")
        }
        val check: GuardrailResult = CorrectionGuardrails.validate(
            response.text,
            isCorrect = attempt.isCorrect,
            mayRevealAnswer = CorrectionGuardrails.mayRevealAnswer(attempt.isCorrect, attempt.attemptNumber),
            correctAnswer = attempt.correctAnswer,
            teacherMessage = attempt.teacherMessage,
            studentWork = body.studentWork,
        )
        if (!check.passed) return Result.Failed(UNAVAILABLE, "Guardrails del teléfono: ${check.rule} ${check.reason}")
        return Result.Ok(
            text = CorrectionGuardrails.clean(response.text), tier = response.tier, source = response.source,
            latencyMs = response.latencyMs, model = response.usage.model, promptTokens = response.usage.promptTokens,
            completionTokens = response.usage.completionTokens, costUsd = response.usage.estimatedCostUsd,
        )
    }

    /** El 403 trae un `detail` de texto; el 503, un objeto con `message` y la traza. */
    private fun detail(body: String): String? = runCatching {
        BundleJson.parseToJsonElement(body).jsonObject["detail"]?.jsonPrimitive?.content
    }.getOrNull()

    companion object {
        const val MAX_WORK_CHARS = 600
        /** Solo para llegar al servidor: si no responde la conexión, el botón informa el fallo. */
        const val CONNECT_TIMEOUT_SECONDS = 10L
        const val UNAVAILABLE = "No se pudo obtener la ayuda del modelo. Puedes intentarlo de nuevo."
        const val INVALID_CODE = "El código de clase no es válido. Revisa el código con tu docente."
        private val JSON = "application/json; charset=utf-8".toMediaType()

        /**
         * Sin límite para la respuesta (RS-D10, 2026-11-26): el estudiante pidió la ayuda y espera hasta que llegue o
         * falle la conexión. `readTimeout(0)` evita el corte de 10 s que OkHttp aplica por defecto entre bytes.
         */
        fun defaultClient(): OkHttpClient = OkHttpClient.Builder()
            .connectTimeout(CONNECT_TIMEOUT_SECONDS, TimeUnit.SECONDS)
            .readTimeout(0, TimeUnit.MILLISECONDS)
            .writeTimeout(0, TimeUnit.MILLISECONDS)
            .callTimeout(0, TimeUnit.MILLISECONDS)
            .build()
    }
}

/** Si el botón «Pedir ayuda al modelo» se puede usar y, si no, por qué (RS-D2). */
sealed interface ModelHelpAvailability {
    data object Available : ModelHelpAvailability
    data class Unavailable(val reason: String) : ModelHelpAvailability

    companion object {
        const val NO_INTERNET = "Necesitas conexión a internet para pedir ayuda al modelo."
        const val NO_CLASS = "Vincula tu clase con el código de tu docente para usar esta ayuda."
        const val NO_SERVER = "Configura el servidor en Ajustes para usar esta ayuda."

        fun of(online: Boolean, classCode: String, serverUrl: String): ModelHelpAvailability = when {
            !online -> Unavailable(NO_INTERNET)
            classCode.isBlank() -> Unavailable(NO_CLASS)
            DownstreamSync.parseServerUrl(serverUrl) == null -> Unavailable(NO_SERVER)
            else -> Available
        }
    }
}

@Serializable
private data class CorrectionRequestDto(
    @SerialName("class_code") val classCode: String,
    @SerialName("exercise_text") val exerciseText: String,
    @SerialName("correct_answer") val correctAnswer: String,
    @SerialName("student_answer") val studentAnswer: String,
    @SerialName("student_work") val studentWork: String?,
    @SerialName("diagnosed_error") val diagnosedError: String?,
    @SerialName("template_id") val templateId: String?,
    @SerialName("teacher_message") val teacherMessage: String,
    @SerialName("is_correct") val isCorrect: Boolean,
    @SerialName("attempt_number") val attemptNumber: Int,
    @SerialName("target_tone") val targetTone: String,
)

@Serializable
private data class UsageDto(
    val model: String = "",
    @SerialName("prompt_tokens") val promptTokens: Int = 0,
    @SerialName("completion_tokens") val completionTokens: Int = 0,
    @SerialName("estimated_cost_usd") val estimatedCostUsd: Double? = null,
)

@Serializable
private data class CorrectionResponseDto(
    val text: String,
    val tier: String,
    val source: String,
    @SerialName("latency_ms") val latencyMs: Long = 0,
    val usage: UsageDto = UsageDto(),
)

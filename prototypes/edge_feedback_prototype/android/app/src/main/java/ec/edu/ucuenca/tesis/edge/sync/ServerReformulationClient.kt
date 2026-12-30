package ec.edu.ucuenca.tesis.edge.sync

import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.feedback.GuardrailResult
import ec.edu.ucuenca.tesis.edge.feedback.ReformulationGuardrails
import ec.edu.ucuenca.tesis.edge.feedback.TargetTone
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import okhttp3.HttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.util.concurrent.TimeUnit

/**
 * Reformulación de la plantilla en el servidor (regla 7 de la enmienda de ADR-017; PLAN-reformulacion-servidor.md, F2).
 * La app la pide sola cuando el modelo local no está listo o su reformulación no se acepta: envía la plantilla
 * interpolada y las variables pedagógicas a `POST /api/v1/feedback/reformulation` y vuelve a validar el texto con
 * [ReformulationGuardrails], los mismos del modelo local (regla 8). No envía el apodo ni el `client_id` (RNF-14).
 * Bloquea: la app lo llama fuera del hilo principal, con la cota de seguridad de ServerEscalation (RN-D10).
 */
class ServerReformulationClient(
    private val baseUrl: HttpUrl,
    private val http: OkHttpClient = defaultClient(),
) {
    /** Lo que la app sabe de la retroalimentación en pantalla, sin el código de clase. */
    data class Attempt(
        val templateId: String?,
        /** Plantilla ya interpolada: lo que el estudiante está leyendo. */
        val teacherMessage: String,
        val variables: Map<String, String>,
        /** Texto de la opción correcta; solo viaja si el intento es incorrecto (R-GD05). */
        val correctAnswer: String?,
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
            val guardrail: GuardrailResult,
        ) : Result

        /** La plantilla se queda; [detail] es para el registro, nunca para el estudiante. */
        data class Failed(val detail: String, val httpStatus: Int? = null) : Result
    }

    fun request(classCode: String, attempt: Attempt, timeoutMs: Long): Result {
        val body = ReformulationRequestDto(
            classCode = classCode.trim(),
            templateId = attempt.templateId,
            teacherMessage = attempt.teacherMessage.take(1000),
            rule = attempt.variables["rule"]?.takeIf { it.isNotBlank() }?.take(500),
            correctAnswer = if (attempt.isCorrect) null else attempt.correctAnswer?.take(300),
            isCorrect = attempt.isCorrect,
            attemptNumber = attempt.attemptNumber,
            targetTone = attempt.tone.name,
        )
        val url = baseUrl.newBuilder().addPathSegments("api/v1/feedback/reformulation").build()
        val json = BundleJson.encodeToString(ReformulationRequestDto.serializer(), body).toRequestBody(JSON)
        val call = http.newBuilder().callTimeout(timeoutMs, TimeUnit.MILLISECONDS).build()
            .newCall(Request.Builder().url(url).post(json).build())
        val response = try {
            call.execute().use { r ->
                val text = r.body?.string().orEmpty()
                if (!r.isSuccessful) return Result.Failed("HTTP ${r.code}: ${text.take(300)}", r.code)
                BundleJson.decodeFromString(ReformulationResponseDto.serializer(), text)
            }
        } catch (e: IOException) {
            return Result.Failed("${e.javaClass.simpleName}: ${e.message}")
        } catch (e: kotlinx.serialization.SerializationException) {
            return Result.Failed("Respuesta ilegible: ${e.message}")
        }
        val check = ReformulationGuardrails.validate(
            response.text, attempt.variables, attempt.teacherMessage,
            forbiddenAnswer = if (attempt.isCorrect) null else attempt.correctAnswer,
            incorrectAttempt = !attempt.isCorrect,
        )
        if (!check.passed) return Result.Failed("Guardrails del teléfono: ${check.rule} ${check.reason}")
        return Result.Ok(
            text = ReformulationGuardrails.clean(response.text), tier = response.tier, source = response.source,
            latencyMs = response.latencyMs, model = response.usage.model, promptTokens = response.usage.promptTokens,
            completionTokens = response.usage.completionTokens, costUsd = response.usage.estimatedCostUsd, guardrail = check,
        )
    }

    companion object {
        private val JSON = "application/json; charset=utf-8".toMediaType()

        /**
         * El tiempo total de cada llamada lo fija [request] (ServerEscalation.CALL_CEILING_MS en la app). La lectura y la
         * escritura no tienen límite propio: OkHttp las corta a los 10 s por defecto, y eso cortaba una reformulación
         * lenta antes de la cota, contra RN-D10 (medición del 2026-11-30, caso 19 de la semilla 28617).
         */
        fun defaultClient(): OkHttpClient = OkHttpClient.Builder()
            .connectTimeout(3, TimeUnit.SECONDS)
            .readTimeout(0, TimeUnit.MILLISECONDS)
            .writeTimeout(0, TimeUnit.MILLISECONDS)
            .build()
    }
}

@Serializable
private data class ReformulationRequestDto(
    @SerialName("class_code") val classCode: String,
    @SerialName("template_id") val templateId: String?,
    @SerialName("teacher_message") val teacherMessage: String,
    val rule: String?,
    @SerialName("correct_answer") val correctAnswer: String?,
    @SerialName("is_correct") val isCorrect: Boolean,
    @SerialName("attempt_number") val attemptNumber: Int,
    @SerialName("target_tone") val targetTone: String,
)

@Serializable
private data class ReformulationUsageDto(
    val model: String = "",
    @SerialName("prompt_tokens") val promptTokens: Int = 0,
    @SerialName("completion_tokens") val completionTokens: Int = 0,
    @SerialName("estimated_cost_usd") val estimatedCostUsd: Double? = null,
)

@Serializable
private data class ReformulationResponseDto(
    val text: String,
    val tier: String,
    val source: String,
    @SerialName("latency_ms") val latencyMs: Long = 0,
    val usage: ReformulationUsageDto = ReformulationUsageDto(),
)

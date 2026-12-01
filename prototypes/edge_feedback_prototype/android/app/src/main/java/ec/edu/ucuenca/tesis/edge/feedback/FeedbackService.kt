package ec.edu.ucuenca.tesis.edge.feedback

import android.os.SystemClock
import ec.edu.ucuenca.tesis.edge.data.ArtifactPayload
import ec.edu.ucuenca.tesis.edge.data.AssessmentOption
import ec.edu.ucuenca.tesis.edge.data.FeedbackCategory
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.data.StaticFeedbackTemplate
import ec.edu.ucuenca.tesis.edge.slm.Estructura
import ec.edu.ucuenca.tesis.edge.slm.InferenceMetrics
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine

/** Biblioteca mínima de seguridad (DEFAULT_TEMPLATES de feedback_service.py). */
val DEFAULT_TEMPLATES: Map<FeedbackCategory, String> = mapOf(
    FeedbackCategory.CORRECT_REINFORCEMENT to "¡Muy bien! Aplicaste correctamente {concept}. Sigue con el siguiente reto.",
    FeedbackCategory.MISCONCEPTION_REMEDIATION to "Revisemos algo: {student_error}. Recuerda que {rule}. ¿Qué cambia si revisas {guiding_question}?",
    FeedbackCategory.SOCRATIC_HINT to "Piensa en {guiding_question}. Recuerda que {rule}. ¿Qué paso darías primero?",
    FeedbackCategory.GENERAL_ENCOURAGEMENT to "Vas avanzando en {concept}. Cada intento te acerca a la respuesta. Inténtalo de nuevo con calma.",
)

private val PLACEHOLDER = Regex("\\{(\\w+)\\}")
private const val FALLBACK_VALUE = "el paso anterior"

/** Interpolación segura: nunca se muestra un marcador crudo al estudiante. */
fun renderTemplate(template: String, variables: Map<String, String>): String =
    PLACEHOLDER.replace(template) { variables[it.groupValues[1]] ?: FALLBACK_VALUE }

/** Plantilla que se va a mostrar; [category] difiere de la decidida si esta no se pudo completar con los valores dados. */
data class SelectedTemplate(val category: FeedbackCategory, val templateId: String?, val rawText: String)

private fun isComplete(template: String, variables: Map<String, String>): Boolean =
    PLACEHOLDER.findAll(template).all { !variables[it.groupValues[1]].isNullOrBlank() }

/**
 * Elige la primera plantilla con valores para todos sus marcadores: la del artefacto para [category], la de
 * [DEFAULT_TEMPLATES] para [category] y, si ninguna se puede completar, las de GENERAL_ENCOURAGEMENT. El modelo de
 * decisión puede pedir una categoría que el artefacto no trae, y su plantilla por defecto puede exigir valores que el
 * artefacto tampoco trae; sin esta cadena el estudiante leería «Recuerda que el paso anterior».
 */
fun selectTemplate(
    category: FeedbackCategory,
    templates: List<StaticFeedbackTemplate>,
    variables: Map<String, String>,
): SelectedTemplate {
    val last = FeedbackCategory.GENERAL_ENCOURAGEMENT
    fun candidates(c: FeedbackCategory) =
        templates.filter { it.category == c }.map { SelectedTemplate(c, it.templateId, it.rawText) } +
            SelectedTemplate(c, null, DEFAULT_TEMPLATES.getValue(c))
    return listOf(category, last).distinct().flatMap(::candidates).firstOrNull { isComplete(it.rawText, variables) }
        ?: SelectedTemplate(last, null, DEFAULT_TEMPLATES.getValue(last))
}

/**
 * Valores de feedback_source (05_feedback_decision_model.md §4). BACK_SERVER y CLOUD_FALLBACK son la reformulación
 * que llega del servidor cuando la local no está disponible o no se acepta ([ServerEscalation]).
 */
enum class FeedbackSource {
    STATIC_TEMPLATE_DETERMINISTIC, ON_DEVICE_SLM, STATIC_TEMPLATE_OFFLINE, STATIC_TEMPLATE_FALLBACK, BACK_SERVER, CLOUD_FALLBACK
}

/** Política de decisión configurable desde Diagnóstico (experimentos). AUTO = modelo de decisión. */
enum class DecisionOverride { AUTO, ALWAYS_TEMPLATE, ALWAYS_INTELLIGENT }

data class FeedbackOutcome(
    val text: String,
    val source: FeedbackSource,
    val decision: FeedbackDecision,
    val templateId: String?,
    val interpolatedTemplate: String,
    val latencyMs: Long,
    val guardrail: GuardrailResult?,
    val rawModelOutput: String?,
    val metrics: InferenceMetrics?,
    val timedOut: Boolean,
    /** Veredicto del modelo (correcto | incorrecto | parcialmente_correcto); null si no hubo inferencia. */
    val verdict: String? = null,
    /** Cómo se restringió la salida (gbnf, regex, json_schema o ninguna); null si no hubo inferencia. */
    val constraintMode: String? = null,
    /** Tono pedido al modelo (T2); null si no se pidió reformulación. */
    val tone: TargetTone? = null,
    /** Milisegundos hasta que la plantilla estuvo lista para mostrarse (ADR-017: ≤ 200 ms). */
    val templateMs: Long? = null,
)

/**
 * Lo que verifica el modelo, en el mismo formato de turno que el banco de prompts ([PromptBank.turno]): ejercicio,
 * respuesta correcta y desarrollo del estudiante (un elemento por paso y, al final, su respuesta).
 */
data class VerificationInput(
    val ejercicio: String,
    val respuestaCorrecta: String,
    val desarrollo: List<String>,
    val respuestaFinal: String? = null,
) {
    val turno: String get() = PromptBank.turno(ejercicio, respuestaCorrecta, desarrollo, respuestaFinal = respuestaFinal)
    val estructura: Estructura
        get() = Estructura(preguntas = false, n = desarrollo.size + if (respuestaFinal != null) 1 else 0)

    companion object {
        /** Ejercicio de opción múltiple: la opción elegida es la respuesta del estudiante (un elemento, pasos:1). */
        fun fromChoice(payload: ArtifactPayload, selected: AssessmentOption): VerificationInput? {
            val rubric = payload.rubric ?: return null
            val correct = rubric.options.firstOrNull { it.isCorrect } ?: return null
            return VerificationInput("${payload.textContent} ${rubric.questionPrompt}", correct.text, emptyList(), selected.text)
        }
    }
}

/** Decisión y plantilla interpolada, listas para mostrarse antes de llamar al modelo (ADR-017). */
data class PreparedFeedback(
    val decision: FeedbackDecision,
    val templateId: String?,
    val rawTemplate: String,
    val interpolated: String,
    val startMs: Long,
    val templateMs: Long,
)

/**
 * Servicio de retroalimentación del EDGE (RF-09, RF-20, RF-26, RF-27; ADR-017):
 *   modelo de decisión -> plantilla interpolada, que se muestra de inmediato  |  en modo inteligente, además,
 *   reformulación con el modelo local (TemplateReformulationRequest) + guardrails; si termina a tiempo y los supera,
 *   reemplaza a la plantilla; si no, la plantilla se queda (R-GD04).
 * Desde la v6 hasta el 2026-11-07 este flujo verificaba la opción elegida con el system prompt del banco; esa tarea
 * sigue en el banco de T1/T1-H (VerificationInput, VerificationGuardrails) y ya no pasa por aquí (D-12).
 * Este servicio solo cubre el nivel EDGE: sin internet la cadena es EDGE -> plantilla estática. Con internet,
 * AppViewModel escala al servidor (BACK -> NUBE, ADR-005) la reformulación que aquí queda en STATIC_TEMPLATE_OFFLINE o
 * STATIC_TEMPLATE_FALLBACK (regla 7 de la enmienda de ADR-017; [ServerEscalation]). El benchmark de T2 no escala.
 */
class FeedbackService(private val engine: LocalSlmEngine) {

    var decisionModel = FeedbackDecisionModel()
    var override = DecisionOverride.AUTO
    /** Presupuesto de la reformulación completa (R-GD04); null lo desactiva para medir la latencia real. */
    var timeoutMs: Long? = TemplateReformulationRequest.TIMEOUT_MS

    /** Paso 1, sin modelo: decide la categoría y el modo e interpola la plantilla. */
    fun prepare(ctx: FeedbackContext, templates: List<StaticFeedbackTemplate>, variables: Map<String, String>): PreparedFeedback {
        val start = SystemClock.elapsedRealtime()
        val modelDecision = decisionModel.decide(ctx)
        val decided = when (override) {
            DecisionOverride.AUTO -> modelDecision
            DecisionOverride.ALWAYS_TEMPLATE -> modelDecision.copy(mode = FeedbackMode.DETERMINISTIC_TEMPLATE, rationale = modelDecision.rationale + "forzado: plantilla")
            DecisionOverride.ALWAYS_INTELLIGENT -> modelDecision.copy(mode = FeedbackMode.INTELLIGENT, rationale = modelDecision.rationale + "forzado: inteligente")
        }
        val selected = selectTemplate(decided.category, templates, variables)
        // La categoría registrada y el tono pedido corresponden a la plantilla que realmente se muestra.
        val decision = if (selected.category == decided.category) decided else
            decided.copy(category = selected.category, rationale = decided.rationale + "sin valores para ${decided.category}: se usa ${selected.category}")
        val interpolated = renderTemplate(selected.rawText, variables)
        return PreparedFeedback(decision, selected.templateId, selected.rawText, interpolated, start, SystemClock.elapsedRealtime() - start)
    }

    /** true si [prepared] está en modo inteligente: la plantilla se puede reformular, en el teléfono o en el servidor. */
    fun isIntelligent(prepared: PreparedFeedback): Boolean = prepared.decision.mode == FeedbackMode.INTELLIGENT

    /** true si [prepared] va a intentar la reformulación con el modelo local. */
    fun willReformulate(prepared: PreparedFeedback): Boolean =
        prepared.decision.mode == FeedbackMode.INTELLIGENT && engine.isReady

    /**
     * Paso 2: reformulación en modo inteligente. [correctAnswerText] es el texto de la opción correcta cuando el
     * intento es incorrecto (R-GD05). [seed] = null usa una semilla nueva en cada intento; el benchmark pasa una por
     * repetición.
     */
    suspend fun refine(
        prepared: PreparedFeedback,
        ctx: FeedbackContext,
        variables: Map<String, String>,
        correctAnswerText: String?,
        seed: Int? = null,
        onPartial: (String) -> Unit = {},
    ): FeedbackOutcome {
        val decision = prepared.decision
        val interpolated = prepared.interpolated

        fun static(source: FeedbackSource, guardrail: GuardrailResult? = null, rawOut: String? = null,
                   metrics: InferenceMetrics? = null, timedOut: Boolean = false, constraintMode: String? = null,
                   tone: TargetTone? = null) =
            FeedbackOutcome(interpolated, source, decision, prepared.templateId, interpolated,
                SystemClock.elapsedRealtime() - prepared.startMs, guardrail, rawOut, metrics, timedOut, null,
                constraintMode, tone, prepared.templateMs)

        if (decision.mode == FeedbackMode.DETERMINISTIC_TEMPLATE) return static(FeedbackSource.STATIC_TEMPLATE_DETERMINISTIC)
        if (!engine.isReady) return static(FeedbackSource.STATIC_TEMPLATE_OFFLINE)

        val tone = TargetTone.of(decision.category, ctx.attemptNumber)
        val request = TemplateReformulationRequest(
            templateId = prepared.templateId, rawTemplateText = prepared.rawTemplate, variables = variables,
            attemptNumber = ctx.attemptNumber, targetTone = tone, isCorrect = ctx.isCorrect,
        )
        val budget = timeoutMs
        val gen = engine.reformulate(request.turn, budget, request.maxTokens, request.temperature, seed = seed, onPartial = onPartial)
        if (gen.error != null || gen.timedOut || gen.text.isBlank()) {
            return static(FeedbackSource.STATIC_TEMPLATE_FALLBACK, rawOut = gen.text, metrics = gen.metrics,
                timedOut = gen.timedOut, constraintMode = gen.constraintMode, tone = tone,
                guardrail = GuardrailResult(false, gen.error ?: if (gen.timedOut) "Superó $budget ms (R-GD04)" else "Salida vacía", "R-GD04"))
        }
        val forbidden = if (ctx.isCorrect) null else correctAnswerText
        val check = ReformulationGuardrails.validate(gen.text, variables, interpolated, forbidden, incorrectAttempt = !ctx.isCorrect)
        return if (check.passed) {
            FeedbackOutcome(ReformulationGuardrails.clean(gen.text), FeedbackSource.ON_DEVICE_SLM, decision, prepared.templateId,
                interpolated, SystemClock.elapsedRealtime() - prepared.startMs, check, gen.text, gen.metrics, false, null,
                gen.constraintMode, tone, prepared.templateMs)
        } else {
            static(FeedbackSource.STATIC_TEMPLATE_FALLBACK, check, gen.text, gen.metrics, false, gen.constraintMode, tone)
        }
    }

    /** Ambos pasos seguidos; [onTemplate] recibe la plantilla antes de llamar al modelo (benchmark de T2). */
    suspend fun provide(
        ctx: FeedbackContext,
        templates: List<StaticFeedbackTemplate>,
        variables: Map<String, String>,
        correctAnswerText: String?,
        seed: Int? = null,
        onTemplate: (PreparedFeedback) -> Unit = {},
        onPartial: (String) -> Unit = {},
    ): FeedbackOutcome {
        val prepared = prepare(ctx, templates, variables)
        onTemplate(prepared)
        return refine(prepared, ctx, variables, correctAnswerText, seed, onPartial)
    }
}

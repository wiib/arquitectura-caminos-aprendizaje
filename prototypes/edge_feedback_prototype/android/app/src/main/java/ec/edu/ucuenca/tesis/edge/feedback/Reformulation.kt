package ec.edu.ucuenca.tesis.edge.feedback

import ec.edu.ucuenca.tesis.edge.data.FeedbackCategory
import ec.edu.ucuenca.tesis.edge.data.PromptBank

/** Tono pedido (TemplateReformulationRequest.student_context.target_tone) y cómo se describe en el turno. */
enum class TargetTone(val description: String) {
    ENCOURAGING("cálido y motivador, que reconozca el esfuerzo"),
    SOCRATIC_CHALLENGE("socrático, que guíe con una pregunta sin dar la respuesta"),
    DIRECT_GUIDANCE("claro y directo, con un paso concreto a seguir"),
    ;

    /** Ante una respuesta incorrecta, el ánimo se dirige a corregir: reconocer el esfuerzo llevaba a felicitar el resultado. */
    fun descriptionFor(isCorrect: Boolean): String =
        if (this == ENCOURAGING && !isCorrect) "cálido, que anime a revisar el error e intentarlo de nuevo" else description

    companion object {
        /** Desde el tercer intento, guía directa; en la pista socrática, pregunta; en el resto, ánimo (como la v5). */
        fun of(category: FeedbackCategory, attempt: Int): TargetTone = when {
            attempt >= 3 -> DIRECT_GUIDANCE
            category == FeedbackCategory.SOCRATIC_HINT -> SOCRATIC_CHALLENGE
            else -> ENCOURAGING
        }
    }
}

/**
 * Entrada de la reformulación (TemplateReformulationRequest, 02_ondevice_slm_contracts.md §2.1). [bloomLevel] es
 * obligatorio en el contrato, pero los ejercicios del prototipo no lo traen: se registra APPLY y no entra en el turno
 * (la instrucción es corta a propósito para modelos de 0,6–2B).
 */
data class TemplateReformulationRequest(
    val templateId: String?,
    val rawTemplateText: String,
    val variables: Map<String, String>,
    val attemptNumber: Int,
    val targetTone: TargetTone,
    val bloomLevel: String = "APPLY",
    val isCorrect: Boolean = true,
    val maxTokens: Int = MAX_TOKENS,
    val temperature: Double = TEMPERATURE,
    val timeoutMs: Long = TIMEOUT_MS,
) {
    init {
        require(attemptNumber >= 1) { "attempt_number debe ser ≥ 1" }
        require(maxTokens in 1..MAX_TOKENS_LIMIT) { "max_tokens fuera de rango: $maxTokens" }
        require(temperature in 0.0..TEMPERATURE_LIMIT) { "temperature fuera de rango: $temperature" }
    }

    /** Plantilla con las variables sustituidas: lo que se muestra de inmediato y el respaldo (R-GD04). */
    val interpolated: String get() = renderTemplate(rawTemplateText, variables)

    /** Turno que recibe el modelo con [PromptBank.INSTRUCCION_REFORMULACION]. */
    val turn: String
        get() = PromptBank.turnoReformulacion(interpolated, targetTone.descriptionFor(isCorrect), attemptNumber, variables["rule"])

    companion object {
        /** Valores por defecto y topes del contrato; 8 000 ms desde ADR-017 (antes 2 500). */
        const val MAX_TOKENS = 50
        const val MAX_TOKENS_LIMIT = 75
        const val TEMPERATURE = 0.2
        const val TEMPERATURE_LIMIT = 0.4
        const val TIMEOUT_MS = 8_000L
    }
}

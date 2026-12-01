package ec.edu.ucuenca.tesis.edge.feedback

import ec.edu.ucuenca.tesis.edge.metrics.VerdictParser
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar

data class GuardrailResult(val passed: Boolean, val reason: String, val rule: String?)

/**
 * Guardrails deterministas locales sobre la verificación del modelo (RF-10). Desde la v6 la app usa el mismo system
 * prompt que el banco, que PIDE el cálculo correcto del paso con error; por eso ya no aplican los de la reformulación
 * acotada (ADR-003): invarianza de la regla (R-GD02), sin cifras nuevas (R-GD02b) y sin revelar la respuesta (R-GD05).
 * Se valida en cambio que la salida sea utilizable y no contradiga la rúbrica del docente:
 *  - R-GD06 Formato: la salida es exactamente el JSON del formato (la gramática lo garantiza salvo si el motor
 *    no aceptó ninguna restricción).
 *  - R-GD07 Coherencia con la rúbrica: el veredicto coincide con la corrección conocida de la opción elegida.
 *  - R-GD01 Comentario: al menos [MIN_COMMENT_WORDS] palabras, y ningún campo cortado por el tope de la gramática
 *    (v7): un texto cortado a la mitad no se muestra al estudiante.
 *  - R-GD03 Tono: sin insultos, sin frases de asistente ni markdown.
 * R-GD04 (presupuesto de tiempo) lo aplica FeedbackService.
 */
object VerificationGuardrails {
    const val MIN_COMMENT_WORDS = 4

    private val forbidden = listOf(
        Regex("como modelo de lenguaje", RegexOption.IGNORE_CASE),
        Regex("as an ai", RegexOption.IGNORE_CASE),
        Regex("\\b(tonto|tonta|inútil|inutil|torpe|burro|burra|fracaso)\\b", RegexOption.IGNORE_CASE),
        Regex("estás mal|estas mal|qué mal|que mal", RegexOption.IGNORE_CASE),
        Regex("```"),
    )
    private val whitespace = Regex("\\s+")

    fun validate(r: VerdictParser.Result, studentCorrect: Boolean): GuardrailResult {
        if (!r.strictJsonValid) return GuardrailResult(false, "La salida no es el JSON del formato", "R-GD06")
        if ((r.verdict == OutputGrammar.CORRECTO) != studentCorrect) {
            val expected = if (studentCorrect) "correcta" else "incorrecta"
            return GuardrailResult(false, "El veredicto \"${r.verdict}\" contradice la rúbrica (la opción es $expected)", "R-GD07")
        }
        if (r.truncated) return GuardrailResult(false, "La salida llegó al tope de la gramática (texto cortado)", "R-GD01")
        val words = r.comentario.split(whitespace).count { it.isNotBlank() }
        if (words < MIN_COMMENT_WORDS) return GuardrailResult(false, "Comentario demasiado corto ($words < $MIN_COMMENT_WORDS palabras)", "R-GD01")
        val text = (listOf(r.comentario) + r.pasos.map { it.calc }).joinToString(" ")
        forbidden.forEach { if (it.containsMatchIn(text)) return GuardrailResult(false, "Patrón prohibido: ${it.pattern}", "R-GD03") }
        return GuardrailResult(true, "Guardrails aprobados", null)
    }

    /**
     * Texto para el estudiante: el comentario y, si hay error, el cálculo correcto de los pasos con error (el "calc"
     * del modelo en esos pasos) cuando el comentario no lo incluye ya.
     */
    fun displayText(r: VerdictParser.Result): String {
        val comentario = r.comentario.trim().replace(whitespace, " ")
        val missing = r.pasos.filter { !it.ok }.map { it.calc.trim().trimEnd('.').trim() }
            .filter { it.isNotEmpty() && !normalize(comentario).contains(normalize(it)) }
        if (missing.isEmpty()) return comentario
        val sep = if (comentario.isEmpty() || comentario.last() in ".!?") "" else "."
        return "$comentario$sep Cálculo correcto: ${missing.joinToString("; ")}.".trim()
    }

    private fun normalize(s: String) = s.lowercase().replace(whitespace, "")
}

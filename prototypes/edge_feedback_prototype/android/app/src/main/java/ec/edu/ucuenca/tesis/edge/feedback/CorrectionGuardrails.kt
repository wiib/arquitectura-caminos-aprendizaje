package ec.edu.ucuenca.tesis.edge.feedback

/**
 * Guardrails de la corrección que devuelve el modelo del servidor (ADR-020; RS-D8 de PLAN-retroalimentacion-servidor.md).
 * Mismo conjunto que `correction_guardrails.py` del servidor; un cambio aquí se repite allá. El teléfono vuelve a
 * validar el texto antes de mostrarlo:
 *  - R-GD01 Longitud: entre [MIN_WORDS] y [MAX_WORDS] palabras (el prompt pide 25 a 60 desde la v3; antes 15–60).
 *  - R-GD03 Tono y formato: sin descalificaciones, frases de asistente, Markdown, LaTeX, llaves ni marcadores; se
 *    permiten cifras y `<`, `>`, `=`. En un intento incorrecto, la primera oración no felicita.
 *  - R-GD04 Cierre: termina en punto o signo.
 *  - R-GD05 Sin revelar la respuesta en los intentos 1 y 2 de una respuesta incorrecta (como término aislado), salvo
 *    que ya la traigan el mensaje del docente o el desarrollo del estudiante (citar su paso no revela nada; v2).
 * No se aplican R-GD02 ni R-GD02b: la corrección necesita sus propias palabras y cifras.
 */
object CorrectionGuardrails {
    const val MIN_WORDS = 15
    const val MAX_WORDS = 75
    /** Desde este intento el modelo puede dar la respuesta correcta (RS-D5). */
    const val REVEAL_FROM_ATTEMPT = 3

    private val forbidden = listOf(
        Regex("como modelo de lenguaje", RegexOption.IGNORE_CASE),
        Regex("como (una )?ia\\b", RegexOption.IGNORE_CASE),
        Regex("as an ai", RegexOption.IGNORE_CASE),
        Regex("\\b(tonto|tonta|inútil|inutil|torpe|burro|burra|fracaso)\\b", RegexOption.IGNORE_CASE),
        Regex("estás mal|estas mal|qué mal|que mal", RegexOption.IGNORE_CASE),
        Regex("^\\s*(comentario|mensaje|respuesta)\\s*:", RegexOption.IGNORE_CASE),
        Regex("```"),
        Regex("[\\{\\}\\[\\]*#$\\\\]"),
    )
    private val praise = Regex(
        "\\b(buen trabajo|gran trabajo|excelente|felicidades|felicitaciones|muy bien|qu[eé] bien|bien hecho|correcto|perfecto|genial)\\b",
        RegexOption.IGNORE_CASE,
    )
    /** Fin de oración: punto o signo seguido de espacio o del final (no corta decimales como 0.875). */
    private val sentenceEnd = Regex("[.!?](?:\\s|$)")

    fun mayRevealAnswer(isCorrect: Boolean, attempt: Int): Boolean = isCorrect || attempt >= REVEAL_FROM_ATTEMPT

    fun clean(raw: String): String = ReformulationGuardrails.clean(raw)

    fun firstSentence(text: String): String = sentenceEnd.find(text)?.let { text.substring(0, it.range.first) } ?: text

    /** La respuesta aparece como término aislado (no como parte de otro número o palabra). */
    fun containsAnswer(text: String, answer: String): Boolean {
        val a = answer.trim().replace(Regex("\\s+"), " ")
        if (a.isEmpty()) return false
        val pattern = Regex("(?<![\\p{L}\\p{N}_.,])" + Regex.escape(a) + "(?![\\p{L}\\p{N}_]|[.,]\\d)", RegexOption.IGNORE_CASE)
        return pattern.containsMatchIn(text.replace(Regex("\\s+"), " "))
    }

    fun validate(
        generated: String,
        isCorrect: Boolean,
        mayRevealAnswer: Boolean,
        correctAnswer: String,
        teacherMessage: String,
        studentWork: String? = null,
    ): GuardrailResult {
        val text = clean(generated)
        val words = text.split(' ').filter { it.isNotBlank() }
        if (words.size < MIN_WORDS) return GuardrailResult(false, "Demasiado corta (${words.size} < $MIN_WORDS palabras)", "R-GD01")
        if (words.size > MAX_WORDS) return GuardrailResult(false, "Demasiado larga (${words.size} > $MAX_WORDS palabras)", "R-GD01")
        forbidden.forEach { if (it.containsMatchIn(text)) return GuardrailResult(false, "Patrón prohibido: ${it.pattern}", "R-GD03") }
        if (!isCorrect && praise.containsMatchIn(firstSentence(text))) {
            return GuardrailResult(false, "Felicita una respuesta incorrecta", "R-GD03")
        }
        if (!Regex("[.!?]$").containsMatchIn(text)) return GuardrailResult(false, "No termina en punto o signo", "R-GD04")
        val alreadySeen = containsAnswer(teacherMessage, correctAnswer) || containsAnswer(studentWork.orEmpty(), correctAnswer)
        if (!mayRevealAnswer && containsAnswer(text, correctAnswer) && !alreadySeen) {
            return GuardrailResult(false, "Reveló la respuesta correcta", "R-GD05")
        }
        return GuardrailResult(true, "Guardrails aprobados", null)
    }
}

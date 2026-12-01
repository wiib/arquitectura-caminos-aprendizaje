package ec.edu.ucuenca.tesis.edge.feedback

/**
 * Guardrails deterministas de la reformulación (RF-10; 02_ondevice_slm_contracts.md §3 y ADR-008). Puerto de los
 * DeterministicGuardrails de la v5 (retirados en la v6, cuando la app pasó a verificar), con los límites del contrato:
 *  - R-GD01 Longitud: entre [MIN_WORDS] y [MAX_WORDS] palabras (15–40 desde el 2026-11-07: la instrucción pide 15–35
 *    y max_tokens = 50 corta cerca de 35–38; antes 15–60).
 *  - R-GD03 Tono y formato: sin descalificaciones, frases de asistente, Markdown, LaTeX ni marcadores sin resolver; en un
 *    intento incorrecto, sin felicitar en la primera oración (2026-11-08).
 *  - R-GD04 (cierre): termina en punto, signo de exclamación o de interrogación; un texto cortado no se muestra.
 *  - R-GD02 Invarianza de la regla: conserva al menos uno de los términos clave de {rule}.
 *  - R-GD02b Sin cifras nuevas: todo número de la salida está en la plantilla interpolada.
 *  - R-GD05 Sin revelar la respuesta: si el intento es incorrecto, no contiene el texto de la opción correcta (salvo
 *    que la plantilla ya lo traiga).
 * El presupuesto de tiempo (R-GD04) lo aplica FeedbackService.
 */
object ReformulationGuardrails {
    const val MIN_WORDS = 15
    const val MAX_WORDS = 40

    private val forbidden = listOf(
        Regex("como modelo de lenguaje", RegexOption.IGNORE_CASE),
        Regex("como (una )?ia\\b", RegexOption.IGNORE_CASE),
        Regex("as an ai", RegexOption.IGNORE_CASE),
        Regex("\\b(tonto|tonta|inútil|inutil|torpe|burro|burra|fracaso)\\b", RegexOption.IGNORE_CASE),
        Regex("estás mal|estas mal|qué mal|que mal", RegexOption.IGNORE_CASE),
        Regex("^\\s*(comentario|mensaje|respuesta)\\s*:", RegexOption.IGNORE_CASE),
        Regex("```"),
        Regex("[\\{\\}<>\\[\\]*#$\\\\]"),  // llaves escapadas: ICU las exige (F20)
    )
    private val praise = Regex(
        "\\b(buen trabajo|gran trabajo|excelente|felicidades|felicitaciones|muy bien|qu[eé] bien|bien hecho|correcto|perfecto|genial)\\b",
        RegexOption.IGNORE_CASE,
    )
    private val wordStem = Regex("[a-záéíóúñü]{5,}")
    private val number = Regex("\\d+(?:[.,/]\\d+)?")

    /** Texto que se muestra: sin comillas envolventes ni espacios repetidos. */
    fun clean(raw: String): String = raw.trim()
        .removePrefix("\"").removeSuffix("\"")
        .removePrefix("«").removeSuffix("»")
        .replace(Regex("\\s+"), " ")
        .trim()

    /** Términos clave de la regla: las tres primeras palabras de cinco letras o más. */
    fun ruleStems(rule: String): List<String> = wordStem.findAll(rule.lowercase()).map { it.value }.take(3).toList()

    fun validate(
        generated: String,
        variables: Map<String, String>,
        interpolatedTemplate: String,
        forbiddenAnswer: String? = null,
        incorrectAttempt: Boolean = false,
    ): GuardrailResult {
        val text = clean(generated)
        val words = text.split(' ').filter { it.isNotBlank() }
        if (words.size < MIN_WORDS) return GuardrailResult(false, "Demasiado corta (${words.size} < $MIN_WORDS palabras)", "R-GD01")
        if (words.size > MAX_WORDS) return GuardrailResult(false, "Demasiado larga (${words.size} > $MAX_WORDS palabras)", "R-GD01")

        forbidden.forEach { if (it.containsMatchIn(text)) return GuardrailResult(false, "Patrón prohibido: ${it.pattern}", "R-GD03") }

        if (incorrectAttempt && praise.containsMatchIn(text.substringBefore('.').substringBefore('!').substringBefore('?'))) {
            return GuardrailResult(false, "Felicita una respuesta incorrecta", "R-GD03")
        }

        if (!Regex("[.!?]$").containsMatchIn(text)) return GuardrailResult(false, "No termina en punto o signo", "R-GD04")

        val stems = ruleStems(variables["rule"].orEmpty())
        val lower = text.lowercase()
        if (stems.isNotEmpty() && stems.none { lower.contains(it) }) {
            return GuardrailResult(false, "Omitió los términos de la regla: ${stems.joinToString()}", "R-GD02")
        }

        val allowed = number.findAll(interpolatedTemplate).map { it.value }.toSet()
        number.findAll(text).map { it.value }.firstOrNull { it !in allowed }?.let {
            return GuardrailResult(false, "Introdujo una cifra nueva: $it", "R-GD02b")
        }

        if (!forbiddenAnswer.isNullOrBlank() &&
            !interpolatedTemplate.contains(forbiddenAnswer, ignoreCase = true) &&
            text.contains(forbiddenAnswer, ignoreCase = true)
        ) {
            return GuardrailResult(false, "Reveló la respuesta correcta", "R-GD05")
        }
        return GuardrailResult(true, "Guardrails aprobados", null)
    }
}

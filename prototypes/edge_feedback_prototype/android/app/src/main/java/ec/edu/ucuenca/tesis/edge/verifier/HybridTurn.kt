package ec.edu.ucuenca.tesis.edge.verifier

import ec.edu.ucuenca.tesis.edge.data.PromptBank
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

/**
 * Condición T1-H (ADR-013): qué hace cada turno según el verificador y cómo queda en el CSV.
 *  - El verificador da el turno por correcto → no se llama al SLM ([Mode.SIN_SLM]).
 *  - Encuentra un error → el SLM solo redacta el comentario ([Mode.COMENTARIO]).
 *  - No puede decidir → el turno se evalúa como en T1, con la instrucción del banco ([Mode.RESPALDO_T1]).
 * La respuesta se guarda con el formato del banco ({"pasos":[{"calc","ok"}],"comentario","veredicto"}) para que
 * tools/evaluar_veredictos.py y evaluar_comentarios.py la lean igual que una de T1; en "calc" va el motivo.
 */
object HybridTurn {
    enum class Mode(val label: String) {
        T1("T1"),
        SIN_SLM("T1-H_sin_slm"),
        COMENTARIO("T1-H_comentario"),
        RESPALDO_T1("T1-H_respaldo_T1"),
    }

    /** version_prompt de las filas de T1-H: banco e instrucción de T1 (respaldo) más la del comentario. */
    val VERSION_PROMPT = "${PromptBank.VERSION_PROMPT}+${PromptBank.VERSION_COMENTARIO}"

    /** Texto del turno correcto: en la app sería la plantilla del docente (tpl_ok); en el banco no hay variables. */
    const val COMENTARIO_CORRECTO = "Tu desarrollo es correcto."

    fun mode(v: Verification): Mode = when (v.verdict) {
        null -> Mode.RESPALDO_T1
        "correcto" -> Mode.SIN_SLM
        else -> Mode.COMENTARIO
    }

    /**
     * Turno del comentario v1 y v2 (para comparar con la v3, [correctionTurn]): ejercicio, respuesta correcta, la línea
     * con el primer error y el motivo. [withDetail] = false
     * da el motivo corto de t1h_comentario_v1 (solo para comparar versiones).
     */
    fun commentTurn(turn: String, preguntas: Boolean, v: Verification, withDetail: Boolean = true): String {
        val correcta = body(turn).substringAfter("\nRespuesta correcta: ").substringBefore("\nDesarrollo del estudiante:\n")
        return PromptBank.turnoComentario(ejercicio(turn), correcta, v.firstError.orEmpty(), preguntas, errorLine(turn, v),
            StepVerifier.errorReason(v, withDetail).orEmpty())
    }

    /**
     * Turno de corrección (desde t1h_comentario_v4; [version] por defecto, la vigente): la línea anterior al primer error
     * (en las preguntas no, porque la anterior es otra pregunta), la línea con el error y el ancla del verificador, con
     * la redacción y el rótulo de [version]. Sin el enunciado, la respuesta correcta completa ni el motivo.
     */
    fun correctionTurn(
        turn: String, preguntas: Boolean, v: Verification,
        version: PromptBank.VersionComentario = PromptBank.COMENTARIO,
    ): String =
        PromptBank.turnoCorreccion(
            anterior = if (preguntas) null else StepVerifier.previousLine(turn, v)?.replace(LABEL, ""),
            obtuvo = errorLine(turn, v), ancla = StepVerifier.anchor(v)?.let(version.ancla), rotulo = version.rotulo,
        )

    /**
     * Desde la v8 (PLAN-prompt-correccion.md, F5; [PromptBank.VersionComentario.guardrail]): guardrails de la reformulación de T2 (R-GD03 y R-GD04 de
     * feature/t2-reformulacion, ReformulationGuardrails) adaptados a una corrección, que sí lleva matemática. Devuelve
     * la regla que incumple el comentario, o null:
     *  - R-GD03: frases de asistente, descalificaciones, prefijos «Comentario:»/«Mensaje:»/«Respuesta:», LaTeX o llaves y
     *    corchetes, o que niegue el error en la primera oración («Correcto:», «La igualdad es correcta»). A diferencia de
     *    T2, admite «<» y «>» (desigualdades) y «el resultado correcto es…».
     *  - R-GD04: salida cortada por el tope de tokens ([truncated]); no exige punto final, porque una corrección como
     *    «x < -3» no lo trae.
     * Con la v8, un comentario rechazado se reemplaza por el texto del verificador ([checkedComment]).
     */
    fun guardrail(comment: String, truncated: Boolean): String? {
        val text = comment.trim()
        if (GUARDRAIL_FORBIDDEN.any { it.containsMatchIn(text) }) return "R-GD03"
        val first = text.split(Regex("""(?<=[.!?])\s+""")).first()
        if (DENIAL.any { it.containsMatchIn(first) }) return "R-GD03"
        if (truncated) return "R-GD04"
        return null
    }

    private val GUARDRAIL_FORBIDDEN = listOf(
        Regex("como modelo de lenguaje", RegexOption.IGNORE_CASE),
        Regex("como (una )?ia\\b", RegexOption.IGNORE_CASE),
        Regex("\\b(tonto|tonta|inútil|inutil|torpe|burro|burra|fracaso)\\b", RegexOption.IGNORE_CASE),
        Regex("^\\s*(comentario|mensaje|respuesta)\\s*:", RegexOption.IGNORE_CASE),
        Regex("[\\{\\}\\[\\]$\\\\]"),
    )

    /** Negar el error: el comentario dice que lo que obtuvo el estudiante está bien. */
    private val DENIAL = listOf(
        // «Correcto:» o «¡Muy bien!» al inicio, pero no «Correcto es -x³» (lo correcto es…).
        Regex("^\\s*¡?(correcto|correcta|muy bien|bien hecho|excelente|perfecto|genial)\\s*[:.!,]", RegexOption.IGNORE_CASE),
        // «La igualdad es correcta», pero no «2x = 36 no es correcto».
        Regex("(?<!\\bno )\\b(est[áa]|es|son|estaba|era)\\s+(bien|correct[oa]s?)\\b", RegexOption.IGNORE_CASE),
        Regex("\\bno requiere correcci[óo]n\\b", RegexOption.IGNORE_CASE),
    )

    /** Resultado de comprobar la corrección del SLM con el verificador (columnas guardrails_ok y regla_guardrail). */
    enum class Check(val rule: String, val ok: Boolean?) {
        VERIFICADA("correccion_verificada", true),
        FALSA("correccion_falsa", false),
        NO_COMPROBABLE("correccion_no_comprobable", null),
        /** Desde la v8: niega el error o trae LaTeX ([guardrail], R-GD03). */
        RGD03("R-GD03", false),
        /** Desde la v8: salida cortada por el tope de tokens ([guardrail], R-GD04). */
        RGD04("R-GD04", false),
    }

    /**
     * Comprueba la corrección del SLM ([StepVerifier.checkCorrection]) y decide qué texto se muestra: la corrección si
     * pasa o no se puede comprobar; si es falsa o repite el error, un texto del verificador ([fallbackComment]).
     */
    fun checkedComment(turn: String, estructura: ec.edu.ucuenca.tesis.edge.slm.Estructura, forma: String, v: Verification,
                       comment: String, applyGuardrail: Boolean = false, truncated: Boolean = false): Pair<Check, String> {
        // Desde la v8 (como en T2): un comentario cortado o que niega el error no se muestra, aunque tenga una cuenta bien.
        if (applyGuardrail) when (guardrail(comment, truncated)) {
            "R-GD03" -> return Check.RGD03 to fallbackComment(turn, v)
            "R-GD04" -> return Check.RGD04 to fallbackComment(turn, v)
        }
        val check = when (StepVerifier.checkCorrection(turn, estructura, forma, v, comment)) {
            true -> Check.VERIFICADA
            false -> Check.FALSA
            null -> Check.NO_COMPROBABLE
        }
        return check to if (check == Check.FALSA) fallbackComment(turn, v) else comment
    }

    /** Texto sin SLM para una corrección falsa: la línea con el error y, si la hay, el ancla del verificador. */
    fun fallbackComment(turn: String, v: Verification): String =
        listOfNotNull("Revisa esta línea: ${errorLine(turn, v)}.".replace("..", "."), StepVerifier.anchor(v)?.let(PromptBank::anclaV6))
            .joinToString(" ")

    private fun body(turn: String) = if (turn.startsWith("Contexto: ")) turn.substringAfter("\n") else turn
    private fun ejercicio(turn: String) = body(turn).substringAfter("Ejercicio: ").substringBefore("\nRespuesta correcta: ")
    private fun errorLine(turn: String, v: Verification) = StepVerifier.errorLine(turn, v).orEmpty().replace(LABEL, "")

    /** Respuesta en el formato del banco: los pasos del verificador (hasta el primer error), el comentario y el veredicto. */
    fun response(v: Verification, comentario: String): String = JsonObject(mapOf(
        "pasos" to JsonArray(v.steps.map { s ->
            JsonObject(mapOf("calc" to JsonPrimitive(s.reason), "ok" to JsonPrimitive(s.status != StepStatus.ERROR)))
        }),
        "comentario" to JsonPrimitive(comentario),
        "veredicto" to JsonPrimitive(v.verdict.orEmpty()),
    )).toString()

    private val LABEL = Regex("""^(\d\)|[a-c]\)|Respuesta:)\s*""")
}

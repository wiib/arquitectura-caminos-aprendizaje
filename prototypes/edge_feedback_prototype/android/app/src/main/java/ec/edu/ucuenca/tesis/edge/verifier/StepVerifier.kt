package ec.edu.ucuenca.tesis.edge.verifier

import ec.edu.ucuenca.tesis.edge.slm.Estructura
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.sqrt

/** Estado de un paso o pregunta tras la verificación determinista. */
enum class StepStatus { CORRECTO, ERROR, NO_VERIFICABLE }

/**
 * [reason] es el motivo corto (va en "calc" de la respuesta). [detail] agrega, cuando se puede calcular, los valores que
 * el verificador ya obtuvo (cuánto vale cada lado, qué soluciones cambian, qué respuesta obtuvo el estudiante), para que
 * el SLM no tenga que hacer la cuenta al redactar el comentario (motivo v2, FINDINGS-latencia-calidad-slm.md).
 * [anchor] es la meta que recibe el SLM en la corrección (desde t1h_comentario_v4): cuánto da la cuenta, qué solución
 * se debe conservar, cuál es la respuesta correcta o qué forma se pide; null si no hay un valor que dar.
 */
data class VerifiedStep(
    val label: String,
    val status: StepStatus,
    val reason: String,
    val detail: String = "",
    val anchor: Anchor? = null,
)

/** Tipo de ancla: cuenta falsa, paso que cambia las soluciones, respuesta final distinta o forma exigida. */
enum class AnchorKind { CUENTA, SOLUCION, RESPUESTA, FORMA }

/**
 * Ancla de un error como dato; cada versión del prompt la redacta a su manera (PromptBank.ancla). [value] es el valor
 * que da la cuenta, la solución que se conserva, la respuesta correcta o el nombre de la forma; [subject] es la
 * expresión de la cuenta («7 × 1.6»), solo en [AnchorKind.CUENTA].
 */
data class Anchor(val kind: AnchorKind, val value: String, val subject: String = "")

/**
 * Resultado de verificar un desarrollo (ADR-013, condición T1-H).
 *
 * [verdict] es null cuando el verificador no puede decidir (pasos en prosa, notación desconocida): el turno pasa al
 * modo T1, en el que el SLM evalúa solo. [firstError] es el paso ("1", "2"…) o la pregunta ("a"…) del primer error
 * encontrado; si [unverifiedBeforeError], hubo pasos previos sin verificar y el error podría estar antes.
 */
data class Verification(
    val verdict: String?,
    val firstError: String?,
    val steps: List<VerifiedStep>,
    val unverifiedBeforeError: Boolean,
) {
    val decided get() = verdict != null
}

/** Ecuación o inecuación: izquierda op derecha, con op en = < > ≤ ≥. */
internal data class Relation(val left: Expr, val op: String, val right: Expr) {
    val variables get() = Expressions.variables(left) + Expressions.variables(right)
}

/** Respuesta final: un valor, una disyunción de relaciones (x = 2 o x = 3) o un texto que no es matemático. */
internal sealed interface Answer {
    data class Value(val expr: Expr) : Answer
    data class Rel(val relations: List<Relation>) : Answer
    data class Text(val text: String) : Answer
}

/** Conjunto solución en una variable. */
internal sealed interface SolutionSet {
    data class Points(val xs: List<Double>) : SolutionSet
    data class Ray(val limit: Double, val greater: Boolean, val strict: Boolean) : SolutionSet
    data object All : SolutionSet
    data object Empty : SolutionSet
}

object StepVerifier {
    const val FORMA_DECIMAL = "decimal"
    const val FORMA_NOTACION_CIENTIFICA = "notacion_cientifica"
    const val FORMA_DENOMINADOR_RACIONAL = "denominador_racional"
    const val FORMA_RADICAL_SIMPLIFICADO = "radical_simplificado"
    const val FORMA_PENDIENTE_INTERCEPTO = "pendiente_intercepto"

    /** Comienzo del motivo de un error de forma; le sigue el nombre de la forma ([FORM_NAMES]). */
    private const val FORM_ERROR = "la respuesta vale lo mismo que la correcta, pero el ejercicio la pide"

    /** Cómo se nombra cada forma en el motivo que recibe el SLM (sin los códigos del banco). */
    private val FORM_NAMES = mapOf(
        FORMA_DECIMAL to "como número decimal",
        FORMA_NOTACION_CIENTIFICA to "en notación científica, con la parte decimal entre 1 y 10",
        FORMA_DENOMINADOR_RACIONAL to "sin raíces en el denominador",
        FORMA_RADICAL_SIMPLIFICADO to "con los radicales simplificados",
        FORMA_PENDIENTE_INTERCEPTO to "en la forma y = mx + b",
    )

    /** Línea del desarrollo donde está el primer error ([Verification.firstError]), con su rótulo; null si no hay. */
    fun errorLine(turn: String, v: Verification): String? {
        val label = v.firstError ?: return null
        val lines = turn.substringAfter("Desarrollo del estudiante:\n").lines()
        val index = label.toIntOrNull()?.minus(1) ?: (label[0] - 'a')
        return lines.getOrNull(index)
    }

    /** Línea del desarrollo anterior a la del primer error (con su rótulo); null si el error está en la primera línea. */
    fun previousLine(turn: String, v: Verification): String? {
        val label = v.firstError ?: return null
        val index = label.toIntOrNull()?.minus(1) ?: (label[0] - 'a')
        return if (index > 0) turn.substringAfter("Desarrollo del estudiante:\n").lines().getOrNull(index - 1) else null
    }

    /** Ancla del primer error ([VerifiedStep.anchor]); null si no hay. */
    fun anchor(v: Verification): Anchor? = v.steps.lastOrNull { it.status == StepStatus.ERROR }?.anchor

    /**
     * ¿La [correction] que propone el SLM arregla la línea del primer error? Reemplaza esa línea del desarrollo por la
     * corrección y vuelve a verificar: true si ahora pasa, false si sigue con error o repite la línea original, null si
     * el verificador no la puede leer (prosa, notación desconocida). Si el texto completo no se puede leer, prueba con lo
     * que sigue al último «:» (p. ej. «Al dividir por -2 se invierte: x < -3») y con cada oración; decide la primera que
     * se pueda leer. Si el error era un cambio de soluciones, la corrección además debe conservar la solución del ancla:
     * sin esto, una corrección que repite la ecuación errónea pasaría cuando la anterior tiene dos variables (sistemas).
     */
    fun checkCorrection(turn: String, estructura: Estructura, formaRequerida: String, v: Verification, correction: String): Boolean? {
        val label = v.firstError ?: return null
        val body = if (turn.startsWith("Contexto: ")) turn.substringAfter("\n") else turn
        val head = body.substringBefore("Desarrollo del estudiante:\n") + "Desarrollo del estudiante:\n"
        val lines = body.substringAfter("Desarrollo del estudiante:\n").lines()
        val index = label.toIntOrNull()?.minus(1) ?: (label[0] - 'a')
        val original = lines.getOrNull(index) ?: return null
        val prefix = (if (estructura.preguntas) QUESTION_LABEL else LABEL).find(original)?.value.orEmpty()
        val originalBody = original.removePrefix(prefix)
        fun norm(t: String) = t.replace(SPACES, "").trimEnd('.')
        val anchor = anchor(v)
        val keep = anchor?.takeIf { it.kind == AnchorKind.SOLUCION }?.value
        // Ancla de una identidad falsa («(-x)³ - 4 = x³ - 4»): la corrección debe terminar en algo idéntico a «(-x)³ - 4».
        val subject = identitySubject(originalBody)

        // Cada lectura también sin el contraste final («…es 11.2, no 10.2»), con la «x» entre números como «×», con la
        // prosa aritmética como símbolos («multiplicando 7 por 1,6 se obtiene 11,2» → «7 × 1,6 = 11,2») y con la coma
        // decimal del español como punto («1,95» → «1.95»), porque el banco escribe con punto.
        fun readings(t: String) = listOf(t.trimEnd('.').trim())
            .flatMap { listOf(it, it.replace(NEGATED_TAIL, "").replace(TIMES_X, " × ")) }
            .flatMap { listOf(it, proseMath(it).replace(SQRT, "√(")) }
            .flatMap { listOf(it, decimalPoint(it)) }
            .distinct().filter { it.isNotEmpty() }

        // ¿Conserva la solución del ancla? Una solución de otra variable («y = 10» con el ancla «x = 15») o ninguna
        // (una cuenta sin incógnitas) no lo decide; una de la misma variable con otro valor («x = 5») lo rompe.
        fun keeps(c: String): Boolean? {
            if (keep == null) return true
            val s = lastSolution(c) ?: return null
            if (s.substringBefore(' ') != keep.substringBefore(' ')) return null
            return s == keep
        }

        // true: la lectura corrige el paso; false: repite el error, lo mantiene o no llega al ancla; null: no se lee.
        fun status(c: String): Boolean? {
            if (norm(c) == norm(originalBody)) return false
            // Un número suelto («12») con un ancla de cuenta: es el valor que da la cuenta o no.
            if (anchor?.kind == AnchorKind.CUENTA && BARE_NUMBER.matches(c)) return reachesCount(c, anchor)
            val replaced = lines.toMutableList().also { it[index] = prefix + c }
            return when (verify(head + replaced.joinToString("\n"), estructura, formaRequerida).steps.firstOrNull { it.label == label }?.status) {
                StepStatus.CORRECTO -> listOf(keeps(c), reachesSubject(c, subject), reachesCount(c, anchor))
                    .let { if (false in it) false else if (null in it) null else true }
                StepStatus.ERROR -> false
                // Con una identidad falsa en el paso, el ancla decide aunque la línea no se pueda verificar
                // («g(-x) = -x³ - 4»: g(-x) no es una expresión).
                else -> if (subject != null && '=' in c) reachesSubject(c, subject) else null
            }
        }

        fun group(texts: List<String>): Boolean? =
            texts.flatMap { readings(it) }.distinct().map { status(it) }.let { if (true in it) true else if (false in it) false else null }

        val whole = group(listOf(correction.trim(), correction.substringAfterLast(":").trim()))
        val sentences = correction.split(SENTENCE).map { it.trim() }.filter { it.trimEnd('.').isNotBlank() }
        val bySentence = sentences.map { s -> s to group(listOf(s, s.substringAfterLast(":").trim())) }
        if (whole == true || bySentence.any { it.second == true } || givesTheSolution(body, estructura, formaRequerida, keep, correction)) {
            // Pasa solo si ninguna otra oración que se pueda leer la contradice: repetir el error o dar otro resultado
            // («cos θ = 9/12 = 0.75. La respuesta correcta es 0.8»). Un valor intermedio correcto del paso original
            // («La razón es 8/5 = 1.6») no la contradice.
            val originalNumbers = numbersIn(originalBody)
            val wrongValue = originalNumbers.lastOrNull()
            fun intermediate(s: String): Boolean {
                val n = numbersIn(s).lastOrNull() ?: return false
                return originalNumbers.any { abs(it - n) < 1e-9 } && (wrongValue == null || abs(wrongValue - n) >= 1e-9)
            }
            if (sentences.size > 1 && bySentence.any { (s, st) -> st == false && !intermediate(s) }) return false
            // Con un resultado erróneo del estudiante (ancla de cuenta o de respuesta), tampoco pasa si una cuenta llega
            // otra vez a ese resultado («8 - 2 = 6; 6 × 3 = 18; 18 - 16 = 2») ni si cambia un valor del paso que estaba
            // bien («Adyacente = 9; cos θ = 0.8», cuando el adyacente era 12).
            if (wrongValue != null && (anchor?.kind == AnchorKind.CUENTA || anchor?.kind == AnchorKind.RESPUESTA)) {
                val reachesWrong = correction.split(SENTENCE).flatMap { it.split(';') }.any { cl ->
                    EQUALS_END.find(decimalPoint(cl.trim().trimEnd('.')))?.groupValues?.get(1)?.toDoubleOrNull()
                        ?.let { abs(it - wrongValue) < 1e-9 } == true
                }
                val before = labelValues(originalBody).filterValues { abs(it - wrongValue) >= 1e-9 }
                val changes = labelValues(correction).any { (k, v) -> before[k]?.let { abs(it - v) >= 1e-9 } == true }
                if (reachesWrong || changes) return false
            }
            return true
        }
        return if (whole == false || bySentence.any { it.second == false }) false else null
    }

    /**
     * Con un ancla de solución («x = 15») y una respuesta final del estudiante que no es la correcta: ¿la corrección da
     * la solución del ancla y, si da otros valores, son los de la respuesta correcta («x = 15; y = 10», «y = 10.
     * Sustituyendo x=15: …»)? Si la respuesta final ya era correcta (el planteo de Luis y Ana), repetirla no corrige
     * el paso y no se usa.
     */
    private fun givesTheSolution(body: String, estructura: Estructura, forma: String, keep: String?, correction: String): Boolean {
        val m = keep?.let { KEEP_ASSIGNMENT.matchEntire(it) } ?: return false
        if (finalAnswerBaseline(body, estructura, forma).verdict != "incorrecto") return false
        val (v, value) = m.destructured
        val given = ASSIGNMENT.findAll(decimalPoint(correction)).map { it.groupValues[1] to it.groupValues[2].toDouble() }.toList()
        if (given.none { it.first == v && abs(it.second - value.toDouble()) < 1e-9 }) return false
        val reference = numbersIn(body.substringAfter("\nRespuesta correcta: ").substringBefore("\n")) + value.toDouble()
        return given.all { (_, n) -> reference.any { abs(it - n) < 1e-9 } }
    }

    /** Valores con nombre de un texto («adyacente = √(15² - 9²) = 12» → adyacente: 12; «El adyacente es 9» → 9). */
    private fun labelValues(text: String): Map<String, Double> =
        decimalPoint(text).split(SENTENCE).flatMap { it.split(";", ", ") }.mapNotNull { seg ->
            val name = NAMED_VALUE.find(seg)?.groupValues?.get(1) ?: return@mapNotNull null
            val n = numbersIn(seg.substring(seg.indexOf(name) + name.length)).lastOrNull() ?: return@mapNotNull null
            java.text.Normalizer.normalize(name.lowercase(), java.text.Normalizer.Form.NFD).replace(ACCENTS, "") to n
        }.toMap()

    /**
     * Si el paso tiene una identidad falsa en una variable («(-x)³ - 4 = x³ - 4»), su lado izquierdo y la variable: lo
     * que vale el paso hasta el error. Sin esto, una corrección que encadena igualdades ciertas, pero que termina en el
     * mismo resultado erróneo («(-(-x))³ - 4 = x³ - 4»), pasaba.
     */
    private fun identitySubject(body: String): Pair<Expr, Char>? {
        for (part in body.split(';', '→')) {
            val pieces = RELATION_OP.split(part).map { it.trim() }
            val ops = RELATION_OP.findAll(part).map { it.value }.toList()
            val terms = pieces.map { if (it.isEmpty()) null else Expressions.parse(it) }
            for (k in ops.indices) {
                if (ops[k] != "=") continue
                val a = terms[k] ?: continue
                val b = terms[k + 1] ?: continue
                val va = Expressions.variables(a)
                val vb = Expressions.variables(b)
                val vars = va + vb
                if (vars.size == 1 && va.isNotEmpty() && vb.isNotEmpty() && a !is Expr.Variable && b !is Expr.Variable &&
                    identical(a, b, vars.first()) == false) return a to vars.first()
            }
        }
        return null
    }

    /** Último término de una lectura («… = x³ - 4» → «x³ - 4»), o null si no es matemático. */
    private fun lastTerm(c: String): Expr? {
        val last = RELATION_OP.split(c.substringAfterLast("→")).map { it.trim() }.lastOrNull { it.isNotEmpty() } ?: return null
        return Expressions.parse(last) ?: LEADING_WORDS.matchEntire(last)?.let { Expressions.parse(it.groupValues[2]) }
    }

    /** Con una identidad falsa en el paso, ¿la lectura termina en algo idéntico a su lado izquierdo? null si no se sabe. */
    private fun reachesSubject(c: String, subject: Pair<Expr, Char>?): Boolean? {
        val (expr, v) = subject ?: return true
        val last = lastTerm(c) ?: return null
        if (Expressions.variables(last) != setOf(v)) return null
        return identical(last, expr, v)
    }

    /**
     * Con un ancla de cuenta («7 × 1.6 vale 11.2»), ¿la lectura termina en ese valor? Así una cuenta cierta pero ajena
     * al paso («8/5 = 1.6») no lo corrige. Si el último término no se puede evaluar, no se bloquea: ya pasó el paso.
     */
    private fun reachesCount(c: String, anchor: Anchor?): Boolean {
        if (anchor?.kind != AnchorKind.CUENTA) return true
        val target = Expressions.parse(anchor.value)?.let { values(it) } ?: return true
        val last = lastTerm(c)?.takeIf { Expressions.variables(it).isEmpty() }
        val got = last?.let { values(it) }
            ?: numbersIn(c).lastOrNull()?.let { listOf<Num>(Num.Exact(Rational.parse(trimNumber(it)))) }
            ?: return true
        val tol = max(last?.let { Expressions.roundingTolerance(it) } ?: 0.0, 1e-9)
        return sameSets(got, target, tol)
    }

    private fun trimNumber(d: Double): String = java.math.BigDecimal(d.toString()).stripTrailingZeros().toPlainString()

    /** Números de un texto, con la coma decimal como punto. */
    private fun numbersIn(text: String): List<Double> =
        NUMBER_IN_TEXT.findAll(normalizeMath(decimalPoint(text))).mapNotNull { it.value.toDoubleOrNull() }.toList()

    /** Prosa aritmética como símbolos: «multiplicando 7 por 1,6 se obtiene 11,2» → «7 × 1,6 = 11,2». */
    internal fun proseMath(text: String): String = text
        .replace(PROSE_VERB_START, "")
        .replace(PROSE_TIMES, " × ")
        .replace(PROSE_DIVIDED, " / ")
        .replace(PROSE_EQUALS, " = ")
        .replace(SPACES, " ")
        .trim()

    /**
     * Motivo del primer error, para el turno del comentario. Con [withDetail] (motivo v2) se agregan los valores que
     * calculó el verificador; sin él, es el motivo corto de la v1.
     */
    fun errorReason(v: Verification, withDetail: Boolean = true): String? =
        v.steps.lastOrNull { it.status == StepStatus.ERROR }?.let { s ->
            if (withDetail && s.detail.isNotEmpty()) "${s.reason}: ${s.detail}" else s.reason
        }

    /**
     * Verifica un turno en el formato del banco (ejercicio, respuesta correcta y desarrollo rotulado). Por pasos,
     * se detiene en el primer error, como la gramática del SLM; por preguntas, revisa todas.
     */
    fun verify(turn: String, estructura: Estructura, formaRequerida: String = ""): Verification {
        val body = if (turn.startsWith("Contexto: ")) turn.substringAfter("\n") else turn
        val correct = body.substringAfter("\nRespuesta correcta: ").substringBefore("\nDesarrollo del estudiante:\n")
        val lines = body.substringAfter("Desarrollo del estudiante:\n").lines()
        return if (estructura.preguntas) verifyQuestions(correct, lines) else verifySteps(correct, lines, formaRequerida)
    }

    /**
     * Líneas base sin el SLM (FINDINGS-banco-v9-verificador.md §1.1): solo compara la respuesta final con la
     * correcta, por valor (numérica) y, si se da [forma], también por la forma exigida. No revisa los pasos: el
     * primer error es la línea «Respuesta» o la primera pregunta distinta.
     */
    fun finalAnswerBaseline(turn: String, estructura: Estructura, forma: String = ""): Verification {
        val body = if (turn.startsWith("Contexto: ")) turn.substringAfter("\n") else turn
        val correct = body.substringAfter("\nRespuesta correcta: ").substringBefore("\nDesarrollo del estudiante:\n")
        val lines = body.substringAfter("Desarrollo del estudiante:\n").lines()
        if (!estructura.preguntas) {
            val final = analyze(lines.last().replace(LABEL, ""), mutableListOf()).final
            val same = final?.let { compare(it, answerOf(correct)) }
            val ok = same == true && (forma.isEmpty() || hasForm(final, forma))
            val label = "${lines.size}"
            return when {
                same == null -> Verification(null, null, listOf(VerifiedStep(label, StepStatus.NO_VERIFICABLE, "")), false)
                ok -> Verification("correcto", null, listOf(VerifiedStep(label, StepStatus.CORRECTO, "")), false)
                else -> Verification("incorrecto", label, listOf(VerifiedStep(label, StepStatus.ERROR, "")), false)
            }
        }
        val references = QUESTION_SPLIT.split(correct).map { it.replace(QUESTION_LABEL, "") }
        val steps = lines.mapIndexed { j, raw ->
            val final = analyze(raw.replace(QUESTION_LABEL, ""), mutableListOf()).final
            val status = when (references.getOrNull(j)?.let { r -> final?.let { compare(it, answerOf(r)) } }) {
                true -> StepStatus.CORRECTO
                false -> StepStatus.ERROR
                null -> StepStatus.NO_VERIFICABLE
            }
            VerifiedStep("${'a' + j}", status, "")
        }
        return questionsVerdict(steps)
    }

    private fun verifySteps(correct: String, lines: List<String>, forma: String): Verification {
        val steps = mutableListOf<VerifiedStep>()
        val previous = mutableListOf<List<Relation>>()
        for ((index, raw) in lines.withIndex()) {
            val label = "${index + 1}"
            val isAnswer = index == lines.lastIndex
            val line = analyze(raw.replace(LABEL, ""), previous)
            val unverifiedBefore = steps.any { it.status == StepStatus.NO_VERIFICABLE }
            line.failure?.let {
                steps += VerifiedStep(label, StepStatus.ERROR, it, line.failureDetail, line.failureAnchor)
                return Verification("incorrecto", label, steps, unverifiedBefore)
            }
            if (!isAnswer) {
                val status = if (line.prose || line.checks == 0) StepStatus.NO_VERIFICABLE else StepStatus.CORRECTO
                steps += VerifiedStep(label, status, if (line.prose) "paso en prosa" else if (line.checks == 0) "sin cálculos que comprobar" else "")
                continue
            }
            when (line.final?.let { compare(it, answerOf(correct)) }) {
                false -> {
                    steps += VerifiedStep(label, StepStatus.ERROR, "la respuesta no coincide con la correcta",
                        answerDetail(line.final, answerOf(correct)), answerAnchor(answerOf(correct)))
                    return Verification("incorrecto", label, steps, unverifiedBefore)
                }
                true -> if (forma.isNotEmpty() && !hasForm(line.final, forma)) {
                    val name = FORM_NAMES[forma] ?: "en otra forma"
                    steps += VerifiedStep(label, StepStatus.ERROR, "$FORM_ERROR $name", anchor = Anchor(AnchorKind.FORMA, name))
                    return Verification("incorrecto", label, steps, unverifiedBefore)
                } else {
                    steps += VerifiedStep(label, StepStatus.CORRECTO, "")
                }
                null -> steps += VerifiedStep(label, StepStatus.NO_VERIFICABLE, "respuesta no comparable")
            }
        }
        val decided = steps.all { it.status == StepStatus.CORRECTO }
        return Verification(if (decided) "correcto" else null, null, steps, unverifiedBeforeError = false)
    }

    private fun verifyQuestions(correct: String, lines: List<String>): Verification {
        val references = QUESTION_SPLIT.split(correct).map { it.replace(QUESTION_LABEL, "") }
        val steps = lines.mapIndexed { j, raw ->
            val label = "${'a' + j}"
            val line = analyze(raw.replace(QUESTION_LABEL, ""), mutableListOf())
            val reference = references.getOrNull(j)
            when {
                line.failure != null -> VerifiedStep(label, StepStatus.ERROR, line.failure!!, line.failureDetail, line.failureAnchor)
                line.prose -> VerifiedStep(label, StepStatus.NO_VERIFICABLE, "pregunta en prosa")
                reference == null || references.size != lines.size -> VerifiedStep(label, StepStatus.NO_VERIFICABLE, "sin respuesta de referencia")
                else -> when (line.final?.let { compare(it, answerOf(reference)) }) {
                    true -> VerifiedStep(label, StepStatus.CORRECTO, "")
                    false -> VerifiedStep(label, StepStatus.ERROR, "la respuesta no coincide con la correcta",
                        answerDetail(line.final, answerOf(reference)), answerAnchor(answerOf(reference)))
                    null -> VerifiedStep(label, StepStatus.NO_VERIFICABLE, "respuesta no comparable")
                }
            }
        }
        return questionsVerdict(steps)
    }

    /** Todas bien → correcto; todas mal → incorrecto; mezcla → parcialmente_correcto; alguna sin decidir → null. */
    private fun questionsVerdict(steps: List<VerifiedStep>): Verification {
        val errors = steps.count { it.status == StepStatus.ERROR }
        val verdict = when {
            steps.any { it.status == StepStatus.NO_VERIFICABLE } -> null
            errors == 0 -> "correcto"
            errors == steps.size -> "incorrecto"
            else -> "parcialmente_correcto"
        }
        val first = steps.indexOfFirst { it.status == StepStatus.ERROR }
        return Verification(verdict, steps.getOrNull(first)?.label,
            steps, first > 0 && steps.take(first).any { it.status == StepStatus.NO_VERIFICABLE })
    }

    // ---------------------------------------------------------------- análisis de una línea
    private class Line {
        var checks = 0
        var failure: String? = null
        var failureDetail = ""
        var failureAnchor: Anchor? = null
        var prose = false
        var final: Answer? = null
        fun fail(reason: String, detail: String, anchor: Anchor?) {
            if (failure == null) { failure = reason; failureDetail = detail; failureAnchor = anchor }
        }
    }

    private val LABEL = Regex("""^(\d\)|Respuesta:)\s*""")
    private val QUESTION_LABEL = Regex("""^[a-c]\)\s*""")
    private val QUESTION_SPLIT = Regex(""";\s*(?=[a-c]\)\s)""")
    private val RELATION_OP = Regex("""(≤|≥|<=|>=|≈|=|<|>)""")
    private val TRAILING_REMARK = Regex("""\s+\([^()]*\p{L}{3,}[^()]*\)\s*$""")
    private val LEADING_WORDS = Regex("""^((?:\p{L}+\s+)+)(.+)$""")
    private val WORD = Regex("""\p{L}+""")
    private val SPACES = Regex("""\s+""")
    /** Fin de oración: punto seguido de espacio (no el punto decimal de 1.6). */
    private val SENTENCE = Regex("""\.\s+""")
    /** Contraste al final de una corrección: «…, no 10.2». */
    private val NEGATED_TAIL = Regex(""",\s*no\s+[^,;]*$""")
    /** Un número solo, sin unidades ni operaciones. */
    private val BARE_NUMBER = Regex("""-?\d+(?:[.,]\d+)?""")
    /** Ancla de solución con un valor: «x = 15». */
    private val KEEP_ASSIGNMENT = Regex("""([a-z]) = (-?\d+(?:\.\d+)?)""")
    /** Valor dado a una incógnita: «x = 15», «y=10» (no «x = 15 - 5»). */
    private val ASSIGNMENT = Regex("""(?<![\p{L}\d])([a-z])\s*=\s*(-?\d+(?:\.\d+)?)(?!\.?\d)(?!\s*[-+×*/^(√])""")
    /** «sqrt(3)» como «√(3)». */
    private val SQRT = Regex("""sqrt\s*\(""")
    /** Una cuenta que termina en un número («6 × 3 = 18», «… = 10.2 cm»). */
    private val EQUALS_END = Regex("""=\s*(-?\d+(?:\.\d+)?)\s*\p{L}{0,3}$""")
    /** Nombre de un valor: palabra de tres letras o más antes de «=», «es», «vale» o «mide». */
    private val NAMED_VALUE = Regex("""(\p{L}{3,})\s*(?:=|\s(?:es|vale|mide)\s)""")
    private val ACCENTS = Regex("""\p{Mn}+""")
    /** «x» como signo de multiplicación entre dos números («7 x 1.6»). */
    private val TIMES_X = Regex("""(?<=\d)\s+x\s+(?=\d)""")
    /** Verbo al comienzo de una cuenta en prosa («Multiplicando 7 por 1,6 …»). */
    private val PROSE_VERB_START = Regex("""(?i)^(?:al\s+)?(?:multiplicando|multiplicar|dividiendo|dividir|calculando|calcular)\s+""")
    /** «por» entre dos números: multiplicación. */
    private val PROSE_TIMES = Regex("""(?i)(?<=[\d)])\s+(?:multiplicado\s+)?por\s+(?=[-\d(√])""")
    /** «entre» o «dividido para» entre dos números: división. */
    private val PROSE_DIVIDED = Regex("""(?i)(?<=[\d)])\s+(?:dividido\s+(?:entre|por|para)|entre)\s+(?=[-\d(√])""")
    /** «se obtiene», «da», «resulta», «es igual a» antes de un número: igualdad. */
    private val PROSE_EQUALS = Regex("""(?i)\s*,?\s+(?:se\s+obtienen?|obtenemos|da\s+como\s+resultado|da|resulta|es\s+igual\s+a)\s+(?=[-\d(√])""")
    /** Separador de miles con coma en dos grupos o más («52,000,000»); un solo grupo («4,520») se lee como decimal. */
    private val THOUSANDS_COMMA = Regex("""(?<![\d,])\d{1,3}(?:,\d{3}){2,}(?![\d,])""")
    /** Coma entre dos dígitos, sin espacio: la coma decimal («1,95»); «Luis = 12, Ana = 24» no cambia. */
    private val DECIMAL_COMMA = Regex("""(?<=\d),(?=\d)""")

    /** Lectura de una corrección con la coma decimal como punto y sin el separador de miles. */
    internal fun decimalPoint(text: String): String =
        text.replace(THOUSANDS_COMMA) { it.value.replace(",", "") }.replace(DECIMAL_COMMA, ".")

    /** Una línea del desarrollo, sin su rótulo; [previous] son las relaciones de los pasos anteriores. */
    private fun analyze(text: String, previous: MutableList<List<Relation>>): Line {
        val line = Line()
        val clauses = splitTop(TRAILING_REMARK.replace(text.trim(), ""), ";").flatMap { splitTop(it, ", ") }
        for (raw in clauses) {
            var clause = raw.trim()
            var conclusion: String? = null
            val colon = indexTop(clause, ':')
            if (colon >= 0) {
                val left = clause.substring(0, colon)
                val right = clause.substring(colon + 1).trim()
                when {
                    RELATION_OP.containsMatchIn(left) && !RELATION_OP.containsMatchIn(right) -> { clause = left; conclusion = right }
                    isLabel(left) -> clause = right
                    else -> { line.prose = true; clause = right }
                }
            }
            if (" o " in clause) {
                val disjunction = clause.split(" o ").mapNotNull { relationOf(it) }
                if (disjunction.isNotEmpty()) {
                    previous += disjunction
                    line.final = Answer.Rel(disjunction)
                }
                continue
            }
            var lastRelation: List<Relation>? = null
            for (part in clause.split("→")) {
                val relation = chain(part, line)
                if (relation != null) {
                    transition(relation, listOfNotNull(lastRelation) + previous.asReversed(), line)
                    previous += listOf(relation)
                    lastRelation = listOf(relation)
                }
            }
            line.final = conclusion?.let { Answer.Text(it) } ?: finalOf(clause)
        }
        return line
    }

    /**
     * Revisa una cadena «t₀ op t₁ op t₂…» y devuelve su relación (ecuación o inecuación) si la hay. Dos términos
     * sin variables deben valer lo mismo (con ≈, hasta el redondeo escrito); con variables, «A = B» es una
     * identidad si ambos lados tienen la misma única variable y ninguno es la variable sola (factoreo,
     * simplificación); si no, es una ecuación.
     */
    private fun chain(part: String, line: Line): Relation? {
        val pieces = RELATION_OP.split(part).map { it.trim() }
        val ops = RELATION_OP.findAll(part).map { it.value }.toList()
        val terms = pieces.map { term(it, line) }
        var relation: Relation? = null
        for (k in ops.indices) {
            val a = terms[k] ?: continue
            val b = terms[k + 1] ?: continue
            val op = ops[k]
            val vars = Expressions.variables(a) + Expressions.variables(b)
            if (vars.isEmpty()) {
                if (op == "=" || op == "≈") check(line, equalConstants(a, b, op == "≈"), "${pieces[k]} $op ${pieces[k + 1]} no es cierto",
                    detail = {
                        val left = values(a)?.let { show(it) }
                        val right = values(b)?.let { show(it) }
                        if (left != null && right != null) "${pieces[k]} vale $left, no $right" else ""
                    },
                    anchor = { values(a)?.let { show(it) }?.let { Anchor(AnchorKind.CUENTA, it, pieces[k]) } },
                )
                continue
            }
            val single = vars.size == 1 && Expressions.variables(a).isNotEmpty() && Expressions.variables(b).isNotEmpty()
            if (op == "=" && single && a !is Expr.Variable && b !is Expr.Variable) {
                identical(a, b, vars.first())?.let { check(line, it, "${pieces[k]} = ${pieces[k + 1]} no se cumple para todo ${vars.first()}") }
            } else if (relation == null && op != "≈") {
                relation = Relation(a, normalizeOp(op), b)
            }
        }
        return relation
    }

    /** Término de una cadena: expresión, rótulo («V prisma», «cos θ», «f(x)») o prosa; null si no es matemático. */
    private fun term(text: String, line: Line): Expr? {
        if (text.isEmpty()) return null
        Expressions.parse(text)?.let { return it }
        LEADING_WORDS.matchEntire(text)?.let { m -> Expressions.parse(m.groupValues[2])?.let { return it } }
        if (!isLabel(text)) line.prose = true
        return null
    }

    private fun isLabel(text: String) = ',' !in text && WORD.findAll(text).count() in 1..4

    /** [detail] y [anchor] solo se calculan si el chequeo falla. */
    private fun check(line: Line, ok: Boolean, reason: String, detail: () -> String = { "" }, anchor: () -> Anchor? = { null }) {
        line.checks++
        if (!ok) line.fail(reason, detail(), anchor())
    }

    /** Una relación nueva debe ser equivalente a la anterior o a alguna previa con las mismas variables. */
    private fun transition(relation: Relation, candidates: List<List<Relation>>, line: Line) {
        var refutedBy: List<Relation>? = null
        for (c in candidates) {
            when (equivalent(c, listOf(relation))) {
                true -> { check(line, true, ""); return }
                false -> if (refutedBy == null) refutedBy = c
                null -> Unit
            }
        }
        // Con dos variables (sistemas), la relación puede salir de combinar varias: no se marca error.
        val before = refutedBy ?: return
        if (relation.variables.size == 1) {
            val v = relation.variables.first()
            val was = solutionSet(before, v)?.let { show(it, v) }
            check(line, false, "este paso no se deduce del anterior: cambia las soluciones",
                detail = {
                    val now = solutionSet(listOf(relation), v)?.let { show(it, v) }
                    if (was != null && now != null) "antes la solución era $was y con este paso queda $now" else ""
                },
                // F22: decir cuál se conserva; es la solución de la relación anterior, no necesariamente la del ejercicio.
                anchor = { was?.let { Anchor(AnchorKind.SOLUCION, it) } },
            )
        }
    }

    private fun finalOf(clause: String): Answer? {
        val pieces = RELATION_OP.split(clause).map { it.trim() }.filter { it.isNotEmpty() }
        if (pieces.isEmpty()) return null
        relationOf(clause)?.let { r -> if (r.left is Expr.Variable || r.right is Expr.Variable || r.variables.size == 2) return Answer.Rel(listOf(r)) }
        val last = pieces.last()
        val expr = Expressions.parse(last) ?: LEADING_WORDS.matchEntire(last)?.let { Expressions.parse(it.groupValues[2]) }
        return when {
            expr != null && Expressions.variables(expr).isEmpty() -> Answer.Value(expr)
            expr != null -> null
            else -> Answer.Text(if (pieces.size > 1) last else clause)
        }
    }

    /** Relación de dos lados matemáticos («x < -2», «y = 2x + 1»), o null. */
    private fun relationOf(text: String): Relation? {
        val ops = RELATION_OP.findAll(text).map { it.value }.toList()
        if (ops.size != 1 || ops[0] == "≈") return null
        val (a, b) = RELATION_OP.split(text).map { Expressions.parse(it.trim()) ?: return null }
        if (Expressions.variables(a).isEmpty() && Expressions.variables(b).isEmpty()) return null
        return Relation(a, normalizeOp(ops[0]), b)
    }

    private fun normalizeOp(op: String) = when (op) { "<=" -> "≤"; ">=" -> "≥"; else -> op }

    // ---------------------------------------------------------------- respuesta de referencia y comparación
    private val NUMBER_IN_TEXT = Regex("""-?\d+(?:\.\d+)?""")

    /** Respuesta correcta del turno: la relación si la hay; si no, el primer término exacto de la cadena. */
    internal fun answerOf(text: String): Answer {
        val clean = TRAILING_REMARK.replace(text.trim(), "").trim()
        if (" o " in clean) {
            val rels = clean.split(" o ").map { relationOf(it) ?: return Answer.Text(clean) }
            return Answer.Rel(rels)
        }
        relationOf(clean)?.let { r -> if (r.left is Expr.Variable || r.right is Expr.Variable || r.variables.size == 2) return Answer.Rel(listOf(r)) }
        val first = RELATION_OP.split(clean).map { it.trim() }.filter { it.isNotEmpty() }.firstNotNullOfOrNull { piece ->
            (Expressions.parse(piece) ?: LEADING_WORDS.matchEntire(piece)?.let { Expressions.parse(it.groupValues[2]) })
                ?.takeIf { Expressions.variables(it).isEmpty() }
        }
        return first?.let { Answer.Value(it) } ?: Answer.Text(clean)
    }

    /** true si la respuesta del estudiante equivale a la correcta, false si difiere, null si no se puede decidir. */
    internal fun compare(student: Answer, reference: Answer): Boolean? = when {
        student is Answer.Value && reference is Answer.Value -> sameValues(student.expr, reference.expr)
        student is Answer.Rel && reference is Answer.Rel -> equivalent(student.relations, reference.relations)
        student is Answer.Text || reference is Answer.Text -> compareText(text(student), text(reference))
        else -> pointValue(student)?.let { s -> pointValue(reference)?.let { r -> sameValues(s, r) } }
    }

    private fun pointValue(a: Answer): Expr? = when (a) {
        is Answer.Value -> a.expr
        is Answer.Rel -> a.relations.singleOrNull()?.takeIf { it.op == "=" }?.let { r ->
            when {
                r.left is Expr.Variable && Expressions.variables(r.right).isEmpty() -> r.right
                r.right is Expr.Variable && Expressions.variables(r.left).isEmpty() -> r.left
                else -> null
            }
        }
        is Answer.Text -> null
    }

    private fun text(a: Answer): String? = (a as? Answer.Text)?.text

    /** Respuestas en palabras: mismos números en el mismo orden, o el mismo texto. */
    private fun compareText(student: String?, reference: String?): Boolean? {
        if (student == null || reference == null) return null
        val s = NUMBER_IN_TEXT.findAll(normalizeMath(student)).map { it.value.toDouble() }.toList()
        val r = NUMBER_IN_TEXT.findAll(normalizeMath(reference)).map { it.value.toDouble() }.toList()
        if (s.isNotEmpty() && r.isNotEmpty()) return s == r
        val norm = { t: String -> t.lowercase().replace(" ", "") }
        return if (norm(student) == norm(reference)) true else null
    }

    private fun values(e: Expr, env: Map<Char, Num> = emptyMap()): List<Num>? = try {
        Expressions.eval(e, env)
    } catch (ex: ArithmeticException) {
        null
    }

    private fun equalConstants(a: Expr, b: Expr, approx: Boolean): Boolean {
        val va = values(a) ?: return false
        val vb = values(b) ?: return false
        val anyApprox = (va + vb).any { it is Num.Approx }
        val tol = if (approx || anyApprox) max(Expressions.roundingTolerance(a), Expressions.roundingTolerance(b)) else 0.0
        return sameSets(va, vb, tol)
    }

    /** El estudiante puede redondear lo que escribió: la tolerancia sale de sus decimales. */
    private fun sameValues(student: Expr, reference: Expr): Boolean? {
        val s = values(student) ?: return null
        val r = values(reference) ?: return null
        return sameSets(s, r, Expressions.roundingTolerance(student))
    }

    private fun sameSets(a: List<Num>, b: List<Num>, tol: Double): Boolean {
        val sa = a.sortedBy { it.double }
        val sb = b.sortedBy { it.double }
        return sa.size == sb.size && sa.zip(sb).all { (x, y) -> sameValue(x, y, tol) }
    }

    // ---------------------------------------------------------------- identidades y equivalencias
    private val SAMPLES = listOf(0.7, 1.3, 2.9, -1.7, 5.1, -3.3)
    private val SAMPLES_2D = listOf(0.7 to 1.9, 1.3 to -0.4, 2.9 to 3.7, -1.7 to 0.6, 5.1 to -2.2, -3.3 to 4.4)

    /** A ≡ B en la variable v, evaluando en varios puntos (Schwartz–Zippel para polinomios); null si no se puede. */
    private fun identical(a: Expr, b: Expr, v: Char): Boolean? {
        var compared = 0
        for (x in SAMPLES) {
            val env = mapOf(v to Num.Approx(x))
            val va = values(a, env)?.singleOrNull() ?: continue
            val vb = values(b, env)?.singleOrNull() ?: continue
            if (!sameValue(va, vb)) return false
            compared++
        }
        return if (compared >= 3) true else null
    }

    /** Dos disyunciones de relaciones con las mismas variables describen el mismo conjunto. */
    internal fun equivalent(a: List<Relation>, b: List<Relation>): Boolean? {
        val vars = a.flatMap { it.variables }.toSet()
        if (vars.isEmpty() || vars != b.flatMap { it.variables }.toSet()) return null
        if (vars.size == 1) {
            val v = vars.first()
            val sa = solutionSet(a, v) ?: return null
            val sb = solutionSet(b, v) ?: return null
            return sameSolutionSet(sa, sb)
        }
        if (vars.size == 2 && a.size == 1 && b.size == 1 && a[0].op == "=" && b[0].op == "=") return proportional(a[0], b[0], vars.sorted())
        return null
    }

    /** Dos ecuaciones en x e y son la misma si izq − der de una es múltiplo constante de la otra (rectas). */
    private fun proportional(a: Relation, b: Relation, vars: List<Char>): Boolean? {
        var ratio: Double? = null
        for ((x, y) in SAMPLES_2D) {
            val env = mapOf(vars[0] to Num.Approx(x), vars[1] to Num.Approx(y))
            val fa = difference(a, env) ?: return null
            val fb = difference(b, env) ?: return null
            if (abs(fb) < 1e-12) { if (abs(fa) > 1e-9) return false; continue }
            val r = fa / fb
            if (abs(r) < 1e-12) return false
            if (ratio == null) ratio = r else if (abs(r - ratio) > 1e-7 * max(1.0, abs(ratio))) return false
        }
        return ratio != null
    }

    private fun difference(r: Relation, env: Map<Char, Num>): Double? {
        val l = values(r.left, env)?.singleOrNull() ?: return null
        val d = values(r.right, env)?.singleOrNull() ?: return null
        return l.double - d.double
    }

    /** Conjunto solución de grado ≤ 2 (inecuaciones de grado 1); null si el grado es mayor o no se puede evaluar. */
    internal fun solutionSet(relations: List<Relation>, v: Char): SolutionSet? {
        val sets = relations.map { single(it, v) ?: return null }
        if (sets.size == 1) return sets[0]
        if (sets.any { it !is SolutionSet.Points }) return null
        return SolutionSet.Points(sets.flatMap { (it as SolutionSet.Points).xs }.distinctBy { Math.round(it * 1e9) })
    }

    private fun single(r: Relation, v: Char): SolutionSet? {
        if (r.op == "=") {
            if (r.left == Expr.Variable(v) && Expressions.variables(r.right).isEmpty()) return values(r.right)?.let { SolutionSet.Points(it.map(Num::double)) }
            if (r.right == Expr.Variable(v) && Expressions.variables(r.left).isEmpty()) return values(r.left)?.let { SolutionSet.Points(it.map(Num::double)) }
        }
        val f = { x: Double -> difference(r, mapOf(v to Num.Approx(x))) }
        val f0 = f(0.0) ?: return null
        val f1 = f(1.0) ?: return null
        val f2 = f(2.0) ?: return null
        val a = (f2 - 2 * f1 + f0) / 2
        val b = f1 - f0 - a
        val c = f0
        for (x in listOf(3.0, -1.5, 7.0)) {
            val fx = f(x) ?: return null
            if (abs(fx - (a * x * x + b * x + c)) > 1e-7 * max(1.0, abs(fx))) return null // grado > 2
        }
        val zero = { t: Double -> abs(t) < 1e-12 }
        if (r.op == "=") return when {
            !zero(a) -> {
                val disc = b * b - 4 * a * c
                when {
                    disc < -1e-12 -> SolutionSet.Empty
                    zero(disc) -> SolutionSet.Points(listOf(-b / (2 * a)))
                    else -> SolutionSet.Points(listOf((-b - sqrt(disc)) / (2 * a), (-b + sqrt(disc)) / (2 * a)))
                }
            }
            !zero(b) -> SolutionSet.Points(listOf(-c / b))
            zero(c) -> SolutionSet.All
            else -> SolutionSet.Empty
        }
        if (!zero(a)) return null // inecuación cuadrática: fuera del alcance
        // f(x) = b·x + c comparada con 0: «>» y «≥» piden f positiva.
        val positive = r.op == ">" || r.op == "≥"
        val strict = r.op == ">" || r.op == "<"
        if (zero(b)) {
            val holds = if (positive) (c > 0 || !strict && zero(c)) else (c < 0 || !strict && zero(c))
            return if (holds) SolutionSet.All else SolutionSet.Empty
        }
        return SolutionSet.Ray(-c / b, greater = positive == (b > 0), strict = strict)
    }

    private fun sameSolutionSet(a: SolutionSet, b: SolutionSet): Boolean = when {
        a is SolutionSet.Points && b is SolutionSet.Points ->
            a.xs.size == b.xs.size && a.xs.sorted().zip(b.xs.sorted()).all { (x, y) -> abs(x - y) <= 1e-9 * max(1.0, abs(x)) }
        a is SolutionSet.Ray && b is SolutionSet.Ray ->
            a.greater == b.greater && a.strict == b.strict && abs(a.limit - b.limit) <= 1e-9 * max(1.0, abs(a.limit))
        else -> a == b
    }

    // ---------------------------------------------------------------- forma exigida por el ejercicio
    internal fun hasForm(answer: Answer?, forma: String): Boolean {
        val expr = when (answer) {
            is Answer.Value -> answer.expr
            is Answer.Rel -> {
                if (forma == FORMA_PENDIENTE_INTERCEPTO) {
                    val r = answer.relations.singleOrNull() ?: return false
                    return r.op == "=" && r.left == Expr.Variable('y') && 'y' !in Expressions.variables(r.right)
                }
                // «x = 1 + √3 o x = 1 - √3»: cada solución debe tener la forma.
                if (answer.relations.size > 1) return answer.relations.all { hasForm(Answer.Rel(listOf(it)), forma) }
                pointExpr(answer) ?: return false
            }
            is Answer.Text, null -> return false
        }
        return when (forma) {
            FORMA_DECIMAL -> unsigned(expr) is Expr.Number
            FORMA_NOTACION_CIENTIFICA -> scientific(unsigned(expr))
            FORMA_DENOMINADOR_RACIONAL -> !radicalInDenominator(expr)
            FORMA_RADICAL_SIMPLIFICADO -> radicalsSimplified(expr)
            FORMA_PENDIENTE_INTERCEPTO -> false
            else -> true
        }
    }

    private fun pointExpr(a: Answer.Rel): Expr? = a.relations.singleOrNull()?.let { r ->
        when {
            r.left is Expr.Variable -> r.right
            r.right is Expr.Variable -> r.left
            else -> null
        }
    }

    private fun unsigned(e: Expr): Expr = if (e is Expr.Neg) e.arg else e

    private fun scientific(e: Expr): Boolean {
        if (e !is Expr.Binary || e.op != '×') return false
        val mantissa = e.a as? Expr.Number ?: return false
        val p = e.b as? Expr.Binary ?: return false
        val ten = p.a as? Expr.Number ?: return false
        val m = mantissa.value.toDouble()
        return p.op == '^' && ten.value == Rational.of(10) && m >= 1 && m < 10 &&
            values(p.b)?.singleOrNull()?.let { it is Num.Exact && it.r.isInteger } == true
    }

    private fun radicalInDenominator(e: Expr): Boolean = when (e) {
        is Expr.Binary -> (e.op == '/' && containsSqrt(e.b)) || radicalInDenominator(e.a) || radicalInDenominator(e.b)
        is Expr.Neg -> radicalInDenominator(e.arg)
        else -> false
    }

    private fun containsSqrt(e: Expr): Boolean = when (e) {
        is Expr.Sqrt -> true
        is Expr.Binary -> containsSqrt(e.a) || containsSqrt(e.b)
        is Expr.Neg -> containsSqrt(e.arg)
        else -> false
    }

    /** Ninguna √n con n entero tiene un factor cuadrado mayor que 1 (√12 = 2√3 no está simplificada). */
    private fun radicalsSimplified(e: Expr): Boolean = when (e) {
        is Expr.Sqrt -> {
            val n = (e.arg as? Expr.Number)?.value
            if (n == null || !n.isInteger) radicalsSimplified(e.arg)
            else { val k = n.num.toLong(); (2L..kotlin.math.sqrt(k.toDouble()).toLong() + 1).none { it * it <= k && k % (it * it) == 0L } }
        }
        is Expr.Binary -> radicalsSimplified(e.a) && radicalsSimplified(e.b)
        is Expr.Neg -> radicalsSimplified(e.arg)
        else -> true
    }

    // ---------------------------------------------------------------- valores para el motivo v2
    /**
     * Valor legible: entero, decimal exacto (hasta 6 cifras, con punto como en el banco), fracción, o aproximación con
     * 4 decimales precedida de «≈»; varios valores (±) se unen con «o».
     */
    internal fun show(values: List<Num>): String? = values.takeIf { it.isNotEmpty() }?.joinToString(" o ") { show(it) }

    internal fun show(n: Num): String = when (n) {
        is Num.Exact -> show(n.r)
        is Num.Approx -> "≈ " + decimal(n.double)
    }

    private fun show(r: Rational): String {
        if (r.isInteger) return "${r.num}"
        var d = r.den
        for (p in listOf(2L, 5L)) { val bp = java.math.BigInteger.valueOf(p); while (d.mod(bp).signum() == 0) d /= bp }
        if (d == java.math.BigInteger.ONE) {
            val bd = java.math.BigDecimal(r.num).divide(java.math.BigDecimal(r.den)).stripTrailingZeros()
            if (bd.scale() <= 6) return bd.toPlainString()
        }
        return "$r"
    }

    private fun decimal(x: Double): String {
        val rounded = Math.round(x * 10_000) / 10_000.0
        val bd = java.math.BigDecimal(rounded.toString()).stripTrailingZeros()
        return if (bd.scale() < 0) bd.setScale(0).toPlainString() else bd.toPlainString()
    }

    /** Conjunto solución en palabras: «x = 2 o x = 3», «x < -3», «todos los números», «ninguna solución». */
    internal fun show(s: SolutionSet, v: Char): String = when (s) {
        is SolutionSet.Points -> if (s.xs.isEmpty()) "ninguna solución" else s.xs.sorted().joinToString(" o ") { "$v = ${decimal(it)}" }
        is SolutionSet.Ray -> "$v ${if (s.greater) (if (s.strict) ">" else "≥") else (if (s.strict) "<" else "≤")} ${decimal(s.limit)}"
        SolutionSet.All -> "todos los números"
        SolutionSet.Empty -> "ninguna solución"
    }

    /** Conjunto solución de la última relación de una línea («… → 2x + 50 = 80» → «x = 15»), o null. */
    private fun lastSolution(text: String): String? {
        val relations = mutableListOf<List<Relation>>()
        analyze(text, relations)
        return relations.lastOrNull()?.let { showAnswer(Answer.Rel(it)) }
    }

    /** Valor de una respuesta (número o conjunto solución en una variable); null si es texto o no se puede calcular. */
    private fun showAnswer(a: Answer?): String? = when (a) {
        is Answer.Value -> values(a.expr)?.let { show(it) }
        is Answer.Rel -> a.relations.flatMap { it.variables }.toSet().singleOrNull()?.let { v -> solutionSet(a.relations, v)?.let { show(it, v) } }
        is Answer.Text, null -> null
    }

    /** Ancla de una respuesta que no coincide: la respuesta correcta, si tiene un valor que mostrar. */
    private fun answerAnchor(reference: Answer): Anchor? = showAnswer(reference)?.let { Anchor(AnchorKind.RESPUESTA, it) }

    /** Detalle de una respuesta que no coincide: qué obtuvo el estudiante y cuál es la correcta, si ambas tienen valor. */
    private fun answerDetail(student: Answer?, reference: Answer): String {
        val s = showAnswer(student) ?: return ""
        val r = showAnswer(reference) ?: return ""
        return "el estudiante obtuvo $s y la respuesta correcta es $r"
    }

    // ---------------------------------------------------------------- utilidades de texto
    /** Separa por [sep] fuera de paréntesis y corchetes. */
    private fun splitTop(text: String, sep: String): List<String> {
        val out = mutableListOf<String>()
        var depth = 0
        var start = 0
        var i = 0
        while (i < text.length) {
            when (text[i]) {
                '(', '[' -> depth++
                ')', ']' -> depth--
            }
            if (depth == 0 && text.startsWith(sep, i)) {
                out += text.substring(start, i)
                i += sep.length
                start = i
                continue
            }
            i++
        }
        out += text.substring(start)
        return out.map { it.trim() }.filter { it.isNotEmpty() }
    }

    private fun indexTop(text: String, c: Char): Int {
        var depth = 0
        for ((i, ch) in text.withIndex()) {
            when (ch) {
                '(', '[' -> depth++
                ')', ']' -> depth--
                c -> if (depth == 0) return i
            }
        }
        return -1
    }
}

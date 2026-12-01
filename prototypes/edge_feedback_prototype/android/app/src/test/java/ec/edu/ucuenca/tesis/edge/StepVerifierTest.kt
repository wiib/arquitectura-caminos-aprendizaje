package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.data.PromptItem
import ec.edu.ucuenca.tesis.edge.metrics.VerdictParser
import ec.edu.ucuenca.tesis.edge.slm.Estructura
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import ec.edu.ucuenca.tesis.edge.verifier.Expr
import ec.edu.ucuenca.tesis.edge.verifier.Expressions
import ec.edu.ucuenca.tesis.edge.verifier.HybridTurn
import ec.edu.ucuenca.tesis.edge.verifier.Num
import ec.edu.ucuenca.tesis.edge.verifier.Rational
import ec.edu.ucuenca.tesis.edge.verifier.StepStatus
import ec.edu.ucuenca.tesis.edge.verifier.StepVerifier
import ec.edu.ucuenca.tesis.edge.verifier.sameValue
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Verificador determinista de pasos (ADR-013, condición T1-H) sobre el banco v9 y casos sueltos. */
class StepVerifierTest {
    private val prompts = PromptBank.parse(File("src/main/assets/${PromptBank.ASSET}").readText())

    private data class Turn(val item: PromptItem, val i: Int) {
        val key = "${item.id} t${i + 1}"
        val text get() = item.turnos[i]
        val estructura get() = Estructura.parse(item.estructuras[i])
        val forma get() = item.formasRequeridas[i]
        val expected get() = item.veredictosEsperados[i]
        val accepted get() = item.pasosErrorAceptados[i]
    }

    private val turns = prompts.flatMap { p -> p.turnos.indices.map { Turn(p, it) } }
    private fun verify(t: Turn) = StepVerifier.verify(t.text, t.estructura, t.forma)

    /**
     * Resultado esperado del verificador en cada turno: veredicto (null = no verificable, pasa al SLM) y paso del
     * primer error. Se revisó a mano turno por turno (PLAN-banco-v9-verificador.md, F3). Las diferencias con el
     * banco son limitaciones conocidas: el paso en prosa o conceptual se ve recién en la respuesta, y el binomial t2
     * llega al valor correcto con una operación errónea.
     */
    private val expected = mapOf(
        "corta_racionales_decimal t1" to ("correcto" to null),
        "corta_propiedad_distributiva t1" to ("incorrecto" to "1"),
        "corta_notacion_cientifica t1" to ("incorrecto" to "3"), // pasos 1 y 2 en prosa
        "media_funcion_lineal t1" to ("correcto" to null),
        "media_semejanza_thales t1" to ("parcialmente_correcto" to "a"),
        "media_inecuaciones t1" to ("incorrecto" to "2"),
        "extensa_medidas_tendencia_central t1" to ("correcto" to null),
        "extensa_volumen_solidos t1" to ("correcto" to null),
        "extensa_probabilidad_combinatoria t1" to ("incorrecto" to "3"), // error conceptual: cada cuenta está bien
        "razonamiento_pitagoras t1" to (null to null), // «altura² + 5² = 13²»: la incógnita es una palabra
        "razonamiento_sistema_ecuaciones t1" to ("incorrecto" to "2"),
        "razonamiento_presupuesto t1" to ("correcto" to null),
        "multiturno_funcion_cuadratica t1" to (null to null), // b) en prosa
        "multiturno_funcion_cuadratica t2" to ("incorrecto" to "1"),
        "multiturno_razones_trigonometricas t1" to ("correcto" to null),
        "multiturno_razones_trigonometricas t2" to ("parcialmente_correcto" to "b"),
        "multiturno_racionalizacion t1" to (null to null), // paso 1 sin igualdad que comprobar
        "multiturno_racionalizacion t2" to ("incorrecto" to "3"), // la estrategia (paso 1) está en prosa
        "corta_operaciones_enteros t1" to ("incorrecto" to "2"), // cada cuenta está bien; el orden no
        "corta_suma_fracciones_decimal t1" to ("correcto" to null),
        "corta_notacion_cientifica_forma t1" to ("incorrecto" to "2"),
        "media_ecuacion_resultado_decimal t1" to ("correcto" to null),
        "media_factoreo_cuadratica t1" to ("incorrecto" to "1"),
        "media_inecuacion_sin_dividir t1" to ("correcto" to null),
        "extensa_mediana_sin_ordenar t1" to (null to null), // b) en prosa
        "extensa_area_hexagono t1" to ("correcto" to null),
        "extensa_probabilidad_permutaciones t1" to ("correcto" to null),
        "razonamiento_probabilidad_empirica t1" to ("incorrecto" to "2"), // error conceptual
        "razonamiento_planteo_ecuacion t1" to ("incorrecto" to "1"),
        "razonamiento_formula_general t1" to ("incorrecto" to "3"),
        "multiturno_signos_enteros t1" to ("incorrecto" to "1"),
        "multiturno_signos_enteros t2" to ("correcto" to null),
        "multiturno_pendiente_recta t1" to ("correcto" to null),
        "multiturno_pendiente_recta t2" to ("incorrecto" to "2"),
        "multiturno_coeficiente_binomial t1" to ("correcto" to null),
        "multiturno_coeficiente_binomial t2" to ("correcto" to null), // limitación medida a propósito (ADR-013)
    )

    @Test fun everyTurnOfTheBankHasItsExpectedVerification() {
        assertEquals(expected.keys, turns.map { it.key }.toSet())
        turns.forEach { t ->
            val v = verify(t)
            assertEquals(t.key, expected.getValue(t.key), v.verdict to v.firstError)
        }
    }

    /** Lo que decide, casi siempre lo decide bien; lo que no puede leer lo deja al SLM en lugar de adivinar. */
    @Test fun decidedVerdictsAreRightExceptTheKnownLimitation() {
        val decided = turns.map { it to verify(it) }.filter { it.second.decided }
        assertEquals(32, decided.size)
        val wrong = decided.filter { (t, v) -> v.verdict != t.expected }.map { it.first.key }
        assertEquals(listOf("multiturno_coeficiente_binomial t2"), wrong)
        val withError = turns.filter { it.expected != "correcto" }
        assertEquals(19, withError.size)
        assertEquals(12, withError.count { verify(it).firstError in it.accepted })
    }

    @Test fun stepsStopAtTheFirstErrorLikeTheGrammar() {
        val v = verify(turns.single { it.key == "razonamiento_sistema_ecuaciones t1" })
        assertEquals(listOf(StepStatus.CORRECTO, StepStatus.ERROR), v.steps.map { it.status })
        assertFalse(v.unverifiedBeforeError)
        assertTrue(verify(turns.single { it.key == "multiturno_racionalizacion t2" }).unverifiedBeforeError)
    }

    /**
     * Líneas base sin el SLM. La numérica falla donde el valor coincide pero la forma o el proceso no; con la forma
     * exigida, solo en el proceso. Las cuenta evaluar_veredictos.py --verificador (exportadas abajo).
     */
    @Test fun finalAnswerBaselinesFailWhereTheBankWasDesignedTo() {
        fun failures(forma: Boolean) = turns.filter { t ->
            StepVerifier.finalAnswerBaseline(t.text, t.estructura, if (forma) t.forma else "").verdict != t.expected
        }.map { it.item.tiposCaso[it.i] to it.key }
        val numeric = failures(forma = false)
        val withForm = failures(forma = true)
        assertTrue(numeric.toString(), numeric.filter { it.first == "forma_no_aceptada" }.size == 4)
        assertTrue(withForm.toString(), withForm.none { it.first == "forma_no_aceptada" })
        assertEquals(4, withForm.count { it.first == "respuesta_correcta_paso_erroneo" })
        assertTrue(withForm.toString(), withForm.none { it.first == "forma_equivalente_aceptada" || it.first == "metodo_alternativo" })
    }

    /** CSV con el resultado del verificador y de las líneas base por turno, para evaluar_veredictos.py --verificador. */
    @Test fun exportsTheVerificationOfTheBank() {
        val out = File("build/verificador/verificacion_banco_${PromptBank.VERSION_PROMPT}.csv")
        out.parentFile.mkdirs()
        val rows = turns.map { t ->
            val v = verify(t)
            val numeric = StepVerifier.finalAnswerBaseline(t.text, t.estructura)
            val withForm = StepVerifier.finalAnswerBaseline(t.text, t.estructura, t.forma)
            listOf(t.item.id, "${t.i + 1}", v.verdict.orEmpty(), v.firstError.orEmpty(), "${v.unverifiedBeforeError}",
                numeric.verdict.orEmpty(), numeric.firstError.orEmpty(), withForm.verdict.orEmpty(), withForm.firstError.orEmpty())
                .joinToString(",")
        }
        out.writeText((listOf("prompt_id,turno_numero,verificador_veredicto,verificador_primer_error,pasos_previos_sin_verificar," +
            "base_numerica_veredicto,base_numerica_primer_error,base_forma_veredicto,base_forma_primer_error") + rows).joinToString("\n") + "\n")
        assertEquals(37, out.readLines().size)
    }

    // ---------------------------------------------------------------- expresiones
    private fun value(text: String): Num = Expressions.eval(assertNotNullAndGet(Expressions.parse(text))).single()
    private fun <T> assertNotNullAndGet(x: T?): T { assertNotNull(x); return x!! }

    @Test fun parsesTheNotationOfTheBank() {
        assertEquals(Num.Exact(Rational.of(12)), value("(-2)² - 4(1)(-2)"))
        assertEquals(Num.Exact(Rational.of(52_000_000)), value("5.2 × 10⁷"))
        assertEquals(Num.Exact(Rational.of(3, 4)), value("3 × 1/4"))
        assertEquals(Num.Exact(Rational.of(35)), value("C(7,3)"))
        assertEquals(Num.Exact(Rational.of(90)), value("P(10,2)"))
        assertEquals(Num.Exact(Rational.of(15)), value("6!/(2! × 4!)"))
        assertEquals(Num.Exact(Rational.of(1786, 10000)), value("17.86 %"))
        assertEquals(Num.Exact(Rational.of(24)), value("$24"))
        assertEquals(Num.Exact(Rational.of(381_37, 100)), value("381.37 cm³"))
        assertEquals(Num.Exact(Rational.of(8)), value("√(10² - 6²)"))
        assertTrue(sameValue(value("4√5 - 8"), value("(8 + 4√5)/(9 + 4√5)")))
        assertEquals(2, Expressions.eval(Expressions.parse("1 ± √3")!!).size)
        assertEquals(setOf('x'), Expressions.variables(Expressions.parse("x² - 5x + 6")!!))
    }

    @Test fun wordsAreNotExpressions() {
        listOf("V prisma", "cos θ", "sin ordenar", "ℝ", "[-4, +∞)", "g(-x)").forEach { assertNull(it, Expressions.parse(it)) }
    }

    @Test fun exactArithmeticAndRoundingTolerance() {
        assertEquals(value("0.3"), value("0.1 + 0.2"))
        assertTrue(sameValue(value("41.57"), value("24√3"), Expressions.roundingTolerance(Expressions.parse("41.57")!!)))
        assertFalse(sameValue(value("0.17"), value("0.2"), Expressions.roundingTolerance(Expressions.parse("0.17")!!)))
        assertEquals(0.00005, Expressions.roundingTolerance(Expressions.parse("17.86 %")!!), 1e-12)
    }

    // ---------------------------------------------------------------- pasos sueltos
    private fun steps(vararg lines: String, correct: String, forma: String = "") =
        StepVerifier.verify("Ejercicio: e\nRespuesta correcta: $correct\nDesarrollo del estudiante:\n" + lines.joinToString("\n"),
            Estructura(preguntas = false, n = lines.size), forma)

    @Test fun inequalitiesMustFlipWhenDividingByANegative() {
        assertEquals("2", steps("1) -2x + 5 > 11 → -2x > 6", "2) x > 6/(-2)", "Respuesta: x > -3", correct = "x < -3").firstError)
        assertEquals("correcto", steps("1) -2x + 5 > 11 → -2x > 6", "2) x < -3", "Respuesta: x < -3", correct = "x < -3").verdict)
        // Un paso sin nada que comprobar no se da por bueno.
        assertNull(steps("1) -2x > 6", "Respuesta: x < -3", correct = "x < -3").verdict)
    }

    @Test fun factorizationIsCheckedAsAnIdentity() {
        assertEquals("1", steps("1) x² - 5x + 6 = (x + 2)(x + 3)", "Respuesta: x = 2 o x = 3", correct = "x = 2 o x = 3").firstError)
        assertEquals("correcto", steps("1) x² - 5x + 6 = (x - 2)(x - 3)", "Respuesta: x = 3 o x = 2", correct = "x = 2 o x = 3").verdict)
    }

    @Test fun equivalentFormsAreAcceptedUnlessAFormIsRequired() {
        assertEquals("correcto", steps("1) 1/4 + 1/4 = 2/4", "Respuesta: 0.5", correct = "1/2").verdict)
        assertEquals("incorrecto", steps("1) 1/4 + 1/4 = 2/4", "Respuesta: 2/4", correct = "0.5", forma = StepVerifier.FORMA_DECIMAL).verdict)
        assertEquals("correcto", steps("1) 6/√2 × √2/√2 = 6√2/2", "Respuesta: 3√2", correct = "3√2", forma = StepVerifier.FORMA_DENOMINADOR_RACIONAL).verdict)
    }

    @Test fun proseStepsAreLeftToTheModel() {
        val v = steps("1) muevo el punto decimal hasta después del 4: 4.52", "Respuesta: 4.52 × 10⁻⁴", correct = "4.52 × 10⁻⁴")
        assertNull(v.verdict)
        assertEquals(StepStatus.NO_VERIFICABLE, v.steps.first().status)
    }

    @Test fun formsFollowTheCurriculumConventions() {
        val form = { answer: String, forma: String -> StepVerifier.hasForm(StepVerifier.answerOf(answer), forma) }
        assertTrue(form("4.52 × 10⁻⁴", StepVerifier.FORMA_NOTACION_CIENTIFICA))
        assertFalse(form("52 × 10⁶", StepVerifier.FORMA_NOTACION_CIENTIFICA))
        assertFalse(form("(8 + 4√5)/(9 + 4√5)", StepVerifier.FORMA_DENOMINADOR_RACIONAL))
        assertTrue(form("5√3/3", StepVerifier.FORMA_DENOMINADOR_RACIONAL))
        assertFalse(form("x = (2 ± √12)/2", StepVerifier.FORMA_RADICAL_SIMPLIFICADO))
        assertTrue(form("x = 1 ± √3", StepVerifier.FORMA_RADICAL_SIMPLIFICADO))
        assertTrue(form("y = (1/2)x", StepVerifier.FORMA_PENDIENTE_INTERCEPTO))
        assertFalse(form("y - 1 = (1/2)(x - 2)", StepVerifier.FORMA_PENDIENTE_INTERCEPTO))
        assertTrue(form("0.875", StepVerifier.FORMA_DECIMAL))
        assertFalse(form("7/8", StepVerifier.FORMA_DECIMAL))
    }

    // ---------------------------------------------------------------- T1-H (HybridTurn)
    @Test fun hybridTurnBuildsTheCommentTurnFromTheVerifier() {
        val t = turns.single { it.key == "media_inecuaciones t1" }
        val v = verify(t)
        assertEquals(HybridTurn.Mode.COMENTARIO, HybridTurn.mode(v))
        assertEquals(
            "Ejercicio: resuelve -2x + 5 > 11.\nRespuesta correcta: x < -3\nPaso con error (2): x > 6/(-2)\n" +
                "Motivo: este paso no se deduce del anterior: cambia las soluciones: antes la solución era x < -3 y con " +
                "este paso queda x > -3",
            HybridTurn.commentTurn(t.text, t.estructura.preguntas, v),
        )
        // Motivo v1 (sin los valores), para comparar versiones.
        assertTrue(HybridTurn.commentTurn(t.text, t.estructura.preguntas, v, withDetail = false)
            .endsWith("\nMotivo: este paso no se deduce del anterior: cambia las soluciones"))
        val q = turns.single { it.key == "multiturno_razones_trigonometricas t2" }
        val vq = verify(q)
        assertTrue(HybridTurn.commentTurn(q.text, true, vq).contains("\nPregunta con error (b): adyacente = √(15² - 9²) = 12; cos θ = 15/12 = 1.25\n"))
        // Sin códigos internos del banco en el motivo.
        val f = turns.single { it.key == "corta_notacion_cientifica_forma t1" }
        assertFalse(HybridTurn.commentTurn(f.text, false, verify(f)).contains("notacion_cientifica"))
    }

    /**
     * v4: el turno de corrección lleva lo que tenía el estudiante (la línea anterior; en las preguntas no), lo que obtuvo
     * con error y el ancla del verificador según el tipo de error. Sin el enunciado, la respuesta correcta completa ni el
     * motivo.
     */
    @Test fun correctionTurnSendsWhatTheStudentHadAndObtainedWithTheAnchor() {
        fun correction(key: String) = turns.single { it.key == key }.let { HybridTurn.correctionTurn(it.text, it.estructura.preguntas, verify(it)) }
        // El paso cambia las soluciones: la solución que se debe conservar.
        assertEquals("Tenía: -2x > 11 - 5 → -2x > 6\nObtuvo (con error): x > 6/(-2)\nLa solución debe seguir siendo x < -3.",
            correction("media_inecuaciones t1"))
        // Cuenta falsa: cuánto da la cuenta.
        assertEquals("Obtuvo (con error): (-3) × (-4) = -12\n(-3) × (-4) da 12.", correction("multiturno_signos_enteros t1"))
        // Identidad falsa: sin ancla y, en el paso 1, sin «Tenía».
        assertEquals("Obtuvo (con error): x² - 5x + 6 = (x + 2)(x + 3)", correction("media_factoreo_cuadratica t1"))
        // Respuesta final distinta: la respuesta correcta.
        assertEquals("Tenía: 8 - 2 = 6; 6 × 3 = 18\nObtuvo (con error): 18\nLa respuesta correcta es 2.",
            correction("corta_operaciones_enteros t1"))
        // Forma exigida.
        assertEquals("Tenía: 52000000 = 52 × 10⁶\nObtuvo (con error): 52 × 10⁶\n" +
            "Se pide la respuesta en notación científica, con la parte decimal entre 1 y 10.", correction("corta_notacion_cientifica_forma t1"))
        // Preguntas: solo la respuesta con error.
        assertEquals("Obtuvo (con error): adyacente = √(15² - 9²) = 12; cos θ = 15/12 = 1.25\nLa respuesta correcta es 0.8.",
            correction("multiturno_razones_trigonometricas t2"))
        val commented = turns.map { it to verify(it) }.filter { HybridTurn.mode(it.second) == HybridTurn.Mode.COMENTARIO }
        assertEquals(17, commented.size)
        val anchored = commented.count { (t, v) ->
            val c = HybridTurn.correctionTurn(t.text, t.estructura.preguntas, v)
            assertFalse(t.key, listOf("Ejercicio:", "Respuesta correcta:", "Motivo:", "Contexto:", "Desarrollo", "1)", "Respuesta: ", "antes la solución").any { it in c })
            assertTrue(t.key, Regex("""^(Tenía: \S.*\n)?Obtuvo \(con error\): \S""").containsMatchIn(c))
            // La v7 habla en primera persona y rotula la pista.
            val v7 = HybridTurn.correctionTurn(t.text, t.estructura.preguntas, v, PromptBank.VersionComentario.V7)
            assertTrue(t.key, "Obtuve (con error): " in v7 && "estudiante" !in v7)
            assertEquals(t.key, StepVerifier.anchor(v) != null, "\nPista: " in v7)
            StepVerifier.anchor(v) != null
        }
        assertEquals("todos menos las dos identidades (factoreo y paridad)", 15, anchored)
    }

    /** F5: gramática del comentario sin LaTeX ni llaves (como la de T2), pero con «<» y «>». */
    @Test fun commentGrammarWithoutLatexKeepsInequalities() {
        val g = Regex(OutputGrammar.forCommentNoLatex().regex)
        assertTrue(g.matches("x < -3"))
        assertTrue(g.matches("7 × 1.6 = 11.2 cm. La respuesta correcta es 0.8."))
        listOf("\$x < 3\$", "\\frac{1}{2}", "{x}", "[1, 2]", "**x**", "a\nb").forEach { assertFalse(it, g.matches(it)) }
        val gbnf = OutputGrammar.forCommentNoLatex().gbnf
        assertTrue(gbnf.startsWith("root ::= char{1,${OutputGrammar.COMENTARIO_MAX_CHARS}}"))
        // El parser de GBNF de llama.cpp solo acepta los escapes \x \u \U \t \r \n \\ \" \[ \]: «\{» invalida la
        // gramática (la corrida del 2026-11-08 20:07 falló en los 34 comentarios por eso).
        val clase = gbnf.substringAfter("char ::= ")
        assertEquals("char ::= [^\"\\\\\\x7F\\x00-\\x1F*#`\${}\\[\\]]", "char ::= $clase")
        Regex("""\\(.)""").findAll(clase).forEach { assertTrue("escape \\${it.groupValues[1]}", it.groupValues[1] in listOf("x", "\\", "\"", "[", "]")) }
    }

    /** F5: R-GD03 y R-GD04 de T2, adaptados a una corrección (en evaluación, no se aplican al texto que se muestra). */
    @Test fun commentGuardrailRejectsDenialsLatexAndCutOutputs() {
        assertNull(HybridTurn.guardrail("x < -3", truncated = false))
        assertNull(HybridTurn.guardrail("El resultado correcto es 12.", truncated = false))
        assertNull(HybridTurn.guardrail("La respuesta correcta es 0.8.", truncated = false))
        assertNull(HybridTurn.guardrail("7 × 1.6 = 11.2 cm, no 10.2.", truncated = false))
        assertNull(HybridTurn.guardrail("2x = 36 no es correcto. Si x = 12, entonces 12 + 24 = 36.", truncated = false))
        assertNull(HybridTurn.guardrail("El error es al reescribir (-x)³. Correcto es -x³.", truncated = false))
        assertEquals("R-GD03", HybridTurn.guardrail("Correcto. La igualdad es correcta.", truncated = false))
        listOf(
            "Correcto: x^2 - 5x + 6 = (x + 2)(x + 3)",
            "La igualdad es correcta. Se aplicó bien la factorización.",
            "Tu ecuación está correcta. Solo aplica la forma y = mx + b.",
            "El resultado está correcto en notación científica. No requiere corrección.",
            "Comentario: el error está en el paso 2.",
            "La solución es \$x < -3\$.",
        ).forEach { assertEquals(it, "R-GD03", HybridTurn.guardrail(it, truncated = false)) }
        assertEquals("R-GD04", HybridTurn.guardrail("Para corregirlo, multiplica el numerador y el", truncated = true))
    }

    /** Comprobación de la corrección del SLM con el verificador (t1h_comentario_v4). */
    @Test fun checkCorrectionReverifiesTheCorrectedLine() {
        fun check(key: String, correction: String) = turns.single { it.key == key }.let {
            StepVerifier.checkCorrection(it.text, it.estructura, it.forma, verify(it), correction)
        }
        assertEquals(true, check("media_inecuaciones t1", "x < 6/(-2)"))
        assertEquals(true, check("media_inecuaciones t1", "Al dividir por -2 se invierte la desigualdad: x < -3"))
        assertEquals("repite el error", false, check("media_inecuaciones t1", "x > 6/(-2)."))
        assertEquals(false, check("media_inecuaciones t1", "x > -3"))
        assertEquals(true, check("multiturno_signos_enteros t1", "(-3) × (-4) = 12"))
        assertEquals(false, check("multiturno_signos_enteros t1", "(-3) × (-4) = -7"))
        assertEquals(true, check("media_factoreo_cuadratica t1", "x² - 5x + 6 = (x - 2)(x - 3)"))
        assertEquals(true, check("corta_operaciones_enteros t1", "2"))
        assertEquals(true, check("corta_notacion_cientifica_forma t1", "5.2 × 10⁷"))
        assertEquals("vale lo mismo, pero sin la forma", false, check("corta_notacion_cientifica_forma t1", "52 × 10⁶"))
        assertEquals(true, check("multiturno_razones_trigonometricas t2", "adyacente = 12; cos θ = 12/15 = 0.8"))
        assertEquals(false, check("multiturno_razones_trigonometricas t2", "cos θ = 9/15 = 0.6"))
        assertNull("prosa", check("media_inecuaciones t1", "Revisa el signo de la desigualdad."))
        // Sistema: repetir la ecuación errónea sin la línea de la que sale no pasa, porque debe conservar x = 15.
        assertEquals(false, check("razonamiento_sistema_ecuaciones t1", "6x + 50 = 80 → 6x = 30 → x = 5"))
        assertEquals(true, check("razonamiento_sistema_ecuaciones t1", "4x + 50 - 2x = 80 → 2x + 50 = 80"))
        // Una oración con la cuenta y otra con la explicación: se comprueba la cuenta.
        assertEquals(true, check("multiturno_signos_enteros t1", "(-3) × (-4) = 12. El producto de dos números negativos es positivo."))
        assertEquals("eco en la primera oración", false, check("corta_operaciones_enteros t1", "18. El error está en la multiplicación."))
        // Contraste final y «x» como multiplicación.
        assertEquals(true, check("media_semejanza_thales t1", "Error en el cálculo. 7 × 1.6 = 11.2, no 10.2."))
        assertEquals(true, check("media_semejanza_thales t1", "La razón es 8/5 = 1.6. 7 x 1.6 = 11.2 cm."))
        assertEquals(false, check("media_semejanza_thales t1", "7 x 1.6 = 10.2 cm"))
        // Si es falsa, se muestra un texto del verificador.
        val t = turns.single { it.key == "media_inecuaciones t1" }
        val (c, shown) = HybridTurn.checkedComment(t.text, t.estructura, t.forma, verify(t), "x > -3")
        assertEquals(HybridTurn.Check.FALSA, c)
        assertEquals("Revisa esta línea: x > 6/(-2). Debe seguir siendo x < -3.", shown)
        assertEquals(HybridTurn.Check.VERIFICADA to "x < -3", HybridTurn.checkedComment(t.text, t.estructura, t.forma, verify(t), "x < -3"))
        // v8: el guardrail va antes de la comprobación; un comentario cortado o que niega el error no se muestra.
        val fallback = "Revisa esta línea: x > 6/(-2). Debe seguir siendo x < -3."
        assertEquals(HybridTurn.Check.RGD04 to fallback,
            HybridTurn.checkedComment(t.text, t.estructura, t.forma, verify(t), "x < -3 porque al dividir", applyGuardrail = true, truncated = true))
        assertEquals(HybridTurn.Check.RGD03 to fallback,
            HybridTurn.checkedComment(t.text, t.estructura, t.forma, verify(t), "Correcto: x > -3", applyGuardrail = true))
        assertEquals(HybridTurn.Check.VERIFICADA to "x < -3",
            HybridTurn.checkedComment(t.text, t.estructura, t.forma, verify(t), "x < -3", applyGuardrail = true))
        assertTrue(PromptBank.VersionComentario.V8.guardrail && !PromptBank.VersionComentario.V5.guardrail)
    }

    /**
     * Coma decimal en la corrección (FINDINGS-latencia-calidad-slm.md §2g, punto 3): Bonsai 2 4B escribe «1,95» y el
     * verificador, que lee el punto del banco, la dejaba sin comprobar. Casos tomados de las corridas de la v8.
     */
    @Test fun checkCorrectionReadsTheSpanishDecimalComma() {
        fun check(key: String, correction: String) = turns.single { it.key == key }.let {
            StepVerifier.checkCorrection(it.text, it.estructura, it.forma, verify(it), correction)
        }
        assertEquals("1.95", StepVerifier.decimalPoint("1,95"))
        assertEquals("separador de miles", "52000000", StepVerifier.decimalPoint("52,000,000"))
        assertEquals("lista con espacio", "Luis = 12, Ana = 24", StepVerifier.decimalPoint("Luis = 12, Ana = 24"))
        assertEquals("un grupo se lee como decimal", "4.520", StepVerifier.decimalPoint("4,520"))
        assertEquals(true, check("corta_propiedad_distributiva t1", "3 × (2/5 + 1/4) = 3 × (0,4 + 0,25) = 3 × 0,65 = 1,95."))
        assertEquals(true, check("media_semejanza_thales t1", "La razón es 8/5 = 1,6. 7 × 1,6 = 11,2 cm."))
        // Antes salía falsa (la segunda oración es prosa); desde la rama feature/verificador-ancla-contradicciones la
        // prosa aritmética se lee como símbolos: ver checkCorrectionUsesTheAnchorAndRejectsContradictions.
        assertEquals(true, check("media_semejanza_thales t1", "La razón es 8/5 = 1,6. Multiplicando 7 por 1,6 se obtiene 11,2 cm."))
        assertEquals(true, check("media_semejanza_thales t1", "La razón es 8/5 = 1.6. Multiplicando 7 por 1.6 se obtiene 11.2 cm."))
        assertEquals(true, check("corta_notacion_cientifica_forma t1", "5,2 × 10⁷"))
        assertEquals("la cuenta está mal: 4,52 × 10⁻³ = 0,00452", false, check("corta_notacion_cientifica t1", "4,52 × 10⁻³ = 0,000452"))
        assertEquals("con punto, como antes", true, check("corta_notacion_cientifica_forma t1", "5.2 × 10⁷"))
    }

    /**
     * Errores del verificador en los dos sentidos (reverificacion_coma_decimal_2026-11-15, rúbrica): aceptaba correcciones
     * falsas de Gemma y rechazaba la de Thales en prosa de Bonsai 2 4B. Textos tomados de las corridas de la v8.
     */
    @Test fun checkCorrectionUsesTheAnchorAndRejectsContradictions() {
        fun check(key: String, correction: String) = turns.single { it.key == key }.let {
            StepVerifier.checkCorrection(it.text, it.estructura, it.forma, verify(it), correction)
        }
        // Identidad falsa: la cadena de igualdades es cierta, pero termina en el error del estudiante.
        assertEquals("repite el error por otro camino", false,
            check("multiturno_funcion_cuadratica t2", "g(-x) = (-(-x))³ - 4 = (x)³ - 4 = x³ - 4."))
        assertEquals(true, check("multiturno_funcion_cuadratica t2", "g(-x) = (-x)³ - 4 = -x³ - 4"))
        assertEquals(true, check("media_factoreo_cuadratica t1", "x² - 5x + 6 = (x - 2)(x - 3)"))
        // Contradicción: una oración da 0.75 y otra afirma 0.8.
        assertEquals("se contradice", false, check("multiturno_razones_trigonometricas t2",
            "adyacente = √(15² - 9²) = 12. cos θ = 9/12 = 0.75. La respuesta correcta es 0.8."))
        assertEquals(true, check("multiturno_razones_trigonometricas t2", "adyacente = 12. cos θ = 12/15 = 0.8."))
        // Repetir el paso erróneo y agregar la respuesta correcta no lo corrige.
        assertEquals(false, check("multiturno_signos_enteros t1", "(-3) × (-4) = -12. La respuesta correcta es 12."))
        // Cuenta cierta pero ajena al paso: no llega al ancla (3 × (2/5 + 1/4) vale 1.95).
        assertEquals(false, check("corta_propiedad_distributiva t1", "2/5 + 1/4 = 0.65"))
        assertEquals(true, check("corta_propiedad_distributiva t1", "3 × (2/5 + 1/4) = 3 × 2/5 + 3 × 1/4"))
        // Prosa aritmética.
        assertEquals("7 × 1,6 = 11,2 cm", StepVerifier.proseMath("Multiplicando 7 por 1,6 se obtiene 11,2 cm"))
        assertEquals("12 / 15 = 0.8", StepVerifier.proseMath("dividiendo 12 entre 15 da 0.8"))
        assertEquals(true, check("media_semejanza_thales t1", "Multiplicando 7 por 1,6 se obtiene 11,2 cm."))
        assertEquals(false, check("media_semejanza_thales t1", "Multiplicando 7 por 1,6 se obtiene 10,2 cm."))
    }

    /** Segunda ronda (reverificacion_ancla_2026-11-22, §2 «Quedan sin resolver»): textos de las corridas de la v8. */
    @Test fun checkCorrectionHandlesTheRemainingPatterns() {
        fun check(key: String, correction: String) = turns.single { it.key == key }.let {
            StepVerifier.checkCorrection(it.text, it.estructura, it.forma, verify(it), correction)
        }
        // Cambia un valor del paso que estaba bien (el adyacente es 12).
        assertEquals(false, check("multiturno_razones_trigonometricas t2", "Adyacente = 9; cos θ = 0.8."))
        assertEquals(false, check("multiturno_razones_trigonometricas t2", "El adyacente es 9. El coseno de la ángulo es 0.8."))
        assertEquals(true, check("multiturno_razones_trigonometricas t2", "El adyacente es 12. cos θ = 12/15 = 0.8."))
        assertEquals("cada valor con su nombre", true, check("multiturno_razones_trigonometricas t2", "Adyacente = 12, cos θ = 0.8."))
        // Una cuenta llega otra vez al resultado erróneo y se fuerza el correcto.
        assertEquals(false, check("corta_operaciones_enteros t1", "8 - 2 = 6; 6 × 3 = 18; 18 - 16 = 2"))
        assertEquals(true, check("corta_operaciones_enteros t1", "2 × 3 = 6; 8 - 6 = 2"))
        // Sistema: la solución del ancla y la otra incógnita de la respuesta correcta.
        assertEquals(true, check("razonamiento_sistema_ecuaciones t1", "x = 15"))
        assertEquals(true, check("razonamiento_sistema_ecuaciones t1", "x = 15; y = 10"))
        assertEquals(true, check("razonamiento_sistema_ecuaciones t1", "y = 10. Sustituyendo x=15: 4(15) + 2(10) = 60 + 20 = 80."))
        assertNotEquals("y = 20 no es de la respuesta correcta", true, check("razonamiento_sistema_ecuaciones t1", "x = 15; y = 20"))
        assertNull("sin la solución del ancla", check("razonamiento_sistema_ecuaciones t1", "y = 10"))
        assertEquals(false, check("razonamiento_sistema_ecuaciones t1", "6x + 50 = 80 → 6x = 30 → x = 5"))
        // Planteo: la respuesta final ya era correcta; repetirla no corrige el paso.
        assertNotEquals(true, check("razonamiento_planteo_ecuacion t1", "x = 12"))
        // Número suelto con ancla de cuenta.
        assertEquals(true, check("multiturno_signos_enteros t1", "12"))
        assertEquals(false, check("multiturno_signos_enteros t1", "-12"))
        // Identidad sin verificar la línea: decide el ancla.
        assertEquals(true, check("multiturno_funcion_cuadratica t2", "g(-x) = -x³ - 4"))
        assertEquals(false, check("multiturno_funcion_cuadratica t2", "g(x) = x³ - 4"))
        // sqrt(3).
        assertEquals(true, check("razonamiento_formula_general t1", "x = 1 + sqrt(3) o x = 1 - sqrt(3)"))
    }

    @Test fun hybridResponseIsReadLikeAT1Response() {
        turns.forEach { t ->
            val v = verify(t)
            val parsed = VerdictParser.parse(HybridTurn.response(v, "Comentario."))
            if (v.decided) {
                assertTrue(t.key, parsed.strictJsonValid)
                assertEquals(t.key, v.verdict, parsed.verdict)
                // El primer ok=false es el paso del error (lo lee evaluar_veredictos.py).
                val first = parsed.pasos.indexOfFirst { !it.ok }
                assertEquals(t.key, v.firstError, if (first < 0) null else if (t.estructura.preguntas) "${'a' + first}" else "${first + 1}")
            }
        }
        assertEquals(HybridTurn.Mode.RESPALDO_T1, HybridTurn.mode(verify(turns.single { it.key == "razonamiento_pitagoras t1" })))
        assertEquals(HybridTurn.Mode.SIN_SLM, HybridTurn.mode(verify(turns.single { it.key == "corta_racionales_decimal t1" })))
    }

    @Test fun commentInstructionIsTheApprovedText() {
        assertEquals(
            "Eres docente de matemáticas de colegio. Responde siempre en español.\n" +
                "Recibes el ejercicio, su respuesta correcta, el paso del estudiante que tiene el error y el motivo del error.\n" +
                "Escribe un comentario de máximo 40 palabras: di en qué paso está el error, qué hizo mal el estudiante y cómo se hace bien. " +
                "Usa solo los números del ejercicio, del paso y de la respuesta correcta.",
            PromptBank.INSTRUCCION_COMENTARIO_V1,
        )
        // v2: solo cambia la última frase, que admite los números del motivo.
        assertEquals(
            PromptBank.INSTRUCCION_COMENTARIO_V1.replace("del paso y de la respuesta", "del paso, del motivo y de la respuesta"),
            PromptBank.INSTRUCCION_COMENTARIO_V2,
        )
        // v5: describe el turno y fija 40 palabras (PLAN-prompt-correccion.md, PC-D11).
        assertTrue(PromptBank.INSTRUCCION_COMENTARIO_V5.endsWith("Máximo 40 palabras, en texto plano, sin LaTeX."))
        // v6 (2026-11-08): la menor cantidad de caracteres, en palabras completas, con tope de 20 palabras.
        assertTrue(PromptBank.INSTRUCCION_COMENTARIO_V6.length < PromptBank.INSTRUCCION_COMENTARIO_V5.length * 2 / 3)
        // v7 (2026-11-08): primera persona, «con error» y la pista.
        assertEquals(
            "Docente de matemáticas. Responde en español.\n" +
                "Corrige lo que obtuve con error; usa la pista si la hay. Solo la corrección: máximo 20 palabras, texto plano, sin LaTeX.",
            PromptBank.INSTRUCCION_COMENTARIO_V7,
        )
        assertFalse("estudiante" in PromptBank.INSTRUCCION_COMENTARIO_V7)
        // Vigente: la v5 (PC-D18).
        assertEquals(PromptBank.VersionComentario.V8, PromptBank.COMENTARIO)
        assertEquals(PromptBank.INSTRUCCION_COMENTARIO_V5, PromptBank.INSTRUCCION_COMENTARIO)
        assertEquals("t1h_comentario_v8", PromptBank.VERSION_COMENTARIO)
        assertEquals("v9_formas_equivalentes_sin_ejemplo+t1h_comentario_v8", HybridTurn.VERSION_PROMPT)
        // v8: el prompt y el turno de la v5, con la gramática sin LaTeX, 50 tokens y el muestreo del contrato de T2.
        val v8 = PromptBank.VersionComentario.V8
        val v5 = PromptBank.VersionComentario.V5
        assertEquals(v5.instruccion, v8.instruccion)
        assertEquals(v5.rotulo, v8.rotulo)
        assertTrue(v8.gramaticaSinLatex && !v5.gramaticaSinLatex)
        assertEquals(50, v8.maxTokens)
        assertEquals(ec.edu.ucuenca.tesis.edge.slm.Sampling(temperature = 0.2, topK = 40, topP = 0.95), v8.muestreo)
        assertNull(v5.muestreo)
        assertEquals(PromptBank.VersionComentario.V7, PromptBank.VersionComentario.of("v7"))
        assertEquals(PromptBank.VersionComentario.V4, PromptBank.VersionComentario.of("t1h_comentario_v4"))
        val comment = Regex(OutputGrammar.forComment().regex)
        assertTrue(comment.matches("Existe un error en el paso 2: al dividir entre -2 se invierte la desigualdad."))
        assertFalse(comment.matches("{\"comentario\":\"x\"}"))
        assertFalse(comment.matches("a\nb"))
        assertFalse("sin Markdown", comment.matches("El error está en el **paso 1**."))
        assertTrue(OutputGrammar.forComment().gbnf.startsWith("root ::= char{1,${OutputGrammar.COMENTARIO_MAX_CHARS}}"))
    }

    @Test fun linesInTwoVariablesAreComparedAsEquations() {
        val a = StepVerifier.answerOf("y = 2x + 1")
        assertEquals(true, StepVerifier.compare(StepVerifier.answerOf("y - 3 = 2x - 2"), a))
        assertEquals(false, StepVerifier.compare(StepVerifier.answerOf("y = 2x - 1"), a))
        assertTrue(Expressions.parse("y") is Expr.Variable)
    }

    // ---------------------------------------------------------------- motivo v2
    /**
     * El motivo v2 empieza igual que el v1 y le agrega los valores que el verificador ya calculó; la cuenta del motivo
     * es la correcta (FINDINGS-latencia-calidad-slm.md). Los turnos con error conceptual o de forma no tienen valores
     * que agregar.
     */
    @Test fun motivoV2AddsTheValuesTheVerifierComputed() {
        val commented = turns.map { it to verify(it) }.filter { HybridTurn.mode(it.second) == HybridTurn.Mode.COMENTARIO }
        assertEquals(17, commented.size)
        commented.forEach { (t, v) ->
            val v1 = StepVerifier.errorReason(v, withDetail = false)!!
            val v2 = StepVerifier.errorReason(v)!!
            assertTrue(t.key, v2.startsWith(v1))
        }
        fun motivo(key: String) = StepVerifier.errorReason(verify(turns.single { it.key == key }))
        assertEquals("7 × 1.6 = 10.2 cm no es cierto: 7 × 1.6 vale 11.2, no 10.2", motivo("media_semejanza_thales t1"))
        assertEquals("3 × (2/5 + 1/4) = 3 × 2/5 + 1/4 no es cierto: 3 × (2/5 + 1/4) vale 1.95, no 1.45",
            motivo("corta_propiedad_distributiva t1"))
        assertEquals(
            "este paso no se deduce del anterior: cambia las soluciones: antes la solución era x < -3 y con este paso queda x > -3",
            motivo("media_inecuaciones t1"),
        )
        // Respuesta final distinta: el valor del estudiante y el correcto.
        val final = steps("1) 2 + 3 = 5", "Respuesta: 6", correct = "5")
        assertEquals("la respuesta no coincide con la correcta: el estudiante obtuvo 6 y la respuesta correcta es 5",
            StepVerifier.errorReason(final))
        // Valores que no son decimales exactos.
        assertEquals("1/3", StepVerifier.show(Num.Exact(Rational.of(1, 3))))
        assertEquals("≈ 1.4142", StepVerifier.show(Num.Approx(kotlin.math.sqrt(2.0))))
        assertEquals("1 o -2", StepVerifier.show(listOf(Num.of(1), Num.of(-2))))
    }

    /**
     * Plan de corrida del banco v9 para el arnés exploratorio del PC (tools/pc_banco_litertlm.py): por turno, el texto y
     * la gramática de T1, el modo de T1-H, la respuesta del verificador y el turno del comentario con el motivo v1 y v2
     * y el de corrección (v4).
     * El arnés no reimplementa la lógica de la app: la lee de aquí.
     */
    @Test fun exportsTheRunPlanForThePcHarness() {
        val out = File("build/pc/plan_banco_${PromptBank.VERSION_PROMPT}.jsonl")
        out.parentFile.mkdirs()
        val comment = OutputGrammar.forComment()
        fun js(s: String) = kotlinx.serialization.json.JsonPrimitive(s)
        val header = kotlinx.serialization.json.JsonObject(mapOf(
            "tipo" to js("encabezado"),
            "version_prompt_t1" to js(PromptBank.VERSION_PROMPT),
            "version_prompt_t1h_v1" to js("${PromptBank.VERSION_PROMPT}+t1h_comentario_v1"),
            "version_prompt_t1h_v2" to js("${PromptBank.VERSION_PROMPT}+t1h_comentario_v2"),
            "version_prompt_t1h_v4" to js("${PromptBank.VERSION_PROMPT}+t1h_comentario_v4"),
            "version_prompt_t1h_v5" to js("${PromptBank.VERSION_PROMPT}+t1h_comentario_v5"),
            "version_prompt_t1h_v6" to js("${PromptBank.VERSION_PROMPT}+t1h_comentario_v6"),
            "version_prompt_t1h_v7" to js("${PromptBank.VERSION_PROMPT}+t1h_comentario_v7"),
            "version_prompt_t1h_v8" to js(HybridTurn.VERSION_PROMPT),
            "instruccion_t1" to js(PromptBank.INSTRUCCION_SISTEMA),
            "instruccion_comentario_v1" to js(PromptBank.INSTRUCCION_COMENTARIO_V1),
            "instruccion_comentario_v2" to js(PromptBank.INSTRUCCION_COMENTARIO_V2),
            "instruccion_comentario_v4" to js(PromptBank.INSTRUCCION_COMENTARIO_V4),
            "instruccion_comentario_v5" to js(PromptBank.INSTRUCCION_COMENTARIO_V5),
            "instruccion_comentario_v6" to js(PromptBank.INSTRUCCION_COMENTARIO_V6),
            "instruccion_comentario_v7" to js(PromptBank.INSTRUCCION_COMENTARIO_V7),
            "instruccion_comentario_v8" to js(PromptBank.VersionComentario.V8.instruccion),
            // Ajustes de la v8 que el arnés aplica con --modo t1h_v8 (si no se dan otros).
            "tokens_comentario_v8" to js("${PromptBank.VersionComentario.V8.maxTokens}"),
            "muestreo_comentario_v8" to js(PromptBank.VersionComentario.V8.muestreo!!.let { "${it.temperature},${it.topK},${it.topP}" }),
            "gramatica_comentario_v8" to js("sin_latex"),
            "regex_comentario" to js(comment.regex),
            "regex_comentario_sin_latex" to js(OutputGrammar.forCommentNoLatex().regex),
            "comentario_correcto" to js(HybridTurn.COMENTARIO_CORRECTO),
            "warmup" to js(PromptBank.warmup.turnos.first()),
        ))
        val rows = turns.map { t ->
            val v = verify(t)
            val mode = HybridTurn.mode(v)
            val c = OutputGrammar.forEstructura(t.estructura)
            kotlinx.serialization.json.JsonObject(mapOf(
                "tipo" to js("turno"),
                "prompt_id" to js(t.item.id),
                "turno_numero" to js("${t.i + 1}"),
                "estructura" to js(t.estructura.toString()),
                "turno" to js(t.text),
                "regex_t1" to js(c.regex),
                "modo_t1h" to js(mode.label),
                "veredicto_verificador" to js(v.verdict.orEmpty()),
                "paso_error_verificador" to js(v.firstError.orEmpty()),
                "turno_comentario_v1" to js(if (mode == HybridTurn.Mode.COMENTARIO) HybridTurn.commentTurn(t.text, t.estructura.preguntas, v, false) else ""),
                "turno_comentario_v2" to js(if (mode == HybridTurn.Mode.COMENTARIO) HybridTurn.commentTurn(t.text, t.estructura.preguntas, v) else ""),
                "turno_comentario_v4" to js(if (mode == HybridTurn.Mode.COMENTARIO) HybridTurn.correctionTurn(t.text, t.estructura.preguntas, v, PromptBank.VersionComentario.V4) else ""),
                // v5: el mismo turno que la v4; solo cambia la instrucción.
                "turno_comentario_v5" to js(if (mode == HybridTurn.Mode.COMENTARIO) HybridTurn.correctionTurn(t.text, t.estructura.preguntas, v, PromptBank.VersionComentario.V5) else ""),
                // v6: anclas más cortas (PromptBank.ancla).
                "turno_comentario_v6" to js(if (mode == HybridTurn.Mode.COMENTARIO) HybridTurn.correctionTurn(t.text, t.estructura.preguntas, v, PromptBank.VersionComentario.V6) else ""),
                // v7: primera persona y la pista.
                "turno_comentario_v7" to js(if (mode == HybridTurn.Mode.COMENTARIO) HybridTurn.correctionTurn(t.text, t.estructura.preguntas, v, PromptBank.VersionComentario.V7) else ""),
                "turno_comentario_v8" to js(if (mode == HybridTurn.Mode.COMENTARIO) HybridTurn.correctionTurn(t.text, t.estructura.preguntas, v, PromptBank.VersionComentario.V8) else ""),
                // Respuesta de T1-H con un marcador en lugar del comentario (el arnés pone el del SLM, escapado en JSON).
                "respuesta_t1h" to js(HybridTurn.response(v, if (mode == HybridTurn.Mode.SIN_SLM) HybridTurn.COMENTARIO_CORRECTO else MARCADOR)),
            ))
        }
        out.writeText((listOf(header) + rows).joinToString("\n") { it.toString() } + "\n")
        assertEquals(37, out.readLines().size)
    }

    /**
     * EXPLORATORIO — comprueba con el verificador las correcciones de los CSV (del arnés del PC o de la app) que se copien a
     * build/pc/correcciones/ (StepVerifier.checkCorrection, como en la app) y escribe build/pc/correcciones/verificado/
     * con la columna `correccion` (verificada, falsa o no_comprobable). Se omite si la carpeta no existe.
     */
    @Test fun checksPcHarnessCorrections() {
        val dir = File("build/pc/correcciones")
        org.junit.Assume.assumeTrue("Sin CSV del arnés en $dir", dir.isDirectory)
        val byKey = turns.associateBy { "${it.item.id}|${it.i + 1}" }
        val out = File(dir, "verificado").apply { mkdirs() }
        dir.listFiles { f -> f.name.endsWith(".csv") }!!.forEach { csv ->
            val rows = csvRows(csv.readText())
            val head = rows.first()
            fun col(r: List<String>, name: String) = r.getOrElse(head.indexOf(name)) { "" }
            val lines = mutableListOf("prompt_id,turno_numero,repeticion,correccion,guardrail,comentario")
            // Tope de tokens del comentario de la corrida: «+tokens<N>» en version_prompt; si no, el de su versión del
            // comentario (la v8 usa 50); si no, el de la app.
            val label = rows.getOrNull(1)?.let { col(it, "version_prompt") }.orEmpty()
            val maxTokens = Regex("""\+tokens(\d+)""").find(label)?.groupValues?.get(1)?.toInt()
                ?: Regex("""t1h_comentario_v\d+""").find(label)?.value
                    ?.let { runCatching { PromptBank.VersionComentario.of(it).maxTokens }.getOrNull() }
                ?: ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine.COMMENT_MAX_TOKENS
            rows.drop(1).filter { col(it, "modo_t1") == HybridTurn.Mode.COMENTARIO.label }.forEach { r ->
                val t = byKey.getValue("${col(r, "prompt_id")}|${col(r, "turno_numero")}")
                // CSV del PC: columna comentario; CSV de la app: el comentario va dentro de respuesta_generada.
                val comment = if ("comentario" in head) col(r, "comentario") else
                    runCatching { kotlinx.serialization.json.Json.parseToJsonElement(col(r, "respuesta_generada"))
                        .let { ((it as kotlinx.serialization.json.JsonObject)["comentario"] as kotlinx.serialization.json.JsonPrimitive).content } }
                        .getOrDefault("")
                val result = when (StepVerifier.checkCorrection(t.text, t.estructura, t.forma, verify(t), comment)) {
                    true -> "verificada"
                    false -> "falsa"
                    null -> "no_comprobable"
                }
                val truncated = (col(r, "tokens_decode_motor").toIntOrNull() ?: 0) >= maxTokens
                lines += listOf(t.item.id, col(r, "turno_numero"), col(r, "repeticion"), result,
                    HybridTurn.guardrail(comment, truncated).orEmpty(), comment)
                    .joinToString(",") { "\"" + it.replace("\"", "\"\"") + "\"" }
            }
            File(out, csv.name).writeText(lines.joinToString("\n") + "\n")
        }
    }

    /** CSV con comillas (RFC 4180), suficiente para los CSV del arnés. */
    private fun csvRows(text: String): List<List<String>> {
        val rows = mutableListOf<List<String>>()
        var row = mutableListOf<String>()
        val field = StringBuilder()
        var quoted = false
        var i = 0
        while (i < text.length) {
            val ch = text[i]
            when {
                quoted && ch == '"' && text.getOrNull(i + 1) == '"' -> { field.append('"'); i++ }
                ch == '"' -> quoted = !quoted
                !quoted && ch == ',' -> { row += field.toString(); field.clear() }
                !quoted && (ch == '\n' || ch == '\r') -> {
                    if (ch == '\r' && text.getOrNull(i + 1) == '\n') i++
                    row += field.toString(); field.clear(); rows += row; row = mutableListOf()
                }
                else -> field.append(ch)
            }
            i++
        }
        if (field.isNotEmpty() || row.isNotEmpty()) { row += field.toString(); rows += row }
        return rows
    }

    private companion object { const val MARCADOR = "@@COMENTARIO@@" }
}

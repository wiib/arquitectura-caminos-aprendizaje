package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.core.GraphNavigator
import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import ec.edu.ucuenca.tesis.edge.core.KnowledgeTracing
import ec.edu.ucuenca.tesis.edge.core.TransitionType
import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.FeedbackCategory
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import ec.edu.ucuenca.tesis.edge.data.ExerciseBank
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackContext
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackDecisionModel
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackMode
import ec.edu.ucuenca.tesis.edge.feedback.VerificationGuardrails
import ec.edu.ucuenca.tesis.edge.feedback.VerificationInput
import ec.edu.ucuenca.tesis.edge.feedback.renderTemplate
import ec.edu.ucuenca.tesis.edge.metrics.VerdictParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Pruebas JVM de la lógica pura (paridad con tests/unit del motor Python). Ejecutar: ./gradlew test */
class EdgeCoreTest {

    private fun bundle(): LearningPathBundle =
        BundleJson.decodeFromString(LearningPathBundle.serializer(), File("src/main/assets/bundle_ecuaciones_9no.json").readText())

    // ---------------------------------------------------------------- Knowledge Tracing
    @Test fun knowledgeTracingMatchesPython() {
        assertEquals(0.74, KnowledgeTracing.newMastery(0.6, 1.0, 0), 1e-9)
        assertEquals(0.705, KnowledgeTracing.newMastery(0.6, 1.0, 1), 1e-9)
        assertEquals(0.39, KnowledgeTracing.newMastery(0.6, 0.0, 0), 1e-9)
    }

    // ---------------------------------------------------------------- Modelo de decisión
    @Test fun quickCorrectAnswerUsesDeterministicTemplate() {
        val d = FeedbackDecisionModel().decide(FeedbackContext(isCorrect = true, mastery = 0.74))
        assertEquals(FeedbackCategory.CORRECT_REINFORCEMENT, d.category)
        assertEquals(FeedbackMode.DETERMINISTIC_TEMPLATE, d.mode)
        assertEquals(0.088, d.personalizationScore, 0.001)
    }

    @Test fun misconceptionTriggersIntelligentFeedback() {
        val d = FeedbackDecisionModel().decide(
            FeedbackContext(isCorrect = false, mastery = 0.39, diagnosedMisconception = "SIGN_CHANGE_TRANSPOSITION_ERROR")
        )
        assertEquals(FeedbackCategory.MISCONCEPTION_REMEDIATION, d.category)
        assertEquals(FeedbackMode.INTELLIGENT, d.mode)
        assertEquals(0.713, d.personalizationScore, 0.001)
    }

    @Test fun disabledIntelligentModeForcesTemplate() {
        val d = FeedbackDecisionModel(intelligentEnabled = false)
            .decide(FeedbackContext(isCorrect = false, mastery = 0.1, diagnosedMisconception = "X", misconceptionRecurrence = 3))
        assertEquals(FeedbackMode.DETERMINISTIC_TEMPLATE, d.mode)
    }

    // ---------------------------------------------------------------- Guardrails de la verificación (v6)
    private fun verification(calc: String, ok: Boolean, comentario: String) = VerdictParser.parse(
        """{"pasos":[{"calc":"$calc","ok":$ok}],"comentario":"$comentario","veredicto":"${if (ok) "correcto" else "incorrecto"}"}"""
    )

    @Test fun coherentVerificationPasses() {
        val r = verification("7 ÷ 8 = 0.875", false, "En el paso 1 juntaste las cifras; el cálculo correcto es 7 ÷ 8 = 0.875.")
        val g = VerificationGuardrails.validate(r, studentCorrect = false)
        assertTrue(g.reason, g.passed)
    }

    /** v7: un comentario que llegó al tope de la gramática quedó cortado a la mitad; se muestra la plantilla. */
    @Test fun truncatedOutputFallsBack() {
        val cortado = "En el paso 1 juntaste las cifras " + "y ".repeat(OutputGrammar.COMENTARIO_MAX_CHARS)
        val r = verification("7 ÷ 8 = 0.875", false, cortado.take(OutputGrammar.COMENTARIO_MAX_CHARS))
        assertTrue(r.truncated)
        assertEquals("R-GD01", VerificationGuardrails.validate(r, studentCorrect = false).rule)
    }

    @Test fun verdictThatContradictsTheRubricFallsBack() {
        // El estudiante eligió la opción incorrecta, pero el modelo dice que está bien.
        val r = verification("7 ÷ 8 = 0.78", true, "Muy bien, dividiste el numerador para el denominador.")
        assertEquals("R-GD07", VerificationGuardrails.validate(r, studentCorrect = false).rule)
    }

    @Test fun malformedOutputFailsTheFormat() {
        assertEquals("R-GD06", VerificationGuardrails.validate(VerdictParser.parse("Está incorrecto."), studentCorrect = false).rule)
    }

    @Test fun shortCommentFailsLength() {
        assertEquals("R-GD01", VerificationGuardrails.validate(verification("0.875", false, "Revisa."), studentCorrect = false).rule)
    }

    @Test fun insultFailsTone() {
        val r = verification("7 ÷ 8 = 0.875", false, "No seas tonto, el cálculo correcto es 7 ÷ 8 = 0.875.")
        assertEquals("R-GD03", VerificationGuardrails.validate(r, studentCorrect = false).rule)
    }

    @Test fun displayAddsTheCorrectCalculationWhenTheCommentOmitsIt() {
        val r = verification("7 ÷ 8 = 0.875", false, "En el paso 1 juntaste las cifras del numerador y del denominador")
        assertEquals(
            "En el paso 1 juntaste las cifras del numerador y del denominador. Cálculo correcto: 7 ÷ 8 = 0.875.",
            VerificationGuardrails.displayText(r),
        )
    }

    @Test fun displayDoesNotRepeatACalculationTheCommentAlreadyGives() {
        val comment = "En el paso 1 juntaste las cifras; el cálculo correcto es 7 ÷ 8 = 0.875."
        assertEquals(comment, VerificationGuardrails.displayText(verification("7÷8 = 0.875", false, comment)))
    }

    @Test fun correctAnswerShowsOnlyTheComment() {
        val r = verification("7 ÷ 8 = 0.875", true, "Correcto: dividiste 7 entre 8 y obtuviste 0.875.")
        assertEquals("Correcto: dividiste 7 entre 8 y obtuviste 0.875.", VerificationGuardrails.displayText(r))
    }

    @Test fun appSendsTheChoiceInTheBankTurnFormat() {
        val ex = ExerciseBank.parse(
            File("src/main/assets/ejercicios_prueba.json").readText(),
            PromptBank.parse(File("src/main/assets/banco_prompts_retroalimentacion.json").readText()),
        ).first { it.id == "corta_racionales_decimal" }
        val wrong = ex.artifact.payload.rubric!!.options.first { it.optionId == "opt_digits" }
        val input = VerificationInput.fromChoice(ex.artifact.payload, wrong)!!
        assertEquals(
            "Ejercicio: Convierte la fracción a número decimal. ¿Cuál es la expresión decimal de 7/8?\n" +
                "Respuesta correcta: 0.875\nDesarrollo del estudiante:\nRespuesta: 0.78",
            input.turno,
        )
        assertEquals("pasos:1", input.estructura.toString())
    }

    @Test fun templatesNeverShowRawPlaceholders() {
        assertEquals("Hola el paso anterior.", renderTemplate("Hola {desconocido}.", emptyMap()))
    }

    // ---------------------------------------------------------------- Navegación del grafo
    /** U6: el nodo de entrada sale del paquete, no de un identificador fijo. */
    @Test fun entryNodeOfSampleBundleIsTheConcept() {
        assertEquals("node_01_concept", GraphNavigator.entryNodeId(bundle()))
    }

    @Test fun entryNodeDoesNotDependOnNodeOrder() {
        val b = bundle()
        val shuffled = b.copy(nodes = b.nodes.sortedByDescending { it.nodeId })  // el refuerzo y el cierre van primero
        assertEquals("node_01_concept", GraphNavigator.entryNodeId(shuffled))
    }

    /** Un paquete del servidor usa node_01, node_02, …: con el identificador fijo se abría con todo bloqueado. */
    @Test fun entryNodeOfServerStyleIds() {
        val b = bundle()
        val ids = mapOf(
            "node_01_concept" to "node_03", "node_02_practice" to "node_01", "node_02_remediation" to "node_02",
            "node_03_advanced" to "node_04", "node_04_checkpoint" to "node_05",
        )
        val renamed = b.copy(
            nodes = b.nodes.map { it.copy(nodeId = ids.getValue(it.nodeId)) },
            edges = b.edges.map { it.copy(source = ids.getValue(it.source), target = ids.getValue(it.target)) },
        )
        assertEquals("node_03", GraphNavigator.entryNodeId(renamed))
    }

    @Test fun entryNodeFallsBackToFirstMainNodeOnACycle() {
        val b = bundle()
        val cyclic = b.copy(edges = b.edges + b.edges.first().copy(source = "node_04_checkpoint", target = "node_01_concept"))
        assertEquals("node_01_concept", GraphNavigator.entryNodeId(cyclic))
        val reordered = cyclic.copy(nodes = b.nodes.sortedByDescending { it.nodeId })
        assertEquals("node_04_checkpoint", GraphNavigator.entryNodeId(reordered))
    }

    @Test fun quickCorrectAnswerAccelerates() {
        val d = GraphNavigator(bundle()).decide("node_02_practice", 0.74, isCorrect = true)
        assertEquals(TransitionType.ACCELERATION, d.transition)
        assertEquals("node_03_advanced", d.nextNodeId)
    }

    @Test fun correctWithHintAdvancesNormally() {
        val d = GraphNavigator(bundle()).decide("node_02_practice", 0.705, isCorrect = true)
        assertEquals(TransitionType.STANDARD_ADVANCE, d.transition)
        assertEquals("node_04_checkpoint", d.nextNodeId)
    }

    @Test fun errorInjectsRemediationUpToMaxDepth() {
        val nav = GraphNavigator(bundle())
        assertEquals(TransitionType.REMEDIATION_INJECTED, nav.decide("node_02_practice", 0.39, false).transition)
        assertEquals(TransitionType.REMEDIATION_INJECTED, nav.decide("node_02_practice", 0.25, false).transition)
        val third = nav.decide("node_02_practice", 0.16, false)
        assertEquals(TransitionType.RETRY, third.transition)
        assertEquals(FeedbackCategory.GENERAL_ENCOURAGEMENT, third.recommendedCategory)
    }

    @Test fun allBundleTemplatesAreValidFallbacks() {
        // Cada plantilla interpolada debe ser, por sí misma, un respaldo que no muestre marcadores crudos.
        bundle().nodes.flatMap { it.artifacts }.forEach { art ->
            art.payload.templates.forEach { t ->
                val text = renderTemplate(t.rawText, art.payload.feedbackVariables + ("student_error" to "un detalle"))
                assertFalse("${t.templateId} deja marcadores", text.contains("{"))
            }
        }
    }
}

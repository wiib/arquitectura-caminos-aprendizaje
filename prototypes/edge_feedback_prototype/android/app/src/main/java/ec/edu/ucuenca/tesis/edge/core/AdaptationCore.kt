package ec.edu.ucuenca.tesis.edge.core

import ec.edu.ucuenca.tesis.edge.data.AssessmentRubric
import ec.edu.ucuenca.tesis.edge.data.FeedbackCategory
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round

/** Puerto de src/adaptation_engine/core/evaluator.py (RF-11): evaluación determinista contra la rúbrica. */
data class EvaluationScore(
    val isCorrect: Boolean,
    val rawScore: Double,
    val explanation: String,
    val diagnosedMisconception: String?,
    val errorSummary: String?,
)

object AssessmentEvaluator {
    fun evaluate(rubric: AssessmentRubric, selectedOptionId: String): EvaluationScore {
        val option = rubric.options.firstOrNull { it.optionId == selectedOptionId }
            ?: return EvaluationScore(false, 0.0, "Opción no válida.", "INVALID_OPTION_SELECTION", null)
        return EvaluationScore(
            isCorrect = option.isCorrect,
            rawScore = if (option.isCorrect) 1.0 else 0.0,
            explanation = option.explanation,
            diagnosedMisconception = if (option.isCorrect) null else option.misconceptionType,
            errorSummary = if (option.isCorrect) null else (option.errorSummary ?: option.explanation),
        )
    }
}

/** Puerto de knowledge_tracing.py (RF-15): suavizado exponencial con penalización por pistas. */
object KnowledgeTracing {
    const val ALPHA_BASE = 0.35
    const val HINT_PENALTY_FACTOR = 0.75

    fun newMastery(current: Double, score: Double, hintsUsed: Int): Double {
        val alpha = ALPHA_BASE * (if (hintsUsed > 0) HINT_PENALTY_FACTOR else 1.0)
        val m = current + alpha * (score - current)
        return round(max(0.0, min(1.0, m)) * 10_000) / 10_000
    }
}

enum class TransitionType { STANDARD_ADVANCE, REMEDIATION_INJECTED, ACCELERATION, RETRY, PATH_COMPLETED }

data class NavigationDecision(
    val transition: TransitionType,
    val nextNodeId: String?,
    val remediationDepth: Int,
    val recommendedCategory: FeedbackCategory?,
)

/**
 * Navegación simplificada del DAG (RF-16/RF-17), suficiente para el prototipo de retroalimentación.
 * La versión completa (pila de remediación, D_max = 2) está en graph_traversal.py / remediation_stack.py.
 */
class GraphNavigator(private val bundle: LearningPathBundle, private val maxRemediationDepth: Int = 2) {
    private var remediationDepth = 0

    companion object {
        /**
         * Nodo de entrada del camino (U6): el primero, en el orden del paquete, que no es de refuerzo y no recibe
         * aristas desde otro nodo que no sea de refuerzo. Se ignoran las aristas que salen de un refuerzo porque
         * vuelven a su nodo de origen y forman un ciclo (p. ej., práctica ↔ refuerzo). Si ningún nodo cumple la
         * regla se usa el primer nodo que no es de refuerzo y, en último caso, el primero del paquete.
         */
        fun entryNodeId(bundle: LearningPathBundle): String {
            require(bundle.nodes.isNotEmpty()) { "El camino no tiene nodos." }
            val remediation = bundle.nodes.filter { it.nodeType == "REMEDIATION" }.map { it.nodeId }.toSet()
            val reached = bundle.edges.filter { it.source !in remediation }.map { it.target }.toSet()
            val main = bundle.nodes.filter { it.nodeId !in remediation }
            return (main.firstOrNull { it.nodeId !in reached } ?: main.firstOrNull() ?: bundle.nodes.first()).nodeId
        }
    }

    fun decide(currentNodeId: String, mastery: Double, isCorrect: Boolean): NavigationDecision {
        val node = bundle.node(currentNodeId)
        val out = bundle.edges.filter { it.source == currentNodeId }

        if (node.nodeType == "REMEDIATION") {
            val back = out.firstOrNull { it.edgeType == "PREREQUISITE" }?.target
            return if (isCorrect) {
                NavigationDecision(TransitionType.STANDARD_ADVANCE, back, remediationDepth, null)
            } else {
                NavigationDecision(TransitionType.RETRY, currentNodeId, remediationDepth, null)
            }
        }

        val remediation = out.firstOrNull { it.edgeType == "REMEDIATION_BRANCH" && it.trigger?.matches(mastery) == true }
        if (!isCorrect && remediation != null) {
            return if (remediationDepth < maxRemediationDepth) {
                remediationDepth += 1
                NavigationDecision(TransitionType.REMEDIATION_INJECTED, remediation.target, remediationDepth, null)
            } else {
                // Remediación agotada: se recomienda ánimo y el estudiante reintenta (ver 05_feedback_decision_model §2.1).
                NavigationDecision(TransitionType.RETRY, currentNodeId, remediationDepth, FeedbackCategory.GENERAL_ENCOURAGEMENT)
            }
        }

        val acceleration = out.firstOrNull { it.edgeType == "ACCELERATION_SHORTCUT" && it.trigger?.matches(mastery) == true }
        if (isCorrect && acceleration != null) {
            remediationDepth = 0
            return NavigationDecision(TransitionType.ACCELERATION, acceleration.target, 0, null)
        }

        if (isCorrect || mastery >= node.masteryThreshold) {
            remediationDepth = 0
            val next = out.firstOrNull { it.edgeType == "PREREQUISITE" }?.target
            return if (next == null) NavigationDecision(TransitionType.PATH_COMPLETED, null, 0, null)
            else NavigationDecision(TransitionType.STANDARD_ADVANCE, next, 0, null)
        }
        return NavigationDecision(TransitionType.RETRY, currentNodeId, remediationDepth, null)
    }

    /**
     * Avance desde un nodo sin evaluación (solo lectura: explicación, analogía, ejemplo resuelto). Los caminos que
     * genera el servidor los tienen; el estudiante los marca leídos y sigue por el prerrequisito, como tras un acierto.
     * Un refuerzo de solo lectura vuelve a su nodo de origen.
     */
    fun advanceWithoutAssessment(currentNodeId: String): NavigationDecision {
        val out = bundle.edges.filter { it.source == currentNodeId }
        val next = out.firstOrNull { it.edgeType == "PREREQUISITE" }?.target
        if (bundle.node(currentNodeId).nodeType == "REMEDIATION") {
            return NavigationDecision(TransitionType.STANDARD_ADVANCE, next, remediationDepth, null)
        }
        remediationDepth = 0
        return if (next == null) NavigationDecision(TransitionType.PATH_COMPLETED, null, 0, null)
        else NavigationDecision(TransitionType.STANDARD_ADVANCE, next, 0, null)
    }
}

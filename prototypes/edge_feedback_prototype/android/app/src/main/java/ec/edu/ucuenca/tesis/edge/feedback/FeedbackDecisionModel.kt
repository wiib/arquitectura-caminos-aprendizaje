package ec.edu.ucuenca.tesis.edge.feedback

import ec.edu.ucuenca.tesis.edge.data.FeedbackCategory
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min

/** Puerto 1:1 de src/adaptation_engine/feedback/decision_model.py (RF-27, ADR-007). */
enum class FeedbackMode { DETERMINISTIC_TEMPLATE, INTELLIGENT }

data class FeedbackContext(
    val isCorrect: Boolean,
    val mastery: Double,
    val attemptNumber: Int = 1,
    val hintsUsed: Int = 0,
    val diagnosedMisconception: String? = null,
    val misconceptionRecurrence: Int = 0,
    val timeSpentSeconds: Int = 15,
    val expectedTimeSeconds: Int = 60,
    val recommendedCategory: FeedbackCategory? = null,
)

data class FeedbackDecision(
    val mode: FeedbackMode,
    val category: FeedbackCategory,
    val personalizationScore: Double,
    val rationale: List<String>,
)

data class DecisionWeights(
    val bias: Double = -1.6,
    val incorrect: Double = 1.4,
    val masteryGap: Double = 1.0,
    val extraAttempt: Double = 0.6,
    val hintUsed: Double = 0.3,
    val recurrentMisconception: Double = 1.2,
    val hasMisconception: Double = 0.5,
    val slowResponse: Double = 0.4,
    val quickCorrect: Double = -1.0,
)

class FeedbackDecisionModel(
    private val w: DecisionWeights = DecisionWeights(),
    private val threshold: Double = 0.60,
    private val intelligentEnabled: Boolean = true,
) {
    fun selectCategory(ctx: FeedbackContext): FeedbackCategory = when {
        ctx.recommendedCategory != null -> ctx.recommendedCategory
        ctx.isCorrect -> FeedbackCategory.CORRECT_REINFORCEMENT
        ctx.diagnosedMisconception != null -> FeedbackCategory.MISCONCEPTION_REMEDIATION
        ctx.attemptNumber <= 1 && ctx.hintsUsed == 0 -> FeedbackCategory.SOCRATIC_HINT
        else -> FeedbackCategory.GENERAL_ENCOURAGEMENT
    }

    fun score(ctx: FeedbackContext): Pair<Double, Map<String, Double>> {
        val slow = ctx.timeSpentSeconds > 1.5 * max(1, ctx.expectedTimeSeconds)
        val terms = linkedMapOf(
            "bias" to w.bias,
            "incorrect" to if (ctx.isCorrect) 0.0 else w.incorrect,
            "mastery_gap" to w.masteryGap * (1.0 - min(1.0, max(0.0, ctx.mastery))),
            "extra_attempts" to w.extraAttempt * min(3, max(0, ctx.attemptNumber - 1)),
            "hints" to w.hintUsed * min(3, max(0, ctx.hintsUsed)),
            "recurrent_misconception" to if (ctx.misconceptionRecurrence >= 2) w.recurrentMisconception else 0.0,
            "has_misconception" to if (ctx.diagnosedMisconception != null) w.hasMisconception else 0.0,
            "slow_response" to if (slow) w.slowResponse else 0.0,
            "quick_correct" to if (ctx.isCorrect && !slow && ctx.hintsUsed == 0) w.quickCorrect else 0.0,
        )
        return sigmoid(terms.values.sum()) to terms
    }

    fun decide(ctx: FeedbackContext): FeedbackDecision {
        val category = selectCategory(ctx)
        val (p, terms) = score(ctx)
        val rationale = terms.filterValues { it != 0.0 }.map { (k, v) -> "%s=%+.2f".format(k, v) }.toMutableList()
        if (!intelligentEnabled) {
            rationale += "modo inteligente deshabilitado por configuración"
            return FeedbackDecision(FeedbackMode.DETERMINISTIC_TEMPLATE, category, p, rationale)
        }
        val mode = if (p >= threshold) FeedbackMode.INTELLIGENT else FeedbackMode.DETERMINISTIC_TEMPLATE
        rationale += "p=%.2f %s umbral %.2f".format(p, if (mode == FeedbackMode.INTELLIGENT) ">=" else "<", threshold)
        return FeedbackDecision(mode, category, p, rationale)
    }

    private fun sigmoid(x: Double) = 1.0 / (1.0 + exp(-x))
}

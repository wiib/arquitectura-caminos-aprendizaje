"""
Pruebas del modelo de decisión de retroalimentación y de la jerarquía Edge -> Back -> Nube en el árbitro.
"""

from src.adaptation_engine.degradation.degradation_arbiter import DegradationArbiter
from src.adaptation_engine.degradation.hardware_profiler import HardwareProfiler, HardwareSpecs
from src.adaptation_engine.feedback import (
    FeedbackContext,
    FeedbackDecisionModel,
    FeedbackMode,
    FeedbackService,
)
from src.shared.models import FeedbackCategory, InferenceTier, StaticFeedbackTemplate

LOW_END = HardwareProfiler(HardwareSpecs(total_ram_mb=2048, available_ram_mb=800, is_arm64=True, free_storage_mb=2000))
MID_RANGE = HardwareProfiler(HardwareSpecs(total_ram_mb=4096, available_ram_mb=2200, is_arm64=True, free_storage_mb=8000))

VARS = {
    "student_error": "sumaste en lugar de restar",
    "rule": "propiedad aditiva de la igualdad",
    "guiding_question": "el signo del término transpuesto",
    "concept": "ecuaciones lineales",
}
GOOD_REMOTE_TEXT = (
    "Casi lo logras: recuerda que la propiedad aditiva de la igualdad pide restar la misma cantidad "
    "a ambos lados para despejar la incógnita. ¿Qué obtienes al restar 4 de 14?"
)


# ------------------------------------------------------------------ modelo de decisión
def test_quick_correct_answer_uses_deterministic_template():
    d = FeedbackDecisionModel().decide(FeedbackContext(is_correct=True, mastery=0.9, time_spent_seconds=20))
    assert d.mode == FeedbackMode.DETERMINISTIC_TEMPLATE
    assert d.category == FeedbackCategory.CORRECT_REINFORCEMENT


def test_recurrent_misconception_triggers_intelligent_feedback():
    d = FeedbackDecisionModel().decide(FeedbackContext(
        is_correct=False, mastery=0.3, attempt_number=3, hints_used=1,
        diagnosed_misconception="SIGN_ERROR", misconception_recurrence=2,
    ))
    assert d.mode == FeedbackMode.INTELLIGENT
    assert d.category == FeedbackCategory.MISCONCEPTION_REMEDIATION
    assert d.personalization_score >= 0.6


def test_first_wrong_attempt_without_diagnosis_gets_socratic_hint_template():
    d = FeedbackDecisionModel().decide(FeedbackContext(is_correct=False, mastery=0.8, attempt_number=1))
    assert d.category == FeedbackCategory.SOCRATIC_HINT
    assert d.mode == FeedbackMode.DETERMINISTIC_TEMPLATE


def test_decision_is_deterministic_and_explainable():
    ctx = FeedbackContext(is_correct=False, mastery=0.4, attempt_number=2, diagnosed_misconception="X")
    a, b = FeedbackDecisionModel().decide(ctx), FeedbackDecisionModel().decide(ctx)
    assert a == b
    assert a.rationale and any(r.startswith("p=") for r in a.rationale)


def test_intelligent_mode_can_be_disabled():
    ctx = FeedbackContext(is_correct=False, mastery=0.1, attempt_number=3, misconception_recurrence=3,
                          diagnosed_misconception="X")
    d = FeedbackDecisionModel(intelligent_enabled=False).decide(ctx)
    assert d.mode == FeedbackMode.DETERMINISTIC_TEMPLATE


def test_graph_recommended_category_takes_precedence():
    d = FeedbackDecisionModel().decide(FeedbackContext(
        is_correct=False, mastery=0.2, diagnosed_misconception="X",
        recommended_category=FeedbackCategory.GENERAL_ENCOURAGEMENT,
    ))
    assert d.category == FeedbackCategory.GENERAL_ENCOURAGEMENT


# ------------------------------------------------------------------ servicio de retroalimentación
def test_deterministic_path_never_calls_any_model():
    called = []
    arbiter = DegradationArbiter(profiler=MID_RANGE, is_online=True,
                                 cloud_feedback_fn=lambda *a: called.append("cloud") or GOOD_REMOTE_TEXT)
    tpl = StaticFeedbackTemplate(template_id="t1", feedback_category=FeedbackCategory.CORRECT_REINFORCEMENT,
                                 raw_template_text="¡Excelente trabajo con {concept}!", variables=["concept"])
    out = FeedbackService(arbiter=arbiter).provide_feedback(
        FeedbackContext(is_correct=True, mastery=0.95, time_spent_seconds=10), [tpl], VARS
    )
    assert out.result.source == "STATIC_TEMPLATE_DETERMINISTIC"
    assert out.result.text == "¡Excelente trabajo con ecuaciones lineales!"
    assert out.template_id == "t1"
    assert called == []


def test_missing_template_uses_safe_default_library_without_raw_placeholders():
    out = FeedbackService().provide_feedback(
        FeedbackContext(is_correct=True, mastery=0.95, time_spent_seconds=10), [], {}
    )
    assert "{" not in out.result.text


HARD_CTX = FeedbackContext(is_correct=False, mastery=0.2, attempt_number=3, hints_used=2,
                           diagnosed_misconception="SIGN_ERROR", misconception_recurrence=3)
HARD_TPL = StaticFeedbackTemplate(
    template_id="t2", feedback_category=FeedbackCategory.MISCONCEPTION_REMEDIATION,
    raw_template_text="Atención: {student_error}. Recuerda que {rule}. Revisa {guiding_question}.",
    variables=["student_error", "rule", "guiding_question"],
)


def _must_not_be_called(*_):
    raise AssertionError("sin internet no debe invocarse ningún nivel remoto")


def test_offline_low_end_device_uses_static_template_without_calling_remote_tiers():
    # Sin internet no hay servidor alcanzable (no existe red local): ni BACK ni NUBE se invocan.
    arbiter = DegradationArbiter(
        profiler=LOW_END, is_online=False,
        back_feedback_fn=_must_not_be_called, is_back_reachable=lambda: True,
        cloud_feedback_fn=_must_not_be_called,
    )
    out = FeedbackService(arbiter=arbiter).provide_feedback(HARD_CTX, [HARD_TPL], VARS)
    assert out.decision.mode == FeedbackMode.INTELLIGENT
    assert out.result.source == "STATIC_TEMPLATE_OFFLINE"
    assert out.result.tier is None
    assert "sumaste en lugar de restar" in out.result.text
    remote = {t["tier"]: t["outcome"] for t in out.result.tier_trace if t["tier"] in ("BACK", "CLOUD")}
    assert remote == {"BACK": "SKIPPED_UNAVAILABLE", "CLOUD": "SKIPPED_UNAVAILABLE"}


def test_offline_mid_range_device_still_gets_intelligent_feedback_from_edge():
    arbiter = DegradationArbiter(
        profiler=MID_RANGE, is_online=False,
        back_feedback_fn=_must_not_be_called, is_back_reachable=lambda: True,
        cloud_feedback_fn=_must_not_be_called,
    )
    result = FeedbackService(arbiter=arbiter).provide_feedback(HARD_CTX, [HARD_TPL], VARS).result
    assert result.tier == InferenceTier.EDGE


def test_online_low_end_device_prefers_back_over_cloud():
    arbiter = DegradationArbiter(
        profiler=LOW_END, is_online=True,
        back_feedback_fn=lambda *a: GOOD_REMOTE_TEXT, is_back_reachable=lambda: True,
        cloud_feedback_fn=lambda *a: "no debería llamarse",
    )
    result = FeedbackService(arbiter=arbiter).provide_feedback(HARD_CTX, [HARD_TPL], VARS).result
    assert result.source == "BACK_SERVER"
    assert result.tier == InferenceTier.BACK


def test_back_unreachable_escalates_to_cloud_when_online():
    arbiter = DegradationArbiter(
        profiler=LOW_END, is_online=True,
        back_feedback_fn=lambda *a: GOOD_REMOTE_TEXT, is_back_reachable=lambda: False,
        cloud_feedback_fn=lambda *a: GOOD_REMOTE_TEXT,
    )
    result = FeedbackService(arbiter=arbiter).provide_feedback(HARD_CTX, [HARD_TPL], VARS).result
    assert result.tier == InferenceTier.CLOUD
    assert result.source == "CLOUD_FALLBACK"


def test_edge_is_preferred_over_back_and_cloud_when_hardware_qualifies():
    arbiter = DegradationArbiter(
        profiler=MID_RANGE, is_online=True,
        back_feedback_fn=lambda *a: GOOD_REMOTE_TEXT, is_back_reachable=lambda: True,
        cloud_feedback_fn=lambda *a: GOOD_REMOTE_TEXT,
    )
    result = FeedbackService(arbiter=arbiter).provide_feedback(HARD_CTX, [HARD_TPL], VARS).result
    assert result.tier == InferenceTier.EDGE


def test_remote_text_failing_guardrails_is_discarded_and_static_template_is_used():
    arbiter = DegradationArbiter(
        profiler=LOW_END, is_online=True,
        back_feedback_fn=lambda *a: "Eres un fracaso total.", is_back_reachable=lambda: True,
        cloud_feedback_fn=lambda *a: "ok",
    )
    result = FeedbackService(arbiter=arbiter).provide_feedback(HARD_CTX, [HARD_TPL], VARS).result
    assert result.source == "STATIC_TEMPLATE_OFFLINE"
    assert result.tier is None
    assert [t["outcome"] for t in result.tier_trace if t["tier"] in ("BACK", "CLOUD")] == ["FAILED", "FAILED"]


def test_connection_lost_during_back_call_falls_through_to_static_template():
    def broken(*_):
        raise ConnectionError("conexión a internet perdida")

    arbiter = DegradationArbiter(profiler=LOW_END, is_online=True,
                                 back_feedback_fn=broken, is_back_reachable=lambda: True,
                                 cloud_feedback_fn=broken)
    result = FeedbackService(arbiter=arbiter).provide_feedback(HARD_CTX, [HARD_TPL], VARS).result
    assert result.source == "STATIC_TEMPLATE_OFFLINE"
    assert "sumaste en lugar de restar" in result.text

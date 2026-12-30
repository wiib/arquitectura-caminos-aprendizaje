"""
Pruebas unitarias para las reglas de ramificación pedagógica en el Grafo Acíclico Dirigido (DAG).
"""

import pytest
from src.adaptation_engine.core.graph_traversal import GraphTraversalService, TransitionType
from src.adaptation_engine.core.remediation_stack import RemediationManager


def test_standard_advance_on_mastery_met(sample_math_bundle):
    rem_mgr = RemediationManager()
    
    decision = GraphTraversalService.resolve_next_step(
        bundle=sample_math_bundle,
        current_node_id="node_01_concept",
        student_uuid="stu_001",
        updated_mastery=0.75,
        diagnosed_misconception=None,
        attempts_count=1,
        misconception_count=0,
        remediation_mgr=rem_mgr
    )
    
    assert decision.transition_type == TransitionType.STANDARD_ADVANCE
    assert decision.next_node_id == "node_02_practice"


def test_acceleration_jump_on_exceptional_mastery(sample_math_bundle):
    rem_mgr = RemediationManager()
    
    decision = GraphTraversalService.resolve_next_step(
        bundle=sample_math_bundle,
        current_node_id="node_02_practice",
        student_uuid="stu_001",
        updated_mastery=0.96,  # Sobresaliente >= 0.95
        diagnosed_misconception=None,
        attempts_count=1,
        misconception_count=0,
        remediation_mgr=rem_mgr
    )
    
    assert decision.transition_type == TransitionType.ACCELERATION_JUMP
    assert decision.next_node_id == "node_03_advanced"


def test_remediation_injected_on_repeated_error(sample_math_bundle):
    rem_mgr = RemediationManager()
    
    decision = GraphTraversalService.resolve_next_step(
        bundle=sample_math_bundle,
        current_node_id="node_02_practice",
        student_uuid="stu_001",
        updated_mastery=0.35,  # Dominio bajo
        diagnosed_misconception="SIGN_CHANGE_TRANSPOSITION_ERROR",
        attempts_count=2,  # Segundo intento fallido
        misconception_count=2,
        remediation_mgr=rem_mgr
    )
    
    assert decision.transition_type == TransitionType.REMEDIATION_INJECTED
    assert decision.next_node_id == "node_02_remediation"
    assert rem_mgr.get_current_depth("stu_001") == 1


def test_remediation_stack_pop_and_return_to_trunk(sample_math_bundle):
    rem_mgr = RemediationManager()
    # Simular que el estudiante fue desviado al nodo remedial
    rem_mgr.push_remediation("stu_001", "node_02_remediation", "node_03_advanced")
    assert rem_mgr.get_current_depth("stu_001") == 1
    
    # El estudiante aprueba el nodo remedial con maestría >= 0.70
    decision = GraphTraversalService.resolve_next_step(
        bundle=sample_math_bundle,
        current_node_id="node_02_remediation",
        student_uuid="stu_001",
        updated_mastery=0.75,
        diagnosed_misconception=None,
        attempts_count=1,
        misconception_count=0,
        remediation_mgr=rem_mgr
    )
    
    assert decision.transition_type == TransitionType.STANDARD_ADVANCE
    assert decision.next_node_id == "node_03_advanced"
    assert rem_mgr.get_current_depth("stu_001") == 0  # Desapilado exitoso


def test_max_remediation_depth_unlocks_worked_example(sample_math_bundle):
    rem_mgr = RemediationManager()
    # Forzar profundidad máxima D_max = 2
    rem_mgr.push_remediation("stu_001", "r1", "ret1")
    rem_mgr.push_remediation("stu_001", "r2", "ret2")
    assert rem_mgr.is_max_depth_reached("stu_001") is True
    
    decision = GraphTraversalService.resolve_next_step(
        bundle=sample_math_bundle,
        current_node_id="node_02_practice",
        student_uuid="stu_001",
        updated_mastery=0.20,
        diagnosed_misconception="INVERSE_OPERATION_ERROR",
        attempts_count=3,
        misconception_count=2,
        remediation_mgr=rem_mgr
    )
    
    # Debe desbloquear el ejemplo paso a paso sin ramificar más
    assert decision.transition_type == TransitionType.WORKED_EXAMPLE_UNLOCKED


# --- Regla de avance y salida de la remediación (ADR-023) ---

def _decide(bundle, rem_mgr, node_id, *, mastery, correct, attempts=1, misconception=None,
            misconception_count=0, hints=0):
    return GraphTraversalService.resolve_next_step(
        bundle=bundle,
        current_node_id=node_id,
        student_uuid="stu_001",
        updated_mastery=mastery,
        diagnosed_misconception=misconception,
        attempts_count=attempts,
        misconception_count=misconception_count,
        remediation_mgr=rem_mgr,
        is_correct=correct,
        hints_used=hints,
    )


def test_correct_answer_below_threshold_advances(sample_math_bundle):
    # Primer acierto desde dominio 0: M = 0.35 < 0.70, pero un acierto avanza (ADR-023)
    decision = _decide(sample_math_bundle, RemediationManager(), "node_01_concept", mastery=0.35, correct=True)

    assert decision.transition_type == TransitionType.STANDARD_ADVANCE
    assert decision.next_node_id == "node_02_practice"


def test_correct_answer_never_injects_remediation(sample_math_bundle):
    rem_mgr = RemediationManager()
    # Segundo intento correcto con dominio bajo: antes inyectaba remediación por contar intentos
    decision = _decide(sample_math_bundle, rem_mgr, "node_02_practice", mastery=0.58, correct=True,
                       attempts=2, hints=1)

    assert decision.transition_type != TransitionType.REMEDIATION_INJECTED
    assert decision.transition_type == TransitionType.UNIT_COMPLETED  # node_02_practice no tiene siguiente estándar
    assert rem_mgr.get_current_depth("stu_001") == 0


def test_incorrect_answer_below_threshold_retries_on_first_attempt(sample_math_bundle):
    decision = _decide(sample_math_bundle, RemediationManager(), "node_02_practice", mastery=0.0, correct=False,
                       misconception="SIGN_CHANGE_TRANSPOSITION_ERROR", misconception_count=1)

    assert decision.transition_type == TransitionType.RETRY_WITH_HINT
    assert decision.next_node_id == "node_02_practice"


def test_acceleration_requires_no_hints(sample_math_bundle):
    decision = _decide(sample_math_bundle, RemediationManager(), "node_02_practice", mastery=0.96, correct=True,
                       hints=1)

    assert decision.transition_type != TransitionType.ACCELERATION_JUMP


def test_no_remediation_available_unlocks_worked_example_and_continues(sample_math_bundle):
    # node_01_concept no tiene rama ni nodo de remediación de su concepto: antes reintentaba sin fin
    decision = _decide(sample_math_bundle, RemediationManager(), "node_01_concept", mastery=0.0, correct=False,
                       attempts=2)

    assert decision.transition_type == TransitionType.WORKED_EXAMPLE_UNLOCKED
    assert decision.next_node_id == "node_02_practice"


def test_worked_example_without_next_standard_node_ends_path(sample_math_bundle):
    # Remediación agotada desde un nodo sin siguiente estándar: el camino termina en lugar de volver al mismo nodo
    rem_mgr = RemediationManager()
    rem_mgr.push_remediation("stu_001", "node_02_remediation", "node_02_practice", origin_node_id="node_02_practice")

    decision = _decide(sample_math_bundle, rem_mgr, "node_02_remediation", mastery=0.0, correct=False, attempts=2)

    assert decision.transition_type == TransitionType.WORKED_EXAMPLE_UNLOCKED
    assert decision.next_node_id is None
    assert rem_mgr.get_current_depth("stu_001") == 0


def test_max_depth_returns_to_trunk_after_worked_example(sample_math_bundle):
    rem_mgr = RemediationManager()
    rem_mgr.push_remediation("stu_001", "r1", "node_trunk_next", origin_node_id="node_trunk")
    rem_mgr.push_remediation("stu_001", "r2", "r1", origin_node_id="r1")

    decision = _decide(sample_math_bundle, rem_mgr, "node_02_remediation", mastery=0.1, correct=False, attempts=2)

    assert decision.transition_type == TransitionType.WORKED_EXAMPLE_UNLOCKED
    assert decision.next_node_id == "node_trunk_next"
    assert rem_mgr.get_current_depth("stu_001") == 0


def test_remediation_fallback_does_not_select_current_node(sample_math_bundle):
    # El nodo de remediación comparte concepto consigo mismo: no debe apilarse a sí mismo
    rem_mgr = RemediationManager()
    rem_mgr.push_remediation("stu_001", "node_02_remediation", "node_02_practice", origin_node_id="node_02_practice")

    decision = _decide(sample_math_bundle, rem_mgr, "node_02_remediation", mastery=0.0, correct=False, attempts=2)

    assert decision.transition_type != TransitionType.REMEDIATION_INJECTED


def test_coordinator_paths_terminate_for_extreme_students(sample_math_bundle):
    from src.adaptation_engine import AdaptationCoordinator, SQLiteAdaptationRepository

    def run(choose_correct):
        coordinator = AdaptationCoordinator(repository=SQLiteAdaptationRepository(db_path=":memory:"))
        node_id, transitions = "node_02_practice", []
        for _ in range(12):
            node = next(n for n in sample_math_bundle.nodes if n.node_id == node_id)
            artifact = next(a for a in node.artifacts if a.content_payload.assessment_rubric)
            option = next(o for o in artifact.content_payload.assessment_rubric.options
                          if o.is_correct == choose_correct)
            result = coordinator.process_attempt("stu", "sess", sample_math_bundle, node_id,
                                                 artifact.artifact_id, option.option_id)
            transitions.append(result.transition_type)
            if result.transition_type == TransitionType.UNIT_COMPLETED or result.next_node_id is None:
                return transitions
            node_id = result.next_node_id
        raise AssertionError(f"El recorrido no terminó: {transitions}")

    # Estudiante que siempre acierta: termina sin remediación ni reintentos
    always_right = run(True)
    assert TransitionType.REMEDIATION_INJECTED not in always_right
    assert TransitionType.RETRY_WITH_HINT not in always_right

    # Estudiante que siempre falla: recibe remediación, luego el ejemplo resuelto, y el recorrido termina
    always_wrong = run(False)
    assert TransitionType.REMEDIATION_INJECTED in always_wrong
    assert always_wrong[-1] == TransitionType.WORKED_EXAMPLE_UNLOCKED


# --- Avance por nodos sin evaluación (ADR-023, ampliación) ---

def test_reading_node_advances_by_prerequisite(sample_math_bundle):
    rem_mgr = RemediationManager()
    decision = GraphTraversalService.advance_without_assessment(
        sample_math_bundle, "node_01_concept", "stu_001", rem_mgr
    )

    assert decision.transition_type == TransitionType.STANDARD_ADVANCE
    assert decision.next_node_id == "node_02_practice"
    assert decision.remediation_depth == 0


def test_reading_node_without_next_completes_unit(sample_math_bundle):
    decision = GraphTraversalService.advance_without_assessment(
        sample_math_bundle, "node_03_advanced", "stu_001", RemediationManager()
    )

    assert decision.transition_type == TransitionType.UNIT_COMPLETED
    assert decision.next_node_id == "node_03_advanced"


def test_reading_remediation_node_returns_to_trunk(sample_math_bundle):
    rem_mgr = RemediationManager()
    rem_mgr.push_remediation("stu_001", "node_02_remediation", "node_trunk_next", origin_node_id="node_02_practice")

    decision = GraphTraversalService.advance_without_assessment(
        sample_math_bundle, "node_02_remediation", "stu_001", rem_mgr
    )

    assert decision.transition_type == TransitionType.STANDARD_ADVANCE
    assert decision.next_node_id == "node_trunk_next"
    assert rem_mgr.get_current_depth("stu_001") == 0


def test_reading_unknown_node_raises(sample_math_bundle):
    with pytest.raises(ValueError):
        GraphTraversalService.advance_without_assessment(
            sample_math_bundle, "node_inexistente", "stu_001", RemediationManager()
        )


def test_coordinator_reading_node_records_no_attempt(sample_math_bundle):
    from src.adaptation_engine import AdaptationCoordinator, SQLiteAdaptationRepository

    repo = SQLiteAdaptationRepository(db_path=":memory:")
    coordinator = AdaptationCoordinator(repository=repo)
    decision = coordinator.advance_without_assessment("stu", sample_math_bundle, "node_01_concept")

    assert decision.next_node_id == "node_02_practice"
    assert repo.get_pending_outbox_events() == []
    assert repo.get_mastery("stu", "eq_linear_balance") == 0.0


def test_node_injects_its_remediation_only_once(sample_math_bundle):
    # Tras volver del refuerzo, un nuevo fallo en el mismo nodo no repite el desvío: ejemplo resuelto
    rem_mgr = RemediationManager()
    first = _decide(sample_math_bundle, rem_mgr, "node_02_practice", mastery=0.0, correct=False, attempts=2)
    assert first.transition_type == TransitionType.REMEDIATION_INJECTED
    rem_mgr.pop_remediation("stu_001")

    second = _decide(sample_math_bundle, rem_mgr, "node_02_practice", mastery=0.0, correct=False, attempts=3)

    assert second.transition_type == TransitionType.WORKED_EXAMPLE_UNLOCKED
    assert second.next_node_id is None  # node_02_practice no tiene siguiente nodo estándar


def test_last_node_with_reading_remediation_terminates(sample_math_bundle):
    # Caso de la prueba de humo del 2026-12-20: último nodo del tronco con un refuerzo de lectura.
    # En la fixture, node_02_practice no tiene siguiente nodo estándar; su refuerzo se vuelve de solo lectura.
    from src.adaptation_engine import AdaptationCoordinator, SQLiteAdaptationRepository

    bundle = sample_math_bundle.model_copy(deep=True)
    remediation = next(n for n in bundle.nodes if n.node_id == "node_02_remediation")
    for artifact in remediation.artifacts:
        artifact.content_payload.assessment_rubric = None

    coordinator = AdaptationCoordinator(repository=SQLiteAdaptationRepository(db_path=":memory:"))
    node_id, transitions = "node_02_practice", []
    for _ in range(12):
        if node_id == "node_02_remediation":
            decision = coordinator.advance_without_assessment("stu", bundle, node_id)
            transition, next_node = decision.transition_type, decision.next_node_id
        else:
            result = coordinator.process_attempt("stu", "s", bundle, node_id, "art_02_quiz", "opt_sign_err")
            transition, next_node = result.transition_type, result.next_node_id
        transitions.append(transition)
        if transition == TransitionType.UNIT_COMPLETED or next_node is None:
            break
        node_id = next_node
    else:
        raise AssertionError(f"El recorrido no terminó: {transitions}")

    assert transitions.count(TransitionType.REMEDIATION_INJECTED) == 1
    assert transitions[-1] == TransitionType.WORKED_EXAMPLE_UNLOCKED

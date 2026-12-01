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

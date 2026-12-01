"""
Pruebas del estado de continuidad determinista entre nodos.

El estado (conceptos enseñados, errores ejercitados, aristas de prerrequisito y extracto
acotado) se deriva del esqueleto y de los artefactos ya validados; nunca de un resumen libre
del modelo. También se comprueba el resumen que se registra en las métricas del trabajo.
"""

import pytest

from src.cloud_generation_service.continuity import ContinuityState, build_continuity_state

from materialization_test_helpers import payload_for


def _completed(plan, *node_ids):
    return {node_id: list(payload_for(plan, node_id).artifacts) for node_id in node_ids}


def test_first_node_has_empty_continuity(sample_skeleton):
    state = build_continuity_state(sample_skeleton, "node_01")

    assert state == ContinuityState()
    assert state.previous_node_id is None
    assert state.previous_generated is False
    assert state.as_prompt_dict()["previous_excerpt"] == ""


def test_second_node_receives_concepts_misconceptions_and_excerpt(sample_skeleton):
    state = build_continuity_state(
        sample_skeleton,
        "node_02",
        _completed(sample_skeleton, "node_01"),
    )

    assert state.concept_keys == ("eq_linear_balance",)
    assert "SIGN_CHANGE_TRANSPOSITION_ERROR" in state.misconceptions
    assert state.previous_node_id == "node_01"
    assert state.previous_generated is True
    assert "Contenido materializado para art_01_01" in state.previous_excerpt


def test_only_completed_nodes_contribute_to_the_ledger(sample_skeleton):
    """Una reanudación parcial no inventa conceptos de nodos aún no materializados."""
    state = build_continuity_state(
        sample_skeleton,
        "node_04",
        _completed(sample_skeleton, "node_01", "node_02"),
    )

    assert state.concept_keys == ("eq_linear_balance", "eq_linear_transposition")
    assert state.previous_node_id == "node_03"
    assert state.previous_generated is False
    assert state.previous_excerpt == ""


def test_prerequisite_edges_are_relevant_and_exclude_branch_edges(sample_skeleton):
    state = build_continuity_state(
        sample_skeleton,
        "node_04",
        _completed(sample_skeleton, "node_01", "node_02", "node_03"),
    )

    pairs = {(edge["source_node_id"], edge["target_node_id"]) for edge in state.prerequisite_edges}
    assert pairs == {("node_01", "node_02"), ("node_02", "node_04")}
    assert all("trigger_condition" not in edge for edge in state.prerequisite_edges)


def test_excerpt_is_bounded_and_metrics_do_not_duplicate_it(sample_skeleton):
    state = build_continuity_state(
        sample_skeleton,
        "node_02",
        _completed(sample_skeleton, "node_01"),
        max_excerpt_chars=20,
    )

    assert len(state.previous_excerpt) <= 21  # 20 caracteres + elipsis
    assert state.previous_excerpt.endswith("…")
    metrics = state.as_metrics()
    assert metrics["previous_excerpt_chars"] == len(state.previous_excerpt)
    assert "previous_excerpt" not in metrics


def test_metrics_record_the_derived_state(sample_skeleton):
    state = build_continuity_state(
        sample_skeleton,
        "node_04",
        _completed(sample_skeleton, "node_01", "node_02", "node_03"),
    )

    metrics = state.as_metrics()
    assert metrics["concept_keys"] == ["eq_linear_balance", "eq_linear_transposition"]
    assert metrics["prerequisite_edge_count"] == 2
    assert metrics["previous_node_id"] == "node_03"


def test_unknown_node_is_rejected(sample_skeleton):
    with pytest.raises(ValueError, match="no pertenece al esqueleto"):
        build_continuity_state(sample_skeleton, "node_99")

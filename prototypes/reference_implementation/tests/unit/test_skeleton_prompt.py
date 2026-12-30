"""
Pruebas del prompt del diseñador de esqueletos.

Verifican que el prefijo system + few-shot sea estable, que el ejemplo no contenga contenido
de artefactos y que las instrucciones específicas queden al final del mensaje de usuario.
"""

import json
from pathlib import Path

import pytest

from src.cloud_generation_service.llm.prompt_registry import PROMPT_ID_SKELETON, prompt_sha256
from src.cloud_generation_service.llm.skeleton_prompt import (
    FEW_SHOT_SKELETON_EXAMPLE,
    FEW_SHOT_SKELETON_EXAMPLE_V1,
    PROMPT_VERSION_SKELETON,
    SYSTEM_SKELETON_DESIGNER_PROMPT,
    SYSTEM_SKELETON_DESIGNER_PROMPT_V1,
    build_skeleton_messages,
)
from src.shared.models import ArtifactType

MANIFEST_PATH = Path(__file__).resolve().parents[4] / "docs" / "04_llm_contracts" / "prompt_registry.json"
_HIGH_BLOOM = {"APPLY", "ANALYZE", "EVALUATE", "CREATE"}


def _rag():
    return {
        "retrieved_fragments": [
            {
                "curriculum_standard_code": "M.4.1.20",
                "official_source": "Currículo MINEDUC",
                "content_text": "Resolver ecuaciones de primer grado con una incógnita.",
                "documented_misconceptions": ["Cambiar el signo solo de un lado de la igualdad."],
            }
        ]
    }


def _messages(**overrides):
    values = {
        "subject": "MATHEMATICS",
        "grade_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
        "bloom_target": "APPLY",
        "rag_context": _rag(),
        "teacher_reference_text": "Usar ejemplos con precios de la feria.",
        "requested_artifact_types": ["FORMATIVE_ASSESSMENT", "WORKED_EXAMPLE"],
    }
    values.update(overrides)
    return build_skeleton_messages(**values)


def test_message_layout_and_prefix_are_stable():
    first = _messages()
    second = _messages(learning_objective="Plantear ecuaciones a partir de enunciados cotidianos.")

    assert [message["role"] for message in first] == ["system", "user", "assistant", "user"]
    assert first[:3] == second[:3]
    assert first[0]["content"] == SYSTEM_SKELETON_DESIGNER_PROMPT
    assert first[1:3] == FEW_SHOT_SKELETON_EXAMPLE


def test_system_prompt_forbids_artifact_content_and_server_ids():
    system = SYSTEM_SKELETON_DESIGNER_PROMPT
    assert "NO escribas el contenido de ningún artefacto" in system
    assert "node_key" in system
    assert "No inventes `plan_id`, `node_id`, `artifact_id`" in system
    assert "content_payload" not in system


def test_few_shot_example_is_structure_only():
    example = str(FEW_SHOT_SKELETON_EXAMPLE)
    assert "node_key" in example
    assert "content_payload" not in example
    assert "text_content" not in example
    assert "artifact_id" not in example
    assert "node_id" not in example


def test_user_message_contains_context_rag_and_requested_types():
    user = _messages()[3]["content"]
    assert "M.4.1.20" in user
    assert "FORMATIVE_ASSESSMENT" in user
    assert "Usar ejemplos con precios de la feria." in user
    assert "Resolver ecuaciones lineales" in user
    assert "APPLY" in user


def test_final_instructions_are_last():
    user = _messages()[3]["content"]
    assert user.rstrip().endswith("sin texto adicional ni bloques markdown.")
    assert user.rfind("INSTRUCCIONES FINALES") > user.rfind("FRAGMENTOS CURRICULARES")


def test_teacher_reference_is_bounded_and_secondary():
    user = _messages(teacher_reference_text="x" * 7000)[3]["content"]
    assert "prevalecen estos últimos" in user
    assert "x" * 6001 not in user


def test_requested_artifact_types_accept_enums():
    user = _messages(requested_artifact_types=[ArtifactType.WORKED_EXAMPLE])[3]["content"]
    assert "WORKED_EXAMPLE" in user


def test_prompt_version_is_declared():
    assert PROMPT_VERSION_SKELETON == "skeleton-v2"


# ------------------------------------------------------------------ nodos de apoyo (skeleton-v2)
def test_system_prompt_states_when_to_add_support_nodes():
    system = SYSTEM_SKELETON_DESIGNER_PROMPT
    assert "9. NODOS DE APOYO: su cantidad depende de la solicitud, no del ejemplo." in system
    assert "por cada nodo estándar de nivel APPLY o superior" in system
    assert "Añade un nodo ACCELERATION solo si" in system
    assert "El total no puede superar 8 nodos." in system
    # La regla de formato sigue antes del contrato y la regla 9 queda dentro de las reglas obligatorias.
    assert system.index("8. FORMATO") < system.index("9. NODOS DE APOYO") < system.index("CONTRATO DE SALIDA")


def test_few_shot_gives_each_apply_node_its_own_remediation():
    example = json.loads(FEW_SHOT_SKELETON_EXAMPLE[1]["content"])
    nodes = {node["node_key"]: node for node in example["nodes"]}
    remediation_sources = {
        edge["source_node_key"]: edge["target_node_key"]
        for edge in example["edges"]
        if edge["edge_type"] == "REMEDIATION_BRANCH"
    }
    high = [key for key, node in nodes.items() if node["node_type"] == "STANDARD" and node["bloom_level"] in _HIGH_BLOOM]

    assert len(high) == 2
    for key in high:
        target = nodes[remediation_sources[key]]
        assert target["node_type"] == "REMEDIATION"
        assert target["concept_key"] == nodes[key]["concept_key"]
    for edge in example["edges"]:
        if edge["edge_type"] == "REMEDIATION_BRANCH":
            assert edge["trigger_condition"]["operator"] == "LT"


def test_final_instructions_remind_the_support_node_rule():
    user = _messages()[3]["content"]
    assert "Agrega los nodos de apoyo que exige la regla 9" in user
    assert user.rstrip().endswith("sin texto adicional ni bloques markdown.")


# ------------------------------------------------------------------ skeleton-v1 seleccionable
def test_v1_is_selectable_and_unchanged():
    messages = _messages(prompt_version="skeleton-v1")
    assert messages[0]["content"] == SYSTEM_SKELETON_DESIGNER_PROMPT_V1
    assert messages[1:3] == FEW_SHOT_SKELETON_EXAMPLE_V1
    assert "NODOS DE APOYO" not in messages[0]["content"]
    assert "regla 9" not in messages[3]["content"]
    assert len([n for n in json.loads(messages[2]["content"])["nodes"] if n["node_type"] == "REMEDIATION"]) == 1


def test_v1_fingerprint_matches_the_manifest_history():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    history = {(row["prompt_id"], row["version"]): row for row in manifest["history"]}
    assert prompt_sha256(PROMPT_ID_SKELETON, "skeleton-v1") == history[(PROMPT_ID_SKELETON, "skeleton-v1")]["sha256"]


def test_unknown_version_is_rejected():
    with pytest.raises(ValueError):
        _messages(prompt_version="skeleton-v9")

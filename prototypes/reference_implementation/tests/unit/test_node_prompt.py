"""
Pruebas del prompt de materialización por nodo.

Verifican el prefijo cacheable, el alcance estricto, el estado previo determinista, el contexto
RAG acotado, la entrada compacta del nodo siguiente y el cierre con las instrucciones docentes.
"""

import json

import pytest

from src.cloud_generation_service.llm.node_prompt import (
    FEW_SHOT_NODE_EXAMPLE,
    FEW_SHOT_NODE_EXAMPLE_V2,
    PROMPT_VERSION_NODE,
    SYSTEM_NODE_MATERIALIZER_PROMPT,
    SYSTEM_NODE_MATERIALIZER_PROMPT_V2,
    SYSTEM_NODE_MATERIALIZER_PROMPT_V4,
    SYSTEM_NODE_MATERIALIZER_PROMPT_V5,
    FEW_SHOT_NODE_EXAMPLE_V5,
    build_node_messages,
)
from src.shared.models import (
    ArtifactPayload,
    ArtifactType,
    AssessmentOption,
    AssessmentRubric,
    EducationalArtifact,
    FeedbackCategory,
    StaticFeedbackTemplate,
)


def _previous_artifacts(text: str = "La igualdad se conserva al operar en ambos lados."):
    return [
        EducationalArtifact(
            artifact_id="art_01_02",
            artifact_type=ArtifactType.FORMATIVE_ASSESSMENT,
            content_payload=ArtifactPayload(
                text_content=text,
                hints=["Piensa en una balanza en equilibrio."],
                assessment_rubric=AssessmentRubric(
                    question_prompt="¿Qué ocurre si restas 3 solo del lado izquierdo?",
                    options=[
                        AssessmentOption(
                            option_id="opt_ok",
                            text="La igualdad se rompe.",
                            is_correct=True,
                            pedagogical_explanation="Correcto: toda operación debe aplicarse en ambos lados.",
                        ),
                        AssessmentOption(
                            option_id="opt_bad",
                            text="La igualdad se conserva.",
                            is_correct=False,
                            pedagogical_explanation="Restar solo de un lado desequilibra la igualdad.",
                            misconception_type="ONE_SIDED_OPERATION",
                        ),
                    ],
                ),
                static_templates=[
                    StaticFeedbackTemplate(
                        template_id="tpl_balance",
                        feedback_category=FeedbackCategory.SOCRATIC_HINT,
                        raw_template_text="Recuerda que {rule} para conservar {concept}.",
                        variables=["rule", "concept"],
                    )
                ],
            ),
        )
    ]


def _rag(fragment_count: int = 3):
    return {
        "retrieved_fragments": [
            {
                "curriculum_standard_code": f"M.4.1.{20 + index}",
                "official_source": "Currículo MINEDUC",
                "content_text": f"Destreza oficial número {index + 1} sobre ecuaciones lineales.",
                "documented_misconceptions": ["Operar solo en un lado de la igualdad."],
            }
            for index in range(fragment_count)
        ]
    }


def _messages(sample_skeleton, **overrides):
    values = {
        "plan": sample_skeleton,
        "node_id": "node_02",
        "rag_context": _rag(),
        "completed_artifacts": {"node_01": _previous_artifacts()},
        "teacher_instructions": "Usa precios de la feria local en el ejemplo resuelto.",
    }
    values.update(overrides)
    return build_node_messages(**values)


def test_node_prompt_prefix_is_stable(sample_skeleton):
    first = _messages(sample_skeleton)
    second = _messages(sample_skeleton, teacher_instructions="Cambia solo el contexto del ejercicio.")

    assert [message["role"] for message in first] == ["system", "user", "assistant", "user"]
    assert first[:3] == second[:3]
    assert first[0]["content"] == SYSTEM_NODE_MATERIALIZER_PROMPT_V5
    assert first[1:3] == FEW_SHOT_NODE_EXAMPLE_V5


def test_system_prompt_enforces_scope_identity_and_pedagogy():
    system = SYSTEM_NODE_MATERIALIZER_PROMPT
    assert "materializa solo el nodo actual" in system
    assert "artifact_id" in system
    assert "AI_GENERATED" in system
    assert "TEACHER_MANUAL" in system
    assert "exactamente una correcta" in system
    assert "misconception_type" in system
    assert "{guiding_question}" in system
    assert "media_material_id" in system
    assert "NodeArtifactsPayload" in system


def test_few_shot_contains_one_node_and_narrative_plus_assessment():
    payload = json.loads(FEW_SHOT_NODE_EXAMPLE[1]["content"])
    types = [artifact["artifact_type"] for artifact in payload["artifacts"]]

    assert payload["node_id"] == "node_02"
    assert types == ["CONTEXTUAL_ANALOGY", "WORKED_EXAMPLE", "FORMATIVE_ASSESSMENT"]
    assert "nodes" not in payload
    assert "edges" not in payload
    assert "bundle_id" not in payload


def test_shared_skeleton_block_is_identical_across_node_calls(sample_skeleton):
    first = _messages(sample_skeleton, node_id="node_02")[3]["content"]
    second = _messages(sample_skeleton, node_id="node_03")[3]["content"]

    def skeleton_block(user_message):
        return user_message.split("<esqueleto_completo>", 1)[1].split("</esqueleto_completo>", 1)[0]

    assert skeleton_block(first) == skeleton_block(second)


def test_user_message_contains_full_skeleton_and_exact_current_artifacts(sample_skeleton):
    user = _messages(sample_skeleton)[3]["content"]

    for node in sample_skeleton.nodes:
        assert node.node_id in user
        assert node.title in user
    for artifact in sample_skeleton.nodes[1].planned_artifacts:
        assert artifact.artifact_id in user
        assert artifact.artifact_type.value in user
        assert artifact.purpose in user

    assert "<esqueleto_completo>" in user
    assert "<nodo_actual>" in user
    assert "No agregues nodos, aristas ni artefactos." in user


def test_previous_state_contains_concepts_misconceptions_edges_and_excerpt(sample_skeleton):
    user = _messages(sample_skeleton)[3]["content"]

    assert "eq_linear_balance" in user
    assert "ONE_SIDED_OPERATION" in user
    assert '"source_node_id": "node_01"' in user
    assert '"target_node_id": "node_02"' in user
    assert "La igualdad se conserva al operar en ambos lados." in user
    assert 'nodo="node_01" generado="true"' in user


def test_previous_excerpt_is_bounded(sample_skeleton):
    long_text = "x" * 120
    user = _messages(
        sample_skeleton,
        completed_artifacts={"node_01": _previous_artifacts(long_text)},
        max_previous_excerpt_chars=60,
    )[3]["content"]

    assert "x" * 80 not in user
    assert "…" in user


def test_next_node_is_a_compact_skeleton_entry(sample_skeleton):
    user = _messages(sample_skeleton)[3]["content"]
    next_block = user.split("<siguiente_nodo>", 1)[1].split("</siguiente_nodo>", 1)[0]
    next_node = next(node for node in sample_skeleton.nodes if node.node_id == "node_03")

    assert next_node.title in next_block
    assert next_node.concept_key in next_block
    assert next_node.bloom_level.value in next_block
    assert "THEORETICAL_EXPLANATION" in next_block
    assert "rationale" not in next_block
    assert "purpose" not in next_block


def test_rag_is_limited_to_two_fragments_and_global_references_are_present(sample_skeleton):
    user = _messages(sample_skeleton, rag_context=_rag(3))[3]["content"]

    assert "M.4.1.20" in user
    assert "M.4.1.21" in user
    assert "M.4.1.22" not in user
    assert "MINEDUC-M.4.1.20" in user


def test_teacher_instructions_close_the_user_message(sample_skeleton):
    user = _messages(sample_skeleton)[3]["content"]

    assert "Usa precios de la feria local en el ejemplo resuelto." in user
    assert user.rstrip().endswith("</instrucciones_docente>")
    assert user.rfind("<instrucciones_docente>") > user.rfind("<nodo_actual>")


def test_missing_previous_content_is_reported_as_not_generated(sample_skeleton):
    user = _messages(sample_skeleton, completed_artifacts={})[3]["content"]

    assert 'generado="false"' in user
    assert "Sin contenido generado todavía." in user


def test_unknown_node_is_rejected(sample_skeleton):
    with pytest.raises(ValueError):
        build_node_messages(sample_skeleton, "node_missing", _rag())


def test_prompt_version_is_declared():
    assert PROMPT_VERSION_NODE == "node-v5"


@pytest.mark.parametrize("system", [SYSTEM_NODE_MATERIALIZER_PROMPT, SYSTEM_NODE_MATERIALIZER_PROMPT_V2])
def test_system_prompt_declares_the_rich_content_contract(system):
    assert "CARTESIAN_PLOT" in system
    assert "alt_text" in system
    assert "long_description" in system
    assert "slope" in system
    assert "intercept" in system


def test_few_shot_example_includes_a_cartesian_plot():
    assistant = json.loads(FEW_SHOT_NODE_EXAMPLE_V2[1]["content"])

    rich = assistant["artifacts"][1]["content_payload"]["rich_content"]
    assert rich["kind"] == "CARTESIAN_PLOT"
    assert rich["spec_version"] == 1
    assert rich["series"][0]["slope"] == 2
    assert assistant["artifacts"][0]["content_payload"].get("rich_content") is None


def test_rich_content_toggle_reaches_the_response_rules(sample_skeleton):
    enabled = _messages(sample_skeleton, prompt_version="node-v2")[3]["content"]
    disabled = _messages(sample_skeleton, rich_content_enabled=False, prompt_version="node-v2")[3]["content"]

    assert "Incluye `rich_content` solo si el concepto es lineal" in enabled
    assert "No incluyas `rich_content`." not in enabled
    assert "No incluyas `rich_content`." in disabled
    assert "Incluye `rich_content` solo si" not in disabled


def test_node_v1_has_no_rich_content_anywhere(sample_skeleton):
    """`node-v1` (A/B del 2026-10-22) no conocía `rich_content`: ni regla, ni esquema, ni ejemplo, ni frase final."""
    for enabled in (True, False):
        messages = _messages(sample_skeleton, rich_content_enabled=enabled, prompt_version="node-v1")
        assert all("rich_content" not in message["content"] for message in messages)
        assert "11. CONTENIDO ENRIQUECIDO" not in messages[0]["content"]
        assert "No marques el contenido como material del docente. Responde únicamente" in messages[3]["content"]


def test_node_v1_keeps_the_rest_of_node_v2(sample_skeleton):
    """Fuera de `rich_content`, los mensajes de `node-v1` y `node-v2` (sin contenido enriquecido) coinciden."""
    v1 = _messages(sample_skeleton, rich_content_enabled=False, prompt_version="node-v1")
    v2 = _messages(sample_skeleton, rich_content_enabled=False, prompt_version="node-v2")

    assert v1[1] == v2[1]
    assert v1[3]["content"] == v2[3]["content"].replace("No incluyas `rich_content`. ", "")

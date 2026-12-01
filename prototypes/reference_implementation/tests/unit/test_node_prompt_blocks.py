"""
Pruebas del prompt de nodo con bloques (`node-v4` vigente y `node-v3`, ADR-014) y de la convivencia con
`node-v2`.

Verifican que el ejemplo few-shot pase el validador real, que el prompt declare exactamente las
secuencias que aplica el servidor, que `node-v2` siga siendo seleccionable y byte a byte igual, y la
materialización de punta a punta con un cliente falso que responde con bloques. Sin llamadas reales.
"""

import copy
import json
from pathlib import Path

import pytest

from src.cloud_generation_service.llm.node_prompt import (
    BLOCK_CATALOG,
    BLOCK_CATALOG_V4,
    BLOCK_KIND_RULES,
    BLOCK_KIND_RULES_V4,
    FEW_SHOT_NODE_EXAMPLE,
    FEW_SHOT_NODE_EXAMPLE_V2,
    NODE_PROMPT_VERSIONS,
    PROMPT_VERSION_NODE,
    SYSTEM_NODE_MATERIALIZER_PROMPT,
    SYSTEM_NODE_MATERIALIZER_PROMPT_V2,
    SYSTEM_NODE_MATERIALIZER_PROMPT_V4,
    SYSTEM_NODE_MATERIALIZER_PROMPT_V5,
    FEW_SHOT_NODE_EXAMPLE_V5,
    build_node_messages,
)
from src.cloud_generation_service.llm.prompt_registry import (
    PROMPT_ID_NODE,
    PROMPT_VERSIONS,
    fingerprint,
    prompt_metadata,
)
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.materialization.assembly import assemble_bundle
from src.cloud_generation_service.validation.block_rules import layout_rule
from src.cloud_generation_service.validation.node_validator import NodeArtifactValidator
from src.shared.models import ArtifactType, NumberLineSpec, PlannedArtifact

MANIFEST_PATH = Path(__file__).resolve().parents[4] / "docs" / "04_llm_contracts" / "prompt_registry.json"


def _rag():
    return {"retrieved_fragments": [], "query_metadata": {}}


def _few_shot_node(sample_skeleton):
    """Nodo del esqueleto de prueba con los artefactos que planifica el ejemplo few-shot."""
    node = next(node for node in sample_skeleton.nodes if node.node_id == "node_02")
    planned = [
        PlannedArtifact(artifact_id=artifact["artifact_id"], artifact_type=artifact["artifact_type"],
                        purpose="Artefacto del ejemplo few-shot del prompt.")
        for artifact in json.loads(FEW_SHOT_NODE_EXAMPLE[1]["content"])["artifacts"]
    ]
    return node.model_copy(update={"planned_artifacts": planned})


# ---------------------------------------------------------------------------
# Texto del prompt
# ---------------------------------------------------------------------------


def test_default_version_is_node_v5_and_older_ones_are_selectable():
    assert PROMPT_VERSION_NODE == "node-v5"
    assert NODE_PROMPT_VERSIONS == ("node-v1", "node-v2", "node-v3", "node-v4", "node-v5")


@pytest.mark.parametrize("system", [SYSTEM_NODE_MATERIALIZER_PROMPT, SYSTEM_NODE_MATERIALIZER_PROMPT_V4])
@pytest.mark.parametrize("artifact_type", list(ArtifactType))
def test_prompt_states_the_validator_sequence_for_every_type(artifact_type, system):
    assert f"{artifact_type.value}: {layout_rule(artifact_type)}" in system


def test_prompt_forbids_server_owned_fields():
    for field in ("`text_content`", "`assessment_rubric`", "`block_id`", "`asset`"):
        assert field in SYSTEM_NODE_MATERIALIZER_PROMPT
    assert "Escribe todos los pasos antes del resultado" in SYSTEM_NODE_MATERIALIZER_PROMPT
    assert "`pedagogical_explanation` antes de `is_correct`" in SYSTEM_NODE_MATERIALIZER_PROMPT


def test_few_shot_writes_only_blocks():
    payload = json.loads(FEW_SHOT_NODE_EXAMPLE[1]["content"])
    serialized = FEW_SHOT_NODE_EXAMPLE[1]["content"]

    for artifact in payload["artifacts"]:
        assert artifact["content_payload"]["blocks"]
    for field in ('"text_content"', '"assessment_rubric"', '"block_id"', '"asset"', '"rich_content"', '"origin"'):
        assert field not in serialized


def test_few_shot_explanations_come_before_conclusions():
    payload = json.loads(FEW_SHOT_NODE_EXAMPLE[1]["content"])
    blocks = [block for artifact in payload["artifacts"] for block in artifact["content_payload"]["blocks"]]

    for block in blocks:
        if block["kind"] == "STEPS":
            assert list(block).index("steps") < list(block).index("final_answer")
        if block["kind"] == "QUESTION":
            for option in block["rubric"]["options"]:
                assert list(option).index("pedagogical_explanation") < list(option).index("is_correct")


def test_few_shot_passes_the_server_validator(sample_skeleton):
    is_valid, payload, errors, warnings = NodeArtifactValidator().validate(
        json.loads(FEW_SHOT_NODE_EXAMPLE[1]["content"]), node=_few_shot_node(sample_skeleton)
    )

    assert is_valid, errors
    assert warnings == []
    worked = payload.artifacts[1].content_payload
    assert worked.text_content.endswith("Resultado: x = 5\n\nUn error frecuente es sumar 4 en lugar de restarlo: "
                                        "se obtiene 2x = 18 y x = 9, que no cumple la ecuación porque 2(9) + 4 = 22.")
    assert payload.artifacts[2].content_payload.assessment_rubric.options[0].is_correct is True


def test_user_rules_ask_for_blocks_and_honor_the_visual_toggle(sample_skeleton):
    enabled = build_node_messages(sample_skeleton, "node_02", _rag())[3]["content"]
    disabled = build_node_messages(sample_skeleton, "node_02", _rag(), rich_content_enabled=False)[3]["content"]

    assert "Escribe el cuerpo de cada artefacto en `blocks`" in enabled
    assert "Usa un bloque VISUAL solo si una de sus clases ayuda a entender el concepto" in enabled
    assert "No incluyas bloques VISUAL." in disabled
    assert "rich_content" not in enabled


def test_v2_is_still_built_byte_for_byte(sample_skeleton):
    messages = build_node_messages(sample_skeleton, "node_02", _rag(), prompt_version="node-v2")

    assert messages[0]["content"] == SYSTEM_NODE_MATERIALIZER_PROMPT_V2
    assert messages[1:3] == FEW_SHOT_NODE_EXAMPLE_V2
    assert "Incluye `rich_content` solo si el concepto es lineal" in messages[3]["content"]


def test_v3_is_still_built_byte_for_byte(sample_skeleton):
    """La versión del banco de la selección de modelos sigue disponible sin cambios."""
    messages = build_node_messages(sample_skeleton, "node_02", _rag(), prompt_version="node-v3")

    assert messages[0]["content"] == SYSTEM_NODE_MATERIALIZER_PROMPT
    assert messages[1:3] == FEW_SHOT_NODE_EXAMPLE


def test_default_build_uses_node_v5(sample_skeleton):
    messages = build_node_messages(sample_skeleton, "node_02", _rag())

    assert messages[0]["content"] == SYSTEM_NODE_MATERIALIZER_PROMPT_V5
    assert messages[1:3] == FEW_SHOT_NODE_EXAMPLE_V5


def test_node_v4_stays_selectable_with_its_own_text(sample_skeleton):
    messages = build_node_messages(sample_skeleton, "node_02", _rag(), prompt_version="node-v4")

    assert messages[0]["content"] == SYSTEM_NODE_MATERIALIZER_PROMPT_V4
    assert messages[1:3] == FEW_SHOT_NODE_EXAMPLE


def test_v5_asks_for_template_values_and_v4_does_not():
    for marker in ("feedback_variables", "error_summary"):
        assert marker in SYSTEM_NODE_MATERIALIZER_PROMPT_V5
        assert marker not in SYSTEM_NODE_MATERIALIZER_PROMPT_V4
        assert marker in FEW_SHOT_NODE_EXAMPLE_V5[1]["content"]
        assert marker not in FEW_SHOT_NODE_EXAMPLE[1]["content"]


def test_v5_example_fills_every_marker_it_uses():
    """ADR-018: el ejemplo de node-v5 debe pasar el validador que exige los valores."""
    import json

    payload = json.loads(FEW_SHOT_NODE_EXAMPLE_V5[1]["content"])
    validator = NodeArtifactValidator(require_template_values=True)
    for artifact in payload["artifacts"]:
        errors = validator._template_value_errors(
            artifact["artifact_id"], _prepared_payload(artifact)
        )
        assert errors == [], errors


def _prepared_payload(artifact):
    from src.cloud_generation_service.validation.block_rules import prepare_model_payload
    from src.shared.models import NodeArtifactsPayload

    prepared, _, _ = prepare_model_payload({"node_id": "node_02", "artifacts": [artifact]})
    return NodeArtifactsPayload.model_validate(prepared).artifacts[0].content_payload


def test_v4_describes_unbounded_intervals_and_v3_does_not():
    for field in ("unbounded_start", "unbounded_end"):
        assert field in SYSTEM_NODE_MATERIALIZER_PROMPT_V4
        assert field not in SYSTEM_NODE_MATERIALIZER_PROMPT
    assert "Nunca cierres con un punto un conjunto que sigue" in SYSTEM_NODE_MATERIALIZER_PROMPT_V4


def test_v4_differs_from_v3_only_in_the_number_line_rule_and_catalog():
    restored = SYSTEM_NODE_MATERIALIZER_PROMPT_V4.replace(BLOCK_KIND_RULES_V4, BLOCK_KIND_RULES).replace(
        BLOCK_CATALOG_V4, BLOCK_CATALOG
    )

    assert restored == SYSTEM_NODE_MATERIALIZER_PROMPT
    changed = [line for line in BLOCK_KIND_RULES_V4.splitlines() if line not in BLOCK_KIND_RULES.splitlines()]
    assert len(changed) == 1 and "NUMBER_LINE" in changed[0]


def test_v4_catalog_number_line_example_is_a_valid_spec():
    """El ejemplo del catálogo debe pasar el validador real, incluido el intervalo sin cota."""
    line = next(line for line in BLOCK_CATALOG_V4.splitlines() if '"NUMBER_LINE"' in line)
    spec = NumberLineSpec.model_validate(json.loads(line)["spec"])

    assert [interval.unbounded_end for interval in spec.intervals] == [False, True]
    assert spec.intervals[1].end == spec.x_max


def test_unknown_version_is_rejected(sample_skeleton):
    with pytest.raises(ValueError, match="node-v9"):
        build_node_messages(sample_skeleton, "node_02", _rag(), prompt_version="node-v9")


# ---------------------------------------------------------------------------
# Registro de versiones
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("version", ["node-v1", "node-v2", "node-v3"])
def test_selectable_old_versions_match_the_manifest_history(version):
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    history = {(row["prompt_id"], row["version"]): row for row in manifest["history"]}

    computed = fingerprint(PROMPT_VERSIONS[(PROMPT_ID_NODE, version)].render())

    assert computed == history[(PROMPT_ID_NODE, version)]["sha256"]


def test_node_v3_keeps_the_fingerprint_frozen_in_the_selection_protocol():
    """MODEL_SELECTION_PROTOCOL.md v1.0, §11: la huella con la que se generó el banco de la selección."""
    computed = fingerprint(PROMPT_VERSIONS[(PROMPT_ID_NODE, "node-v3")].render())

    assert computed == "95d0dad85b43f6e3e40ca920fc57b40cca09bbd0b3fc073dec9f552ab561f08a"


def test_metadata_reports_the_selected_version():
    current = prompt_metadata(PROMPT_ID_NODE)
    legacy = prompt_metadata(PROMPT_ID_NODE, "node-v2")

    assert current["prompt_version"] == "node-v5"
    assert legacy["prompt_version"] == "node-v2"
    assert current["prompt_sha256"] != legacy["prompt_sha256"]
    with pytest.raises(KeyError):
        prompt_metadata(PROMPT_ID_NODE, "node-v9")


# ---------------------------------------------------------------------------
# Materialización de punta a punta con un cliente falso
# ---------------------------------------------------------------------------


class FakeClient:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.calls = 0

    def is_configured(self):
        return True

    def invoke_structured_generation(self, messages):
        self.calls += 1
        payload = copy.deepcopy(self.payloads[min(self.calls - 1, len(self.payloads) - 1)])
        return payload, {"total_tokens": 100, "generation_time_ms": 250, "model": "fake-model"}


def _text(role, body):
    return {"kind": "TEXT", "role": role, "text": body}


def _question():
    return {
        "kind": "QUESTION",
        "rubric": {
            "question_prompt": "¿Cuál es el valor de x en 3x - 5 = 16?",
            "options": [
                {"option_id": "opt_ok", "text": "x = 7", "pedagogical_explanation": "Correcto: 3x = 21.", "is_correct": True},
                {
                    "option_id": "opt_sign",
                    "text": "x = 11/3",
                    "pedagogical_explanation": "Restaste 5 en lugar de sumarlo al despejar.",
                    "is_correct": False,
                    "misconception_type": "SIGN_CHANGE_TRANSPOSITION_ERROR",
                },
            ],
        },
    }


TEMPLATE = {
    "template_id": "tpl_rule",
    "feedback_category": "SOCRATIC_HINT",
    "raw_template_text": "Recuerda que {rule}.",
    "variables": ["rule"],
}


def _content(blocks):
    return {"blocks": blocks, "hints": ["Una pista socrática."], "static_templates": [TEMPLATE]}


def _block_payloads():
    """Salida con bloques para todos los nodos del esqueleto de prueba."""
    return {
        "node_01": {
            "node_id": "node_01",
            "artifacts": [
                {
                    "artifact_id": "art_01_01",
                    "artifact_type": "CONTEXTUAL_ANALOGY",
                    "content_payload": _content(
                        [_text("CONTEXT", "Una balanza del mercado en equilibrio."), _text("EXPLANATION", "Una ecuación es una balanza: ambos lados valen lo mismo.")]
                    ),
                },
                {
                    "artifact_id": "art_01_02",
                    "artifact_type": "FORMATIVE_ASSESSMENT",
                    "content_payload": _content([_text("PROBLEM", "Resuelve la ecuación del enunciado."), _question()]),
                },
            ],
        },
        "node_02": {
            "node_id": "node_02",
            "artifacts": [
                {
                    "artifact_id": "art_02_01",
                    "artifact_type": "WORKED_EXAMPLE",
                    "content_payload": _content(
                        [
                            _text("PROBLEM", "Resuelve 2x + 4 = 14."),
                            {
                                "kind": "STEPS",
                                "steps": [{"label": "Restar 4", "text": "Restamos 4 en ambos miembros.", "expression": "2x = 10"}],
                                "final_answer": "x = 5",
                            },
                        ]
                    ),
                },
                {
                    "artifact_id": "art_02_02",
                    "artifact_type": "PRACTICE_EXERCISE",
                    "content_payload": _content([_text("PROBLEM", "Resuelve 3x - 5 = 16."), _question()]),
                },
                {
                    "artifact_id": "art_02_03",
                    "artifact_type": "VIDEO_LESSON",
                    "content_payload": _content(
                        [
                            _text("INTRO", "Video breve sobre la transposición de términos."),
                            {
                                "kind": "MEDIA",
                                "media_kind": "VIDEO",
                                "request": {
                                    "description": "Una docente resuelve 2x + 4 = 14 en la pizarra paso a paso.",
                                    "purpose": "Reforzar la transposición con un ejemplo narrado.",
                                },
                                "accessibility": {
                                    "alt_text": "Video de una docente resolviendo una ecuación.",
                                    "long_description": "La docente resta 4 en ambos miembros y luego divide entre 2.",
                                },
                            },
                        ]
                    ),
                },
            ],
        },
        "node_03": {
            "node_id": "node_03",
            "artifacts": [
                {
                    "artifact_id": "art_03_01",
                    "artifact_type": "THEORETICAL_EXPLANATION",
                    "content_payload": _content(
                        [
                            _text("DEFINITION", "Una ecuación lineal tiene una incógnita de grado uno."),
                            _text("EXPLANATION", "Se resuelve operando igual en ambos miembros hasta aislar x."),
                        ]
                    ),
                }
            ],
        },
        "node_04": {
            "node_id": "node_04",
            "artifacts": [
                {
                    "artifact_id": "art_04_01",
                    "artifact_type": "FORMATIVE_ASSESSMENT",
                    "content_payload": _content([_question()]),
                }
            ],
        },
    }


def test_block_materialization_end_to_end(sample_skeleton):
    payloads = _block_payloads()
    contents = {}
    for node in sample_skeleton.nodes:
        client = FakeClient([payloads[node.node_id]])
        service = TieredGenerationService(
            back_client_factory=lambda client=client: client,
            cloud_client_factory=lambda model=None: FakeClient([]),
        )
        messages = build_node_messages(sample_skeleton, node.node_id, _rag())

        result, metrics = service.generate_node_artifacts(
            messages, plan=sample_skeleton, node_id=node.node_id, max_retries=1, prompt_version="node-v3"
        )

        assert metrics["prompt_version"] == "node-v3"
        contents[node.node_id] = list(result.artifacts)

    bundle = assemble_bundle(sample_skeleton, contents)

    worked = bundle.nodes[1].artifacts[0].content_payload
    assert [block.block_id for block in worked.blocks] == ["art_02_01_b01", "art_02_01_b02"]
    assert worked.text_content.endswith("Resultado: x = 5")
    assert bundle.nodes[1].artifacts[1].content_payload.assessment_rubric.options[0].text == "x = 7"


def test_visual_catalog_offers_every_spec_class_with_the_servers_ranges():
    from src.shared.models import SIMULATION_PARAMETER_RANGES

    spec_kinds = [
        json.loads(line)["spec"]["kind"]
        for line in BLOCK_CATALOG.splitlines()
        if line.startswith('{"kind": "VISUAL"')
    ]

    assert spec_kinds == ["CARTESIAN_PLOT", "NUMBER_LINE", "SIMULATION", "BLOCK_DIAGRAM"]
    for kind in spec_kinds:
        assert kind in BLOCK_KIND_RULES
    # Los rangos que lee el modelo son los que valida el servidor.
    for ranges in SIMULATION_PARAMETER_RANGES.values():
        for name, (low, high) in ranges.items():
            assert f"`{name.value}` de {low:g} a {high:g}" in BLOCK_KIND_RULES, name

"""
Pruebas del prompt de generación en una sola llamada (*one-shot*) y de su contrato de salida.

`bundle-v2` (adenda C del protocolo de evaluación, §13) agrega a `bundle-v1` un bloque `CONTRATO DE SALIDA` con
los valores enumerados y los campos obligatorios de `LearningPathBundle`, como ya hacían los prompts del brazo
esqueleto-primero (`skeleton-v1`, `node-v1`). Estas pruebas comprueban que:

- el bloque coincide con el JSON Schema y con los modelos Pydantic (enumerados y campos obligatorios), para que no
  pueda desviarse del contrato que valida el servidor;
- el bloque enumera los mismos valores que los contratos de `skeleton-v1` y `node-v1` (paridad de información entre
  los brazos de la comparación);
- `bundle-v2` es `bundle-v1` más el bloque, sin ningún otro cambio, y `bundle-v1` se conserva byte a byte con la
  huella registrada en el manifiesto de prompts.

No se realizan llamadas reales al LLM.
"""

import json
import sys
from pathlib import Path

import pytest

from src.cloud_generation_service.llm.node_prompt import SYSTEM_NODE_MATERIALIZER_PROMPT_V1
from src.cloud_generation_service.llm.prompt_registry import PROMPT_ID_GENERATION, prompt_sha256
from src.cloud_generation_service.llm.prompt_templates import (
    BUNDLE_OUTPUT_CONTRACT,
    FEW_SHOT_MATH_BLOOM_EXAMPLES,
    GENERATION_PROMPT_VERSIONS,
    PROMPT_VERSION_GENERATION,
    SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1,
    SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2,
    build_generation_messages,
)
from src.cloud_generation_service.llm.skeleton_prompt import SYSTEM_SKELETON_DESIGNER_PROMPT_V1
from src.shared.models import (
    ArtifactType,
    BloomLevel,
    ComparisonOperator,
    EdgeType,
    FeedbackCategory,
    NodeType,
    SubjectArea,
    TargetGradeLevel,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import manual_skeleton_first_eval as harness  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
MANIFEST_PATH = ROOT / "docs" / "04_llm_contracts" / "prompt_registry.json"
SCHEMA_PATH = ROOT / "prototypes" / "reference_implementation" / "src" / "shared" / "schemas" / "learning_path_bundle.json"
CONTRACT_HEADER = "CONTRATO DE SALIDA (estructura, no contenido):\n"


@pytest.fixture(scope="module")
def schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def contract():
    return json.loads(BUNDLE_OUTPUT_CONTRACT)


def _options(value: str) -> list:
    return value.split(" | ")


def _contract_from_prompt(prompt: str) -> dict:
    """El bloque JSON que sigue a «CONTRATO DE SALIDA» en un prompt de sistema."""
    start = prompt.index("CONTRATO DE SALIDA")
    return json.loads(prompt[prompt.index("{", start):prompt.rindex("}") + 1])


def _messages(**overrides):
    values = {
        "subject": "MATHEMATICS",
        "grade_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
        "bloom_target": "APPLY",
        "rag_context": {"retrieved_fragments": []},
        "requested_artifact_types": ["FORMATIVE_ASSESSMENT"],
    }
    values.update(overrides)
    return build_generation_messages(**values)


# ------------------------------------------------------------------ versiones
def test_versions_and_default():
    assert GENERATION_PROMPT_VERSIONS == ("bundle-v1", "bundle-v2")
    assert PROMPT_VERSION_GENERATION == "bundle-v2"
    assert _messages()[0]["content"] == SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2


def test_v2_is_v1_plus_the_contract_block_and_nothing_else():
    assert SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2 == (
        SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1 + "\n" + CONTRACT_HEADER + BUNDLE_OUTPUT_CONTRACT + "\n"
    )
    v1 = _messages(prompt_version="bundle-v1")
    v2 = _messages(prompt_version="bundle-v2")
    assert v1[0]["content"] == SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1
    assert v1[1:] == v2[1:]
    assert v2[1:3] == FEW_SHOT_MATH_BLOOM_EXAMPLES


def test_v1_has_no_contract_block():
    assert "CONTRATO DE SALIDA" not in SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1


def test_v1_fingerprint_matches_the_manifest_history():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    history = {(row["prompt_id"], row["version"]): row for row in manifest["history"]}
    assert prompt_sha256(PROMPT_ID_GENERATION, "bundle-v1") == history[(PROMPT_ID_GENERATION, "bundle-v1")]["sha256"]


def test_unknown_version_is_rejected():
    with pytest.raises(ValueError):
        _messages(prompt_version="bundle-v9")


# ------------------------------------------------------------------ contrato frente al esquema y los modelos
@pytest.mark.parametrize(
    "path, schema_pointer, enum_class",
    [
        (("curriculum_metadata", "subject"), ("properties", "curriculum_metadata", "properties", "subject"), SubjectArea),
        (
            ("curriculum_metadata", "target_level"),
            ("properties", "curriculum_metadata", "properties", "target_level"),
            TargetGradeLevel,
        ),
        (
            ("curriculum_metadata", "bloom_target"),
            ("properties", "curriculum_metadata", "properties", "bloom_target"),
            BloomLevel,
        ),
        (("nodes", 0, "node_type"), ("$defs", "LearningNode", "properties", "node_type"), NodeType),
        (("nodes", 0, "bloom_level"), ("$defs", "LearningNode", "properties", "bloom_level"), BloomLevel),
        (
            ("nodes", 0, "artifacts", 0, "artifact_type"),
            ("$defs", "EducationalArtifact", "properties", "artifact_type"),
            ArtifactType,
        ),
        (
            ("nodes", 0, "artifacts", 0, "content_payload", "static_templates", 0, "feedback_category"),
            ("$defs", "StaticFeedbackTemplate", "properties", "feedback_category"),
            FeedbackCategory,
        ),
        (("edges", 0, "edge_type"), ("$defs", "LearningEdge", "properties", "edge_type"), EdgeType),
        (
            ("edges", 0, "trigger_condition", "operator"),
            ("$defs", "LearningEdge", "properties", "trigger_condition", "anyOf", 0, "properties", "operator"),
            ComparisonOperator,
        ),
    ],
)
def test_contract_enums_match_the_schema_and_the_models(contract, schema, path, schema_pointer, enum_class):
    value = contract
    for key in path:
        value = value[key]
    node = schema
    for key in schema_pointer:
        node = node[key]
    assert sorted(_options(value)) == sorted(node["enum"])
    assert sorted(_options(value)) == sorted(member.value for member in enum_class)


def _required_pairs(schema):
    """(fragmento del contrato, definición del esquema) para cada objeto con campos obligatorios."""
    defs = schema["$defs"]
    return [
        ("raíz", lambda c: c, schema),
        ("curriculum_metadata", lambda c: c["curriculum_metadata"], schema["properties"]["curriculum_metadata"]),
        ("nodo", lambda c: c["nodes"][0], defs["LearningNode"]),
        ("arista", lambda c: c["edges"][0], defs["LearningEdge"]),
        ("artefacto", lambda c: c["nodes"][0]["artifacts"][0], defs["EducationalArtifact"]),
        (
            "content_payload",
            lambda c: c["nodes"][0]["artifacts"][0]["content_payload"],
            defs["EducationalArtifact"]["properties"]["content_payload"],
        ),
        (
            "rúbrica",
            lambda c: c["nodes"][0]["artifacts"][0]["content_payload"]["assessment_rubric"],
            defs["AssessmentRubric"],
        ),
        (
            "opción",
            lambda c: c["nodes"][0]["artifacts"][0]["content_payload"]["assessment_rubric"]["options"][0],
            defs["AssessmentRubric"]["properties"]["options"]["items"],
        ),
        (
            "plantilla",
            lambda c: c["nodes"][0]["artifacts"][0]["content_payload"]["static_templates"][0],
            defs["StaticFeedbackTemplate"],
        ),
    ]


def test_contract_lists_every_required_field(contract, schema):
    for label, select, definition in _required_pairs(schema):
        missing = set(definition["required"]) - set(select(contract))
        assert not missing, f"{label}: faltan {sorted(missing)}"


def test_contract_has_no_field_outside_the_schema(contract, schema):
    for label, select, definition in _required_pairs(schema):
        unknown = set(select(contract)) - set(definition["properties"])
        assert not unknown, f"{label}: campos fuera del esquema {sorted(unknown)}"


def test_contract_example_values_have_the_schema_types(contract):
    assert isinstance(contract["version"], int) and contract["version"] >= 1
    assert isinstance(contract["nodes"][0]["mastery_threshold"], float)
    assert isinstance(contract["curriculum_metadata"]["rag_source_references"], list)
    options = contract["nodes"][0]["artifacts"][0]["content_payload"]["assessment_rubric"]["options"]
    assert [option["is_correct"] for option in options] == [True, False]
    assert "misconception_type" in options[1]


# ------------------------------------------------------------------ paridad con el brazo esqueleto-primero
def _enum_strings(value, found=None):
    """Todas las cadenas con alternativas «A | B» de un contrato, como conjuntos de valores."""
    found = [] if found is None else found
    if isinstance(value, dict):
        for item in value.values():
            _enum_strings(item, found)
    elif isinstance(value, list):
        for item in value:
            _enum_strings(item, found)
    elif isinstance(value, str) and " | " in value:
        found.append(frozenset(_options(value)))
    return found


def test_every_enum_listed_to_the_skeleton_first_arm_is_listed_in_bundle_v2(contract):
    skeleton_first = set(_enum_strings(_contract_from_prompt(SYSTEM_SKELETON_DESIGNER_PROMPT_V1)))
    skeleton_first |= set(_enum_strings(_contract_from_prompt(SYSTEM_NODE_MATERIALIZER_PROMPT_V1)))
    assert skeleton_first <= set(_enum_strings(contract))


def test_bundle_v2_lists_only_enums_of_the_skeleton_first_arm_or_of_curriculum_metadata(contract):
    """Lo único nuevo son los enumerados de `curriculum_metadata`, que en esqueleto-primero completa el servidor."""
    skeleton_first = set(_enum_strings(_contract_from_prompt(SYSTEM_SKELETON_DESIGNER_PROMPT_V1)))
    skeleton_first |= set(_enum_strings(_contract_from_prompt(SYSTEM_NODE_MATERIALIZER_PROMPT_V1)))
    metadata = set(_enum_strings(contract["curriculum_metadata"]))
    assert set(_enum_strings(contract)) - skeleton_first <= metadata


# ------------------------------------------------------------------ arnés de la comparación y ruta one-shot
@pytest.mark.parametrize("version", ["bundle-v1", "bundle-v2"])
def test_harness_baseline_uses_the_configured_generation_prompt(monkeypatch, sample_math_bundle, version):
    monkeypatch.setattr(harness.settings, "generation_prompt_version", version)
    calls = []

    class FakeGenerator:
        def generate_bundle(self, messages, model_preference=None, prompt_version=None):
            calls.append((messages, prompt_version))
            return sample_math_bundle, {"prompt_version": prompt_version}

    request = {
        "subject": "MATHEMATICS",
        "grade_level": "EGB_SUPERIOR_9NO",
        "learning_objective": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
        "bloom_target": "APPLY",
        "requested_artifact_types": ["FORMATIVE_ASSESSMENT"],
    }
    result = harness._run_baseline_phase(FakeGenerator(), {"retrieved_fragments": []}, request)

    assert result["ok"] is True
    messages, prompt_version = calls[0]
    assert prompt_version == version
    expected = SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1 if version == "bundle-v1" else SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2
    assert messages[0]["content"] == expected


@pytest.mark.parametrize("version", ["bundle-v1", "bundle-v2"])
def test_one_shot_route_uses_the_configured_generation_prompt(monkeypatch, tmp_path, sample_math_bundle, version):
    """`POST /api/v1/curriculum/generate-learning-path` construye y registra la versión de GENERATION_PROMPT_VERSION."""
    from fastapi.testclient import TestClient

    from src.cloud_generation_service.api.dependencies import (
        get_generation_service,
        get_material_store,
        get_retriever,
        get_review_service,
    )
    from src.cloud_generation_service.config import settings
    from src.cloud_generation_service.governance import DraftRepository, MaterialStore, ReviewService
    from src.cloud_generation_service.main import app

    monkeypatch.setattr(settings, "generation_prompt_version", version)
    materials = MaterialStore(tmp_path / "materials")
    service = ReviewService(DraftRepository(tmp_path / "drafts"), materials, bundles_dir=tmp_path / "bundles")
    calls = []

    class FakeGenerator:
        def generate_bundle(self, messages, model_preference=None, prompt_version=None):
            calls.append((messages, prompt_version))
            return sample_math_bundle.model_copy(deep=True), {"tier_used": "CLOUD"}

    class FakeRetriever:
        def retrieve_context(self, objective, top_k=3, **kwargs):
            return {"query_objective": objective, "retrieved_fragments": []}

    app.dependency_overrides[get_review_service] = lambda: service
    app.dependency_overrides[get_material_store] = lambda: materials
    app.dependency_overrides[get_generation_service] = lambda: FakeGenerator()
    app.dependency_overrides[get_retriever] = lambda: FakeRetriever()
    try:
        res = TestClient(app).post(
            "/api/v1/curriculum/generate-learning-path",
            headers={"X-User-Id": "doc_1"},
            json={"learning_objective": "Resolver inecuaciones de primer grado con una incógnita en Q."},
        )
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 201, res.text
    messages, prompt_version = calls[0]
    assert prompt_version == version
    expected = SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V1 if version == "bundle-v1" else SYSTEM_INSTRUCTIONAL_DESIGNER_PROMPT_V2
    assert messages[0]["content"] == expected

"""
Pruebas del registro de prompts (PLAN-prompt-registry.md, fase 1; ADR-012).

Cubren que la huella de cada prompt coincide con el manifiesto `docs/04_llm_contracts/prompt_registry.json`,
de modo que cambiar el texto de un prompt sin subir su versión hace fallar la suite, y que las métricas de
cada superficie de generación llevan el identificador, la versión y la huella del prompt usado.
No se realizan llamadas reales al LLM.
"""

import json
from pathlib import Path

import pytest

from src.cloud_generation_service.feedback import (
    PROMPT_VERSION_FEEDBACK_CORRECTION,
    PROMPT_VERSION_FEEDBACK_REFORMULATION,
)
from src.cloud_generation_service.llm import prompt_registry, teacher_context
from src.cloud_generation_service.llm.image_prompt import IMAGE_PROMPT_VERSION
from src.cloud_generation_service.llm.node_prompt import PROMPT_VERSION_NODE
from src.cloud_generation_service.llm.prompt_registry import (
    PROMPTS,
    fingerprint,
    prompt_metadata,
)
from src.cloud_generation_service.llm.prompt_templates import (
    PROMPT_VERSION_GENERATION,
    PROMPT_VERSION_REGENERATION,
)
from src.cloud_generation_service.llm.skeleton_prompt import PROMPT_VERSION_SKELETON
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.llm.video_brief_prompt import PROMPT_VERSION_VIDEO_BRIEF

MANIFEST_PATH = Path(__file__).resolve().parents[4] / "docs" / "04_llm_contracts" / "prompt_registry.json"

BRIEF_PAYLOAD = {
    "title": "La balanza y las ecuaciones",
    "learning_objective": "Resolver ecuaciones de primer grado con una incógnita",
    "total_duration_seconds": 40,
    "script_summary": "Una balanza en equilibrio muestra por qué restamos en ambos lados.",
    "scenes": [
        {"scene_number": 1, "duration_seconds": 20, "narration": "Imagina una balanza equilibrada.",
         "visual_description": "Balanza con cajas", "generation_prompt": "Una balanza de dos platos, animación 2D."},
        {"scene_number": 2, "duration_seconds": 20, "narration": "Quitamos lo mismo de ambos lados.",
         "visual_description": "Se retiran 3 manzanas", "generation_prompt": "Manos retirando manzanas, animación 2D."},
    ],
    "production_steps": ["Abrir la herramienta", "Generar escenas", "Montar y exportar MP4"],
}


@pytest.fixture(scope="module")
def manifest():
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _entries(manifest):
    """Prompts del servicio; los del juez (``eval.*``) viven en scripts/judge y se prueban en test_judge.py."""
    return {entry["prompt_id"]: entry for entry in manifest["prompts"] if entry["prompt_id"].startswith("cloud.")}


# ------------------------------------------------------------------ manifiesto
def test_manifest_ids_are_unique_and_match_the_registry(manifest):
    ids = [entry["prompt_id"] for entry in manifest["prompts"]]
    assert len(ids) == len(set(ids))
    assert {pid for pid in ids if pid.startswith("cloud.")} == set(PROMPTS)


@pytest.mark.parametrize("prompt_id", sorted(PROMPTS))
def test_prompt_text_matches_the_manifest(manifest, prompt_id):
    entry = _entries(manifest)[prompt_id]
    spec = PROMPTS[prompt_id]
    computed = fingerprint(spec.render())
    if entry["version"] == spec.version:
        assert computed == entry["sha256"], (
            f"El texto del prompt '{prompt_id}' cambió sin subir la versión ({spec.version}). "
            "Sube la versión en el código y registra la nueva huella y el cambio en el manifiesto."
        )
    else:
        pytest.fail(
            f"La versión de '{prompt_id}' en el código ({spec.version}) no coincide con el manifiesto "
            f"({entry['version']}). Actualiza el manifiesto con la huella {computed}."
        )


def test_registry_versions_are_the_code_constants():
    assert {spec_id: spec.version for spec_id, spec in PROMPTS.items()} == {
        "cloud.skeleton": PROMPT_VERSION_SKELETON,
        "cloud.node": PROMPT_VERSION_NODE,
        "cloud.generation": PROMPT_VERSION_GENERATION,
        "cloud.regeneration": PROMPT_VERSION_REGENERATION,
        "cloud.video_brief": PROMPT_VERSION_VIDEO_BRIEF,
        "cloud.image": IMAGE_PROMPT_VERSION,
        "cloud.feedback_correction": PROMPT_VERSION_FEEDBACK_CORRECTION,
        "cloud.feedback_reformulation": PROMPT_VERSION_FEEDBACK_REFORMULATION,
    }


def test_every_version_has_a_changelog_row(manifest):
    for entry in manifest["prompts"]:
        assert entry["version"] in {row["version"] for row in entry["changelog"]}, entry["prompt_id"]


# ------------------------------------------------------------------ huella
def test_fingerprint_is_deterministic_and_ignores_key_order():
    a = [[{"role": "user", "content": "hola"}]]
    b = [[{"content": "hola", "role": "user"}]]
    assert fingerprint(a) == fingerprint(b)
    assert len(fingerprint(a)) == 64


def test_fingerprint_changes_with_any_character():
    assert fingerprint([[{"role": "user", "content": "hola"}]]) != fingerprint([[{"role": "user", "content": "hola."}]])


def test_fingerprint_covers_the_shared_teacher_wrapper(monkeypatch, manifest):
    """El envoltorio del material docente forma parte del texto enviado: cambiarlo cambia las huellas."""
    monkeypatch.setattr(teacher_context, "TEACHER_REFERENCE_HEADER", "ENCABEZADO DISTINTO:\n")
    entries = _entries(manifest)
    for prompt_id in ("cloud.skeleton", "cloud.node", "cloud.generation"):
        assert fingerprint(PROMPTS[prompt_id].render()) != entries[prompt_id]["sha256"], prompt_id


def test_prompt_metadata_has_the_three_fields():
    meta = prompt_metadata("cloud.skeleton")
    assert meta == {
        "prompt_id": "cloud.skeleton",
        "prompt_version": PROMPT_VERSION_SKELETON,
        "prompt_sha256": prompt_registry.prompt_sha256("cloud.skeleton"),
    }


# ------------------------------------------------------------------ métricas
class _FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.temperature = None

    def is_configured(self):
        return True

    def invoke_structured_generation(self, messages):
        return self.payload, {"total_tokens": 10, "generation_time_ms": 5, "model": "fake"}


def _service(payload):
    client = _FakeClient(payload)
    return TieredGenerationService(back_client_factory=lambda: client, cloud_client_factory=lambda m=None: client)


def test_bundle_metrics_identify_the_generation_prompt(sample_math_bundle):
    service = _service(sample_math_bundle.model_dump(mode="json"))
    _, metrics = service.generate_bundle([{"role": "user", "content": "genera"}])
    assert {key: metrics[key] for key in ("prompt_id", "prompt_version", "prompt_sha256")} == prompt_metadata(
        "cloud.generation"
    )


@pytest.mark.parametrize("version", ["bundle-v1", "bundle-v2"])
def test_bundle_metrics_identify_the_requested_generation_prompt_version(sample_math_bundle, version):
    service = _service(sample_math_bundle.model_dump(mode="json"))
    _, metrics = service.generate_bundle([{"role": "user", "content": "genera"}], prompt_version=version)
    assert metrics["prompt_version"] == version
    assert metrics["prompt_sha256"] == prompt_registry.prompt_sha256("cloud.generation", version)


def test_video_brief_metrics_identify_the_video_prompt():
    service = _service(BRIEF_PAYLOAD)
    _, metrics = service.generate_video_brief([{"role": "user", "content": "x"}])
    assert {key: metrics[key] for key in ("prompt_id", "prompt_version", "prompt_sha256")} == prompt_metadata(
        "cloud.video_brief"
    )

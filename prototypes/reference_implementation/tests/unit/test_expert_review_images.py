"""
Pruebas de la selección y generación de imágenes de la revisión con expertos.

Trabajan sobre un banco falso en `tmp_path` y un generador falso; no llaman a ningún proveedor (invariante 10).
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import build_expert_review_images as images  # noqa: E402
from src.cloud_generation_service.llm.image_base import (  # noqa: E402
    GeneratedImage,
    ImageGenerationError,
    ImageProviderTransientError,
)

PRIMARY = images.PRIMARY_MODEL_DIR
SECONDARY = images.SECONDARY_MODEL_DIR


def media(block_id, description="Una balanza."):
    return {
        "kind": "MEDIA",
        "block_id": block_id,
        "media_kind": "IMAGE",
        "request": {"description": description, "purpose": "Mostrar la igualdad."},
        "accessibility": {"alt_text": "Balanza.", "long_description": "Dos platos."},
        "asset": None,
    }


def write_bundle(bank, objective, run, model_dir, blocks):
    directory = bank / objective / f"run_{run}" / model_dir
    directory.mkdir(parents=True)
    bundle = {
        "curriculum_metadata": {"target_level": "EGB_SUPERIOR_9NO"},
        "nodes": [
            {"node_id": "n1", "title": "Igualdad", "artifacts": [{"artifact_id": "a1", "content_payload": {"blocks": blocks}}]}
        ],
    }
    (directory / images.BUNDLE_NAME).write_text(json.dumps(bundle), encoding="utf-8")


@pytest.fixture
def bank(tmp_path):
    root = tmp_path / "banco"
    write_bundle(root, "math-a", 2, PRIMARY, [media("p1")])
    write_bundle(root, "math-a", 3, PRIMARY, [media("p2")])
    write_bundle(root, "science-x", 1, PRIMARY, [media("ciencia")])
    write_bundle(root, "math-a", 1, SECONDARY, [media("s_a")])
    write_bundle(root, "math-b", 1, SECONDARY, [media("s_b1"), media("s_b2")])
    write_bundle(root, "math-c", 1, SECONDARY, [media("s_c")])
    write_bundle(root, "math-d", 2, SECONDARY, [media("s_d"), {"kind": "TEXT", "block_id": "t"}])
    return root


def selection(bank, seed=7):
    return images.select_slots(images.collect_slots(bank, PRIMARY), images.collect_slots(bank, SECONDARY), seed)


class FakeGenerator:
    model = "falso"
    size = "1024x1024"
    quality = "low"

    def __init__(self, errors=(), cost=0.014):
        self.errors = list(errors)
        self.cost = cost
        self.prompts = []

    def generate(self, prompt):
        self.prompts.append(prompt)
        if self.errors:
            error = self.errors.pop(0)
            if error is not None:
                raise error
        return GeneratedImage(data=b"\x89PNG", provider="fake", model="falso", estimated_cost_usd=self.cost,
                              latency_seconds=1.0, input_tokens=156, output_tokens=439)


def test_collect_reads_only_math_image_slots(bank):
    assert sorted(slot.block_id for slot in images.collect_slots(bank, PRIMARY)) == ["p1", "p2"]
    assert len(images.collect_slots(bank, SECONDARY)) == 5


def test_selection_is_deterministic(bank):
    assert selection(bank) == selection(bank)


def test_selection_has_one_primary_and_three_secondary_from_distinct_objectives(bank):
    selected = selection(bank)

    primary = [slot for slot in selected if slot.model_dir == PRIMARY]
    secondary = [slot for slot in selected if slot.model_dir == SECONDARY]
    assert len(primary) == 1 and len(secondary) == 3
    objectives = [slot.objective_id for slot in secondary]
    assert len(set(objectives)) == 3 and primary[0].objective_id not in objectives


def test_selection_fails_without_enough_objectives(bank):
    primary = images.collect_slots(bank, PRIMARY)
    only_one = [slot for slot in images.collect_slots(bank, SECONDARY) if slot.objective_id == "math-b"]

    with pytest.raises(ValueError, match="objetivos"):
        images.select_slots(primary, only_one, 7)


def test_prompt_uses_the_service_template(bank):
    prompt = images.prompt_for(selection(bank)[0])

    assert "No incluyas texto" in prompt and "EGB_SUPERIOR_9NO" in prompt and "Igualdad" in prompt


def test_each_slot_gets_one_attempt_and_is_recorded(bank, tmp_path):
    generator = FakeGenerator()
    out = tmp_path / "salida"

    manifest = images.generate_all(selection(bank), generator, out, 0.10, 7)

    assert len(generator.prompts) == 4
    assert [image["status"] for image in manifest["images"]] == ["generated"] * 4
    assert sorted(path.name for path in out.iterdir()) == ["I1.png", "I2.png", "I3.png", "I4.png", "manifest.json"]
    assert manifest["spent_usd"] == pytest.approx(0.056)
    saved = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert saved["images"][0]["sha256"] and saved["generator"]["model"] == "falso"


def test_a_rejected_image_is_kept_as_a_failure_and_not_replaced(bank, tmp_path):
    generator = FakeGenerator(errors=[ImageGenerationError("moderation_blocked")])

    manifest = images.generate_all(selection(bank), generator, tmp_path / "salida", 0.10, 7)

    assert len(generator.prompts) == 4
    assert manifest["images"][0]["status"] == "failed_provider"
    assert not (tmp_path / "salida" / "I1.png").exists()


def test_a_transient_failure_is_retried_and_logged(bank, tmp_path):
    generator = FakeGenerator(errors=[ImageProviderTransientError("sin red"), None])

    manifest = images.generate_all(selection(bank), generator, tmp_path / "salida", 0.10, 7)

    first = manifest["images"][0]
    assert first["status"] == "generated" and len(first["attempts"]) == 2 and first["attempts"][0]["transient"] is True


def test_persistent_transient_failure_stops_at_the_attempt_limit(bank, tmp_path):
    errors = [ImageProviderTransientError("sin red") for _ in range(images.MAX_ATTEMPTS)]
    generator = FakeGenerator(errors=errors)

    manifest = images.generate_all(selection(bank), generator, tmp_path / "salida", 0.10, 7)

    assert manifest["images"][0]["status"] == "failed_transient"
    assert len(manifest["images"][0]["attempts"]) == images.MAX_ATTEMPTS


def test_spend_cap_stops_further_calls(bank, tmp_path):
    generator = FakeGenerator(cost=0.06)

    manifest = images.generate_all(selection(bank), generator, tmp_path / "salida", 0.10, 7)

    assert len(generator.prompts) == 1
    assert [image["status"] for image in manifest["images"]] == ["generated"] + ["skipped_spend_cap"] * 3


def test_dry_run_writes_nothing_and_needs_no_generator(bank, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(images, "build_image_generator", lambda *_: pytest.fail("no debe construir el generador"))

    assert images.main(["--bank", str(bank), "--seed", "7", "--output-dir", str(tmp_path / "salida")]) == 0

    assert not (tmp_path / "salida").exists() and "Sin --execute" in capsys.readouterr().out


def test_execute_refuses_an_existing_directory(bank, tmp_path):
    existing = tmp_path / "salida"
    existing.mkdir()

    with pytest.raises(SystemExit):
        images.main(["--bank", str(bank), "--seed", "7", "--output-dir", str(existing), "--execute"])

"""
Pruebas de los ítems de la corrida de humo de la condición N (AUDIO_SYNTHESIS_PROTOCOL.md AR6; decisiones 1 y 2 de
PLAN-audio-smoke-cloud.md).

Verifican que S2 y S3 son el segundo THEORETICAL_EXPLANATION del primer camino de cada asignatura (fuera de la
muestra, que usa el primero), que S1 es la frase de prueba, la forma que acepta run_cloud_tts.load_corpus, el rechazo
de «<» y «>», la reproducibilidad byte a byte y que no se sobrescribe un archivo. Sin llamadas a modelos.
"""

import json

import pytest

from scripts import build_smoke_items
from scripts.build_smoke_items import TEST_PHRASE, SmokeItemsError, build_items, main
from scripts.run_cloud_tts import load_corpus


def _artifact(artifact_id, artifact_type, text):
    return {"artifact_id": artifact_id, "artifact_type": artifact_type, "content_payload": {"text_content": text}}


def _write_sample(root, extra_explanation=True):
    paths = {
        "math-b": "MATHEMATICS",
        "math-a": "MATHEMATICS",
        "science-z": "NATURAL_SCIENCES",
    }
    for objective, subject in paths.items():
        nodes = [
            {"node_id": "node_01", "artifacts": [_artifact("a1", "THEORETICAL_EXPLANATION", f"Primera de {objective}.")]},
            {"node_id": "node_02", "artifacts": [_artifact("a2", "WORKED_EXAMPLE", "Ejemplo.")]},
        ]
        if extra_explanation:
            nodes.append({"node_id": "node_03", "artifacts": [_artifact("a3", "THEORETICAL_EXPLANATION", "Segunda explicación: x ≥ 2.")]})
        bundle = {"curriculum_metadata": {"subject": subject}, "nodes": nodes}
        path = root / objective / "run_1" / "bundle_skeleton_first.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
    return root


def test_items_are_the_test_phrase_and_the_second_explanations(tmp_path):
    data = build_items(_write_sample(tmp_path / "muestra"))
    items = {item["item_id"]: item for item in data["items"]}
    assert list(items) == ["S1", "S2", "S3"]
    assert items["S1"]["text"] == TEST_PHRASE
    assert items["S2"]["objective_id"] == "math-a"  # primer camino de Matemática en orden alfabético
    assert items["S2"]["source"]["artifact_id"] == "a3" and items["S2"]["source"]["position"] == 2
    assert items["S3"]["objective_id"] == "science-z"
    assert items["S2"]["verbalized"] == "Segunda explicación: x mayor o igual que 2."
    assert data["rules_version"] == build_smoke_items.RULES_VERSION


def test_items_are_accepted_by_the_cloud_script(tmp_path):
    out = tmp_path / "humo" / "items_humo.json"
    assert main(["--sample-dir", str(_write_sample(tmp_path / "muestra")), "--output", str(out)]) == 0
    corpus, items = load_corpus(out, None)
    assert [item["item_id"] for item in items] == ["S1", "S2", "S3"]
    assert corpus["plan"] == "thesis/PLAN-audio-smoke-cloud.md"


def test_build_is_reproducible_and_never_overwrites(tmp_path):
    sample = _write_sample(tmp_path / "muestra")
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    assert main(["--sample-dir", str(sample), "--output", str(first)]) == 0
    assert main(["--sample-dir", str(sample), "--output", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert b"\r\n" not in first.read_bytes()
    assert main(["--sample-dir", str(sample), "--output", str(first)]) == 1


def test_a_path_without_a_second_explanation_fails(tmp_path):
    with pytest.raises(SmokeItemsError, match="no tiene un segundo THEORETICAL_EXPLANATION"):
        build_items(_write_sample(tmp_path / "muestra", extra_explanation=False))


def test_angle_brackets_are_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(build_smoke_items, "verbalize", lambda text: "a < b")
    with pytest.raises(SmokeItemsError, match="«<» o «>»"):
        build_items(_write_sample(tmp_path / "muestra"))


def test_s1_is_the_approved_test_phrase_of_the_protocol():
    protocol = (build_smoke_items.ROOT.parents[1] / "thesis" / "AUDIO_SYNTHESIS_PROTOCOL.md").read_text(encoding="utf-8")
    assert f"> {TEST_PHRASE}" in protocol

"""
Pruebas de la instantánea de recuperación curricular (PLAN-curriculum-expansion.md, Fases 0 y 2).

Sin llamadas a modelos: usan las semillas del repositorio y el conjunto dorado de 12 objetivos, y escriben en
``tmp_path``.
"""

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import snapshot_retrieval as snap  # noqa: E402

SEED_DIR = ROOT / "src" / "cloud_generation_service" / "rag" / "curriculum_data"


@pytest.fixture(scope="module")
def snapshot():
    return snap.build_snapshot(snap.DEFAULT_GOLDEN_SET, SEED_DIR)


def test_every_golden_objective_keeps_its_expected_code_first_by_score(snapshot):
    # Criterio de salida de la ampliación (enmendado el 2026-11-12): crecer el corpus o reasignar grados no puede
    # quitarle al código esperado el primer lugar por puntuación ni sacarlo de los 3 fragmentos de la ruta.
    assert snapshot["summary"]["objectives"] == 12
    displaced = [item["objective_id"] for item in snapshot["objectives"] if not item["expected_first_by_score"]]
    assert displaced == []
    assert all(item["expected_in_top_k"] for item in snapshot["objectives"])
    assert snap.passes_regression(snapshot)


def test_snapshot_mirrors_the_route_call_and_respects_subject(snapshot):
    assert snapshot["call"]["top_k"] == 3
    for item in snapshot["objectives"]:
        assert 1 <= len(item["top_k"]) <= 3
        prefix = "M." if item["subject"] == "MATHEMATICS" else "CN."
        assert all(entry["code"].startswith(prefix) for entry in item["top_k"])
        assert all(entry["code"].startswith(prefix) for entry in item["subject_ranking"])
        ranking_scores = [entry["score"] for entry in item["subject_ranking"]]
        assert ranking_scores == sorted(ranking_scores, reverse=True)


def test_snapshot_is_deterministic(snapshot):
    again = snap.build_snapshot(snap.DEFAULT_GOLDEN_SET, SEED_DIR)
    assert again["objectives"] == snapshot["objectives"]
    assert again["corpus"] == snapshot["corpus"]


def test_snapshot_records_corpus_and_code_fingerprints(snapshot):
    seeds = {Path(item["path"]).name: item for item in snapshot["corpus"]["seed_files"]}
    assert set(seeds) == {"seed_math_egb.json", "seed_science_egb.json"}
    assert snapshot["corpus"]["indexed_fragments"] == sum(item["entries"] for item in seeds.values())
    assert all(len(item["sha256"]) == 64 for item in seeds.values())
    assert {Path(item["path"]).name for item in snapshot["retrieval_code"]} == {"retriever.py", "vector_store.py"}
    assert len(snapshot["golden_set"]["sha256"]) == 64


def test_cli_writes_both_files_and_refuses_a_non_empty_output(tmp_path, capsys):
    out = tmp_path / "retrieval_snapshot_antes"
    assert snap.main(["--output-dir", str(out)]) == 0
    data = json.loads((out / "snapshot.json").read_text(encoding="utf-8"))
    assert data["schema_version"] == "retrieval_snapshot.v1"
    assert "| `math-algebraic-language-8no` |" in (out / "RESUMEN.md").read_text(encoding="utf-8")

    with pytest.raises(SystemExit):
        snap.main(["--output-dir", str(out)])
    assert "no está vacía" in capsys.readouterr().err


def test_cli_exits_non_zero_when_an_expected_code_is_displaced(tmp_path):
    # Un fragmento añadido que copia el texto de un objetivo debe desplazar al código esperado y hacerlo visible.
    data_dir = tmp_path / "curriculum_data"
    shutil.copytree(SEED_DIR, data_dir)
    golden = json.loads(snap.DEFAULT_GOLDEN_SET.read_text(encoding="utf-8"))
    target = golden["objectives"][0]
    decoy = {
        "fragment_id": "MINEDUC-M.4.9.99",
        "curriculum_standard_code": "M.4.9.99",
        "subject": target["subject"],
        "grade_level": target["grade_level"],
        "content_text": target["learning_objective"] * 3,
        "key_concepts": [],
        "documented_misconceptions": [],
    }
    (data_dir / "seed_decoy.json").write_text(json.dumps([decoy], ensure_ascii=False), encoding="utf-8")

    out = tmp_path / "despues"
    assert snap.main(["--data-dir", str(data_dir), "--output-dir", str(out)]) == 1
    result = json.loads((out / "snapshot.json").read_text(encoding="utf-8"))
    first = next(item for item in result["objectives"] if item["objective_id"] == target["objective_id"])
    assert first["expected_first"] is False
    assert first["expected_first_by_score"] is False
    assert first["top_k"][0]["code"] == "M.4.9.99"
    assert "| **no** |" in (out / "RESUMEN.md").read_text(encoding="utf-8")


def test_grade_preference_alone_is_reported_but_not_a_regression(tmp_path):
    # Un código del mismo grado puede quedar delante por la preferencia de grado sin ganar por puntuación.
    data_dir = tmp_path / "curriculum_data"
    shutil.copytree(SEED_DIR, data_dir)
    math_path = data_dir / "seed_math_egb.json"
    entries = json.loads(math_path.read_text(encoding="utf-8"))
    for entry in entries:
        if entry["curriculum_standard_code"] == "M.4.1.20":
            entry["grade_level"] = "EGB_SUPERIOR_8VO"
    math_path.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")

    result = snap.build_snapshot(snap.DEFAULT_GOLDEN_SET, data_dir)
    item = next(o for o in result["objectives"] if o["objective_id"] == "math-linear-equations-q-9no")
    assert item["top_k"][0]["code"] != "M.4.1.20"
    assert item["expected_first"] is False
    assert item["expected_first_by_score"] is True and item["expected_in_top_k"] is True
    assert snap.passes_regression(result)

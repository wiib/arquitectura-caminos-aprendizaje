"""
Revisión humana de errores de corrección (R8; MODEL_SELECTION_PROTOCOL.md §6.3, v0.11, `SM-D9`).

Cubren la selección de casos (mayoría de muestras de al menos un juez o verificación determinista no coincidente),
el material ciego (códigos neutros, sin modelo, brazo ni ruta), la revisión de la hoja completada, `SM-P6` contado
solo con errores confirmados y la línea de órdenes. Ninguna prueba llama a un modelo.
"""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from judge import error_review, items as judge_items  # noqa: E402

RAG = {"retrieved_fragments": [{"curriculum_standard_code": "M.4.1.20", "official_source": "Currículo", "content_text": "Resolver ecuaciones lineales."}]}
MODELS = {
    "deepseek:deepseek-flash": "model_selection_2026-11-10/math-linear-equations-q-9no/run_1/deepseek__deepseek-flash::skeleton_first",
    "gemini:gemini-3.8-flash": "model_selection_2026-11-10/math-linear-equations-q-9no/run_1/gemini__gemini-3.8-flash::skeleton_first",
}


@pytest.fixture
def items(sample_math_bundle):
    bundle = sample_math_bundle.model_dump(mode="json")
    built = []
    for model, path_key in MODELS.items():
        meta = {"model": model, "arm": "skeleton_first", "objective_id": "math-linear-equations-q-9no", "run_index": 1}
        built += judge_items.items_for_path(bundle, RAG, path_key=path_key, meta=meta)
    for item in built:  # verificación determinista controlada por la prueba
        if item["kind"] == "node":
            item["deterministic"] = [{"artefacto": label, "computed": "no_aplica"} for label in item["artifact_labels"]]
    return built


def _nodes(items, model):
    return [item for item in items if item["kind"] == "node" and item["model"] == model]


def _judgments(items, flags=None, samples=3):
    """Juicios de un juez: todo verificable y sin error, salvo ``flags`` = {(item_id, artefacto): muestras con error}."""
    flags = flags or {}
    rows = []
    for item in items:
        if item["kind"] != "node":
            continue
        for sample in range(1, samples + 1):
            verification = [
                {
                    "artefacto": label,
                    "verificable": True,
                    "solucion_propia": "x = 5",
                    "error": sample <= flags.get((item["item_id"], label), 0),
                    "detalle": "el resultado no satisface la ecuación" if sample <= flags.get((item["item_id"], label), 0) else "",
                }
                for label in item["artifact_labels"]
            ]
            rows.append({"item_id": item["item_id"], "sample": sample, "judgment": {"verificacion": verification, "dimensiones": []}})
    return rows


def _target(items, model, index=0):
    node = _nodes(items, model)[index]
    return node, node["artifact_labels"][0]


# ------------------------------------------------------------------ selección
def test_a_case_needs_a_majority_of_one_judge_or_a_failed_deterministic_check(items):
    deep_node, deep_label = _target(items, "deepseek:deepseek-flash")
    gem_node, gem_label = _target(items, "gemini:gemini-3.8-flash")
    minority_node, minority_label = _target(items, "gemini:gemini-3.8-flash", 1)
    gem_node["deterministic"][0] = {"artefacto": gem_label, "computed": "no_coincide", "equation": "3x+5=20", "expected": "5", "marked": "6"}
    judges = {
        "juez_a": _judgments(items, {(deep_node["item_id"], deep_label): 2, (minority_node["item_id"], minority_label): 1}),
        "juez_b": _judgments(items),
    }
    review = {(a["item_id"], a["artefacto"]): a for a in error_review.classify(items, judges) if a["to_review"]}
    assert set(review) == {(deep_node["item_id"], deep_label), (gem_node["item_id"], gem_label)}
    assert review[(deep_node["item_id"], deep_label)]["flagged_by"] == ["juez_a"]
    assert review[(gem_node["item_id"], gem_label)]["flagged_by"] == []


def test_artifacts_no_one_can_verify_are_left_out(items):
    rows = _judgments(items)
    for row in rows:
        for entry in row["judgment"]["verificacion"]:
            entry["verificable"] = False
    assert error_review.classify(items, {"juez_a": rows}) == []


def test_an_error_flag_on_a_sample_that_is_not_verifiable_does_not_count(items):
    node, label = _target(items, "deepseek:deepseek-flash")
    rows = _judgments(items, {(node["item_id"], label): 3})
    for row in rows:
        if row["item_id"] == node["item_id"]:
            row["judgment"]["verificacion"][0]["verificable"] = row["sample"] == 1
    assert not any(a["to_review"] for a in error_review.classify(items, {"juez_a": rows}))


# ------------------------------------------------------------------ material ciego
def test_review_material_hides_model_arm_and_path_and_is_reproducible(items):
    node, label = _target(items, "deepseek:deepseek-flash")
    other, other_label = _target(items, "gemini:gemini-3.8-flash")
    judges = {"juez_a": _judgments(items, {(node["item_id"], label): 3, (other["item_id"], other_label): 2}), "juez_b": _judgments(items)}
    review = error_review.build_review(items, judges, seed=7)

    assert [row["caso"] for row in review["rows"]] == ["R001", "R002"]
    visible = review["booklet"] + json.dumps(review["rows"], ensure_ascii=False)
    for secret in ("deepseek", "gemini", "skeleton_first", "run_1", "model_selection"):
        assert secret not in visible.lower()
    assert "el resultado no satisface la ecuación" in review["booklet"]
    assert {entry["model"] for entry in review["key"].values()} == set(MODELS)
    assert error_review.build_review(items, judges, seed=7)["rows"] == review["rows"]


def test_material_that_would_reveal_the_model_is_refused(items):
    node, label = _target(items, "deepseek:deepseek-flash")
    node["messages"]["user"] = node["messages"]["user"].replace("<nodo>\n", "<nodo>\nGenerado por deepseek-flash.\n")
    judges = {"juez_a": _judgments(items, {(node["item_id"], label): 3})}
    with pytest.raises(error_review.ReviewError, match="metadatos ocultos"):
        error_review.build_review(items, judges, seed=1)


def test_spanish_words_that_contain_a_path_fragment_are_not_leaks():
    assert not error_review._appears("model", "Un modelo lineal")
    assert error_review._appears("deepseek-flash", "salida de deepseek-flash.")


# ------------------------------------------------------------------ hoja y SM-P6
def _completed(review, decisions):
    rows = []
    for row in review["rows"]:
        decision, reason = decisions[row["caso"]]
        rows.append({**row, "decision": decision, "motivo": reason, "revisor": "autor"})
    return rows


def test_the_sheet_must_be_complete_and_decided(items):
    node, label = _target(items, "deepseek:deepseek-flash")
    other, other_label = _target(items, "gemini:gemini-3.8-flash")
    review = error_review.build_review(items, {"juez_a": _judgments(items, {(node["item_id"], label): 3, (other["item_id"], other_label): 3})}, seed=3)
    rows = _completed(review, {"R001": ("dudoso", "no está claro"), "R002": ("quizás", "")})
    problems = error_review.check_sheet(rows + [{"caso": "R999", "decision": "error", "motivo": "x"}], review["key"])
    assert any("sigue dudoso" in p for p in problems)
    assert any("decisión «quizás»" in p for p in problems)
    assert any("falta el motivo" in p for p in problems)
    assert any("R999" in p for p in problems)
    assert any("Faltan 1 casos" in p for p in error_review.check_sheet(rows[:1], review["key"]))


def test_sm_p6_counts_only_confirmed_errors(items):
    deep_node, deep_label = _target(items, "deepseek:deepseek-flash")
    gem_node, gem_label = _target(items, "gemini:gemini-3.8-flash")
    gem_node["deterministic"][0] = {"artefacto": gem_label, "computed": "no_coincide", "equation": "3x+5=20", "expected": "5", "marked": "6"}
    judges = {"juez_a": _judgments(items, {(deep_node["item_id"], deep_label): 3}), "juez_b": _judgments(items)}
    review = error_review.build_review(items, judges, seed=5)
    code_of = {(entry["item_id"], entry["artefacto"]): code for code, entry in review["key"].items()}
    rows = _completed(review, {
        code_of[(deep_node["item_id"], deep_label)]: ("sin_error", "el juez resolvió mal la ecuación"),
        code_of[(gem_node["item_id"], gem_label)]: ("error", "la opción marcada no es la solución"),
    })
    report = error_review.score(items, judges, review["key"], rows)

    per_model_verifiable = sum(len(n["artifact_labels"]) for n in _nodes(items, "gemini:gemini-3.8-flash"))
    gemini = report["per_model"]["gemini:gemini-3.8-flash"]
    deepseek = report["per_model"]["deepseek:deepseek-flash"]
    assert gemini["confirmed_errors"] == 1 and gemini["verifiable"] == per_model_verifiable
    assert gemini["sm_p6"] == pytest.approx(1 - 1 / per_model_verifiable, abs=1e-6)
    assert deepseek["confirmed_errors"] == 0 and deepseek["sm_p6"] == 1.0
    assert deepseek["reviewed"] == 1 and deepseek["discarded"] == 1
    assert report["per_source"]["juez_a"] == {"flagged": 1, "confirmed": 0, "discarded": 1}
    assert report["per_source"]["determinista"] == {"flagged": 1, "confirmed": 1, "discarded": 0}
    assert report["per_path"][MODELS["gemini:gemini-3.8-flash"]]["confirmed_errors"] == 1


def test_score_refuses_a_key_from_other_judgments(items):
    node, label = _target(items, "deepseek:deepseek-flash")
    review = error_review.build_review(items, {"juez_a": _judgments(items, {(node["item_id"], label): 3})}, seed=1)
    rows = _completed(review, {"R001": ("error", "resultado incorrecto")})
    with pytest.raises(error_review.ReviewError, match="no corresponde"):
        error_review.score(items, {"juez_a": _judgments(items)}, review["key"], rows)


# ------------------------------------------------------------------ línea de órdenes
def _write_judge(directory: Path, name: str, rows):
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(json.dumps({"judge": name}), encoding="utf-8")
    (directory / "judgments.jsonl").write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")


def _run(*args):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "build_error_review.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


def test_cli_builds_the_review_refuses_to_overwrite_and_scores(items, tmp_path):
    node, label = _target(items, "deepseek:deepseek-flash")
    items_path = tmp_path / "items.jsonl"
    judge_items.write_items(items, items_path)
    _write_judge(tmp_path / "haiku", "claude-haiku", _judgments(items, {(node["item_id"], label): 2}))
    _write_judge(tmp_path / "glm", "glm-flash", _judgments(items))
    review_dir = tmp_path / "revision"
    judges = ["--judge-dirs", tmp_path / "haiku", tmp_path / "glm"]

    built = _run("build", "--items", items_path, *judges, "--seed", 42, "--output-dir", review_dir)
    assert built.returncode == 0, built.stdout + built.stderr
    assert "1 casos a revisión" in built.stdout
    assert {p.name for p in review_dir.iterdir()} == {"hoja_revision.csv", "cuadernillo.md", "clave.json"}
    assert _run("build", "--items", items_path, *judges, "--seed", 42, "--output-dir", review_dir).returncode == 2

    unchecked = _run("score", "--items", items_path, *judges, "--review-dir", review_dir)
    assert unchecked.returncode == 1 and "falta el motivo" in unchecked.stdout

    sheet = review_dir / "hoja_revision.csv"
    with sheet.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows[0].update(decision="error", motivo="el resultado final no satisface la ecuación", revisor="autor")
    error_review.write_sheet(rows, sheet)
    output = tmp_path / "sm_p6.json"
    scored = _run("score", "--items", items_path, *judges, "--review-dir", review_dir, "--output", output)
    assert scored.returncode == 0, scored.stdout + scored.stderr
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["judges"] == ["claude-haiku", "glm-flash"] and report["seed"] == 42
    assert report["per_model"]["deepseek:deepseek-flash"]["confirmed_errors"] == 1

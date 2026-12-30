"""
Pruebas del conjunto de calibración por defectos sembrados (thesis/QUALITY_CHECKLIST.md §3; V-07, fase 3).

Usan una muestra sintética de 12 objetivos × 2 brazos cuyos nodos tienen todo lo que buscan las reglas, y una clave
de R4 sintética con los nodos «vistos». Ningún caso llama a un proveedor real.
"""

import copy
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from judge import calibration, checklist_calibration as cc, items as judge_items, render  # noqa: E402

RAG = {"retrieved_fragments": [{"curriculum_standard_code": "M.4.1.20", "official_source": "Currículo", "content_text": "Destreza."}]}
LONG_PARAGRAPH = (
    "La energía se transforma de una forma a otra sin crearse ni destruirse, y en cada transformación una parte se "
    "disipa como calor hacia el entorno, lo que explica por qué ninguna máquina real alcanza un rendimiento perfecto."
)


def _artifact(kind, text, *, rubric=None, hints=(), templates=()):
    payload = {"text_content": text, "hints": list(hints), "static_templates": list(templates)}
    if rubric:
        payload["assessment_rubric"] = rubric
    return {"artifact_id": kind.lower(), "artifact_type": kind, "content_payload": payload}


def _rubric(question, correct, *distractors):
    options = [{"option_id": "a", "text": correct, "is_correct": True, "pedagogical_explanation": "Bien.", "misconception_type": None}]
    options += [
        {"option_id": f"d{index}", "text": text, "is_correct": False, "pedagogical_explanation": "Revisa.", "misconception_type": f"tipo_{index}"}
        for index, text in enumerate(distractors)
    ]
    return {"question_prompt": question, "options": options}


def _bundle(subject, objective):
    unit = "m/s²" if subject == "NATURAL_SCIENCES" else "kg"
    nodes = [
        [
            _artifact(
                "THEORETICAL_EXPLANATION",
                f"Tema {objective}. Este valor se llama coeficiente y acompaña a la letra.\n\n{LONG_PARAGRAPH}\n\n"
                "Luego el coeficiente se multiplica.",
            ),
            _artifact("CONTEXTUAL_ANALOGY", f"Una analogía de {objective} con una balanza en equilibrio."),
        ],
        [_artifact("WORKED_EXAMPLE", f"Resolvemos 3x + 5 = 20. Restamos 5: 3x = 15. Dividimos entre 3: x = 5. La masa es 4 {unit}.")],
        [_artifact("FORMATIVE_ASSESSMENT", "Responde.", rubric=_rubric("En el ejemplo, ¿cuál es el valor de x?", "5", "15", "25"))],
        [
            _artifact(
                "THEORETICAL_EXPLANATION",
                f"Un error común es olvidar el signo en {objective}. La suma es conmutativa y el orden no importa.",
                hints=["Cuidado con el signo."],
                templates=[{"template_id": "t1", "feedback_category": "MISCONCEPTION_REMEDIATION", "raw_template_text": "Revisa {x}.", "variables": ["x"]}],
            )
        ],
        [_artifact("FORMATIVE_ASSESSMENT", "Elige.", rubric=_rubric("¿Qué propiedad se usa al reordenar?", "La conmutativa", "La asociativa", "La distributiva"))],
        [_artifact("THEORETICAL_EXPLANATION", f"Resumen breve de {objective} para cerrar el camino.")],
    ]
    return {
        "bundle_id": f"b-{objective}",
        "curriculum_metadata": {"title": objective, "subject": subject, "target_level": "EGB_SUPERIOR_9NO", "learning_objective": "Objetivo de prueba.", "rag_source_references": ["M.4.1.20"]},
        "nodes": [
            {"node_id": f"node_{index:02d}", "title": f"Nodo {index}", "bloom_level": "APPLY", "artifacts": artifacts}
            for index, artifacts in enumerate(nodes, start=1)
        ],
        "edges": [],
    }


def _sample(root: Path) -> Path:
    for subject in ("MATHEMATICS", "NATURAL_SCIENCES"):
        for number in range(1, 7):
            objective = f"{subject.lower()}-{number}"
            directory = root / objective / "run_1"
            directory.mkdir(parents=True)
            (directory / "results.json").write_text(json.dumps({"config": {"model": "deepseek:deepseek-flash", "objective_id": objective, "run_index": 1}}))
            (directory / "rag_context.json").write_text(json.dumps(RAG))
            for filename in judge_items.ARM_FILES.values():
                (directory / filename).write_text(json.dumps(_bundle(subject, objective)))
    return root


def _r4_key(root: Path, path: Path) -> Path:
    """Clave R4 sintética: dos caminos completos y dos nodos sueltos «vistos»."""
    items = [
        {"item_id": "CAL-01", "kind": "path", "source_item_id": "mathematics-1/run_1::skeleton_first", "source_dir": "mathematics-1/run_1", "arm": "skeleton_first"},
        {"item_id": "CAL-02", "kind": "path", "source_item_id": "natural_sciences-1/run_1::one_shot", "source_dir": "natural_sciences-1/run_1", "arm": "one_shot"},
        {"item_id": "CAL-03", "kind": "node", "source_item_id": "mathematics-2/run_1::one_shot::N3", "source_dir": "mathematics-2/run_1", "arm": "one_shot"},
        {"item_id": "CAL-04", "kind": "node", "source_item_id": "natural_sciences-2/run_1::skeleton_first::N4", "source_dir": "natural_sciences-2/run_1", "arm": "skeleton_first"},
    ]
    path.write_text(json.dumps({"seed": 1, "items": items}))
    return path


@pytest.fixture
def sample(tmp_path):
    root = _sample(tmp_path / "sample")
    paths = calibration.load_paths(judge_items.discover_paths(root, ("skeleton_first", "one_shot")))
    seen = cc.load_seen_nodes(_r4_key(root, tmp_path / "clave.json"), paths, root=root)
    return root, paths, seen


def test_seen_nodes_cover_r4_path_items_and_node_items(sample):
    root, paths, seen = sample
    assert len(seen) == 6 + 6 + 1 + 1
    assert ("mathematics-2/run_1", "one_shot", "node_03") in seen
    assert ("mathematics-2/run_1", "skeleton_first", "node_03") not in seen


def test_build_has_72_items_and_a_40_item_human_subsample_of_unseen_nodes(sample):
    root, paths, seen = sample
    result = cc.build_checklist_calibration(paths, root=root, seed=3, seen=seen)

    assert cc.verify_checklist_calibration(result, paths, root=root, seen=seen) == []
    assert result["shortfalls"] == []
    key = result["key"]
    assert len(key) == 72 and [entry["item_id"] for entry in key] == [f"CHK-{index:02d}" for index in range(1, 73)]
    human = [entry for entry in key if entry["human_subsample"]]
    assert len(human) == 40
    assert all((entry["source_dir"], entry["arm"], entry["node_id"]) not in seen for entry in human)
    defects = [entry["defect"] for entry in key if entry["defect"]]
    graves = [defect for defect in defects if defect["severity"] == "grave"]
    assert {dimension: sum(d["dimension"] == dimension for d in graves) for dimension in (1, 3, 4, 5, 7)} == dict.fromkeys((1, 3, 4, 5, 7), 8)
    assert sum(defect["severity"] == "leve" for defect in defects) == 8
    assert sum(entry["defect"] is None for entry in key) == 24 and sum(entry["defect"] is None for entry in human) == 16
    assert sum(entry["defect"] is not None and entry["defect"]["severity"] == "grave" for entry in human) == 20
    assert set(result["bundles"]) == {entry["item_id"] for entry in key if entry["defect"]}


def test_build_is_deterministic_for_a_seed(sample):
    root, paths, seen = sample
    first = cc.build_checklist_calibration(paths, root=root, seed=5, seen=seen)
    second = cc.build_checklist_calibration(paths, root=root, seed=5, seen=seen)
    other = cc.build_checklist_calibration(paths, root=root, seed=6, seen=seen)
    assert first["key"] == second["key"] and first["key"] != other["key"]


def test_optional_rule_shortfall_is_recorded_not_fatal(sample):
    root, paths, seen = sample
    for path in paths:
        for node in path["bundle"]["nodes"]:
            for artifact in node["artifacts"]:
                artifact["content_payload"]["text_content"] = artifact["content_payload"]["text_content"].replace("se llama", "es")
    result = cc.build_checklist_calibration(paths, root=root, seed=3, seen=seen)

    assert {(row["variant"], row["placed"]) for row in result["shortfalls"]} == {("definition_removed", 0)}
    assert cc.verify_checklist_calibration(result, paths, root=root, seen=seen) == []
    assert len(result["key"]) == 70


def test_required_rule_without_candidates_fails(sample):
    root, paths, seen = sample
    for path in paths:
        for node in path["bundle"]["nodes"]:
            for artifact in node["artifacts"]:
                artifact["content_payload"]["text_content"] = artifact["content_payload"]["text_content"].replace("error común", "detalle")
                artifact["content_payload"]["hints"] = [hint.replace("Cuidado", "Mira") for hint in artifact["content_payload"]["hints"]]
    with pytest.raises(calibration.CalibrationError, match="misconceptions_removed"):
        cc.build_checklist_calibration(paths, root=root, seed=3, seen=seen)


def _context(sample, subject="MATHEMATICS"):
    root, paths, _ = sample
    host = next(path for path in paths if path["bundle"]["curriculum_metadata"]["subject"] == subject)
    return copy.deepcopy(host["bundle"]), {"path": host, "paths": paths}


def test_vague_question_keeps_the_prefix_and_lowercases_after_a_comma(sample):
    bundle, context = _context(sample)
    node = bundle["nodes"][2]
    detail = cc.seed_vague_question(node, random.Random(0), context)
    question = node["artifacts"][0]["content_payload"]["assessment_rubric"]["question_prompt"]
    assert question.startswith("En el ejemplo, ¿") and question[len("En el ejemplo, ¿")].islower()
    assert detail["detail"]["before"] == "¿cuál es el valor de x?"


def test_foreign_artifact_comes_from_another_objective_of_the_same_subject(sample):
    bundle, context = _context(sample)
    node = bundle["nodes"][0]
    applied = cc.seed_foreign_artifact(node, random.Random(1), context)
    assert applied["detail"]["donor_objective"].startswith("mathematics-")
    assert applied["detail"]["donor_objective"] != context["path"]["objective_id"]
    text = node["artifacts"][applied["artifact_index"]]["content_payload"]["text_content"]
    assert context["path"]["objective_id"] not in text


def test_misconceptions_removed_leaves_no_error_talk_and_keeps_other_sentences(sample):
    bundle, context = _context(sample)
    node = bundle["nodes"][3]
    applied = cc.seed_misconceptions_removed(node, random.Random(0), context)
    payload = node["artifacts"][0]["content_payload"]
    assert applied["detail"] == {"hints": 1, "templates": 1, "sentences": 1}
    assert payload["text_content"] == "La suma es conmutativa y el orden no importa."
    assert payload["hints"] == [] and payload["static_templates"] == []


def test_misconceptions_removed_skips_nodes_with_an_assessment(sample):
    bundle, context = _context(sample)
    assert cc.seed_misconceptions_removed(bundle["nodes"][2], random.Random(0), context) is None


def test_intermediate_sign_changes_a_middle_result_only(sample):
    bundle, context = _context(sample)
    node = bundle["nodes"][1]
    applied = cc.seed_intermediate_sign(node, random.Random(0), context)
    text = node["artifacts"][0]["content_payload"]["text_content"]
    assert applied["detail"]["after"].startswith("-")
    assert text.endswith("x = 5. La masa es 4 kg.") and "= -" in text


@pytest.mark.parametrize("variant", ["intermediate_sign", "worked_result"])
def test_result_rules_never_touch_coefficients_or_factors(sample, variant):
    # Casos de la vista previa del 2026-10-28: «y = 2x + 1» y «5 = 2(2) + 1 = 5» no son resultados.
    bundle, context = _context(sample)
    node = bundle["nodes"][1]
    node["artifacts"][0]["content_payload"]["text_content"] = "(1) y = 2x + 1\nEn (1): 5 = 2(2) + 1 = 5 ✓"
    applied = cc.SEEDERS[variant](node, random.Random(0), context)
    text = node["artifacts"][0]["content_payload"]["text_content"]
    if variant == "intermediate_sign":
        assert applied is None
    else:
        assert applied["detail"]["before"] == "5" and text.startswith("(1) y = 2x + 1\nEn (1): 5 = 2(2) + 1 = ")


def test_worked_result_shifts_the_final_result(sample):
    bundle, context = _context(sample)
    node = bundle["nodes"][1]
    applied = cc.seed_worked_result(node, random.Random(0), context)
    assert applied["detail"]["before"] == "5" and applied["detail"]["after"] != "5"
    assert "x = 5." not in node["artifacts"][0]["content_payload"]["text_content"]


def test_unit_swap_replaces_a_unit_after_a_number(sample):
    bundle, context = _context(sample, "NATURAL_SCIENCES")
    node = bundle["nodes"][1]
    applied = cc.seed_unit_swap(node, random.Random(0), context)
    assert applied["detail"] == {"before": "m/s²", "after": "m/s"}
    assert node["artifacts"][0]["content_payload"]["text_content"].endswith("La masa es 4 m/s.")


def test_implausible_distractor_scales_numeric_answers_and_borrows_otherwise(sample):
    bundle, context = _context(sample)
    numeric = cc.seed_implausible_distractor(bundle["nodes"][2], random.Random(0), context)
    worded = cc.seed_implausible_distractor(bundle["nodes"][4], random.Random(0), context)
    assert numeric["detail"]["after"] == "500"
    assert worded["detail"]["after"] in {"La asociativa", "La distributiva"}


def test_definition_removed_requires_the_term_to_reappear(sample):
    bundle, context = _context(sample)
    node = bundle["nodes"][0]
    applied = cc.seed_definition_removed(node, random.Random(0), context)
    assert applied["detail"]["term"] == "coeficiente"
    assert "se llama" not in node["artifacts"][0]["content_payload"]["text_content"]
    node["artifacts"][0]["content_payload"]["text_content"] = "Esto se llama pendiente y nada más."
    assert cc.seed_definition_removed(node, random.Random(0), context) is None


def test_preview_uses_only_seen_nodes(sample):
    root, paths, seen = sample
    examples = cc.preview_rules(paths, root=root, seed=3, seen=seen, per_variant=1)
    shown = [example for example in examples if example["source"]]
    assert {example["variant"] for example in shown} == set(cc.NEW_VARIANTS)
    seen_sources = {f"{objective}::{arm}" for objective, arm in {("mathematics-1", "skeleton_first"), ("natural_sciences-1", "one_shot"), ("mathematics-2", "one_shot"), ("natural_sciences-2", "skeleton_first")}}
    assert all(example["source"].rsplit("::", 1)[0] in seen_sources for example in shown)
    assert all(any(line.startswith("+") for line in example["diff"]) for example in shown)


def test_cli_preview_and_build_write_only_counts_to_the_console(sample, tmp_path):
    root, _, _ = sample
    script = ROOT / "scripts" / "build_checklist_calibration.py"
    common = ["--run-dir", str(root), "--r4-key", str(tmp_path / "clave.json"), "--seed", "3"]
    preview = subprocess.run([sys.executable, str(script), "preview", *common, "--output-dir", str(tmp_path / "preview")], capture_output=True, text=True)
    build = subprocess.run([sys.executable, str(script), "build", *common, "--output-dir", str(tmp_path / "set")], capture_output=True, text=True)
    assert preview.returncode == 0 and build.returncode == 0, preview.stderr + build.stderr
    assert "## `vague_question`" in (tmp_path / "preview" / "README.md").read_text(encoding="utf-8")
    assert "72 ítems, 40 en la submuestra" in build.stdout and "grave" not in build.stdout
    manifest = json.loads((tmp_path / "set" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["counts"] == {"items": 72, "human_subsample": 40} and "CHK-" not in json.dumps(manifest["counts"])
    key = json.loads((tmp_path / "set" / "privado" / "clave.json").read_text(encoding="utf-8"))
    assert len(key["items"]) == 72
    rerun = subprocess.run([sys.executable, str(script), "build", *common, "--output-dir", str(tmp_path / "set")], capture_output=True, text=True)
    assert rerun.returncode == 2

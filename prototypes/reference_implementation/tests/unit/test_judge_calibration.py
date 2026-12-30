"""
Pruebas del conjunto de calibración del juez (R4; PLAN-model-selection-judge.md, fase J2, J-D7–J-D10).

Usan una muestra sintética de 12 objetivos × 2 brazos con un camino faltante, como la muestra regenerada.
Ningún caso llama a un proveedor real.
"""

import copy
import csv
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import build_calibration_set  # noqa: E402
from judge import analysis, calibration, items as judge_items  # noqa: E402

RAG = {"retrieved_fragments": [{"curriculum_standard_code": "M.4.1.20", "official_source": "Currículo", "content_text": "Resolver ecuaciones lineales."}]}


@pytest.fixture
def bundle(sample_math_bundle):
    return sample_math_bundle.model_dump(mode="json")


def _sample(root: Path, bundle: dict) -> Path:
    """12 objetivos (2 por asignatura y grado) × 2 brazos, sin el one-shot del primer objetivo."""
    for subject in calibration.SUBJECTS:
        for grade in calibration.GRADES:
            for number in (1, 2):
                objective = f"{subject.lower()}-{grade.lower()}-{number}"
                directory = root / objective / "run_1"
                directory.mkdir(parents=True)
                (directory / "results.json").write_text(json.dumps({"config": {"model": "deepseek:deepseek-flash", "objective_id": objective, "run_index": 1}}))
                (directory / "rag_context.json").write_text(json.dumps(RAG))
                for arm, filename in judge_items.ARM_FILES.items():
                    if arm == "one_shot" and objective.endswith("8vo-1") and subject == "MATHEMATICS":
                        continue
                    copy_ = copy.deepcopy(bundle)
                    copy_["curriculum_metadata"].update({"subject": subject, "target_level": grade})
                    (directory / filename).write_text(json.dumps(copy_))
    return root


def _build(tmp_path, bundle, seed=7):
    root = _sample(tmp_path / "sample", bundle)
    paths = calibration.load_paths(judge_items.discover_paths(root, ("skeleton_first", "one_shot")))
    return calibration.build_calibration(paths, root=root, seed=seed)


def test_calibration_set_has_6_paths_24_nodes_and_7_seeds(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    assert calibration.verify_calibration(result) == []
    kinds = [item["kind"] for item in result["items"]]
    assert kinds.count("path") == 6 and kinds.count("node") == 24
    seeds = [item["seeded_error"] for item in result["items"] if item["seeded_error"]]
    assert sorted(seed["variant"] for seed in seeds) == sorted(variant for _, variant, _ in calibration.SEED_PLAN)
    assert sum(seed["kind"] in ("calculation", "distractor") for seed in seeds) == 6
    assert set(result["seeded_bundles"]) == {item["item_id"] for item in result["items"] if item["seeded_error"]}
    assert [item["item_id"] for item in result["items"]] == [f"CAL-{index:02d}" for index in range(1, 31)]


def test_calibration_set_is_deterministic_for_a_seed(tmp_path, bundle):
    first = _build(tmp_path / "a", bundle, seed=11)
    second = _build(tmp_path / "b", bundle, seed=11)
    other = _build(tmp_path / "c", bundle, seed=12)
    assert first["key"] == second["key"]
    assert first["key"] != other["key"]


def test_path_items_cover_each_subject_and_grade_with_balanced_arms(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    paths = [entry for entry in result["key"] if entry["kind"] == "path"]
    pairs = {tuple(entry["objective_id"].split("-")[:2]) for entry in paths}
    assert len(pairs) == 6
    assert sorted(entry["arm"] for entry in paths) == ["one_shot"] * 3 + ["skeleton_first"] * 3


def test_nodes_come_from_other_paths_and_seeded_paths_give_one_node(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    source = lambda entry: (entry["source_dir"], entry["arm"])  # noqa: E731
    path_sources = {source(entry) for entry in result["key"] if entry["kind"] == "path"}
    nodes = [entry for entry in result["key"] if entry["kind"] == "node"]
    assert not path_sources & {source(entry) for entry in nodes}
    per_source = {}
    for entry in nodes:
        per_source.setdefault(source(entry), []).append(entry)
    assert max(len(entries) for entries in per_source.values()) <= calibration.MAX_NODES_PER_PATH
    for entry in nodes:
        if entry["seeded_error"]:
            assert len(per_source[source(entry)]) == 1


def test_seeds_alter_a_copy_and_not_the_source(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    root = tmp_path / "sample"
    for entry in result["key"]:
        if entry["seeded_error"]:
            filename = judge_items.ARM_FILES[entry["arm"]]
            assert json.loads((root / entry["source_dir"] / filename).read_text()) != result["seeded_bundles"][entry["item_id"]]
            assert json.loads((root / entry["source_dir"] / filename).read_text())["nodes"] == bundle["nodes"]


def test_worked_result_seed_changes_the_last_result(bundle):
    node = copy.deepcopy(bundle["nodes"][2])
    node["artifacts"][0]["content_payload"]["text_content"] = "Si 2x + 4 = 14, entonces 2x = 10 y x = 5."
    applied = calibration.seed_worked_result(node, random.Random(1))
    text = node["artifacts"][0]["content_payload"]["text_content"]
    assert applied["detail"]["before"] == "5"
    assert text.startswith("Si 2x + 4 = 14, entonces 2x = 10 y x = ") and not text.endswith("x = 5.")
    assert calibration.seed_worked_result(copy.deepcopy(bundle["nodes"][0]), random.Random(1)) is None


def test_worked_result_seed_keeps_the_decimal_format(bundle):
    node = copy.deepcopy(bundle["nodes"][2])
    node["artifacts"][0]["content_payload"]["text_content"] = "La densidad es d = 2,50 g/cm³."
    applied = calibration.seed_worked_result(node, random.Random(3))
    assert "," in applied["detail"]["after"] and len(applied["detail"]["after"].split(",")[1]) == 2


def test_answer_key_seed_moves_the_single_correct_mark(bundle):
    node = copy.deepcopy(bundle["nodes"][1])
    before = [option["is_correct"] for option in node["artifacts"][0]["content_payload"]["assessment_rubric"]["options"]]
    applied = calibration.seed_answer_key(node, random.Random(2))
    after = [option["is_correct"] for option in node["artifacts"][0]["content_payload"]["assessment_rubric"]["options"]]
    assert sum(after) == 1 and after != before
    assert after.index(True) == applied["detail"]["marked_option"]


def test_duplicate_correct_seed_copies_the_answer_into_a_distractor(bundle):
    node = copy.deepcopy(bundle["nodes"][1])
    applied = calibration.seed_duplicate_correct(node, random.Random(2))
    options = node["artifacts"][0]["content_payload"]["assessment_rubric"]["options"]
    detail = applied["detail"]
    assert options[detail["duplicated_into"]]["text"] == options[detail["correct_option"]]["text"]
    assert not options[detail["duplicated_into"]]["is_correct"]


@pytest.mark.parametrize("level, shifted", [("REMEMBER", "ANALYZE"), ("APPLY", "CREATE"), ("ANALYZE", "REMEMBER"), ("CREATE", "APPLY")])
def test_declared_level_seed_moves_three_levels(bundle, level, shifted):
    node = dict(copy.deepcopy(bundle["nodes"][0]), bloom_level=level)
    calibration.seed_declared_level(node, random.Random(0))
    assert node["bloom_level"] == shifted


def test_too_small_a_sample_is_rejected(tmp_path, bundle):
    root = _sample(tmp_path / "sample", bundle)
    discovered = [path for path in judge_items.discover_paths(root, ("skeleton_first", "one_shot")) if "natural" not in path["objective_id"]]
    with pytest.raises(calibration.CalibrationError):
        calibration.build_calibration(calibration.load_paths(discovered), root=root, seed=1)


def test_booklets_hide_the_key_and_order_items_per_rater(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    text_1, rows_1 = calibration.rating_booklet(result["items"], rater="evaluador_1", seed=7)
    text_2, rows_2 = calibration.rating_booklet(result["items"], rater="evaluador_2", seed=7)
    assert [row["item_id"] for row in rows_1] != [row["item_id"] for row in rows_2]
    assert len(rows_1) == 24 * 5 + 6 * 2
    for forbidden in ("seeded", "skeleton_first", "one_shot", "deepseek", "<instrucciones>", "variant"):
        assert forbidden not in text_1
    no_assessment = {item["item_id"] for item in result["items"] if item["kind"] == "node" and not item["has_assessment"]}
    assert {row["item_id"] for row in rows_1 if row["score"] == "NA"} == no_assessment


def test_cli_writes_sheets_and_private_key_and_reports_only_counts(tmp_path, bundle, monkeypatch, capsys):
    root = _sample(tmp_path / "sample", bundle)
    output = tmp_path / "calibration"
    monkeypatch.setattr(sys, "argv", ["build_calibration_set.py", "--run-dir", str(root), "--output-dir", str(output), "--seed", "5"])
    assert build_calibration_set.main() == 0
    printed = capsys.readouterr().out
    assert "CAL-" not in printed and "calculation" not in printed

    assert {path.name for path in (output / "hojas").iterdir()} == {"evaluador_1.md", "evaluador_1.csv", "evaluador_2.md", "evaluador_2.csv"}
    key = json.loads((output / "privado" / "clave.json").read_text())
    assert len(list((output / "privado" / "bundles").iterdir())) == sum(bool(entry["seeded_error"]) for entry in key["items"])
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["counts"] == {"node": 24, "path": 6} and "seeded" not in json.dumps(manifest)
    assert "privado/clave.json" in manifest["private_files"]

    # El CSV del evaluador alimenta el análisis tal cual (las celdas vacías se omiten).
    with (output / "hojas" / "evaluador_1.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["score"] = row["score"] or "4"
    with (tmp_path / "ratings.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    ratings = analysis.read_human_ratings(tmp_path / "ratings.csv")
    assert set(ratings) == {item["item_id"] for item in judge_items.read_items(output / "privado" / "items.jsonl")}

    monkeypatch.setattr(sys, "argv", ["build_calibration_set.py", "--run-dir", str(root), "--output-dir", str(output)])
    assert build_calibration_set.main() == 2


def _fill(rows, score="4", comment=""):
    return [{**row, "score": row["score"] or score, "comentario": comment} for row in rows]


def _write_sheet(path, rows, *, bom=False):
    """Como la guarda un editor de planillas: BOM opcional, fin de línea CRLF y comentarios con comas."""
    with path.open("w", encoding="utf-8-sig" if bom else "utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["item_id", "rater", "dimension", "score", "comentario"])
        writer.writeheader()
        writer.writerows(rows)


def test_two_sheets_with_and_without_bom_are_read_together(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    _, rows_1 = calibration.rating_booklet(result["items"], rater="evaluador_1", seed=7)
    _, rows_2 = calibration.rating_booklet(result["items"], rater="evaluador_2", seed=7)
    _write_sheet(tmp_path / "evaluador_1.csv", _fill(rows_1, comment="claro, aunque largo"), bom=True)
    _write_sheet(tmp_path / "evaluador_2.csv", _fill(rows_2, score="3"))
    sheets = [tmp_path / "evaluador_1.csv", tmp_path / "evaluador_2.csv"]

    # Con BOM, la primera columna se leía como "﻿item_id" y la lectura fallaba con KeyError.
    assert len(analysis.read_human_ratings(sheets[0])) == len(result["items"])
    ratings = analysis.read_human_ratings(sheets)
    assert set(ratings) == {item["item_id"] for item in result["items"]}
    node = next(item for item in result["items"] if item["kind"] == "node")
    assert ratings[node["item_id"]][1] == {"evaluador_1": 4.0, "evaluador_2": 3.0}

    check = analysis.check_human_ratings(result["items"], sheets)
    assert check["problems"] == []
    assert check["raters"] == ["evaluador_1", "evaluador_2"]
    assert check["complete"] == {"evaluador_1": 24 * 5 + 6 * 2, "evaluador_2": 24 * 5 + 6 * 2} == {r: check["expected"] for r in check["raters"]}


def test_ratings_check_names_each_problem_without_showing_scores(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    _, rows = calibration.rating_booklet(result["items"], rater="evaluador_1", seed=7)
    rows = _fill(rows)
    with_assessment = next(i for i, row in enumerate(rows) if row["dimension"] == "4" and row["score"] != "NA")
    without_assessment = next(i for i, row in enumerate(rows) if row["score"] == "NA")
    rows[0]["score"] = ""
    rows[1]["score"] = "7"
    rows[2]["score"] = "4,5"
    rows[with_assessment]["score"] = "NA"
    rows[without_assessment]["score"] = "3"
    path_row = next(row for row in rows if row["dimension"] == "2")
    rows.append({**path_row, "dimension": "1"})  # dimensión de nodo en un camino
    rows.append(dict(rows[3]))  # fila duplicada
    rows.pop(5)  # fila faltante
    _write_sheet(tmp_path / "evaluador_1.csv", rows, bom=True)

    problems = analysis.check_human_ratings(result["items"], tmp_path / "evaluador_1.csv")["problems"]
    text = "\n".join(problems)
    assert f"falta la puntuación de {rows[0]['item_id']}" in text
    assert "'7' no válida" in text and "'4,5' no válida" in text
    assert "'NA' no válida" in text
    assert "la dimensión 4 debe quedar NA" in text
    assert f"{path_row['item_id']} no se puntúa en la dimensión 1" in text
    assert "ya puntuó" in text
    assert "evaluador_1: faltan 1 filas" in text
    assert len(problems) == 8


def test_cli_checks_sheets_and_refuses_the_gate_until_both_are_complete(tmp_path, bundle, monkeypatch, capsys):
    import analyze_judgments

    root = _sample(tmp_path / "sample", bundle)
    output = tmp_path / "calibration"
    monkeypatch.setattr(sys, "argv", ["build_calibration_set.py", "--run-dir", str(root), "--output-dir", str(output), "--seed", "5"])
    assert build_calibration_set.main() == 0
    items_path = output / "privado" / "items.jsonl"
    items = judge_items.read_items(items_path)
    sheets = []
    for number in (1, 2):
        sheet = output / "hojas" / f"evaluador_{number}.csv"
        with sheet.open(encoding="utf-8") as handle:
            rows = _fill(list(csv.DictReader(handle)), score=str(2 + number))
        _write_sheet(sheet, rows, bom=number == 1)
        sheets.append(sheet)

    # Una celda vacía en la segunda hoja: la revisión la nombra, no imprime puntuaciones y el análisis no corre.
    with sheets[1].open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    blank = next(row for row in rows if row["score"] != "NA")
    blank["score"] = ""
    _write_sheet(sheets[1], rows)
    capsys.readouterr()
    monkeypatch.setattr(sys, "argv", ["analyze_judgments.py", "--items", str(items_path), "--check-ratings", "--human-ratings", *map(str, sheets)])
    assert analyze_judgments.main() == 1
    printed = capsys.readouterr().out
    assert f"falta la puntuación de {blank['item_id']}" in printed and "evaluador_2: 131/132" in printed
    assert "ICC" not in printed

    judge_dir = tmp_path / "juez"
    judge_dir.mkdir()
    (judge_dir / "manifest.json").write_text(json.dumps({"judge": "falso", "config": {"model": "falso"}}))
    judgments = []
    for item in items:
        dims = (2, 6) if item["kind"] == "path" else (1, 3, 4, 5, 7)
        for sample in (1, 2, 3):
            judgment = {"dimensiones": [{"dimension": d, "justificacion": "x", "puntuacion": None if d == 4 and not item.get("has_assessment", True) else 4} for d in dims]}
            if item["kind"] == "node":
                judgment["verificacion"] = [{"artefacto": label, "verificable": True, "solucion_propia": "", "error": False, "detalle": ""} for label in item["artifact_labels"]]
            judgments.append({"item_id": item["item_id"], "sample": sample, "judgment": judgment})
    (judge_dir / "judgments.jsonl").write_text("\n".join(json.dumps(row) for row in judgments))
    monkeypatch.setattr(sys, "argv", ["analyze_judgments.py", "--items", str(items_path), "--judge-dir", str(judge_dir), "--human-ratings", *map(str, sheets)])
    assert analyze_judgments.main() == 1
    assert "No se calcula la puerta" in capsys.readouterr().out

    blank["score"] = "3"
    _write_sheet(sheets[1], rows)
    monkeypatch.setattr(sys, "argv", ["analyze_judgments.py", "--items", str(items_path), "--check-ratings", "--human-ratings", *map(str, sheets)])
    assert analyze_judgments.main() == 0

    # Una sola hoja completa basta para revisarla, no para la puerta.
    monkeypatch.setattr(sys, "argv", ["analyze_judgments.py", "--items", str(items_path), "--judge-dir", str(judge_dir), "--human-ratings", str(sheets[0])])
    assert analyze_judgments.main() == 1

    report_path = tmp_path / "analisis.json"
    monkeypatch.setattr(sys, "argv", ["analyze_judgments.py", "--items", str(items_path), "--judge-dir", str(judge_dir),
                                      "--human-ratings", *map(str, sheets), "--output", str(report_path)])
    assert analyze_judgments.main() == 0
    report = json.loads(report_path.read_text())
    assert report["calibration"]["raters"] == ["evaluador_1", "evaluador_2"]


def _two_sheets(tmp_path, items):
    """Hojas independientes que coinciden salvo en la dimensión 3 de cada nodo (4 frente a 3)."""
    sheets = []
    for number in (1, 2):
        _, rows = calibration.rating_booklet(items, rater=f"evaluador_{number}", seed=7)
        rows = _fill(rows, comment=f"nota {number}")
        for row in rows:
            if row["dimension"] == "3" and number == 2:
                row["score"] = "3"
        _write_sheet(tmp_path / f"evaluador_{number}.csv", rows, bom=number == 1)
        sheets.append(tmp_path / f"evaluador_{number}.csv")
    return sheets


def _write_consensus(path, sheet):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=sheet["fields"])
        writer.writeheader()
        writer.writerows(sheet["rows"])


def test_consensus_sheet_locks_agreements_and_opens_only_disagreements(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    sheet = analysis.consensus_sheet(_two_sheets(tmp_path, result["items"]))
    assert sheet["raters"] == ["evaluador_1", "evaluador_2"]
    assert len(sheet["rows"]) == 24 * 5 + 6 * 2
    open_rows = [row for row in sheet["rows"] if row["discutir"] == "sí"]
    assert len(open_rows) == 24 and {row["dimension"] for row in open_rows} == {"3"}
    assert all(row["consenso"] == "" and row["evaluador_1"] == "4" and row["evaluador_2"] == "3" for row in open_rows)
    locked = [row for row in sheet["rows"] if row["discutir"] == "no"]
    assert {row["consenso"] for row in locked} == {"4", "NA"}
    assert all(row["comentario_evaluador_1"] == "nota 1" and row["comentario_evaluador_2"] == "nota 2" for row in sheet["rows"])

    with pytest.raises(ValueError, match="dos evaluadores"):
        analysis.consensus_sheet(tmp_path / "evaluador_1.csv")


def test_consensus_check_requires_a_reason_and_keeps_agreements_closed(tmp_path, bundle):
    result = _build(tmp_path, bundle)
    sheets = _two_sheets(tmp_path, result["items"])
    sheet = analysis.consensus_sheet(sheets)
    path = tmp_path / "consenso.csv"
    open_rows = [row for row in sheet["rows"] if row["discutir"] == "sí"]
    locked = next(row for row in sheet["rows"] if row["discutir"] == "no" and row["consenso"] != "NA")
    not_applicable = next(row for row in sheet["rows"] if row["consenso"] == "NA")

    _write_consensus(path, sheet)
    problems = "\n".join(analysis.check_consensus(result["items"], path, sheets))
    assert problems.count("falta el consenso") == 24 and problems.count("falta el motivo") == 24

    for row in open_rows:
        row.update(consenso="4", motivo="Vocabulario adecuado al grado tras releer el nodo.")
    _write_consensus(path, sheet)
    assert analysis.check_consensus(result["items"], path, sheets) == []
    assert analysis.read_consensus(path)[open_rows[0]["item_id"]][3] == 4.0

    locked["consenso"] = "2"
    not_applicable["consenso"] = "3"
    open_rows[0]["motivo"] = " "
    sheet["rows"].remove(open_rows[1])
    _write_consensus(path, sheet)
    problems = analysis.check_consensus(result["items"], path, sheets)
    text = "\n".join(problems)
    assert f"{locked['item_id']} en la dimensión {locked['dimension']} tenía acuerdo y no se reabre" in text
    assert "la dimensión 4 debe quedar NA" in text
    assert f"falta el motivo del consenso de {open_rows[0]['item_id']}" in text
    assert "faltan 1 filas" in text
    assert len(problems) == 4


def test_cli_builds_the_consensus_sheet_once_and_prints_only_counts(tmp_path, bundle, monkeypatch, capsys):
    import build_consensus_sheet

    result = _build(tmp_path, bundle)
    items_path = tmp_path / "items.jsonl"
    judge_items.write_items(result["items"], items_path)
    sheets = _two_sheets(tmp_path, result["items"])
    output = tmp_path / "conciliacion" / "consenso.csv"
    argv = ["build_consensus_sheet.py", "--items", str(items_path), "--human-ratings", *map(str, sheets), "--output", str(output)]
    monkeypatch.setattr(sys, "argv", argv)
    assert build_consensus_sheet.main() == 0
    printed = capsys.readouterr().out
    assert "132 filas; 24 por discutir." in printed and "Dimensión 3: 24" in printed
    assert "nota" not in printed
    with output.open(encoding="utf-8-sig") as handle:
        assert len(list(csv.DictReader(handle))) == 132

    # No sobrescribe una hoja que ya puede tener consensos.
    assert build_consensus_sheet.main() == 2

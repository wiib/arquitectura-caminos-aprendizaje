"""
Análisis del piloto de la fase 6 (PLAN-block-artifacts.md, `B-D15`): umbrales P6-1 a P6-5, regla de formato,
límites `B-O2` y categorías de errores. Usa salidas sintéticas del arnés; ninguna prueba llama a un modelo.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_block_pilot as pilot  # noqa: E402

ACCESSIBILITY = {"alt_text": "Texto alternativo suficiente.", "long_description": "Descripción larga de la figura para lectores de pantalla."}
MODELS = ("deepseek:deepseek-flash", "gemini:gemini-3.8-flash", "openai:gpt-6-luna")


def _node(node_id, *, ok=True, failed=0, completion=3000, truncated=False):
    failed_attempts = [{"attempt": i + 1, "errors": ["DeepSeek retornó JSON malformado: Expecting ','."], "completion_tokens": 2000,
                        "finish_reason": "stop", "truncated": False} for i in range(failed)]
    return {"node_id": node_id, "status": "SUCCEEDED" if ok else "FAILED", "attempts": 1,
            "metrics": {"failed_attempts": failed_attempts, "max_call_completion_tokens": completion,
                        "finish_reasons": ["length" if truncated else "stop"], "truncated_calls": int(truncated),
                        "estimated_cost_usd": 0.01}}


def _results(model, objective, *, ok=True, nodes=None, cost=0.02):
    nodes = nodes if nodes is not None else [_node(f"n{i}") for i in range(5)]
    return {
        "config": {"model": model, "objective_id": objective},
        "skeleton": {"metrics": {"estimated_cost_usd": cost / 2, "max_call_completion_tokens": 2000, "finish_reasons": ["stop"]}},
        "skeleton_first": {"ok": ok, "materialization": {"per_node": nodes, "totals": {"estimated_cost_usd": cost / 2}}},
    }


def _bundle(*kinds):
    blocks = [{"kind": "TEXT", "role": "CONTEXT", "text": "Contexto del problema."}]
    specs = {
        "CARTESIAN_PLOT": {"kind": "CARTESIAN_PLOT", "accessibility": ACCESSIBILITY},
        "NUMBER_LINE": {"kind": "NUMBER_LINE", "x_min": -5, "x_max": 5, "tick_step": 0.5, "points": [{"value": 1, "label": "A"}], "accessibility": ACCESSIBILITY},
        "SIMULATION": {"kind": "SIMULATION", "template": "NEWTON_SECOND_LAW", "accessibility": ACCESSIBILITY},
        "BLOCK_DIAGRAM": {"kind": "BLOCK_DIAGRAM", "nodes": [{"key": str(i)} for i in range(9)], "edges": [{"source": "0", "target": "1"}], "accessibility": ACCESSIBILITY},
    }
    for kind in kinds:
        if kind in specs:
            blocks.append({"kind": "VISUAL", "spec": specs[kind]})
        elif kind == "MEDIA:IMAGE":
            blocks.append({"kind": "MEDIA", "media_kind": "IMAGE", "request": {}, "accessibility": ACCESSIBILITY})
        elif kind == "STEPS":
            blocks.append({"kind": "STEPS", "steps": [{"label": "Restar", "text": "x" * 590}], "final_answer": "x = 5"})
        elif kind == "QUESTION":
            blocks.append({"kind": "QUESTION", "rubric": {}})
    return {"nodes": [{"artifacts": [{"content_payload": {"blocks": blocks}}]}]}


def _path(model, objective="o", bundle=None, **kwargs):
    return {"dir": f"{objective}/{model}", "model": model, "objective_id": objective, "results": _results(model, objective, **kwargs), "bundle": bundle}


def _full_pilot(per_model_nodes=None, bundle=None):
    paths = []
    for model in MODELS:
        for index in range(12):
            nodes = per_model_nodes(model, index) if per_model_nodes else None
            paths.append(_path(model, f"obj{index}", bundle=bundle or _bundle(*pilot.REQUIRED_KINDS), nodes=nodes))
    return paths


def test_first_pass_ignores_attempts_and_counts_failed_attempts():
    results = _results(MODELS[0], "o", nodes=[_node("a"), _node("b", failed=1), _node("c", ok=False)])
    assert pilot.node_first_pass(results) == {"nodes": 3, "first_pass": 1}


def test_a_complete_pilot_that_meets_every_threshold():
    summary = pilot.summarize(_full_pilot())
    assert summary["format_rule"]["verdict"] == "P6-1 y P6-2 se cumplen"
    assert all(d["p6_1_pass"] and d["p6_2_pass"] and d["node_first_pass_rate"] == 1.0 for d in summary["per_model"].values())
    assert summary["p6_3"]["missing"] == [] and summary["p6_4"]["pass"] and summary["p6_5"]["pass"]
    assert summary["p6_5"]["pilot_spend_usd"] == round(36 * 0.02, 6)
    assert summary["p6_5"]["bank_estimate_usd"] == round(3 * 36 * 0.02, 4) and not summary["p6_5"]["bank_cap_needs_reapproval"]


def test_two_finalists_below_the_first_pass_threshold_is_a_format_problem():
    def nodes(model, index):  # 3 de 5 nodos limpios = 0,60 para dos finalistas
        failed = 2 if model != MODELS[2] else 0
        return [_node(f"n{i}", failed=1 if i < failed else 0) for i in range(5)]

    summary = pilot.summarize(_full_pilot(nodes))
    assert summary["per_model"][MODELS[0]]["node_first_pass_rate"] == 0.6
    assert summary["format_rule"]["failing_models"] == [MODELS[0], MODELS[1]]
    assert summary["format_rule"]["verdict"].startswith("problema de formato")
    assert summary["per_model"][MODELS[0]]["error_categories"] == {"json": 24}


def test_one_finalist_with_two_invalid_paths_asks_to_read_its_errors():
    paths = _full_pilot()
    for path in [p for p in paths if p["model"] == MODELS[1]][:2]:
        path["results"]["skeleton_first"]["ok"] = False
    summary = pilot.summarize(paths)
    assert summary["per_model"][MODELS[1]]["valid_paths"] == 10 and not summary["per_model"][MODELS[1]]["p6_1_pass"]
    assert summary["format_rule"]["verdict"] == "revisar los errores de validación del finalista que falla"


def test_an_incomplete_pilot_does_not_decide_the_format():
    summary = pilot.summarize(_full_pilot()[:-1])
    assert not summary["format_rule"]["complete"]
    assert summary["format_rule"]["verdict"].startswith("piloto incompleto")


def test_coverage_counts_only_valid_paths():
    paths = [_path(MODELS[0], bundle=_bundle("NUMBER_LINE", "STEPS")),
             _path(MODELS[1], bundle=_bundle("SIMULATION"), ok=False)]
    p3 = pilot.summarize(paths)["p6_3"]
    assert p3["counts"]["NUMBER_LINE"] == 1 and p3["counts"]["SIMULATION"] == 0
    assert "SIMULATION" in p3["missing"] and "NUMBER_LINE" not in p3["missing"]


def test_headroom_flags_truncated_and_oversized_calls():
    over = int(pilot.OUTPUT_CAP_TOKENS * pilot.MAX_CALL_FRACTION) + 1
    big = pilot.summarize([_path(MODELS[0], nodes=[_node("a", completion=over)])])["p6_4"]
    assert not big["pass"] and big["largest_call"]["completion_tokens"] == over and len(big["calls_over_limit"]) == 1
    cut = pilot.summarize([_path(MODELS[0], nodes=[_node("a", truncated=True)])])["p6_4"]
    assert not cut["pass"] and len(cut["truncated_calls"]) == 1


def test_costly_pilot_requires_reapproving_the_bank_cap():
    p5 = pilot.summarize([_path(m, cost=0.2) for m in MODELS])["p6_5"]
    assert p5["bank_estimate_usd"] == round(3 * 36 * 0.2, 4) and p5["bank_cap_needs_reapproval"]


def test_limits_come_from_the_models_and_report_near_maxima():
    from src.shared.models.artifact_models import MAX_DIAGRAM_NODES, DiagramEdge, Step

    assert pilot.LIMITS["diagram_nodes"] == MAX_DIAGRAM_NODES
    assert pilot.LIMITS["step_text_chars"] == pilot._max_length(Step, "text")
    assert pilot.LIMITS["step_expression_chars"] == pilot._max_length(Step, "expression")
    assert pilot.LIMITS["diagram_edge_label_chars"] == pilot._max_length(DiagramEdge, "label")
    limits = pilot.summarize([_path(MODELS[0], bundle=_bundle("NUMBER_LINE", "BLOCK_DIAGRAM", "STEPS"))])["b_o2_limits"]
    assert limits["number_line_ticks"]["observed_max"] == 20 and not limits["number_line_ticks"]["near_limit"]
    assert limits["diagram_nodes"]["observed_max"] == 9 and limits["diagram_nodes"]["near_limit"]
    assert limits["step_text_chars"]["near_limit"]


def test_error_categories():
    assert pilot.error_category("DeepSeek retornó JSON malformado") == "json"
    assert pilot.error_category("List should have at most 12 items after validation") == "limite"
    assert pilot.error_category("La recta tendría 50 marcas; el máximo es 40.") == "limite"
    assert pilot.error_category("Artefacto 'a1': la secuencia de bloques [0:TEXT:INTRO] no cumple la regla") == "bloques"
    assert pilot.error_category("Field required") == "esquema"
    assert pilot.error_category("algo distinto") == "otro"


def test_cli_reads_a_run_directory_and_writes_reports(tmp_path):
    for path in _full_pilot():
        directory = tmp_path / path["objective_id"] / path["model"].replace(":", "__")
        directory.mkdir(parents=True)
        (directory / "results.json").write_text(json.dumps(path["results"]), encoding="utf-8")
        (directory / "results.attempt_1.json").write_text(json.dumps(path["results"]), encoding="utf-8")  # no cuenta
        (directory / "bundle_skeleton_first.json").write_text(json.dumps(path["bundle"]), encoding="utf-8")
    output, markdown = tmp_path / "out" / "analisis.json", tmp_path / "out" / "REPORT.md"
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "analyze_block_pilot.py"), "--run-dir", str(tmp_path),
                           "--output", str(output), "--markdown", str(markdown)], capture_output=True, text=True, cwd=ROOT)
    assert done.returncode == 0, done.stdout + done.stderr
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert sum(d["paths"] for d in summary["per_model"].values()) == 36
    assert "P6-1 y P6-2 se cumplen" in markdown.read_text(encoding="utf-8")

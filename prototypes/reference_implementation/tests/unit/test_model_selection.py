"""
Pruebas del runner y del análisis de la selección de modelos (MODEL_SELECTION_PROTOCOL.md, R2).

No realizan llamadas reales: validan el calendario por ternas balanceado, la resolución de modelos,
la regla de reintentos solo por transporte, el tope de gasto, la agregación por objetivo, las
comparaciones pareadas contra la línea base y la prueba de Friedman.
"""

import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_model_selection as analysis  # noqa: E402
import manual_skeleton_first_eval as harness  # noqa: E402
import run_ab_evaluation as ab  # noqa: E402
import run_model_selection as ms  # noqa: E402

from src.cloud_generation_service.config import Settings  # noqa: E402
from src.cloud_generation_service.llm.model_catalog import ModelCatalog, UnknownModelError  # noqa: E402

MODELS = ["deepseek:deepseek-flash", "openai:gpt-modelo", "gemini:gemini-3.8-flash"]


def _golden():
    return json.loads(ab.DEFAULT_GOLDEN_SET.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ calendario
def test_schedule_has_balanced_triplets_and_is_deterministic(tmp_path):
    first = ms.build_selection_schedule(_golden(), MODELS, tmp_path, seed=20261025)
    second = ms.build_selection_schedule(_golden(), MODELS, tmp_path, seed=20261025)
    other = ms.build_selection_schedule(_golden(), MODELS, tmp_path, seed=7)

    assert first == second and first != other
    assert len(first) == 108
    assert ms.position_balance(first) == {model: {"1": 12, "2": 12, "3": 12} for model in MODELS}
    assert len({path["output_dir"] for path in first}) == 108

    triplets = {}
    for path in first:
        triplets.setdefault(path["triplet"], []).append(path)
    assert len(triplets) == 36
    for paths in triplets.values():
        assert [path["position"] for path in paths] == [1, 2, 3]
        assert sorted(path["model"] for path in paths) == sorted(MODELS)
        assert len({(path["objective_id"], path["run_index"]) for path in paths}) == 1

    cold = [path for path in first if path["cache_state"] == "cold_expected"]
    assert len(cold) == 36 and all(path["run_index"] == 1 for path in cold)
    # Los caminos de una terna se ejecutan seguidos.
    assert [path["triplet"] for path in first] == sorted(path["triplet"] for path in first)


def test_pilot_schedule_has_one_run_of_every_objective_and_stays_balanced(tmp_path):
    pilot = ms.build_selection_schedule(_golden(), MODELS, tmp_path, seed=20261025, runs_per_objective=1)
    assert len(pilot) == 36 and {path["run_index"] for path in pilot} == {1}
    assert {(path["objective_id"], path["model"]) for path in pilot} == {(o["objective_id"], m) for o in _golden()["objectives"] for m in MODELS}
    assert ms.position_balance(pilot) == {model: {"1": 4, "2": 4, "3": 4} for model in MODELS}
    assert all(path["cache_state"] == "cold_expected" for path in pilot)
    with pytest.raises(ValueError):
        ms.build_selection_schedule(_golden(), MODELS, tmp_path, seed=1, runs_per_objective=4)


def test_dry_run_manifest_marks_only_the_full_sample_as_confirmatory(tmp_path):
    import subprocess

    finalists = ["deepseek:deepseek-flash", "openai:gpt-6-luna", "gemini:gemini-3.8-flash"]

    def dry_run(output_dir, *extra):
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_model_selection.py"), "--models", *finalists,
                               "--dry-run", "--output-dir", str(output_dir), *extra], capture_output=True, text=True, cwd=ROOT)
        assert done.returncode == 0, done.stdout + done.stderr
        return json.loads((output_dir / "manifest_dry_run.json").read_text(encoding="utf-8"))

    pilot = dry_run(tmp_path / "piloto", "--runs-per-objective", "1")
    assert pilot["path_count"] == 36 and pilot["runs_per_objective"] == 1 and pilot["objective_count"] == 12
    assert pilot["confirmatory_ready"] is False
    bank = dry_run(tmp_path / "banco")
    assert bank["path_count"] == 108 and bank["runs_per_objective"] == 3 and bank["confirmatory_ready"] is True


def _execute_without_calls(tmp_path, monkeypatch, capsys, **overrides):
    """Corre ``main`` en modo real con ``execute_schedule`` sustituido: si una guarda faltara, falla sin llamar."""

    def no_calls(*args, **kwargs):
        raise AssertionError("execute_schedule no debe ejecutarse")

    monkeypatch.setattr(ms, "execute_schedule", no_calls)
    settings = {"send_sampling_params": False, "llm_max_tokens": None,
                "llm_max_tokens_skeleton": ms.SM_D3_OUTPUT_CAP_TOKENS, "llm_max_tokens_node": ms.SM_D3_OUTPUT_CAP_TOKENS}
    for name, value in {**settings, **overrides}.items():
        monkeypatch.setattr(ms.settings, name, value)
    output_dir = tmp_path / "corrida"
    monkeypatch.setattr(sys, "argv", ["run_model_selection.py", "--models", "deepseek:deepseek-flash",
                                      "gemini:gemini-3.8-flash", "--max-paths", "1", "--execute",
                                      "--spend-cap-usd", "0.01", "--output-dir", str(output_dir)])
    code = ms.main()
    assert not output_dir.exists()
    return code, capsys.readouterr().err


def test_execute_refuses_to_send_sampling_params(tmp_path, monkeypatch, capsys):
    """SM-D8: el modo real se detiene antes de escribir o llamar si se enviarían parámetros de muestreo."""
    code, err = _execute_without_calls(tmp_path, monkeypatch, capsys, send_sampling_params=True)
    assert code == 2 and "SEND_SAMPLING_PARAMS=false" in err


@pytest.mark.parametrize("overrides", [
    {"llm_max_tokens_skeleton": None, "llm_max_tokens_node": None},  # como en las corridas v1 y r3 del piloto
    {"llm_max_tokens_node": 32768},
    {"llm_max_tokens_skeleton": None, "llm_max_tokens_node": None, "llm_max_tokens": 32768},
])
def test_execute_refuses_a_cap_other_than_sm_d3(tmp_path, monkeypatch, capsys, overrides):
    """SM-D3: sin la cota de 40 960 en esqueleto y nodo, cada proveedor usaría su propio límite."""
    code, err = _execute_without_calls(tmp_path, monkeypatch, capsys, **overrides)
    assert code == 2 and "SM-D3" in err


def test_model_slug_is_filesystem_safe():
    assert ms.model_slug("openai:gpt-5.5/preview") == "openai__gpt-5.5_preview"


def _catalog():
    return ModelCatalog.from_settings(
        Settings(
            deepseek_api_key="",
            deepseek_model="deepseek-flash",
            cloud_llm_model="deepseek:deepseek-flash",
            gemini_api_key="clave",
            gemini_model="gemini-3.8-flash",
            gemini_input_cost_per_million_usd=0.1,
            gemini_output_cost_per_million_usd=0.4,
            # Explícitas para que las tarifas de caché del .env local (R7) no cambien los costos esperados.
            gemini_cached_input_cost_per_million_usd=None,
            openai_cached_input_cost_per_million_usd=None,
            back_llm_base_url="http://localhost:11434/v1",
            back_llm_model="qwen2.5:7b",
        )
    )


def test_resolve_models_accepts_catalog_ids():
    descriptors = ms.resolve_models(_catalog(), ["deepseek:deepseek-flash", "gemini:gemini-3.8-flash"])
    assert [descriptor.model_id for descriptor in descriptors] == ["deepseek:deepseek-flash", "gemini:gemini-3.8-flash"]


@pytest.mark.parametrize(
    "model_ids",
    [
        ["deepseek:deepseek-flash", "deepseek:deepseek-flash"],
        ["deepseek:deepseek-flash", "openai:no-registrado"],
        ["deepseek:deepseek-flash", "back:qwen2.5:7b"],
        ["deepseek:deepseek-flash"],
    ],
)
def test_resolve_models_rejects_invalid_selections(model_ids):
    with pytest.raises(UnknownModelError):
        ms.resolve_models(_catalog(), model_ids)


# ------------------------------------------------------------------ reintentos y gasto
def _failed(error_type):
    detail = f"AllTiersFailedError: Ningún nivel: BACK=SKIPPED_UNAVAILABLE(); CLOUD=FAILED({error_type})"
    return {"skeleton": {"ok": False, "error": detail}, "skeleton_first": {"ok": False}}


def _ok(cost=0.004):
    return {
        "skeleton": {"ok": True, "metrics": {"estimated_cost_usd": 0.001}},
        "skeleton_first": {"ok": True, "materialization": {"totals": {"estimated_cost_usd": cost - 0.001}}},
    }


@pytest.mark.parametrize(
    "results, expected",
    [
        (_failed("RateLimitError"), True),
        (_failed("APITimeoutError"), True),
        (_failed("InternalServerError"), True),
        (_failed("JSONDecodeError"), False),
        (_failed("HTTPStatusError"), False),
        (_failed("SkeletonGenerationExhaustedError"), False),
        (_ok(), False),
        (None, False),
    ],
)
def test_only_transport_failures_are_retryable(results, expected):
    assert ms.is_transport_failure(results) is expected


def test_recorded_cost_sums_skeleton_and_materialization():
    assert ms.recorded_cost_usd(_ok(0.004)) == 0.004
    assert ms.recorded_cost_usd(_failed("RateLimitError")) is None


class _ScriptedRunner:
    """Escribe en el directorio del camino los ``results.json`` de una secuencia predefinida."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def __call__(self, path):
        output = Path(path["output_dir"])
        output.mkdir(parents=True, exist_ok=True)
        outcome = self.outcomes[min(self.calls, len(self.outcomes) - 1)]
        self.calls += 1
        (output / "results.json").write_text(json.dumps(outcome), encoding="utf-8")
        return {"exit_code": 0 if outcome["skeleton_first"]["ok"] else 1, "wall_ms": 1, "stdout_tail": "", "stderr_tail": ""}


def _path(tmp_path, name="p1"):
    return {"output_dir": str(tmp_path / name), "model": MODELS[0], "triplet": 1, "position": 1,
            "objective_id": "obj", "run_index": 1}


def test_transport_failures_are_retried_and_attempts_preserved(tmp_path):
    runner = _ScriptedRunner([_failed("RateLimitError"), _failed("APIConnectionError"), _ok(0.004)])
    run = ms.run_path_with_retries(_path(tmp_path), runner=runner)

    assert runner.calls == 3 and run["transport_retries"] == 2
    assert run["path_ok"] is True
    assert (tmp_path / "p1" / "results.attempt_1.json").exists()
    assert (tmp_path / "p1" / "results.attempt_2.json").exists()
    assert run["spend_usd"] == 0.004 and run["spend_unknown_attempts"] == 2


def test_non_transport_failure_is_not_retried(tmp_path):
    runner = _ScriptedRunner([_failed("SkeletonGenerationExhaustedError"), _ok()])
    run = ms.run_path_with_retries(_path(tmp_path), runner=runner)

    assert runner.calls == 1 and run["path_ok"] is False
    assert not list((tmp_path / "p1").glob("results.attempt_*.json"))


def test_retries_stop_after_two_and_the_path_counts_as_invalid(tmp_path):
    runner = _ScriptedRunner([_failed("ReadTimeout")])
    run = ms.run_path_with_retries(_path(tmp_path), runner=runner)

    assert runner.calls == 3 and run["path_ok"] is False
    assert (tmp_path / "p1" / "results.json").exists()
    assert len(list((tmp_path / "p1").glob("results.attempt_*.json"))) == 2


def test_spend_cap_stops_the_run(tmp_path):
    schedule = [_path(tmp_path, f"p{index}") for index in range(4)]
    manifest = {"runs": [], "spend_usd": 0.0, "spend_unknown_attempts": 0, "validity_failures": 0,
                "stopped_by_spend_cap": False, "finished_at": None}
    ms.execute_schedule(
        schedule, manifest, tmp_path / "manifest.json", spend_cap_usd=1.0,
        runner=_ScriptedRunner([_ok(0.4)]), log=lambda message: None,
    )

    assert len(manifest["runs"]) == 3 and manifest["stopped_by_spend_cap"] is True
    assert manifest["spend_usd"] == pytest.approx(1.2)
    assert json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["stopped_by_spend_cap"] is True


# ------------------------------------------------------------------ análisis
def _results(model, objective, run, *, valid=True, first_pass=True, cost=0.01, wall=100000):
    summary = {
        "path_first_pass": first_pass, "cost_usd": cost, "wall_ms": wall, "tokens": 1000,
        "reasoning_tokens": 100, "skeleton_wall_ms": 20000, "slowest_node_ms": 30000, "words": 2000,
        "artifact_count": 10, "cost_per_1k_words": cost / 2, "cost_per_artifact": cost / 10,
        "cache_hit_tokens": 300, "cache_miss_tokens": 700,
    }
    return {
        "config": {"model": model, "objective_id": objective, "run_index": run, "cache_state": "warm_expected"},
        "skeleton_first": {"ok": valid},
        "comparison": {"available": valid, "skeleton_first": summary if valid else None},
    }


def _records(rows):
    return [analysis.path_metrics(_results(*row[:3], **row[3])) for row in rows]


def test_failed_path_is_invalid_and_has_no_continuous_values():
    record = analysis.path_metrics(_results(MODELS[0], "obj", 1, valid=False))
    assert record["path_valid"] is False and record["path_first_pass"] is False
    assert all(record[metric] is None for metric in analysis.CONTINUOUS_METRICS)


def test_cache_hit_rate_is_derived():
    record = analysis.path_metrics(_results(MODELS[0], "obj", 1))
    assert record["cache_hit_rate"] == 0.3


def test_paired_deltas_use_per_objective_aggregates():
    base, other = MODELS[0], MODELS[1]
    records = _records([
        (base, "a", 1, {"cost": 0.010}), (base, "a", 2, {"cost": 0.012}),
        (other, "a", 1, {"cost": 0.020}), (other, "a", 2, {"cost": 0.030}),
        (base, "b", 1, {"cost": 0.010}), (base, "b", 2, {"cost": 0.010, "first_pass": False}),
        (other, "b", 1, {"cost": 0.016}), (other, "b", 2, {"valid": False}),
    ])

    cost = analysis.paired_against_baseline(records, "cost_usd", other, base, iterations=200)
    # a: median(0.020, 0.030) − median(0.010, 0.012) = 0.014; b: 0.016 − 0.010 = 0.006 (el fallo no aporta costo)
    assert cost["deltas_by_objective"] == {"a": 0.014, "b": 0.006}
    assert cost["estimate"] == 0.01 and cost["statistic"] == "median"

    valid = analysis.paired_against_baseline(records, "path_valid", other, base, iterations=200)
    # a: 1 − 1 = 0; b: 0.5 − 1 = −0.5; media −0.25
    assert valid["deltas_by_objective"] == {"a": 0.0, "b": -0.5}
    assert valid["estimate"] == -0.25 and valid["statistic"] == "mean"


def test_gate_sm_g1_and_descriptive_counts():
    base, other = MODELS[0], MODELS[1]
    rows = [(base, f"o{i}", 1, {}) for i in range(20)]
    rows += [(other, f"o{i}", 1, {"valid": i != 0}) for i in range(20)]
    summary = analysis.summarize(_records(rows), baseline=base, iterations=200)

    assert summary["descriptive"][base]["gate_sm_g1"] is True
    assert summary["descriptive"][other]["path_valid"] == 19
    assert summary["descriptive"][other]["gate_sm_g1"] is True  # 19/20 = 0,95
    assert summary["confirmatory_ready"] is True
    assert "SM-G2" in summary["pending"]


def test_summary_rejects_a_missing_baseline():
    with pytest.raises(ValueError):
        analysis.summarize(_records([(MODELS[0], "a", 1, {})]), baseline=MODELS[2])


def test_bootstrap_is_deterministic():
    values = [0.1, 0.4, -0.2, 0.3, 0.0]
    assert analysis.bootstrap_ci(values, analysis._median, iterations=500, seed=3) == analysis.bootstrap_ci(
        values, analysis._median, iterations=500, seed=3
    )


def test_friedman_matches_the_hand_computed_statistic():
    # Cuatro objetivos con el mismo orden A < B < C: R = (4, 8, 12) → χ² = 0,25 · 224 − 48 = 8.
    result = analysis.friedman_test([[1, 2, 3], [10, 20, 30], [0.1, 0.2, 0.3], [5, 6, 7]])
    assert result["statistic"] == 8.0 and result["df"] == 2
    assert result["p_value"] == pytest.approx(math.exp(-4), abs=1e-6)


def test_friedman_handles_ties_and_too_few_blocks():
    assert analysis.friedman_test([[1, 2, 3]]) is None
    result = analysis.friedman_test([[1, 1, 2], [3, 3, 4], [5, 5, 6]])
    assert result["statistic"] is not None and 0 <= result["p_value"] <= 1


@pytest.mark.parametrize(
    "x, df, expected",
    [(8.0, 2, math.exp(-4)), (8.0, 4, math.exp(-4) * 5), (3.841459, 1, 0.05), (0.5, 3, 0.918891)],
)
def test_chi2_survival_function(x, df, expected):
    assert analysis.chi2_sf(x, df) == pytest.approx(expected, abs=1e-5)


def test_load_paths_ignores_preserved_attempts(tmp_path):
    final = tmp_path / "obj" / "run_1" / "deepseek__deepseek-flash"
    final.mkdir(parents=True)
    (final / "results.json").write_text(json.dumps(_results(MODELS[0], "obj", 1)), encoding="utf-8")
    (final / "results.attempt_1.json").write_text(json.dumps(_results(MODELS[0], "obj", 1, valid=False)), encoding="utf-8")

    records = analysis.load_paths(sorted(tmp_path.glob("**/results.json")))
    assert len(records) == 1 and records[0]["path_valid"] is True


def test_markdown_reports_inconclusive_intervals():
    base, other = MODELS[0], MODELS[1]
    rows = [(model, obj, 1, {"cost": 0.01}) for model in (base, other) for obj in ("a", "b")]
    text = analysis.render_markdown(analysis.summarize(_records(rows), baseline=base, iterations=100))
    assert "no concluyente" in text and "no se usa para la regla de decisión" in text


# ------------------------------------------------------------------ arnés por camino
def _skeleton_first_block():
    skeleton_metrics = {
        "estimated_cost_usd": 0.001, "prompt_tokens": 1000, "completion_tokens": 500,
        "total_tokens_consumed": 1500, "reasoning_tokens": 100, "total_generation_time_ms": 10000,
        "regeneration_attempts": 1, "cache_hit_tokens": 0, "cache_miss_tokens": 1000,
    }
    totals = {
        "estimated_cost_usd": 0.003, "prompt_tokens": 3000, "completion_tokens": 1500, "total_tokens": 4500,
        "reasoning_tokens": 300, "total_generation_time_ms": 30000, "attempts": 2,
        "cache_hit_tokens": 2000, "cache_miss_tokens": 1000,
    }
    nodes = [
        {"attempts": 1, "wall_ms": 12000, "metrics": {"total_generation_time_ms": 11000, "regeneration_attempts": 1}},
        {"attempts": 1, "wall_ms": 18000, "metrics": {"total_generation_time_ms": 17000, "regeneration_attempts": 1}},
    ]
    return {
        "ok": True,
        "skeleton": {"wall_ms": 15000, "metrics": skeleton_metrics, "structure": {"node_count": 2}},
        "materialization": {
            "ok": True, "wall_ms": 31000, "totals": totals, "per_node": nodes,
            "draft": {"bundle": {"word_count": 1000, "artifact_count": 4}},
        },
    }


def test_node_repaired_inside_the_loop_breaks_path_first_pass():
    block = _skeleton_first_block()
    block["materialization"]["per_node"][1]["metrics"]["regeneration_attempts"] = 2
    assert block["materialization"]["per_node"][1]["attempts"] == 1
    assert harness.path_first_pass(block) is False
    assert harness.path_first_pass(_skeleton_first_block()) is True


def test_skeleton_only_comparison_uses_the_evaluated_model_prices():
    descriptor = _catalog().resolve("gemini:gemini-3.8-flash")
    comparison = harness._comparison(_skeleton_first_block(), {"ok": None, "skipped": True}, descriptor, arms="skeleton_first")

    assert comparison["available"] is True and comparison["one_shot"] is None
    summary = comparison["skeleton_first"]
    assert summary["cost_usd"] == 0.004 and summary["path_first_pass"] is True
    assert summary["wall_ms"] == 46000 and summary["skeleton_wall_ms"] == 15000 and summary["slowest_node_ms"] == 18000
    # 4000 tokens de entrada × 0,1 + 2000 de salida × 0,4 por millón.
    assert summary["cost_breakdown"]["total_usd"] == pytest.approx(0.0012)


def test_skeleton_only_comparison_reports_a_failed_path():
    descriptor = _catalog().resolve("gemini:gemini-3.8-flash")
    assert harness._comparison({"ok": False}, {}, descriptor, arms="skeleton_first")["available"] is False


def test_full_content_is_persisted_next_to_results(tmp_path):
    """El juez y los expertos necesitan el texto íntegro: se guarda aparte y sale de results.json."""
    import hashlib

    results = {
        "skeleton_first": {"ok": True, "materialization": {"_bundle_payload": {"bundle_id": "b1", "nodes": []}}},
        "baseline": {"ok": True, "_bundle_payload": {"bundle_id": "b2", "nodes": []}},
    }
    rag = {"retrieved_fragments": [{"content_text": "Fragmento completo, sin recortar."}]}

    files = harness.persist_content(results, rag, tmp_path)

    assert set(files) == {"rag_context", "skeleton_first", "one_shot"}
    assert "_bundle_payload" not in results["skeleton_first"]["materialization"]
    assert "_bundle_payload" not in results["baseline"]
    stored = (tmp_path / "bundle_skeleton_first.json").read_bytes()
    assert json.loads(stored)["bundle_id"] == "b1"
    assert files["skeleton_first"]["sha256"] == hashlib.sha256(stored).hexdigest()
    assert json.loads((tmp_path / "rag_context.json").read_text(encoding="utf-8")) == rag


def test_skeleton_only_run_persists_no_one_shot_bundle(tmp_path):
    results = {"skeleton_first": {"ok": False}, "baseline": {"ok": None, "skipped": True}}
    files = harness.persist_content(results, {"retrieved_fragments": []}, tmp_path)
    assert set(files) == {"rag_context"}


# ------------------------------------------------------------------ conjunto exploratorio (PLAN-curriculum-expansion.md)
NEW_CODES = ["M.4.1.39", "M.4.1.50", "M.4.1.57", "M.4.1.59", "M.4.2.6", "M.4.2.15", "M.4.2.18", "M.4.3.7",
             "M.4.3.10", "CN.4.1.6", "CN.4.1.11", "CN.4.2.7", "CN.4.3.3", "CN.4.3.5", "CN.4.4.3", "CN.4.4.17",
             "CN.4.5.5"]


def _exploratory_golden():
    """Conjunto sintético de 17 objetivos con las destrezas nuevas; grado y asignatura tomados de las semillas."""
    frozen = _golden()
    fragments = ab._seed_fragments()
    objectives = []
    for code in NEW_CODES:
        fragment = fragments[code]
        objectives.append({
            "objective_id": f"exploratorio-{code}",
            "subject": fragment["subject"],
            "grade_level": fragment["grade_level"],
            "bloom_target": "APPLY",
            "curriculum_standard_code": code,
            "learning_objective": fragment["topic"] + " en situaciones del entorno.",
            "requested_artifact_types": frozen["design"]["requested_artifact_types"],
            "rag_expectations": {"status": "indexed", "expected_codes": [code], "allowed_codes": [code]},
        })
    return {**frozen, "objectives": objectives}


def test_fixed_design_is_the_default_and_rejects_an_exploratory_set():
    assert ab.validate_golden_set(_golden(), ab._seed_fragments()) == []
    errors = ab.validate_golden_set(_exploratory_golden(), ab._seed_fragments())
    assert any("Se esperaban 12 objetivos" in error for error in errors)


def test_exploratory_validation_skips_only_size_and_balance():
    fragments = ab._seed_fragments()
    assert ab.validate_golden_set(_exploratory_golden(), fragments, fixed_design=False) == []
    wrong_grade = _exploratory_golden()
    wrong_grade["objectives"][0]["grade_level"] = "EGB_SUPERIOR_8VO"  # M.4.1.39 es de 9.º en la semilla
    errors = ab.validate_golden_set(wrong_grade, fragments, fixed_design=False)
    assert errors == ["exploratorio-M.4.1.39: el seed de M.4.1.39 pertenece a otro grado."]
    assert ab.validate_golden_set({**_golden(), "objectives": []}, fragments, fixed_design=False) == [
        "El conjunto no tiene objetivos."
    ]


def test_exploratory_dry_run_with_one_model_is_never_confirmatory(tmp_path):
    import subprocess

    golden_path = tmp_path / "golden_exploratorio.json"
    golden_path.write_text(json.dumps(_exploratory_golden(), ensure_ascii=False), encoding="utf-8")

    def dry_run(output_dir, *extra):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "run_model_selection.py"), "--models",
                               "openai:gpt-6-luna", "--golden-set", str(golden_path), "--dry-run", "--output-dir",
                               str(output_dir), *extra], capture_output=True, text=True, cwd=ROOT)

    refused = dry_run(tmp_path / "sin_bandera")
    assert refused.returncode == 2 and "Se esperaban 12 objetivos" in refused.stderr

    done = dry_run(tmp_path / "exploratorio", "--exploratory")
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = json.loads((tmp_path / "exploratorio" / "manifest_dry_run.json").read_text(encoding="utf-8"))
    assert manifest["path_count"] == 51 and manifest["objective_count"] == 17 and manifest["runs_per_objective"] == 3
    assert manifest["exploratory"] is True and manifest["confirmatory_ready"] is False
    assert {path["model"] for path in manifest["schedule"]} == {"openai:gpt-6-luna"}


def test_a_single_model_is_accepted_only_when_asked():
    with pytest.raises(UnknownModelError, match="al menos dos modelos"):
        ms.resolve_models(_catalog(), ["deepseek:deepseek-flash"])
    assert len(ms.resolve_models(_catalog(), ["deepseek:deepseek-flash"], min_models=1)) == 1

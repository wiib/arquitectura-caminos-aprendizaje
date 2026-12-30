"""
Pruebas del análisis pareado de la evaluación.

Verifican el emparejamiento por objetivo, el bootstrap con semilla fija, la reconstrucción de la
validez de primera pasada y la marca de "no listo para inferencia" cuando hay pocos objetivos.
"""

import json

from scripts.analyze_paired_evaluation import (
    _normalized,
    _path_first_pass,
    bootstrap_median_ci,
    load_runs,
    paired_deltas,
    summarize,
)


def _run(objective, index, tokens, first_pass, cache="warm"):
    return {
        "objective_id": objective,
        "run_index": index,
        "cache_state": cache,
        "skeleton_first": {"tokens": tokens, "cost_usd": 0.01, "path_first_pass": first_pass},
        "one_shot": {"tokens": 100, "cost_usd": 0.005, "path_first_pass": False},
    }


def test_paired_deltas_use_per_objective_medians():
    runs = [
        _run("obj-a", 1, 150, True),
        _run("obj-a", 2, 210, False),
        _run("obj-b", 1, 90, True),
        _run("obj-b", 2, 110, True),
    ]

    result = paired_deltas(runs, "tokens")

    # obj-a: median(150, 210) - 100 = 80; obj-b: median(90, 110) - 100 = 0
    assert result["deltas"] == {"obj-a": 80.0, "obj-b": 0.0}
    assert result["median_delta"] == 40.0
    assert result["objective_count"] == 2


def test_bootstrap_median_ci_is_ordered_and_seeded():
    values = [1.0, 2.0, 3.0, 10.0, 12.0]
    first = bootstrap_median_ci(values, iterations=2000, seed=7)
    second = bootstrap_median_ci(values, iterations=2000, seed=7)

    assert first == second
    low, high, median = first
    assert low <= median <= high
    assert median == 3.0


def _node(job_attempts=1, loop_attempts=1):
    return {"attempts": job_attempts, "metrics": {"regeneration_attempts": loop_attempts}}


def _sf_results(nodes, *, stored_flag=None):
    results = {
        "skeleton": {"metrics": {"regeneration_attempts": 1}},
        "skeleton_first": {"materialization": {"ok": True, "per_node": nodes}},
    }
    if stored_flag is not None:
        results["comparison"] = {"skeleton_first": {"path_first_pass": stored_flag}}
    return results


def test_path_first_pass_is_reconstructed_from_node_attempts():
    assert _path_first_pass(_sf_results([_node(), _node(job_attempts=2)])) is False
    assert _path_first_pass(_sf_results([_node(), _node()])) is True


def test_node_repaired_inside_the_loop_is_not_first_pass():
    """Un nodo reparado en el bucle conserva attempts == 1; antes se contaba como primera pasada."""
    assert _path_first_pass(_sf_results([_node(), _node(loop_attempts=2)])) is False


def test_stored_first_pass_flag_is_recomputed_from_per_node_data():
    results = _sf_results([_node(loop_attempts=2)], stored_flag=True)
    results["comparison"]["skeleton_first"].update({"tokens": 10, "cost_usd": 0.01})

    assert _normalized(results, "skeleton_first")["path_first_pass"] is False


def test_one_shot_first_pass_uses_the_loop_attempts():
    results = {
        "baseline": {"metrics": {"regeneration_attempts": 2, "validation_passed": True}},
        "comparison": {"one_shot": {"tokens": 10, "path_first_pass": True}},
    }
    assert _normalized(results, "one_shot")["path_first_pass"] is False


def test_binary_metric_uses_the_proportion_of_repetitions():
    """`P1` es una proporción por objetivo: 2 de 3 frente a 0 de 3 da 0,667, no el voto de mayoría (1)."""
    runs = [_run("a", 1, 10, True), _run("a", 2, 10, True), _run("a", 3, 10, False)]
    assert paired_deltas(runs, "path_first_pass")["deltas"]["a"] == 0.666667
    # Las métricas continuas conservan la mediana de las repeticiones.
    tokens = [_run("a", 1, 10, True), _run("a", 2, 20, True), _run("a", 3, 90, True)]
    assert paired_deltas(tokens, "tokens")["deltas"]["a"] == 20 - 100


def test_summary_reports_first_pass_counts_and_definition():
    runs = [_run("a", 1, 10, True), _run("a", 2, 10, False), _run("b", 1, 10, True)]
    summary = summarize(runs)
    assert summary["first_pass_counts"] == {"skeleton_first": 2, "one_shot": 0}
    assert "regeneration_attempts == 1" in summary["first_pass_definition"]


def test_normalized_reconstructs_metrics_without_comparison_block():
    results = {
        "skeleton": {
            "metrics": {
                "total_tokens_consumed": 1000,
                "estimated_cost_usd": 0.002,
                "total_generation_time_ms": 5000,
                "regeneration_attempts": 1,
            },
            "wall_ms": 6000,
        },
        "skeleton_first": {
            "materialization": {
                "ok": True,
                "totals": {
                    "total_tokens": 2000,
                    "estimated_cost_usd": 0.004,
                    "total_generation_time_ms": 10000,
                },
                "wall_ms": 12000,
                "per_node": [{"attempts": 1, "metrics": {"regeneration_attempts": 1}}],
                "draft": {"bundle": {"word_count": 1000, "artifact_count": 5}},
            }
        },
    }

    metrics = _normalized(results, "skeleton_first")

    assert metrics["tokens"] == 3000
    assert metrics["cost_usd"] == 0.006
    assert metrics["cost_per_1k_words"] == 0.006
    assert metrics["cost_per_artifact"] == 0.0012
    assert metrics["path_first_pass"] is True


def test_summary_marks_small_samples_as_not_confirmatory():
    runs = [_run("obj-a", 1, 150, True), _run("obj-a", 2, 170, True)]

    summary = summarize(runs, seed=1)

    assert summary["objective_count"] == 1
    assert summary["confirmatory_ready"] is False
    assert summary["metrics"]["tokens"]["available"] is True


def test_load_runs_reads_objective_and_cache_state(tmp_path):
    payload = {
        "run_id": "run-x",
        "config": {"objective_id": "obj-x", "run_index": 2, "cache_state": "cold"},
        "comparison": {
            "skeleton_first": {"tokens": 10, "cost_usd": 0.01, "path_first_pass": True},
            "one_shot": {"tokens": 5, "cost_usd": 0.005, "path_first_pass": False},
        },
    }
    path = tmp_path / "results.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    runs = load_runs([path])

    assert runs[0]["objective_id"] == "obj-x"
    assert runs[0]["run_index"] == 2
    assert runs[0]["cache_state"] == "cold"
    assert runs[0]["skeleton_first"]["tokens"] == 10


# ---------------------------------------------------------------------------- adenda B (§12 del protocolo)

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from scripts import analyze_paired_evaluation as apa  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[4]
RESULTS = REPO_ROOT / "data" / "results"
REPLICA_DIR = RESULTS / "ab_luna_2026-11-12_corrida2"


def _priced_results(*, sf_prompt=1000, sf_completion=200, one_prompt=500, one_completion=800, prices=(0.10, 0.50)):
    config = {}
    if prices is not None:
        config = {"input_cost_per_million_usd": prices[0], "output_cost_per_million_usd": prices[1]}
    return {
        "config": config,
        "comparison": {
            "available": True,
            "skeleton_first": {"tokens": sf_prompt + sf_completion, "prompt_tokens": sf_prompt,
                               "completion_tokens": sf_completion, "cost_usd": 0.0001},
            "one_shot": {"tokens": one_prompt + one_completion, "prompt_tokens": one_prompt,
                         "completion_tokens": one_completion, "cost_usd": 0.0002},
        },
    }


def test_no_cache_cost_charges_every_input_token_at_the_input_price():
    results = _priced_results()
    # (1000 × 0,10 + 200 × 0,50) / 10⁶ = 0,0002; (500 × 0,10 + 800 × 0,50) / 10⁶ = 0,00045
    assert apa.no_cache_cost(results, "skeleton_first") == pytest.approx(0.0002)
    assert apa.no_cache_cost(results, "one_shot") == pytest.approx(0.00045)
    # El costo con descuento del arnés no cambia.
    assert _normalized(results, "skeleton_first")["cost_usd"] == 0.0001
    assert _normalized(results, "skeleton_first")["cost_usd_no_cache"] == pytest.approx(0.0002)


def test_no_cache_cost_is_rebuilt_from_phase_metrics_without_comparison_block():
    results = {
        "config": {"input_cost_per_million_usd": 1.0, "output_cost_per_million_usd": 2.0},
        "skeleton": {"metrics": {"prompt_tokens": 100, "completion_tokens": 10}},
        "skeleton_first": {"materialization": {"totals": {"prompt_tokens": 300, "completion_tokens": 40}}},
        "baseline": {"metrics": {"prompt_tokens": 50, "completion_tokens": 5}},
    }
    assert apa.no_cache_cost(results, "skeleton_first") == pytest.approx((400 * 1.0 + 50 * 2.0) / 1e6)
    assert apa.no_cache_cost(results, "one_shot") == pytest.approx((50 + 10) / 1e6)


def test_no_cache_cost_is_unavailable_without_prices_or_tokens():
    assert apa.no_cache_cost(_priced_results(prices=None), "one_shot") is None
    assert apa.no_cache_cost({"config": {"input_cost_per_million_usd": 1, "output_cost_per_million_usd": 1}},
                             "one_shot") is None


def test_default_ci_level_keeps_the_original_95_percent_positions():
    values = [float(v) for v in range(1, 13)]
    medians = apa._bootstrap_medians(values, iterations=10000, seed=20261020)
    assert bootstrap_median_ci(values) == (round(medians[250], 6), round(medians[9749], 6), 6.5)
    assert bootstrap_median_ci(values, level=0.95) == bootstrap_median_ci(values)


def test_wider_level_contains_the_95_percent_interval():
    values = [0.3, -0.1, 0.8, 1.2, 0.0, 0.5, 0.9, -0.4, 0.7, 0.2, 1.5, 0.6]
    low95, high95, _ = bootstrap_median_ci(values)
    low975, high975, _ = bootstrap_median_ci(values, level=0.975)
    assert low975 <= low95 <= high95 <= high975
    medians = apa._bootstrap_medians(values, iterations=10000, seed=20261020)
    assert (low975, high975) == (round(medians[125], 6), round(medians[9874], 6))


def test_invalid_ci_level_is_rejected():
    with pytest.raises(ValueError):
        bootstrap_median_ci([1.0, 2.0], level=1.0)


def test_summary_without_extras_has_no_new_keys():
    runs = [_run("a", 1, 10, True), _run("b", 1, 30, False)]
    summary = summarize(runs)
    assert "extra_ci_levels" not in summary
    assert "cost_usd_no_cache" not in summary["metrics"]
    assert set(summary["metrics"]["tokens"]) == {
        "available", "objective_count", "median_delta", "ci95_low", "ci95_high", "deltas_by_objective",
        "ci_excludes_zero",
    }


def test_summary_with_extra_level_reports_both_intervals_from_the_same_resamples():
    runs = [_run(f"o{i}", 1, 100 + 10 * i, True) for i in range(12)]
    summary = summarize(runs, extra_levels=(0.975,))
    tokens = summary["metrics"]["tokens"]
    values = list(tokens["deltas_by_objective"].values())
    assert (tokens["ci975_low"], tokens["ci975_high"]) == bootstrap_median_ci(values, level=0.975)[:2]
    assert (tokens["ci95_low"], tokens["ci95_high"]) == bootstrap_median_ci(values)[:2]
    assert summary["extra_ci_levels"] == [0.975]
    assert "IC 97.5 %" in apa.render_markdown(summary)


@pytest.mark.parametrize(
    "low, high, direction, incomplete, verdict, degenerate",
    [
        (0.2, 0.9, 1, False, apa.VERDICT_CONFIRMED, False),
        (-0.002, -0.001, -1, False, apa.VERDICT_CONFIRMED, False),
        (-0.1, 0.5, 1, False, apa.VERDICT_NOT_CONFIRMED, False),
        (0.0, 0.5, 1, False, apa.VERDICT_NOT_CONFIRMED, False),
        (-0.9, -0.2, 1, False, apa.VERDICT_CONTRARY, False),
        (0.001, 0.002, -1, False, apa.VERDICT_CONTRARY, False),
        (1.0, 1.0, 1, False, apa.VERDICT_CONFIRMED, True),
        (0.0, 0.0, 1, False, apa.VERDICT_NOT_CONFIRMED, True),
        (0.2, 0.9, 1, True, apa.VERDICT_INCONCLUSIVE, False),
        (None, None, -1, False, apa.VERDICT_INCONCLUSIVE, False),
    ],
)
def test_hypothesis_verdict_follows_the_reading_rule(low, high, direction, incomplete, verdict, degenerate):
    result = apa.hypothesis_verdict(low, high, direction, incomplete=incomplete)
    assert result == {"verdict": verdict, "degenerate": degenerate}


def test_hypothesis_verdict_rejects_an_unknown_direction():
    with pytest.raises(ValueError):
        apa.hypothesis_verdict(0.1, 0.2, 0)


def _cost_run(objective, index, sf_cost, one_cost, sf_pass=True, one_pass=False):
    return {
        "objective_id": objective,
        "run_index": index,
        "cache_state": "warm",
        "skeleton_first": {"tokens": 10, "cost_usd": sf_cost, "cost_usd_no_cache": sf_cost, "path_first_pass": sf_pass},
        "one_shot": {"tokens": 10, "cost_usd": one_cost, "cost_usd_no_cache": one_cost, "path_first_pass": one_pass},
    }


def test_addendum_b_reading_confirms_both_hypotheses_with_clear_differences():
    runs = [_cost_run(f"o{i}", r, 0.003 + 0.0001 * i, 0.005 + 0.0001 * r) for i in range(12) for r in (1, 2, 3)]
    reading = apa.addendum_b_reading(runs, expected_objectives=[f"o{i}" for i in range(12)])["addendum_b"]
    assert reading["objectives_without_complete_pair"] == []
    assert reading["hypotheses"]["HB1"]["verdict"] == apa.VERDICT_CONFIRMED
    assert reading["hypotheses"]["HB1"]["degenerate"] is True
    assert reading["hypotheses"]["HB2"]["verdict"] == apa.VERDICT_CONFIRMED


def test_volume_metrics_are_descriptive_extras_that_do_not_change_the_verdicts():
    """Adenda C (§13.2): palabras y artefactos por camino, fuera de la salida predeterminada."""
    runs = [_cost_run(f"o{i}", r, 0.003 + 0.0001 * i, 0.005 + 0.0001 * r) for i in range(12) for r in (1, 2, 3)]
    for run in runs:
        run["skeleton_first"].update({"words": 2000, "artifact_count": 11})
        run["one_shot"].update({"words": 500, "artifact_count": 8})
    expected = [f"o{i}" for i in range(12)]
    plain = apa.addendum_b_reading(runs, expected_objectives=expected)
    with_volume = apa.addendum_b_reading(runs, expected_objectives=expected, extra_metrics=apa.VOLUME_METRICS)
    assert "words" not in plain["metrics"] and "words" not in apa.summarize(runs)["metrics"]
    assert with_volume["metrics"]["words"]["median_delta"] == 1500
    assert with_volume["metrics"]["artifact_count"]["median_delta"] == 3
    assert with_volume["addendum_b"] == plain["addendum_b"]


def test_addendum_b_reading_is_inconclusive_when_an_objective_has_no_pair():
    runs = [_cost_run(f"o{i}", 1, 0.003, 0.005) for i in range(11)]
    reading = apa.addendum_b_reading(runs, expected_objectives=[f"o{i}" for i in range(12)])["addendum_b"]
    assert reading["objectives_without_complete_pair"] == ["o11"]
    assert {data["verdict"] for data in reading["hypotheses"].values()} == {apa.VERDICT_INCONCLUSIVE}


def test_addendum_b_reading_reports_a_contrary_cost_difference():
    runs = [_cost_run(f"o{i}", 1, 0.006 + 0.0001 * i, 0.004) for i in range(12)]
    reading = apa.addendum_b_reading(runs, expected_objectives=[f"o{i}" for i in range(12)])["addendum_b"]
    assert reading["hypotheses"]["HB2"]["verdict"] == apa.VERDICT_CONTRARY


# ---------------------------------------------------------------------------- selección desde el manifiesto


def _write_attempt(run_dir, objective, folder, *, exit_code, error=None, write_results=True):
    output_dir = run_dir / objective / folder
    if write_results:
        output_dir.mkdir(parents=True, exist_ok=True)
        payload = {"config": {"objective_id": objective}, "baseline": {"ok": error is None}}
        if error:
            payload["baseline"]["error"] = error
        (output_dir / "results.json").write_text(json.dumps(payload), encoding="utf-8")
    return {
        "objective_id": objective,
        "run_index": int(folder.split("_")[1]),
        # Ruta absoluta de otra máquina: la selección solo usa los dos últimos componentes.
        "output_dir": f"/otra/maquina/corrida/{objective}/{folder}",
        "exit_code": exit_code,
        "results_exists": write_results,
        "stderr_tail": error or "",
    }


def _manifest(run_dir, schedule, runs, retries=None):
    manifest = {"mode": "execute", "schedule": schedule, "runs": runs}
    if retries is not None:
        manifest["retries"] = retries
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def _scheduled(objective, index):
    return {
        "objective_id": objective, "run_index": index, "arm_order": "skeleton_first", "cache_state": "warm_expected"
    }


def test_select_pairs_applies_the_retry_policy(tmp_path):
    schedule = [_scheduled("a", 1), _scheduled("b", 1), _scheduled("c", 1), _scheduled("d", 1)]
    runs = [
        _write_attempt(tmp_path, "a", "run_1", exit_code=0),
        _write_attempt(tmp_path, "b", "run_1", exit_code=1, error="JSONDecodeError: Expecting value"),
        _write_attempt(tmp_path, "c", "run_1", exit_code=1, error="APIConnectionError: Connection error."),
        _write_attempt(
            tmp_path, "d", "run_1", exit_code=1,
            error="ArtifactRegenerationExhaustedError: Se excedió el número máximo de reintentos (3)",
        ),
    ]
    retries = [
        {**_write_attempt(tmp_path, "b", "run_1_retry_1", exit_code=0), "attempt": 1},
        {**_write_attempt(tmp_path, "c", "run_1_retry_1", exit_code=1, error="ReadTimeout: timed out"), "attempt": 1},
        {**_write_attempt(tmp_path, "c", "run_1_retry_2", exit_code=1, error="ReadTimeout: timed out"), "attempt": 2},
    ]
    _manifest(tmp_path, schedule, runs, retries)

    selection = apa.select_pairs(tmp_path)

    by_objective = {entry["objective_id"]: entry for entry in selection["selected"]}
    assert list(by_objective) == ["a", "b", "d"]
    assert by_objective["a"]["results_path"] == str(tmp_path / "a" / "run_1" / "results.json")
    assert by_objective["b"]["results_path"] == str(tmp_path / "b" / "run_1_retry_1" / "results.json")
    assert by_objective["b"]["attempt"] == 1
    assert by_objective["d"]["validity_failure"] is True
    assert selection["missing_pairs"] == [{"objective_id": "c", "run_index": 1}]
    kinds = [(item["objective_id"], item["attempt"], item["kind"]) for item in selection["failures"]]
    assert kinds == [("b", 0, "transport"), ("c", 0, "transport"), ("c", 1, "transport"), ("c", 2, "transport"),
                     ("d", 0, "validity")]
    assert selection["expected_objectives"] == ["a", "b", "c", "d"]


def test_attempt_without_results_and_unknown_error_is_other(tmp_path):
    record = _write_attempt(tmp_path, "a", "run_1", exit_code=1, error="KeyError: 'x'", write_results=False)
    assert apa.classify_attempt(record, tmp_path) == "other"
    crash = _write_attempt(tmp_path, "b", "run_1", exit_code=1, error="httpx.ConnectError: fallo", write_results=False)
    assert apa.classify_attempt(crash, tmp_path) == "transport"


def test_validity_failure_counts_for_first_pass_only(tmp_path):
    results = {
        "config": {"objective_id": "a", "input_cost_per_million_usd": 0.1, "output_cost_per_million_usd": 0.5},
        "skeleton": {"metrics": {"regeneration_attempts": 1, "prompt_tokens": 10, "completion_tokens": 5}},
        "skeleton_first": {
            "materialization": {
                "ok": True,
                "per_node": [{"attempts": 1, "metrics": {"regeneration_attempts": 1}}],
                "totals": {"prompt_tokens": 10, "completion_tokens": 5},
            }
        },
        "baseline": {"ok": False, "error": "ArtifactRegenerationExhaustedError: Se excedió el número máximo"},
        "comparison": {"available": False},
    }
    path = tmp_path / "results.json"
    path.write_text(json.dumps(results), encoding="utf-8")
    entry = {"objective_id": "a", "run_index": 1, "results_path": str(path), "validity_failure": True}
    selection = {"selected": [entry]}

    run = apa.load_selection(selection)[0]

    assert run["skeleton_first"]["path_first_pass"] is True
    assert run["one_shot"]["path_first_pass"] is False
    assert run["one_shot"]["cost_usd"] is None and run["skeleton_first"]["cost_usd_no_cache"] is None


def test_main_requires_run_dir_for_the_addendum_b_reading(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["analyze_paired_evaluation.py", "--addendum-b", "--input-dir", str(tmp_path)])
    with pytest.raises(SystemExit) as error:
        apa.main()
    assert error.value.code == 2


# ---------------------------------------------------------------------------- regresión con la réplica publicada

replica = pytest.mark.skipif(not REPLICA_DIR.is_dir(), reason="datos de la réplica no disponibles")


@replica
def test_selection_reproduces_the_replica_selection_file():
    selection = apa.select_pairs(REPLICA_DIR)
    published = json.loads((RESULTS / "ab_luna_2026-11-12_paired_selection.json").read_text(encoding="utf-8"))
    key = lambda entry: (entry["objective_id"], entry["run_index"], entry["arm_order"], entry["cache_state"])
    base = REPO_ROOT / "prototypes" / "reference_implementation"
    assert [key(entry) for entry in selection["selected"]] == [key(entry) for entry in published["selected"]]
    assert [Path(entry["results_path"]).resolve() for entry in selection["selected"]] == [
        (base / entry["results_path"]).resolve() for entry in published["selected"]
    ]
    assert selection["missing_pairs"] == published["missing_pairs"] == []
    assert selection["failures"] == []


@replica
def test_default_summary_reproduces_the_published_replica_analysis_byte_for_byte():
    runs = apa.load_selection(apa.select_pairs(REPLICA_DIR))
    published = (RESULTS / "ab_luna_2026-11-12_paired_analysis.json").read_text(encoding="utf-8")
    assert json.dumps(summarize(runs), ensure_ascii=False, indent=2) == published


@replica
def test_no_cache_cost_reproduces_the_published_replica_note():
    """Nota `ab_luna_2026-11-12_cost_without_cache.md`: Δ −0,001697, IC 95 % [−0,002448, −0,001111]."""
    runs = apa.load_selection(apa.select_pairs(REPLICA_DIR))
    data = summarize(runs, extra_metrics=(apa.NO_CACHE_COST_METRIC,))["metrics"][apa.NO_CACHE_COST_METRIC]
    assert (data["median_delta"], data["ci95_low"], data["ci95_high"]) == (-0.001697, -0.002448, -0.001111)


# ---------------------------------------------------------------------------- brazos fallidos, 429 y regla de HB2


def _failed_pair_results(tmp_path, *, with_usage=True, name="results.json"):
    """Par con el one-shot fallido tras sus reparaciones y esqueleto-primero completo."""
    baseline = {"ok": False, "error": "AllTiersFailedError: CLOUD=FAILED(ArtifactRegenerationExhaustedError)"}
    if with_usage:
        baseline["failed_arm_usage"] = {
            "calls": 3, "prompt_tokens": 3000, "completion_tokens": 900, "cache_hit_tokens": 1000,
            "estimated_cost_usd": 0.00056, "call_errors": [],
        }
    results = {
        "config": {"objective_id": "a", "input_cost_per_million_usd": 0.1, "output_cost_per_million_usd": 0.5},
        "skeleton": {"metrics": {"regeneration_attempts": 1, "prompt_tokens": 1000, "completion_tokens": 200,
                                 "estimated_cost_usd": 0.0002, "total_tokens_consumed": 1200}},
        "skeleton_first": {
            "ok": True,
            "materialization": {
                "ok": True,
                "per_node": [{"attempts": 1, "metrics": {"regeneration_attempts": 1}}],
                "totals": {"prompt_tokens": 2000, "completion_tokens": 800, "estimated_cost_usd": 0.0006,
                           "total_tokens": 2800},
            },
        },
        "baseline": baseline,
        "comparison": {"available": False},
    }
    path = tmp_path / name
    path.write_text(json.dumps(results), encoding="utf-8")
    return path


def test_failed_arm_cost_is_what_its_attempts_spent(tmp_path):
    path = _failed_pair_results(tmp_path)
    entry = {"objective_id": "a", "run_index": 1, "results_path": str(path), "validity_failure": True}

    run = apa.load_selection({"selected": [entry]})[0]

    assert run["failed_arm"] is True and run["failed_arm_cost"] is True
    assert run["one_shot"]["path_first_pass"] is False
    assert run["one_shot"]["cost_usd"] == 0.00056
    assert run["one_shot"]["cost_usd_no_cache"] == pytest.approx((3000 * 0.1 + 900 * 0.5) / 1e6)
    assert run["skeleton_first"]["cost_usd"] == pytest.approx(0.0008)
    assert run["skeleton_first"]["cost_usd_no_cache"] == pytest.approx((3000 * 0.1 + 1000 * 0.5) / 1e6)
    assert run["one_shot"]["tokens"] is None and run["skeleton_first"]["wall_ms"] is None
    assert all(run[arm][metric] is None for arm in ("skeleton_first", "one_shot") for metric in apa.VOLUME_METRICS)


def test_old_files_without_usage_keep_the_failed_pair_out_of_the_cost(tmp_path):
    path = _failed_pair_results(tmp_path, with_usage=False)
    entry = {"objective_id": "a", "run_index": 1, "results_path": str(path), "validity_failure": True}

    run = apa.load_selection({"selected": [entry]})[0]

    assert run["failed_arm"] is True and run["failed_arm_cost"] is False
    assert run["one_shot"]["cost_usd"] is None and run["skeleton_first"]["cost_usd_no_cache"] is None


def test_hb2_is_inconclusive_when_an_objective_lacks_cost_in_both_arms():
    runs = [_cost_run(f"o{i}", 1, 0.003 + 0.0001 * i, 0.005) for i in range(12)]
    runs[0]["skeleton_first"]["cost_usd_no_cache"] = None  # objetivo con pares, pero sin costo
    reading = apa.addendum_b_reading(runs, expected_objectives=[f"o{i}" for i in range(12)])["addendum_b"]

    assert reading["objectives_without_complete_pair"] == []
    assert reading["hypotheses"]["HB1"]["verdict"] == apa.VERDICT_CONFIRMED
    assert reading["hypotheses"]["HB2"]["objective_count"] == 11
    assert reading["hypotheses"]["HB2"]["verdict"] == apa.VERDICT_INCONCLUSIVE


def test_addendum_b_reading_counts_pairs_with_a_failed_arm():
    runs = [_cost_run(f"o{i}", 1, 0.003, 0.005) for i in range(12)]
    runs[0].update({"failed_arm": True, "failed_arm_cost": True})
    runs[1].update({"failed_arm": True, "failed_arm_cost": False})
    reading = apa.addendum_b_reading(runs, expected_objectives=[f"o{i}" for i in range(12)])
    assert (reading["addendum_b"]["failed_arm_pairs"], reading["addendum_b"]["failed_arm_pairs_with_cost"]) == (2, 1)
    assert "Pares con un brazo fallido: 2 (1 con costo registrado" in apa.render_markdown(reading)


def _results_with(tmp_path, folder, baseline):
    output_dir = tmp_path / "a" / folder
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "results.json").write_text(
        json.dumps({"skeleton_first": {"ok": True}, "baseline": baseline}), encoding="utf-8"
    )
    return {"objective_id": "a", "run_index": 1, "output_dir": str(output_dir), "exit_code": 1, "stderr_tail": ""}


@pytest.mark.parametrize(
    "baseline, expected",
    [
        # SDK de OpenAI: RateLimitError tras sus reintentos internos; el enrutador conserva el tipo.
        ({"ok": False, "error": "AllTiersFailedError: Ningún nivel…: CLOUD=FAILED(RateLimitError)"}, "transport"),
        # Gemini (httpx): el envoltorio solo dice HTTPStatusError; el registro del arnés trae el estado.
        ({"ok": False, "error": "AllTiersFailedError: …CLOUD=FAILED(HTTPStatusError)",
          "failed_arm_usage": {"call_errors": [
              "HTTPStatusError: Client error '429 Too Many Requests' for url 'https://x'"]}}, "transport"),
        ({"ok": False, "error": "AllTiersFailedError: …CLOUD=FAILED(HTTPStatusError)",
          "failed_arm_usage": {"call_errors": ["HTTPStatusError: Server error '503 Service Unavailable' for url"]}},
         "transport"),
        ({"ok": False, "error": "AllTiersFailedError: …CLOUD=FAILED(HTTPStatusError)",
          "failed_arm_usage": {"call_errors": ["HTTPStatusError: Client error '400 Bad Request' for url"]}}, "other"),
        # Archivo antiguo de Gemini sin registro: no se puede saber el estado.
        ({"ok": False, "error": "AllTiersFailedError: …CLOUD=FAILED(HTTPStatusError)"}, "other"),
        # Reparaciones agotadas tras respuestas mal formadas: fallo de validez, no de decodificación.
        ({"ok": False, "error": "AllTiersFailedError: …CLOUD=FAILED(ArtifactRegenerationExhaustedError)",
          "failed_arm_usage": {"call_errors": [], "malformed_responses": 3}}, "validity"),
        # Salida que no pasó la validación final del arnés.
        ({"ok": False, "schema_errors": ["falta text_content"]}, "validity"),
    ],
)
def test_classify_attempt_reads_rate_limits_and_failed_arm_errors(tmp_path, baseline, expected):
    record = _results_with(tmp_path, "run_1", baseline)
    assert apa.classify_attempt(record, tmp_path) == expected


def test_stderr_rate_limit_is_transport_when_results_are_missing(tmp_path):
    record = {"objective_id": "a", "run_index": 1, "output_dir": str(tmp_path / "a" / "run_1"), "exit_code": 1,
              "stderr_tail": "openai.RateLimitError: Error code: 429 - {'error': 'rate_limit_exceeded'}"}
    assert apa.classify_attempt(record, tmp_path) == "transport"

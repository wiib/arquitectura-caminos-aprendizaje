"""
Pruebas del conjunto dorado de Fase 4 y del calendario contrabalanceado.

No realizan llamadas reales: validan datos, orden de pares y etiquetas de caché.
"""

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import run_ab_evaluation as ab  # noqa: E402


def _golden() -> dict:
    return json.loads(
        (ab.REPO_ROOT / "data" / "results" / "golden_set_2026-10-21.json").read_text(encoding="utf-8")
    )


def test_golden_set_is_valid_against_the_indexed_seeds():
    errors = ab.validate_golden_set(_golden(), ab._seed_fragments())
    assert errors == []


def test_golden_set_rejects_an_unindexed_standard_code():
    golden = copy.deepcopy(_golden())
    golden["objectives"][0]["curriculum_standard_code"] = "M.9.9.99"
    errors = ab.validate_golden_set(golden, ab._seed_fragments())
    assert any("M.9.9.99" in error for error in errors)


def test_golden_set_rejects_an_unbalanced_subject_sample():
    golden = copy.deepcopy(_golden())
    golden["objectives"][0]["subject"] = "NATURAL_SCIENCES"
    errors = ab.validate_golden_set(golden, ab._seed_fragments())
    assert any("6 objetivos de Matemática" in error for error in errors)


def test_schedule_is_counterbalanced_and_deterministic(tmp_path):
    golden = _golden()
    first = ab.build_schedule(golden, tmp_path, seed=20261020)
    second = ab.build_schedule(golden, tmp_path, seed=20261020)
    other = ab.build_schedule(golden, tmp_path, seed=7)

    assert first == second
    assert first != other
    assert len(first) == 36
    assert sum(pair["arm_order"] == "skeleton_first" for pair in first) == 18
    assert sum(pair["arm_order"] == "baseline_first" for pair in first) == 18
    assert sum(pair["cache_state"] == "cold_expected" for pair in first) == 12
    assert sum(pair["cache_state"] == "warm_expected" for pair in first) == 24

    by_objective = {}
    for pair in first:
        by_objective.setdefault(pair["objective_id"], []).append(pair)
    assert len(by_objective) == 12
    for pairs in by_objective.values():
        assert sorted(pair["run_index"] for pair in pairs) == [1, 2, 3]
        orders = [pair["arm_order"] for pair in pairs]
        assert orders.count("skeleton_first") in (1, 2)
        assert orders.count("baseline_first") in (1, 2)
        assert next(pair for pair in pairs if pair["run_index"] == 1)["cache_state"] == "cold_expected"


def test_single_repetition_schedule_is_the_balanced_24_path_sample(tmp_path):
    first = ab.build_schedule(_golden(), tmp_path, seed=20261020, repetitions=1)

    assert first == ab.build_schedule(_golden(), tmp_path, seed=20261020, repetitions=1)
    assert len(first) == 12
    assert len({pair["objective_id"] for pair in first}) == 12
    assert sum(pair["arm_order"] == "skeleton_first" for pair in first) == 6
    assert sum(pair["arm_order"] == "baseline_first" for pair in first) == 6
    assert all(pair["run_index"] == 1 for pair in first)
    assert all(pair["cache_state"] == "cold_expected" for pair in first)
    assert all(pair["output_dir"].endswith("run_1") for pair in first)


@pytest.mark.parametrize("repetitions", [0, 4])
def test_schedule_rejects_repetitions_outside_the_design(tmp_path, repetitions):
    with pytest.raises(ValueError, match="repetitions"):
        ab.build_schedule(_golden(), tmp_path, seed=1, repetitions=repetitions)


class _Completed:
    returncode = 0
    stdout = ""
    stderr = ""


def _capture_command(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return _Completed()

    monkeypatch.setattr(ab.subprocess, "run", fake_run)
    return calls


def _pair(tmp_path):
    return ab.build_schedule(_golden(), tmp_path, seed=20261020)[0]


def test_run_pair_passes_the_model_to_the_harness(tmp_path, monkeypatch):
    calls = _capture_command(monkeypatch)

    ab.run_pair(_pair(tmp_path), "openai:gpt-6-luna")

    command = calls[0]
    assert command[command.index("--model") + 1] == "openai:gpt-6-luna"


def test_run_pair_without_model_keeps_the_original_command(tmp_path, monkeypatch):
    calls = _capture_command(monkeypatch)

    ab.run_pair(_pair(tmp_path))

    assert "--model" not in calls[0]


def test_unknown_model_stops_before_any_call(tmp_path, monkeypatch):
    calls = _capture_command(monkeypatch)
    monkeypatch.setattr(
        sys, "argv", ["run_ab_evaluation.py", "--dry-run", "--model", "nadie:modelo", "--output-dir", str(tmp_path)]
    )

    assert ab.main() == 2
    assert calls == []
    assert not (tmp_path / "manifest_dry_run.json").exists()


def test_dry_run_manifest_records_the_prompt_configuration(tmp_path, monkeypatch):
    monkeypatch.setattr(ab.settings, "node_prompt_version", "node-v1")
    monkeypatch.setattr(ab.settings, "rich_content_enabled", False)
    monkeypatch.setattr(ab.settings, "llm_max_tokens", 40960)
    monkeypatch.setattr(sys, "argv", ["run_ab_evaluation.py", "--dry-run", "--output-dir", str(tmp_path)])

    assert ab.main() == 0

    config = json.loads((tmp_path / "manifest_dry_run.json").read_text(encoding="utf-8"))["config"]
    assert config["node_prompt_version"] == "node-v1"
    assert config["rich_content_enabled"] is False
    assert config["max_tokens"] == 40960


def test_start_pair_resumes_the_same_schedule(tmp_path, monkeypatch):
    full_dir = tmp_path / "completo"
    resumed_dir = tmp_path / "retomado"
    monkeypatch.setattr(sys, "argv", ["run_ab_evaluation.py", "--dry-run", "--output-dir", str(full_dir)])
    assert ab.main() == 0
    monkeypatch.setattr(
        sys,
        "argv",
        ["run_ab_evaluation.py", "--dry-run", "--start-pair", "15", "--output-dir", str(resumed_dir)],
    )
    assert ab.main() == 0

    full = json.loads((full_dir / "manifest_dry_run.json").read_text(encoding="utf-8"))
    resumed = json.loads((resumed_dir / "manifest_dry_run.json").read_text(encoding="utf-8"))
    key = lambda pair: (pair["objective_id"], pair["run_index"], pair["arm_order"], pair["cache_state"])
    assert resumed["start_pair"] == 15
    assert [key(pair) for pair in resumed["schedule"]] == [key(pair) for pair in full["schedule"][14:]]
    assert resumed["schedule"][0]["schedule_position"] == 15
    assert all(pair["output_dir"].startswith(str(resumed_dir)) for pair in resumed["schedule"])


@pytest.mark.parametrize("start_pair", ["0", "37"])
def test_start_pair_outside_the_schedule_stops(tmp_path, monkeypatch, start_pair):
    monkeypatch.setattr(
        sys,
        "argv",
        ["run_ab_evaluation.py", "--dry-run", "--start-pair", start_pair, "--output-dir", str(tmp_path)],
    )
    assert ab.main() == 2


# ---------------------------------------------------------------------------- reintentos por par (2026-10-22)

from types import SimpleNamespace  # noqa: E402

TRANSPORT_ERROR = "JSONDecodeError: Expecting ',' delimiter"
VALIDITY_ERROR = "ArtifactRegenerationExhaustedError: Se excedió el número máximo de reintentos (3)"


def _current_config():
    return {
        "model": "fake:modelo",
        "send_sampling_params": ab.settings.send_sampling_params,
        "max_tokens": ab.settings.llm_max_tokens,
        "node_prompt_version": ab.settings.node_prompt_version,
        "skeleton_prompt_version": ab.settings.skeleton_prompt_version,
        "generation_prompt_version": ab.settings.generation_prompt_version,
        "rich_content_enabled": ab.settings.rich_content_enabled,
    }


def _attempt(run_dir, objective, folder, *, error=None):
    output_dir = run_dir / objective / folder
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = {"baseline": {"ok": error is None, **({"error": error} if error else {})}}
    (output_dir / "results.json").write_text(json.dumps(payload), encoding="utf-8")
    return {
        "objective_id": objective,
        "run_index": int(folder.split("_")[1]),
        "arm_order": "skeleton_first",
        "cache_state": "cold_expected",
        "subject": "MATHEMATICS",
        "grade_level": "EGB_SUPERIOR_8VO",
        "bloom_target": "APPLY",
        "learning_objective": "Objetivo de prueba sin llamadas reales.",
        "output_dir": str(output_dir),
        "exit_code": 1 if error else 0,
        "results_exists": True,
        "stderr_tail": error or "",
    }


def _retry_manifest(run_dir, runs, retries=None, config=None):
    schedule = [
        {key: value for key, value in run.items() if key not in ("exit_code", "results_exists", "stderr_tail")}
        for run in runs
    ]
    manifest = {"mode": "execute", "schedule": schedule, "runs": runs, "config": config or _current_config()}
    if retries is not None:
        manifest["retries"] = retries
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return manifest


def _fake_harness(monkeypatch, *, fail=False):
    """Sustituye al arnés: escribe un results.json en el directorio pedido, sin llamadas reales."""
    calls = []

    def fake_run(command, **kwargs):
        output_dir = Path(command[command.index("--output-dir") + 1])
        output_dir.mkdir(parents=True, exist_ok=True)
        error = TRANSPORT_ERROR if fail else None
        payload = {"baseline": {"ok": not fail, **({"error": error} if error else {})}}
        (output_dir / "results.json").write_text(json.dumps(payload), encoding="utf-8")
        calls.append(command)
        completed = _Completed()
        completed.returncode = 1 if fail else 0
        return completed

    monkeypatch.setattr(ab.subprocess, "run", fake_run)
    descriptor = SimpleNamespace(model_id="fake:modelo", api_key="k")
    monkeypatch.setattr(ab, "_cloud_descriptor", lambda model=None: descriptor)
    return calls


def _setup_failed_run(tmp_path):
    runs = [
        _attempt(tmp_path, "ok-obj", "run_1"),
        _attempt(tmp_path, "transport-obj", "run_1", error=TRANSPORT_ERROR),
        _attempt(tmp_path, "validity-obj", "run_1", error=VALIDITY_ERROR),
    ]
    return _retry_manifest(tmp_path, runs)


def test_retry_reruns_only_transport_failures_without_touching_originals(tmp_path, monkeypatch):
    original = _setup_failed_run(tmp_path)
    original_results = (tmp_path / "transport-obj" / "run_1" / "results.json").read_text(encoding="utf-8")
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 0

    assert len(calls) == 1
    command = calls[0]
    assert command[command.index("--objective-id") + 1] == "transport-obj"
    assert command[command.index("--output-dir") + 1] == str(tmp_path / "transport-obj" / "run_1_retry_1")
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["runs"] == original["runs"]
    assert [(item["objective_id"], item["attempt"], item["exit_code"]) for item in manifest["retries"]] == [
        ("transport-obj", 1, 0)
    ]
    assert manifest["retries"][0]["retry_of"] == str(tmp_path / "transport-obj" / "run_1")
    assert (tmp_path / "transport-obj" / "run_1" / "results.json").read_text(encoding="utf-8") == original_results


def test_second_round_uses_a_new_directory_and_stops_after_two_retries(tmp_path, monkeypatch):
    _setup_failed_run(tmp_path)
    calls = _fake_harness(monkeypatch, fail=True)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 1
    assert ab.retry_failed(tmp_path, model=None, execute=True) == 1
    assert ab.retry_failed(tmp_path, model=None, execute=True) == 0

    folders = [Path(command[command.index("--output-dir") + 1]).name for command in calls]
    assert folders == ["run_1_retry_1", "run_1_retry_2"]
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert [item["attempt"] for item in manifest["retries"]] == [1, 2]
    plan = ab.retry_plan(manifest, tmp_path)
    assert [item["objective_id"] for item in plan["exhausted"]] == ["transport-obj"]
    assert [(item["objective_id"], item["kind"]) for item in plan["not_retried"]] == [("validity-obj", "validity")]


def test_retry_without_execute_only_reports_the_plan(tmp_path, monkeypatch, capsys):
    _setup_failed_run(tmp_path)
    before = (tmp_path / "manifest.json").read_text(encoding="utf-8")
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=False) == 0

    assert calls == []
    assert (tmp_path / "manifest.json").read_text(encoding="utf-8") == before
    assert not (tmp_path / "transport-obj" / "run_1_retry_1").exists()
    assert "reintento 1: transport-obj r1" in capsys.readouterr().out


def test_retry_refuses_to_overwrite_an_existing_retry_directory(tmp_path, monkeypatch):
    _setup_failed_run(tmp_path)
    existing = tmp_path / "transport-obj" / "run_1_retry_1"
    existing.mkdir(parents=True)
    (existing / "results.json").write_text("{}", encoding="utf-8")
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 2
    assert calls == []
    assert (existing / "results.json").read_text(encoding="utf-8") == "{}"


def test_retry_refuses_a_different_configuration(tmp_path, monkeypatch):
    runs = [_attempt(tmp_path, "transport-obj", "run_1", error=TRANSPORT_ERROR)]
    _retry_manifest(tmp_path, runs, config={**_current_config(), "node_prompt_version": "otro-prompt"})
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 2
    assert calls == []


def test_retry_refuses_a_different_skeleton_prompt_version(tmp_path, monkeypatch):
    """Adenda B (§12.3): un reintento con otra versión del esqueleto mezclaría prompts dentro de la corrida."""
    runs = [_attempt(tmp_path, "transport-obj", "run_1", error=TRANSPORT_ERROR)]
    _retry_manifest(tmp_path, runs, config={**_current_config(), "skeleton_prompt_version": "skeleton-v1-otro"})
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 2
    assert calls == []


def test_retry_refuses_a_different_generation_prompt_version(tmp_path, monkeypatch):
    """Adenda C (§13): un reintento con otra versión del prompt one-shot mezclaría prompts dentro de la corrida."""
    runs = [_attempt(tmp_path, "transport-obj", "run_1", error=TRANSPORT_ERROR)]
    _retry_manifest(tmp_path, runs, config={**_current_config(), "generation_prompt_version": "bundle-v1"})
    monkeypatch.setattr(ab.settings, "generation_prompt_version", "bundle-v2")
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 2
    assert calls == []


@pytest.mark.parametrize("current, allowed", [("bundle-v1", True), ("bundle-v2", False)])
def test_manifest_without_generation_prompt_version_means_bundle_v1(tmp_path, monkeypatch, current, allowed):
    """Las corridas anteriores a la adenda C no registraban la clave y todas usaron bundle-v1."""
    monkeypatch.setattr(ab.settings, "generation_prompt_version", current)
    runs = [_attempt(tmp_path, "transport-obj", "run_1", error=TRANSPORT_ERROR)]
    old_config = {key: value for key, value in _current_config().items() if key != "generation_prompt_version"}
    _retry_manifest(tmp_path, runs, config=old_config)
    calls = _fake_harness(monkeypatch)

    assert (ab.retry_failed(tmp_path, model=None, execute=True) == 0) is allowed
    assert bool(calls) is allowed


@pytest.mark.parametrize("mode", [None, "dry_run"])
def test_retry_needs_the_manifest_of_a_real_run(tmp_path, monkeypatch, mode):
    calls = _fake_harness(monkeypatch)
    if mode:
        (tmp_path / "manifest.json").write_text(json.dumps({"mode": mode}), encoding="utf-8")

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 2
    assert calls == []


def test_retry_flag_goes_through_main(tmp_path, monkeypatch):
    _setup_failed_run(tmp_path)
    calls = _fake_harness(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["run_ab_evaluation.py", "--retry-failed", str(tmp_path)])

    assert ab.main() == 0
    assert calls == []


def test_rate_limited_pair_is_retried(tmp_path, monkeypatch):
    runs = [_attempt(tmp_path, "rate-obj", "run_1", error="AllTiersFailedError: CLOUD=FAILED(RateLimitError)")]
    _retry_manifest(tmp_path, runs)
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 0
    assert [Path(command[command.index("--output-dir") + 1]).name for command in calls] == ["run_1_retry_1"]


def test_run_pair_passes_skeleton_first_arms_to_the_harness(tmp_path, monkeypatch):
    calls = _capture_command(monkeypatch)

    ab.run_pair(_pair(tmp_path), "openai:gpt-6-luna", "skeleton_first")

    command = calls[0]
    assert command[command.index("--arms") + 1] == "skeleton_first"


def test_run_pair_with_both_arms_keeps_the_original_command(tmp_path, monkeypatch):
    calls = _capture_command(monkeypatch)

    ab.run_pair(_pair(tmp_path), None, "both")

    assert "--arms" not in calls[0]


def test_dry_run_manifest_records_the_arms(tmp_path, monkeypatch):
    calls = _capture_command(monkeypatch)
    monkeypatch.setattr(
        sys, "argv", ["run_ab_evaluation.py", "--dry-run", "--arms", "skeleton_first", "--output-dir", str(tmp_path)]
    )

    assert ab.main() == 0

    manifest = json.loads((tmp_path / "manifest_dry_run.json").read_text(encoding="utf-8"))
    assert manifest["arms"] == "skeleton_first"
    assert not any("manual_skeleton_first_eval.py" in str(part) for command in calls for part in command)


def test_retry_reuses_the_arms_of_the_original_run(tmp_path, monkeypatch):
    manifest = _setup_failed_run(tmp_path)
    manifest["arms"] = "skeleton_first"
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    calls = _fake_harness(monkeypatch)

    assert ab.retry_failed(tmp_path, model=None, execute=True) == 0

    command = calls[0]
    assert command[command.index("--arms") + 1] == "skeleton_first"

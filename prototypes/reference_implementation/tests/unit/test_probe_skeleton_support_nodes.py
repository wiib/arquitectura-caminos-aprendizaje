"""
Pruebas del script exploratorio de nodos de apoyo (FINDINGS-nodos-de-apoyo.md).

No realizan llamadas reales: el generador es falso y la corrida escribe en `tmp_path`.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import probe_skeleton_support_nodes as probe  # noqa: E402


def _structure(nodes, edges):
    return {
        "nodes": [
            {"node_id": node_id, "node_type": node_type, "bloom_level": bloom, "concept_key": concept}
            for node_id, node_type, bloom, concept in nodes
        ],
        "edges": [{"source": source, "target": target, "type": kind} for source, target, kind in edges],
    }


def test_support_summary_counts_coverage_by_branch_or_concept_key():
    structure = _structure(
        [
            ("n1", "STANDARD", "UNDERSTAND", "a"),
            ("n2", "STANDARD", "APPLY", "b"),
            ("n3", "REMEDIATION", "UNDERSTAND", "b"),
            ("n4", "STANDARD", "APPLY", "c"),
            ("n5", "REMEDIATION", "UNDERSTAND", "c"),
            ("n6", "STANDARD", "APPLY", "d"),
            ("n7", "ACCELERATION", "APPLY", "d"),
        ],
        [("n1", "n2", "PREREQUISITE"), ("n2", "n3", "REMEDIATION_BRANCH"), ("n6", "n7", "ACCELERATION_SHORTCUT")],
    )
    summary = probe.support_summary(structure)
    assert summary["remediation"] == 2
    assert summary["acceleration"] == 1
    assert summary["high_standard"] == 3
    # n2 por su rama y n4 por la clave conceptual compartida con n5; n6 solo tiene aceleración.
    assert summary["high_standard_covered"] == 2


def test_schedule_alternates_the_version_order():
    objectives = [{"objective_id": "a"}, {"objective_id": "b"}]
    plan = probe.schedule(objectives, ["skeleton-v1", "skeleton-v2"], repeats=2)
    assert len(plan) == 8
    first_pair = [item["prompt_version"] for item in plan[:2]]
    second_pair = [item["prompt_version"] for item in plan[2:4]]
    assert first_pair == list(reversed(second_pair))


def test_dry_run_makes_no_calls_and_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "_cloud_descriptor", lambda model=None: SimpleNamespace(model_id="fake:model"))
    monkeypatch.setattr(probe, "_build_generator", lambda model=None: (_ for _ in ()).throw(AssertionError("sin red")))
    output = tmp_path / "corrida"
    assert probe.main(["--output-dir", str(output)]) == 0
    assert not output.exists()


class FakeGenerator:
    def __init__(self, skeleton):
        self.skeleton = skeleton
        self.versions = []

    def generate_skeleton(self, messages, model_preference=None, **kwargs):
        version = kwargs["prompt_version"]
        self.versions.append(version)
        assert ("NODOS DE APOYO" in messages[0]["content"]) == (version == "skeleton-v2")
        return self.skeleton.model_copy(deep=True), {
            "regeneration_attempts": 1,
            "validation_passed": True,
            "completion_tokens": 300,
            "prompt_version": version,
            "validation_warnings": [],
        }


def test_execute_writes_results_summary_and_manifest(tmp_path, monkeypatch, sample_skeleton):
    generator = FakeGenerator(sample_skeleton)
    monkeypatch.setattr(probe, "_cloud_descriptor", lambda model=None: SimpleNamespace(model_id="fake:model"))
    monkeypatch.setattr(probe, "_build_generator", lambda model=None: generator)
    output = tmp_path / "corrida"

    code = probe.main(
        ["--output-dir", str(output), "--objectives", "math-algebraic-language-8no", "science-cells-8no", "--execute"]
    )

    assert code == 0
    rows = [json.loads(line) for line in (output / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 4 and all(row["ok"] for row in rows)
    assert sorted(generator.versions) == ["skeleton-v1", "skeleton-v1", "skeleton-v2", "skeleton-v2"]
    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    assert summary["skeleton-v2"]["valid"] == 2
    assert summary["skeleton-v2"]["coverage"] == 1.0
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["kind"] == "exploratory" and manifest["finished_at"]
    assert set(manifest["versions"]) == {"skeleton-v1", "skeleton-v2"}


def test_execute_stops_on_the_first_authentication_error(tmp_path, monkeypatch):
    class RejectingGenerator:
        calls = 0

        def generate_skeleton(self, messages, model_preference=None, **kwargs):
            RejectingGenerator.calls += 1
            raise RuntimeError("AllTiersFailedError: CLOUD=FAILED(AuthenticationError)")

    monkeypatch.setattr(probe, "_cloud_descriptor", lambda model=None: SimpleNamespace(model_id="fake:model"))
    monkeypatch.setattr(probe, "_build_generator", lambda model=None: RejectingGenerator())
    output = tmp_path / "corrida"

    assert probe.main(["--output-dir", str(output), "--execute"]) == 3
    assert RejectingGenerator.calls == 1
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["aborted"] == "AuthenticationError"


def test_execute_refuses_an_existing_output_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "_cloud_descriptor", lambda model=None: SimpleNamespace(model_id="fake:model"))
    assert probe.main(["--output-dir", str(tmp_path), "--execute"]) == 2

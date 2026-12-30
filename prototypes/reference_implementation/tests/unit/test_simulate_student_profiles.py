"""
Pruebas del simulador de perfiles sintéticos (PLAN-simulacion-perfiles-sinteticos.md, Fase 2).

Usan la fixture ``sample_math_bundle`` escrita en ``tmp_path``; no leen ``data/`` ni llaman a ningún modelo.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import simulate_student_profiles as sim  # noqa: E402
from src.adaptation_engine.core.knowledge_tracing import KnowledgeTracingService  # noqa: E402

ALWAYS_RIGHT = sim.Profile("SIEMPRE_ACIERTA", p_l0=1.0, p_t=0.0, p_s=0.0, error_mode="random",
                           hints_on_retry=False, time_seconds=20)
ALWAYS_WRONG = sim.Profile("SIEMPRE_FALLA", p_l0=0.0, p_t=0.0, p_s=0.0, error_mode="fixed",
                           hints_on_retry=True, time_seconds=60, guess=0.0)


def _write_bundle(base: Path, bundle, objective="obj-prueba", run="run_1") -> Path:
    folder = base / objective / run
    folder.mkdir(parents=True)
    path = folder / sim.BUNDLE_FILE
    path.write_text(bundle.model_dump_json(), encoding="utf-8")
    return path


class _FixedRng:
    """Generador con valores dados, para fijar cada sorteo del estudiante."""

    def __init__(self, values):
        self.values = list(values)

    def random(self):
        return self.values.pop(0)

    def choice(self, seq):
        return seq[0]


def test_fixture_is_eligible_and_a_linear_path_is_not(sample_math_bundle):
    raw = json.loads(sample_math_bundle.model_dump_json())
    assert sim.is_eligible(raw) is True

    linear = {"nodes": raw["nodes"], "edges": [e for e in raw["edges"] if e["edge_type"] == "PREREQUISITE"]}
    assert sim.is_eligible(linear) is False


def test_entry_node_follows_the_android_rule(sample_math_bundle):
    assert sim.entry_node_id(sample_math_bundle) == "node_01_concept"


def test_guess_is_one_over_the_number_of_options(sample_math_bundle):
    node = next(n for n in sample_math_bundle.nodes if n.node_id == "node_02_practice")
    options = next(a for a in node.artifacts if a.content_payload.assessment_rubric).content_payload.assessment_rubric.options
    assert len(options) == 3
    profile = sim.Profile("X", p_l0=0.0, p_t=0.0, p_s=0.05, error_mode="random", hints_on_retry=False, time_seconds=20)

    # Sorteos: conoce (0,99 ≥ P(L0) = 0 → no), acierto (0,30 < 1/3 → acierta), aprendizaje (0,99 → no)
    option, knew = sim.BKTStudent(profile, _FixedRng([0.99, 0.30, 0.99])).answer("c", options)
    assert knew is False and option.is_correct

    # Con 0,34 ya no alcanza 1/3
    option, _ = sim.BKTStudent(profile, _FixedRng([0.99, 0.34, 0.99])).answer("c", options)
    assert not option.is_correct


def test_fixed_error_mode_repeats_the_same_misconception(sample_math_bundle):
    node = next(n for n in sample_math_bundle.nodes if n.node_id == "node_02_practice")
    options = next(a for a in node.artifacts if a.content_payload.assessment_rubric).content_payload.assessment_rubric.options
    student = sim.BKTStudent(ALWAYS_WRONG, __import__("random").Random(1))

    picks = {student.answer("c", options)[0].option_id for _ in range(20)}

    assert picks == {"opt_sign_err"}


def test_learning_transition_marks_the_concept_as_known(sample_math_bundle):
    node = next(n for n in sample_math_bundle.nodes if n.node_id == "node_02_practice")
    options = next(a for a in node.artifacts if a.content_payload.assessment_rubric).content_payload.assessment_rubric.options
    profile = sim.Profile("X", p_l0=0.0, p_t=1.0, p_s=0.0, error_mode="random", hints_on_retry=False,
                          time_seconds=20, guess=0.0)
    student = sim.BKTStudent(profile, __import__("random").Random(1))

    first, knew_first = student.answer("c", options)
    second, knew_second = student.answer("c", options)

    assert (knew_first, first.is_correct) == (False, False)
    assert (knew_second, second.is_correct) == (True, True)


def test_extreme_students_finish_with_the_expected_transitions(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)

    summary = sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=3,
                                 profiles=(ALWAYS_RIGHT, ALWAYS_WRONG))

    rows = {r["profile"]: r for r in summary["by_config_and_profile"]}
    assert rows["SIEMPRE_ACIERTA"]["unfinished"] == 0
    assert rows["SIEMPRE_ACIERTA"]["share_with_remediation"] == 0
    assert rows["SIEMPRE_FALLA"]["unfinished"] == 0
    assert rows["SIEMPRE_FALLA"]["share_with_remediation"] == 1
    assert rows["SIEMPRE_FALLA"]["share_with_worked_example"] == 1


def test_frozen_profiles_finish_and_write_the_three_files(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)

    summary = sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=5)

    assert {r["profile"] for r in summary["by_config_and_profile"]} == {"P1", "P2", "P3"}
    assert all(r["unfinished"] == 0 for r in summary["by_config_and_profile"])
    for name in ("trazas.csv", "resumen.json", "manifest.json"):
        assert (tmp_path / "salida" / name).is_file()
    manifest = json.loads((tmp_path / "salida" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["paths_eligible"][0]["path_id"] == "obj-prueba/run_1"
    assert manifest["engine_defaults"]["alpha"] == 0.35


def test_same_seed_gives_identical_traces_and_summary(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)

    sim.run_simulation(tmp_path / "caminos", tmp_path / "a", students=10, seed=7)
    sim.run_simulation(tmp_path / "caminos", tmp_path / "b", students=10, seed=7)

    for name in ("trazas.csv", "resumen.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_feedback_never_reaches_a_model(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)

    sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=10)

    sources = {
        line.split(",")[-1]
        for line in (tmp_path / "salida" / "trazas.csv").read_text(encoding="utf-8").splitlines()[1:]
    }
    assert sources <= {"STATIC_TEMPLATE_DETERMINISTIC", "STATIC_TEMPLATE_OFFLINE", ""}


def test_sensitivity_adds_nine_configurations_and_restores_alpha(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)

    summary = sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=2, sensitivity=True)

    assert len({r["config"] for r in summary["by_config_and_profile"]}) == 10
    assert KnowledgeTracingService.ALPHA_BASE == 0.35


def test_main_refuses_a_non_empty_output_directory(tmp_path, monkeypatch, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)
    (tmp_path / "salida").mkdir()
    (tmp_path / "salida" / "previo.txt").write_text("x", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["simulate_student_profiles.py", "--bundles-dir", str(tmp_path / "caminos"),
                                      "--out", str(tmp_path / "salida")])

    assert sim.main() == 2


def test_no_eligible_paths_stops(tmp_path, sample_math_bundle):
    linear = sample_math_bundle.model_copy(deep=True)
    linear.edges = [e for e in linear.edges if e.edge_type.value == "PREREQUISITE"]
    _write_bundle(tmp_path / "caminos", linear)

    with pytest.raises(ValueError):
        sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=1)


def test_sensitivity_writes_traces_only_for_the_default_configuration(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)

    sim.run_simulation(tmp_path / "caminos", tmp_path / "solo", students=2, sensitivity=True)
    sim.run_simulation(tmp_path / "caminos", tmp_path / "todas", students=2, sensitivity=True, sensitivity_traces=True)

    def configs(folder):
        lines = (tmp_path / folder / "trazas.csv").read_text(encoding="utf-8").splitlines()[1:]
        return {line.split(",")[0] for line in lines}

    assert configs("solo") == {"alpha=0.35;umbral=nodo"}
    assert len(configs("todas")) == 10


def test_summary_reports_the_share_of_personalized_feedback(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)

    summary = sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=3,
                                 profiles=(ALWAYS_RIGHT, ALWAYS_WRONG))

    rows = {r["profile"]: r["share_personalized_feedback"] for r in summary["by_config_and_profile"]}
    # Un acierto rápido sin pistas no requiere personalización; un error con dominio bajo sí (ADR-007)
    assert rows["SIEMPRE_ACIERTA"] == 0.0
    assert rows["SIEMPRE_FALLA"] > 0.5


def test_alpha_changes_the_personalized_feedback_share_in_sensitivity(tmp_path, sample_math_bundle):
    _write_bundle(tmp_path / "caminos", sample_math_bundle)
    profile = sim.Profile("MIXTO", p_l0=0.3, p_t=0.3, p_s=0.1, error_mode="random", hints_on_retry=True,
                          time_seconds=45)

    summary = sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=50, sensitivity=True,
                                 profiles=(profile,))

    shares = {r["config"]: r["share_personalized_feedback"] for r in summary["by_config_and_profile"]}
    assert all(0.0 <= share <= 1.0 for share in shares.values())
    assert len(set(shares.values())) > 1


def test_figure_export_reports_each_profile_and_node(tmp_path, sample_math_bundle):
    import export_simulation_figure as fig

    _write_bundle(tmp_path / "caminos", sample_math_bundle)
    sim.run_simulation(tmp_path / "caminos", tmp_path / "salida", students=4)
    raw = json.loads(sample_math_bundle.model_dump_json())

    rows = fig.figure_data(tmp_path / "salida" / "trazas.csv", raw, "obj-prueba/run_1")

    assert len(rows) == 3 * len(raw["nodes"])
    entry = [r for r in rows if r["node_id"] == "node_01_concept"]
    assert all(r["visited_pct"] == 100.0 for r in entry)
    remediation = [r for r in rows if r["node_id"] == "node_02_remediation"]
    assert all(r["origin_node_id"] == "node_02_practice" for r in remediation)
    svg = fig.draw_svg(rows, raw)
    assert svg.startswith("<svg") and "P3 · Dificultad persistente" in svg

    with pytest.raises(ValueError):
        fig.figure_data(tmp_path / "salida" / "trazas.csv", raw, "otro/run_9")

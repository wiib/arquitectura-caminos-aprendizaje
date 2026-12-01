"""
Pruebas de la sensibilidad con modelo mixto de `P1` (`V-01` de thesis/PLAN-validity.md).

Verifican la conversión a una fila por camino, la exclusión de objetivos y que ambos modelos devuelvan el efecto
del brazo con su intervalo. Se omiten si no está instalado el extra ``analysis``.
"""

import pytest

from scripts.analyze_mixed_model import analyze, long_rows, selected_paths


def _run(objective, index, skeleton_first, one_shot):
    return {
        "objective_id": objective,
        "run_index": index,
        "skeleton_first": {"path_first_pass": skeleton_first},
        "one_shot": {"path_first_pass": one_shot},
    }


def _runs():
    # 6 objetivos × 3 repeticiones: esqueleto-primero acierta 2/3 por objetivo y one-shot 1/3, con variación.
    runs = []
    for objective in range(6):
        for index in range(1, 4):
            runs.append(
                _run(f"obj-{objective}", index, index != (objective % 3) + 1, index == (objective % 3) + 1)
            )
    return runs


def test_long_rows_emit_one_row_per_path_with_binary_outcome():
    rows = long_rows([_run("obj-a", 1, True, False)])

    assert rows == [
        {"objective_id": "obj-a", "run_index": 1, "arm": 0, "first_pass": 0},
        {"objective_id": "obj-a", "run_index": 1, "arm": 1, "first_pass": 1},
    ]


def test_long_rows_treat_missing_arm_as_not_first_pass():
    rows = long_rows([{"objective_id": "obj-a", "run_index": 1, "skeleton_first": None, "one_shot": {}}])

    assert [row["first_pass"] for row in rows] == [0, 0]


def test_selected_paths_exclude_objectives():
    selection = {
        "selected": [
            {"objective_id": "a", "results_path": "/x/a/run_1/results.json"},
            {"objective_id": "b", "results_path": "/x/b/run_1/results.json"},
        ]
    }

    paths = selected_paths(selection, ["b"])

    assert [str(path) for path in paths] == ["/x/a/run_1/results.json"]


def test_selected_paths_resolve_relative_paths_from_base(tmp_path):
    selection = {"selected": [{"objective_id": "a", "results_path": "../data/a/results.json"}]}

    paths = selected_paths(selection, [], base=tmp_path / "harness")

    assert paths == [(tmp_path / "data" / "a" / "results.json").resolve()]


def test_analyze_reports_arm_effect_for_both_models():
    pytest.importorskip("statsmodels")

    summary = analyze(_runs())

    assert summary["n_pairs"] == 18
    assert summary["n_objectives"] == 6
    assert summary["first_pass_counts"] == {"one_shot": 6, "skeleton_first": 12}
    primary = summary["primary"]
    # Sin variación entre objetivos, el efecto lineal es la diferencia de proporciones: 12/18 − 6/18.
    assert primary["estimate"] == pytest.approx(1 / 3, abs=1e-6)
    assert primary["ci95_low"] < primary["estimate"] < primary["ci95_high"]
    secondary = summary["secondary"]
    assert secondary["log_odds_mean"] > 0
    assert secondary["ci95_low"] < secondary["log_odds_mean"] < secondary["ci95_high"]
    assert secondary["odds_ratio"] > 1

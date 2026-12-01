#!/usr/bin/env python3
"""
Sensibilidad con modelo mixto de la validez de primera pasada (`P1`) del A/B de Fase 4.

Implementa el análisis secundario de ``thesis/EVALUATION_PROTOCOL.md`` §4.4 con la especificación fijada antes de
ajustarlo en ``thesis/PLAN-validity.md`` (`V-01`):

- principal: modelo lineal mixto ``first_pass ~ arm`` con intercepto aleatorio por objetivo (REML);
- secundario: modelo logístico mixto bayesiano con la misma fórmula (Bayes variacional, priors por defecto).

`P1` se recalcula por camino con ``load_runs`` de ``analyze_paired_evaluation.py`` (definición corregida, `D-16`).
Requiere el extra ``analysis`` (``statsmodels``).

Uso (desde la raíz del repositorio):

    .venv/bin/python prototypes/reference_implementation/scripts/analyze_mixed_model.py \
        --selection data/results/ab_2026-10-22_paired_selection.json \
        --output data/results/ab_2026-10-22_mixed_model_2026-10-28/primary.json
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_paired_evaluation import FIRST_PASS_DEFINITION, load_runs  # noqa: E402

ARMS = ("one_shot", "skeleton_first")
Z_95 = 1.959963984540054


def long_rows(runs: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Una fila por camino: objetivo, repetición, brazo (0 = one-shot, 1 = esqueleto-primero) y `P1` (0/1)."""
    rows: List[Dict[str, Any]] = []
    for run in runs:
        for arm_index, arm in enumerate(ARMS):
            rows.append(
                {
                    "objective_id": run["objective_id"],
                    "run_index": run.get("run_index"),
                    "arm": arm_index,
                    "first_pass": int(bool((run.get(arm) or {}).get("path_first_pass"))),
                }
            )
    return rows


def _warning_texts(caught: Iterable[warnings.WarningMessage]) -> List[str]:
    return sorted({f"{w.category.__name__}: {w.message}" for w in caught})


def fit_linear_mixed(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Modelo principal: lineal mixto con intercepto aleatorio por objetivo, REML, IC de Wald al 95 %."""
    import pandas as pd
    import statsmodels.formula.api as smf

    frame = pd.DataFrame(rows)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = smf.mixedlm("first_pass ~ arm", frame, groups=frame["objective_id"])
        result = model.fit(reml=True)
    low, high = (float(v) for v in result.conf_int(alpha=0.05).loc["arm"])
    return {
        "model": "MixedLM first_pass ~ arm, intercepto aleatorio por objetivo, REML",
        "estimate": float(result.params["arm"]),
        "ci95_low": low,
        "ci95_high": high,
        "scale": "diferencia en la probabilidad de primera pasada (esqueleto-primero − one-shot)",
        "random_intercept_variance": float(result.cov_re.iloc[0, 0]),
        "residual_variance": float(result.scale),
        "converged": bool(result.converged),
        "warnings": _warning_texts(caught),
        "includes_zero": low <= 0.0 <= high,
    }


def fit_bayes_logit(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Modelo secundario: logístico mixto bayesiano (Bayes variacional, priors por defecto de statsmodels)."""
    import math

    import pandas as pd
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

    frame = pd.DataFrame(rows)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = BinomialBayesMixedGLM.from_formula(
            "first_pass ~ arm", {"objective": "0 + C(objective_id)"}, frame
        )
        result = model.fit_vb()
    index = list(model.exog_names).index("arm")
    mean = float(result.fe_mean[index])
    sd = float(result.fe_sd[index])
    low, high = mean - Z_95 * sd, mean + Z_95 * sd
    return {
        "model": "BinomialBayesMixedGLM first_pass ~ arm, intercepto aleatorio por objetivo, Bayes variacional",
        "log_odds_mean": mean,
        "log_odds_sd": sd,
        "ci95_low": low,
        "ci95_high": high,
        "odds_ratio": math.exp(mean),
        "odds_ratio_ci95": [math.exp(low), math.exp(high)],
        "random_intercept_log_sd_mean": float(result.vcp_mean[0]),
        "warnings": _warning_texts(caught),
        "includes_zero": low <= 0.0 <= high,
    }


def analyze(runs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    import statsmodels

    rows = long_rows(runs)
    objectives = sorted({row["objective_id"] for row in rows})
    return {
        "first_pass_definition": FIRST_PASS_DEFINITION,
        "n_pairs": len(runs),
        "n_objectives": len(objectives),
        "objectives": objectives,
        "first_pass_counts": {
            arm: sum(row["first_pass"] for row in rows if row["arm"] == index) for index, arm in enumerate(ARMS)
        },
        "statsmodels_version": statsmodels.__version__,
        "primary": fit_linear_mixed(rows),
        "secondary": fit_bayes_logit(rows),
    }


def selected_paths(selection: Dict[str, Any], exclude: Sequence[str], *, base: Path = ROOT) -> List[Path]:
    """Rutas de los pares seleccionados; las relativas se resuelven desde ``base``, donde corrió el arnés."""
    paths = [Path(item["results_path"]) for item in selection["selected"] if item["objective_id"] not in exclude]
    return [path if path.is_absolute() else (base / path).resolve() for path in paths]


def render_markdown(summary: Dict[str, Any]) -> str:
    primary, secondary = summary["primary"], summary["secondary"]
    counts = summary["first_pass_counts"]
    return "\n".join(
        [
            f"Pares: {summary['n_pairs']}; objetivos: {summary['n_objectives']}; "
            f"primera pasada: esqueleto-primero {counts['skeleton_first']}/{summary['n_pairs']}, "
            f"one-shot {counts['one_shot']}/{summary['n_pairs']}",
            f"Principal (lineal mixto): Δ {primary['estimate']:+.3f} "
            f"[{primary['ci95_low']:+.3f}, {primary['ci95_high']:+.3f}]; "
            f"varianza del intercepto {primary['random_intercept_variance']:.4f}; "
            f"convergió: {primary['converged']}; incluye 0: {primary['includes_zero']}",
            f"Secundario (logístico bayesiano): log-odds {secondary['log_odds_mean']:+.3f} "
            f"[{secondary['ci95_low']:+.3f}, {secondary['ci95_high']:+.3f}]; "
            f"OR {secondary['odds_ratio']:.2f}; incluye 0: {secondary['includes_zero']}",
            "Advertencias: "
            + ("; ".join(primary["warnings"] + secondary["warnings"]) or "ninguna"),
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True, help="JSON de pares seleccionados del A/B.")
    parser.add_argument(
        "--exclude-objective", action="append", default=[], help="Objetivo a excluir (repetible)."
    )
    parser.add_argument("--output", type=Path, help="Archivo JSON de salida (opcional).")
    args = parser.parse_args()

    selection = json.loads(args.selection.read_text(encoding="utf-8"))
    runs = load_runs(selected_paths(selection, args.exclude_objective))
    summary = analyze(runs)
    summary["selection"] = str(args.selection)
    summary["excluded_objectives"] = list(args.exclude_objective)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(render_markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

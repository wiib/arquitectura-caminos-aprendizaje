"""
Pruebas de la exportación de los datos de las figuras de la selección de modelos.

Verifican que el CSV copia los valores descriptivos de ``analysis.json`` sin recalcularlos (latencia mediana,
primera pasada y validez final), que el costo es ``SM-P3`` calculado desde los tokens del banco con las tarifas
de la §7.1 y sin descuento de caché (valle y punta en DeepSeek), y que se rechazan un modelo sin caminos válidos,
un modelo sin tarifa y un banco que no coincide con el análisis.
"""

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import export_model_selection_figure_data as export  # noqa: E402

MODELS = ["deepseek:deepseek-flash", "openai:gpt-6-luna", "gemini:gemini-3.8-flash"]


def _entry(first, valid, cost, wall_ms, paths=3):
    return {
        "paths": paths,
        "path_valid": valid,
        "path_first_pass": first,
        "medians": {"cost_usd": cost, "wall_ms": wall_ms},
    }


def _analysis():
    return {
        "models": list(MODELS),
        "baseline": "deepseek:deepseek-flash",
        "descriptive": {
            "deepseek:deepseek-flash": _entry(1, 3, 0.024111, 165799.0),
            "openai:gpt-6-luna": _entry(3, 3, 0.005007, 62375.0),
            "gemini:gemini-3.8-flash": _entry(2, 2, 0.081296, 1049.0),
        },
    }


# Tres caminos por modelo: (prompt_tokens, completion_tokens). La mediana es la del camino del medio.
TOKENS = {
    "deepseek:deepseek-flash": [(10_000, 20_000), (40_000, 30_000), (100_000, 50_000)],
    "openai:gpt-6-luna": [(20_000, 10_000), (30_000, 8_000), (5_000, 1_000)],
    "gemini:gemini-3.8-flash": [(10_000, 10_000), (20_000, 20_000), (30_000, 30_000)],
}


def _write_bank(root: Path) -> Path:
    bank = root / "bank"
    for model, paths in TOKENS.items():
        for run, (prompt, completion) in enumerate(paths, start=1):
            folder = bank / "objetivo" / f"run_{run}" / model.replace(":", "__")
            folder.mkdir(parents=True)
            results = {
                "config": {"model": model, "input_cost_per_million_usd": 99.0},
                "comparison": {
                    "skeleton_first": {
                        "prompt_tokens": prompt,
                        "completion_tokens": completion,
                        "cost_usd": 123.0,
                    }
                },
            }
            (folder / "results.json").write_text(json.dumps(results), encoding="utf-8")
    return bank


def test_rows_use_sm_p3_without_cache_and_copy_descriptive_values():
    rows = export.build_rows(_analysis(), TOKENS)

    assert [row["modelo"] for row in rows] == ["DeepSeek V4.1 Flash", "GPT6 Luna", "Gemini 3.8 Flash"]
    deepseek, luna, gemini = rows
    # DeepSeek: camino mediano (40 000, 30 000); valle 0,15/0,60 y punta 0,30/1,20.
    assert deepseek["costo_camino_usd"] == pytest.approx(0.024)
    assert deepseek["costo_camino_punta_usd"] == pytest.approx(0.048)
    assert deepseek["costo_cache_usd"] == 0.024111
    # Luna: costos 0,007, 0,007 y 0,001 → mediana 0,007; sin franja horaria.
    assert luna["costo_camino_usd"] == pytest.approx(0.007)
    assert luna["costo_camino_punta_usd"] == ""
    # Gemini: camino mediano (20 000, 20 000) a 0,75/3,75.
    assert gemini["costo_camino_usd"] == pytest.approx(0.09)
    assert deepseek["latencia_camino_s"] == 165.8
    assert deepseek["primera_pasada"] == pytest.approx(1 / 3, abs=1e-6)
    assert deepseek["primera_pasada_txt"] == "1/3"
    assert deepseek["validez_final_txt"] == "3/3"
    assert deepseek["linea_base"] == 1
    assert luna["linea_base"] == 0 and luna["primera_pasada"] == 1.0
    assert gemini["validez_final_txt"] == "2/3" and gemini["latencia_camino_s"] == 1.0


def test_model_without_valid_paths_is_rejected():
    analysis = _analysis()
    analysis["descriptive"]["gemini:gemini-3.8-flash"]["medians"]["cost_usd"] = None

    with pytest.raises(ValueError, match="gemini:gemini-3.8-flash"):
        export.build_rows(analysis, TOKENS)


def test_model_without_protocol_tariff_is_rejected():
    analysis = _analysis()
    analysis["models"].append("otro:modelo")
    analysis["descriptive"]["otro:modelo"] = _entry(0, 3, 0.1, 1000.0)

    with pytest.raises(ValueError, match="tarifa"):
        export.build_rows(analysis, {**TOKENS, "otro:modelo": TOKENS["openai:gpt-6-luna"]})


def test_bank_and_analysis_must_have_the_same_paths():
    tokens = {**TOKENS, "openai:gpt-6-luna": TOKENS["openai:gpt-6-luna"][:2]}

    with pytest.raises(ValueError, match="2 caminos"):
        export.build_rows(_analysis(), tokens)


def test_load_path_tokens_reads_skeleton_first_tokens_by_model(tmp_path):
    tokens = export.load_path_tokens(_write_bank(tmp_path))

    assert {model: sorted(paths) for model, paths in tokens.items()} == {
        model: sorted(paths) for model, paths in TOKENS.items()
    }


def test_main_writes_utf8_csv_with_fixed_columns(tmp_path):
    source = tmp_path / "analysis.json"
    source.write_text(json.dumps(_analysis()), encoding="utf-8")
    bank = _write_bank(tmp_path)
    output = tmp_path / "figuras" / "datos_modelos.csv"

    assert export.main(["--analysis", str(source), "--bank", str(bank), "--output", str(output)]) == 0

    with output.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == list(export.COLUMNS)
        rows = list(reader)
    assert len(rows) == 3
    assert rows[1]["primera_pasada_txt"] == "3/3"
    # El costo no viene de cost_usd ni de las tarifas de config del arnés.
    assert float(rows[0]["costo_camino_usd"]) == pytest.approx(0.024)
    assert rows[1]["costo_camino_punta_usd"] == ""

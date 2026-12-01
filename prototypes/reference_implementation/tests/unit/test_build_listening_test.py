"""
Pruebas del instrumento de la prueba de escucha (AUDIO_SYNTHESIS_PROTOCOL.md §6.4 y Anexo B; AR7).

Verifican la selección de los 24 ítems, los conteos, el determinismo, los órdenes distintos entre evaluadores,
el tope por sesión, que los formularios no revelan la configuración ni el ítem, la normalización RMS con WAV
sintéticos, el fallo ante un SHA-256 distinto y el reparto con la duración real. Sin audio real ni modelos.
"""

import array
import csv
import hashlib
import json
import math
import wave

import pytest

from scripts.build_listening_test import (
    CODE_ALPHABET,
    LABELS,
    MAX_SESSION_SECONDS,
    RATERS,
    TARGET_RMS_DBFS,
    ListeningTestError,
    build_plan,
    main,
    normalize,
    parse_configurations,
    parse_runs,
    read_wav,
    rms_dbfs,
    select_items,
    split_sessions,
)

CONFIGURATIONS = ["N", "D0-realme7", "D1", "D2"]


def _corpus():
    items = []
    for category, words in (("L1", 300), ("L2", 320), ("C", 17)):
        for index in range(1, 13):
            items.append(
                {
                    "item_id": f"{category}-{index:02d}",
                    "category": category,
                    "objective_id": f"obj-{index:02d}",
                    "verbalized_words": words,
                }
            )
    items += [{"item_id": f"N{index:02d}", "category": "N", "verbalized_words": 8} for index in range(1, 25)]
    return {"rules_version": "3", "items": items}


def test_selection_alternates_long_items_by_objective_and_adds_the_short_ones():
    selected = [item["item_id"] for item in select_items(_corpus())]
    assert selected[:4] == ["L1-01", "L2-02", "L1-03", "L2-04"]
    assert selected[11] == "L2-12"
    assert selected[12:] == [f"C-{index:02d}" for index in range(1, 13)]
    assert len(selected) == 24


def test_selection_rejects_long_items_from_different_objectives():
    corpus = _corpus()
    corpus["items"][12]["objective_id"] = "other"  # L2-01
    with pytest.raises(ListeningTestError, match="no son del mismo objetivo"):
        select_items(corpus)


def test_plan_counts_codes_and_sessions():
    rows = build_plan(_corpus(), CONFIGURATIONS)
    assert len(rows) == len(RATERS) * len(CONFIGURATIONS) * 24
    codes = [row["codigo"] for row in rows]
    assert len(set(codes)) == len(codes)
    assert all(len(code) == 4 and set(code) <= set(CODE_ALPHABET) for code in codes)
    for rater in RATERS:
        own = [row for row in rows if row["evaluador"] == rater]
        assert [row["orden"] for row in own] == list(range(1, 97))
        assert {(row["configuracion"], row["item_id"]) for row in own} == {
            (configuration, item["item_id"]) for configuration in CONFIGURATIONS for item in select_items(_corpus())
        }
        totals = {}
        for row in own:
            totals[row["sesion"]] = totals.get(row["sesion"], 0) + row["duracion_s"]
        assert max(totals.values()) <= MAX_SESSION_SECONDS


def test_plan_is_deterministic_and_orders_differ_between_raters():
    first, second = build_plan(_corpus(), CONFIGURATIONS), build_plan(_corpus(), CONFIGURATIONS)
    assert first == second
    order = {rater: [(row["configuracion"], row["item_id"]) for row in first if row["evaluador"] == rater] for rater in RATERS}
    assert order["evaluador_1"] != order["evaluador_2"]
    assert build_plan(_corpus(), CONFIGURATIONS, seed=1) != first


def test_sessions_mix_configurations():
    rows = [row for row in build_plan(_corpus(), CONFIGURATIONS) if row["evaluador"] == "evaluador_1" and row["sesion"] == 1]
    assert len({row["configuracion"] for row in rows}) > 1


def test_split_sessions_respects_the_cap_and_rejects_a_longer_fragment():
    assert split_sessions([600, 600, 600, 100], 1500) == [1, 1, 2, 2]
    with pytest.raises(ListeningTestError, match="supera el tope"):
        split_sessions([1600], 1500)


def test_configuration_parsing():
    assert parse_configurations(" N, D0-realme7 ,D1") == ["N", "D0-realme7", "D1"]
    with pytest.raises(ListeningTestError, match="repetidas"):
        parse_configurations("N,N")
    with pytest.raises(ListeningTestError, match="inválidos"):
        parse_configurations("N,D0 realme")
    assert parse_runs(["N=a/b"])["N"].as_posix() == "a/b"
    with pytest.raises(ListeningTestError, match="CONFIGURACIÓN=DIRECTORIO"):
        parse_runs(["N"])


def _plan_cli(tmp_path, configurations="N,D0"):
    corpus_path = tmp_path / "corpus_congelado.json"
    corpus_path.write_text(json.dumps(_corpus()), encoding="utf-8")
    assert main(["plan", "--corpus", str(corpus_path), "--configurations", configurations, "--output-dir", str(tmp_path / "plan")]) == 0
    return tmp_path / "plan"


def test_plan_cli_writes_blind_forms_key_instructions_and_manifest(tmp_path):
    plan = _plan_cli(tmp_path)
    forms = sorted((plan / "sesiones").glob("*.csv"))
    assert forms and all(path.name.startswith(RATERS) for path in forms)
    for path in forms:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            assert next(reader) == ["codigo", "calidad", "comprension", "nota"]
            for code, quality, comprehension, note in reader:
                assert quality == comprehension == note == ""
        text = path.read_text(encoding="utf-8-sig")
        assert "D0" not in text and "L1-" not in text and "C-0" not in text
    with (plan / "privado" / "clave.csv").open(encoding="utf-8-sig", newline="") as handle:
        assert len(list(csv.DictReader(handle))) == 2 * 2 * 24
    instructions = (plan / "INSTRUCCIONES.md").read_text(encoding="utf-8")
    assert all(f"| {score} | {label} |" in instructions for score, label in LABELS.items())
    assert "Voz natural, sin defectos audibles".lower() in instructions.lower()
    manifest = json.loads((plan / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["configurations"] == ["N", "D0"]
    assert manifest["corpus"]["rules_version"] == "3"
    assert manifest["record"]["fragments_per_configuration_and_rater"] == {"N": 24, "D0": 24}
    assert "privado/clave.csv" in manifest["outputs"]
    assert main(["plan", "--corpus", str(tmp_path / "corpus_congelado.json"), "--configurations", "N", "--output-dir", str(plan)]) == 1


def _tone(path, seconds=0.5, amplitude=3000, rate=8000):
    samples = array.array("h", (round(amplitude * math.sin(2 * math.pi * 440 * n / rate)) for n in range(int(seconds * rate))))
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(samples.tobytes())


def _run_dir(tmp_path, name, amplitude, items, tamper=None):
    run = tmp_path / "runs" / name
    (run / "audio").mkdir(parents=True)
    rows = []
    for item_id in items:
        path = run / "audio" / f"{item_id}_r1.wav"
        _tone(path, amplitude=amplitude)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        rows.append([f"audio/{item_id}_r1.wav", "0" * 64 if item_id == tamper else digest, path.stat().st_size])
    with (run / "MANIFEST.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["file", "sha256", "bytes"])
        writer.writerows(rows)
    return run


def test_normalize_reaches_the_target_level_and_never_clips():
    quiet = array.array("h", [1000, -1000] * 400)
    scaled, level = normalize(quiet)
    assert level["rms_dbfs_after"] == pytest.approx(TARGET_RMS_DBFS, abs=0.1)
    assert not level["limited_by_peak"]
    spiky = array.array("h", [0] * 999 + [20000])
    scaled, level = normalize(spiky)
    assert level["limited_by_peak"] and max(scaled) <= 32767
    with pytest.raises(ListeningTestError, match="silencio"):
        normalize(array.array("h", [0] * 10))


def test_stage_verifies_normalizes_and_hides_the_configuration(tmp_path):
    plan = _plan_cli(tmp_path)
    items = [item["item_id"] for item in select_items(_corpus())]
    runs = [f"N={_run_dir(tmp_path, 'N', 2000, items)}", f"D0={_run_dir(tmp_path, 'D0', 12000, items)}"]
    practice = []
    for number in range(1, 4):
        _tone(tmp_path / f"p{number}.wav")
        practice.append(str(tmp_path / f"p{number}.wav"))
    out = tmp_path / "staged"
    args = ["stage", "--plan-dir", str(plan), "--practice", *practice, "--output-dir", str(out)]
    for run in runs:
        args[1:1] = ["--run", run]
    assert main(args) == 0

    with (out / "privado" / "clave.csv").open(encoding="utf-8-sig", newline="") as handle:
        key = list(csv.DictReader(handle))
    assert len(key) == 96
    assert all(float(row["duracion_s"]) == 0.5 for row in key)
    assert {row["sesion"] for row in key} == {"1"}  # con la duración real cabe todo en una sesión
    wavs = sorted((out / "sesiones" / "evaluador_1_s1").glob("*.wav"))
    assert len(wavs) == 48 + 3
    levels = {round(rms_dbfs(read_wav(path)[1]), 1) for path in wavs}
    assert levels == {TARGET_RMS_DBFS}
    assert {path.stem for path in wavs} == {row["codigo"] for row in key if row["evaluador"] == "evaluador_1"} | {
        "practica_1", "practica_2", "practica_3"
    }
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["stage"] == "stage" and manifest["normalization"]["target_rms_dbfs"] == TARGET_RMS_DBFS
    assert len(manifest["normalization"]["fragments"]) == 96


def test_stage_fails_on_a_hash_mismatch_or_missing_configuration(tmp_path):
    plan = _plan_cli(tmp_path)
    items = [item["item_id"] for item in select_items(_corpus())]
    good = _run_dir(tmp_path, "N", 2000, items)
    bad = _run_dir(tmp_path, "D0", 2000, items, tamper="C-03")
    for number in range(1, 4):
        _tone(tmp_path / f"p{number}.wav")
    practice = [str(tmp_path / f"p{number}.wav") for number in range(1, 4)]
    base = ["stage", "--plan-dir", str(plan), "--practice", *practice]
    assert main(base + ["--run", f"N={good}", "--run", f"D0={bad}", "--output-dir", str(tmp_path / "o1")]) == 1
    assert not (tmp_path / "o1").exists()
    assert main(base + ["--run", f"N={good}", "--output-dir", str(tmp_path / "o2")]) == 1
    assert main(["stage", "--plan-dir", str(plan), "--practice", practice[0], "--run", f"N={good}", "--run", f"D0={good}",
                 "--output-dir", str(tmp_path / "o3")]) == 1


def test_read_wav_rejects_other_sample_widths(tmp_path):
    path = tmp_path / "eight.wav"
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(1)
        handle.setframerate(8000)
        handle.writeframes(bytes([128] * 100))
    with pytest.raises(ListeningTestError, match="16 bits"):
        read_wav(path)

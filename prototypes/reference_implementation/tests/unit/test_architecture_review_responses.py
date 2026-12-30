"""
Pruebas del registro y el análisis de las respuestas de la revisión externa de la arquitectura (B-07, protocolo v0.8).

Usan CSV sintéticos con los títulos de columna que genera el formulario versionado, en `tmp_path`; ningún correo real.
No llaman a ningún modelo (invariante 10).
"""

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import architecture_review_form as arf  # noqa: E402
import architecture_review_responses as arr  # noqa: E402

FORM = arf.load_form(arf.DEFAULT_FORM)
CONSENT = FORM["consentimiento"]
PARTICIPATION = next(q["titulo"] for q in FORM["perfil"]["preguntas"] if q["titulo"].startswith("¿Participó"))


def header():
    columns = [arr.TIMESTAMP_COLUMN, "Nombre de usuario", CONSENT["pregunta"]]
    columns += [q["titulo"] for q in FORM["perfil"]["preguntas"]]
    for scenario in FORM["escenarios"]["lista"]:
        columns += [arf.scenario_title(scenario, key, FORM["escenarios"][key]["pregunta"]) for key in arf.SCENARIO_KEYS]
    columns += list(arr.checklist_columns_from_form(FORM).values())
    columns += [f"{arf.CHECKLIST_PREFIX} {FORM['lista_verificacion'][k]['pregunta']}" for k in ("evidencia_cp_nc", "evidencia_c")]
    columns += [q["titulo"] for q in FORM["cierre"]["preguntas"]]
    return columns


def row(timestamp, email, consent=True, participation="No", rating="C", judgment="Sí", text="respuesta"):
    values = {column: "" for column in header()}
    values[arr.TIMESTAMP_COLUMN] = timestamp
    values["Nombre de usuario"] = email
    values[CONSENT["pregunta"]] = CONSENT["si"] if consent else CONSENT["no"]
    values[PARTICIPATION] = participation
    for column in header():
        if column.startswith("[ES-"):
            values[column] = {"juicio": judgment, "respuesta": text, "severidad": "Menor: conviene corregirlo", "confianza": "Media"}[
                column.split(" · ")[1].split("]")[0]
            ]
        elif column.startswith(arf.CHECKLIST_PREFIX) and column.endswith("]"):
            values[column] = rating
    return values


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header())
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_invitees(path, emails):
    path.write_text("nombre,correo\n" + "".join(f"P{i},{e}\n" for i, e in enumerate(emails)), encoding="utf-8")
    return path


def run(tmp_path, rows, invitees, *extra):
    raw = write_csv(tmp_path / "descarga.csv", rows)
    inv = write_invitees(tmp_path / "invitados.csv", invitees)
    out = tmp_path / "repo_data" / "revision"
    codes = tmp_path / "privado" / "codigos.csv"
    argv = ["seudonimizar", "--csv", str(raw), "--invitados", str(inv), "--tabla-codigos", str(codes), "--output-dir", str(out), *extra]
    return arr.main(argv), out, codes


# ------------------------------------------------------------------ marcas de tiempo
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2026/11/27 9:42:47 p. m. GMT-5", "2026-11-27T21:42:47-05:00"),
        ("2026/11/29 10:35:20 a. m. GMT-5", "2026-11-29T10:35:20-05:00"),
        ("2026/11/30 12:05:00 a. m. GMT-5", "2026-11-30T00:05:00-05:00"),
        ("2026/11/30 12:05:00 p. m. GMT-5", "2026-11-30T12:05:00-05:00"),
        ("2026/11/30 23:10:00 GMT-5", "2026-11-30T23:10:00-05:00"),
    ],
)
def test_parse_timestamp_google_spanish_format(text, expected):
    assert arr.parse_timestamp(text).isoformat() == expected


def test_parse_timestamp_rejects_unknown_format():
    with pytest.raises(arr.ResponsesError):
        arr.parse_timestamp("27/11/2026 21:42")


# ------------------------------------------------------------------ paso 6
def test_pseudonymize_orders_codes_by_timestamp_and_drops_email(tmp_path):
    rows = [
        row("2026/11/29 10:35:20 a. m. GMT-5", "b@x.org"),
        row("2026/11/27 9:42:47 p. m. GMT-5", "A@x.org "),
    ]
    status, out, codes = run(tmp_path, rows, ["a@x.org", "b@x.org", "c@x.org"])
    assert status == 0
    text = (out / "respuestas.csv").read_text(encoding="utf-8")
    assert "@" not in text and "Nombre de usuario" not in text and arr.TIMESTAMP_COLUMN not in text
    written = list(csv.DictReader(text.splitlines()))
    assert [r[arr.CODE_COLUMN] for r in written] == ["EA1", "EA2"]
    assert written[0][arr.ISO_TIME_COLUMN] == "2026-11-27T21:42:47-05:00"
    record = json.loads((out / "registro.json").read_text(encoding="utf-8"))
    assert record["invitados"] == 3 and record["envios"] == 2 and record["incluidos"] == 2
    assert not (out / "aparte.csv").exists()
    assert list(csv.reader(codes.read_text(encoding="utf-8").splitlines()))[1][:2] == ["a@x.org", "EA1"]


def test_pseudonymize_excludes_after_cutoff(tmp_path):
    rows = [row("2026/11/30 11:59:59 p. m. GMT-5", "a@x.org"), row("2026/12/01 12:00:01 a. m. GMT-5", "b@x.org")]
    status, out, _ = run(tmp_path, rows, ["a@x.org", "b@x.org"])
    assert status == 0
    record = json.loads((out / "registro.json").read_text(encoding="utf-8"))
    assert record["despues_del_corte"] == 1 and record["codigos"] == ["EA1"]


def test_pseudonymize_keeps_last_submission_and_orders_by_it(tmp_path):
    rows = [
        row("2026/11/27 9:00:00 a. m. GMT-5", "a@x.org", text="primera"),
        row("2026/11/28 9:00:00 a. m. GMT-5", "b@x.org"),
        row("2026/11/29 9:00:00 a. m. GMT-5", "a@x.org", text="segunda"),
    ]
    status, out, _ = run(tmp_path, rows, ["a@x.org", "b@x.org"])
    assert status == 0
    written = list(csv.DictReader((out / "respuestas.csv").read_text(encoding="utf-8").splitlines()))
    assert written[1]["[ES-1 · respuesta] " + FORM["escenarios"]["respuesta"]["pregunta"]] == "segunda"
    assert written[1][arr.CODE_COLUMN] == "EA2"
    record = json.loads((out / "registro.json").read_text(encoding="utf-8"))
    assert record["envios_repetidos_descartados"] == 1


def test_pseudonymize_stops_on_unknown_email(tmp_path, capsys):
    status, out, codes = run(tmp_path, [row("2026/11/28 9:00:00 a. m. GMT-5", "z@x.org")], ["a@x.org"])
    assert status == 1 and not out.exists() and not codes.exists()
    assert "z@x.org" not in capsys.readouterr().err


def test_pseudonymize_alias_maps_to_invitee(tmp_path):
    status, out, _ = run(tmp_path, [row("2026/11/28 9:00:00 a. m. GMT-5", "z@x.org")], ["a@x.org"], "--alias", "z@x.org=a@x.org")
    assert status == 0
    assert json.loads((out / "registro.json").read_text(encoding="utf-8"))["incluidos"] == 1


def test_pseudonymize_reports_unknown_and_ineligible_apart(tmp_path):
    rows = [
        row("2026/11/28 9:00:00 a. m. GMT-5", "a@x.org"),
        row("2026/11/28 10:00:00 a. m. GMT-5", "b@x.org", participation=arr.INELIGIBLE_ANSWER),
        row("2026/11/28 11:00:00 a. m. GMT-5", "z@x.org"),
        row("2026/11/28 12:00:00 p. m. GMT-5", "c@x.org", consent=False),
    ]
    status, out, _ = run(tmp_path, rows, ["a@x.org", "b@x.org", "c@x.org"], "--aparte-desconocidos")
    assert status == 0
    record = json.loads((out / "registro.json").read_text(encoding="utf-8"))
    assert (record["incluidos"], record["no_elegibles"], record["correo_desconocido"], record["sin_consentimiento"]) == (1, 1, 1, 1)
    apart = (out / "aparte.csv").read_text(encoding="utf-8")
    assert "@" not in apart and apart.count("\nAP") == 2


def test_pseudonymize_refuses_existing_output_and_private_files_in_repo(tmp_path):
    rows = [row("2026/11/28 9:00:00 a. m. GMT-5", "a@x.org")]
    (tmp_path / "repo_data" / "revision").mkdir(parents=True)
    assert run(tmp_path, rows, ["a@x.org"])[0] == 1
    raw = write_csv(tmp_path / "d.csv", rows)
    inv = write_invitees(tmp_path / "i.csv", ["a@x.org"])
    argv = ["seudonimizar", "--csv", str(raw), "--invitados", str(inv), "--tabla-codigos", str(arr.REPO / "codigos.csv"),
            "--output-dir", str(tmp_path / "otra")]
    assert arr.main(argv) == 1
    assert not (arr.REPO / "codigos.csv").exists()


# ------------------------------------------------------------------ análisis
def test_parse_self_assessment_reads_bold_ids_only():
    text = "\n".join(
        [
            "| ID | Requisito | Evidencia | Estado | Obs |",
            "| **5.2-a** | x | y | **C** | — |",
            "| **5.5-b** | x | y | **CP** | z |",
            "| **7-a** | las preocupaciones | **C** | «P». |",
            "| 5.7.1 | Recomendación | Parcial |",
        ]
    )
    assert arr.parse_self_assessment(text) == {"5.2-a": "C", "5.5-b": "CP", "7-a": "C"}


def _has_package_commit() -> bool:
    result = subprocess.run(
        ["git", "-C", str(arr.REPO), "cat-file", "-e", f"{arr.PACKAGE_COMMIT}^{{commit}}"],
        capture_output=True,
    )
    return result.returncode == 0


@pytest.mark.skipif(not _has_package_commit(), reason="El clon no incluye el commit histórico e9ca607 del repositorio de desarrollo")
def test_frozen_self_assessment_covers_the_28_requirements():
    statuses = arr.self_assessment(arr.PACKAGE_COMMIT)
    ids = [r["id"] for g in FORM["lista_verificacion"]["grupos"] for r in g["filas"]]
    assert set(ids) <= set(statuses) and len(ids) == 28


def test_analyze_counts_agreement_and_writes_report(tmp_path, monkeypatch):
    rows = [
        row("2026/11/27 9:00:00 a. m. GMT-5", "a@x.org"),
        row("2026/11/28 9:00:00 a. m. GMT-5", "b@x.org", rating="CP", judgment=arr.CANNOT_DETERMINE),
    ]
    status, out, _ = run(tmp_path, rows, ["a@x.org", "b@x.org"])
    assert status == 0
    ids = [r["id"] for g in FORM["lista_verificacion"]["grupos"] for r in g["filas"]]
    statuses = {rid: "C" for rid in ids}
    statuses["5.5-b"] = "CP"
    monkeypatch.setattr(arr, "self_assessment", lambda commit: statuses)
    report = tmp_path / "informe.md"
    assert arr.main(["analizar", "--respuestas", str(out / "respuestas.csv"), "--output", str(report)]) == 0
    text = report.read_text(encoding="utf-8")
    # 27 requisitos C: EA1 coincide, EA2 no → «algunos»; 5.5-b CP: solo EA2 coincide → «algunos».
    assert "en todos los evaluadores: 0; en algunos: 28; en ninguno: 0" in text
    assert "ES-1 (EA2)" in text and "**CP**" in text
    assert arr.main(["analizar", "--respuestas", str(out / "respuestas.csv"), "--output", str(report)]) == 1


def test_pseudonymize_with_author_confirmation_records_invited_count(tmp_path):
    raw = write_csv(tmp_path / "d.csv", [row("2026/11/28 9:00:00 a. m. GMT-5", "a@x.org"), row("2026/11/29 9:00:00 a. m. GMT-5", "b@x.org")])
    out, codes = tmp_path / "out", tmp_path / "privado" / "c.csv"
    base = ["seudonimizar", "--csv", str(raw), "--tabla-codigos", str(codes), "--output-dir", str(out)]
    assert arr.main([*base, "--confirmado-por-autor", "1"]) == 1
    assert arr.main(base) == 1
    assert arr.main([*base, "--confirmado-por-autor", "4"]) == 0
    record = json.loads((out / "registro.json").read_text(encoding="utf-8"))
    assert record["invitados"] == 4 and record["incluidos"] == 2
    assert record["verificacion_invitados"].startswith("confirmación del autor")


def test_pseudonymize_eligibility_fix_includes_the_submission_and_is_recorded(tmp_path):
    rows = [
        row("2026/11/27 9:00:00 a. m. GMT-5", "a@x.org"),
        row("2026/11/29 10:35:20 a. m. GMT-5", "b@x.org", participation=arr.INELIGIBLE_ANSWER),
    ]
    status, out, _ = run(tmp_path, rows, ["a@x.org", "b@x.org"], "--corregir-elegibilidad", "2026-11-29T10:35:20-05:00")
    assert status == 0
    record = json.loads((out / "registro.json").read_text(encoding="utf-8"))
    assert record["codigos"] == ["EA1", "EA2"] and record["no_elegibles"] == 0
    assert record["elegibilidad_corregida"] == ["2026-11-29T10:35:20-05:00"]
    assert not (out / "aparte.csv").exists()


def test_pseudonymize_eligibility_fix_must_match_an_ineligible_submission(tmp_path):
    rows = [row("2026/11/27 9:00:00 a. m. GMT-5", "a@x.org")]
    status, out, _ = run(tmp_path, rows, ["a@x.org"], "--corregir-elegibilidad", "2026-11-27T09:00:00-05:00")
    assert status == 1 and not out.exists()

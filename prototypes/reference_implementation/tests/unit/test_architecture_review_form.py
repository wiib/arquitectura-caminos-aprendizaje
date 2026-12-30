"""
Pruebas del formulario de la revisión externa de la arquitectura (B-07, protocolo v0.2).

Usan la fuente versionada `thesis/ARCHITECTURE_REVIEW_FORM.json` o copias modificadas en `tmp_path`. No llaman a ningún
modelo (invariante 10) y no ejecutan el Apps Script, que solo corre en Google.
"""

import json
import shutil
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import architecture_review_form as arf  # noqa: E402

COMMIT = "fc31d92"
DEADLINE = "1 de diciembre de 2026, 23:59"
SITE = "https://revision.example.app"
# Los 28 requisitos de la lista v0.1 (cláusulas 5 y 7 de ISO/IEC/IEEE 42010:2011).
CHECKLIST_IDS = [
    "5.2-a", "5.2-b", "5.3-a", "5.3-b", "5.3-c", "5.3-d", "5.3-e",
    "5.4-a", "5.4-b", "5.4-c", "5.5-a", "5.5-b", "5.5-c", "5.6-a", "5.6-b", "5.6-c",
    "5.7.1", "5.7.2-a", "5.7.2-b", "5.7.3-a", "5.7.3-b", "5.8.1-a", "5.8.1-b",
    "7-a", "7-b", "7-c", "7-d", "7-e",
]


@pytest.fixture
def form():
    return arf.load_form(arf.DEFAULT_FORM)


@pytest.fixture
def spec(form):
    return arf.form_spec(form, COMMIT, DEADLINE, SITE)


def _items(spec, kind):
    return [item for item in spec["items"] if item["tipo"] == kind]


def test_committed_instrument_matches_the_source(form):
    committed = arf.DEFAULT_INSTRUMENT.read_text(encoding="utf-8")
    assert committed == arf.render_instrument(form), "Regenere el instrumento con `architecture_review_form.py instrument`."


def test_four_scenarios_with_four_required_questions_each(form, spec):
    scenarios = [scenario["id"] for scenario in form["escenarios"]["lista"]]
    assert scenarios == ["ES-1", "ES-2", "ES-3", "ES-4"]
    for scenario in scenarios:
        questions = [item for item in spec["items"] if item.get("titulo", "").startswith(f"[{scenario} · ")]
        assert [q["titulo"].split(" · ")[1].split("]")[0] for q in questions] == list(arf.SCENARIO_KEYS)
        assert all(q["obligatorio"] for q in questions)
        assert [q["tipo"] for q in questions] == ["opcion", "parrafo", "opcion", "opcion"]


def test_scenario_judgment_allows_saying_the_documentation_is_not_enough(spec):
    judgment = next(item for item in spec["items"] if item["titulo"].startswith("[ES-1 · juicio]"))
    assert "No puedo determinarlo con la documentación" in judgment["opciones"]


def test_checklist_keeps_the_28_requirements_in_required_grids(spec):
    grids = _items(spec, "cuadricula")
    rows = [row.split(" · ")[0] for grid in grids for row in grid["filas"]]
    assert rows == CHECKLIST_IDS
    assert all(grid["columnas"] == ["C", "CP", "NC"] and grid["obligatorio"] for grid in grids)


def test_checklist_asks_for_evidence_of_gaps_and_of_three_passes(spec):
    evidence = [item for item in _items(spec, "parrafo") if item["titulo"].startswith(arf.CHECKLIST_PREFIX)]
    assert len(evidence) == 2 and all(item["obligatorio"] for item in evidence)
    assert "CP o NC" in evidence[0]["titulo"] and "tres requisitos" in evidence[1]["titulo"]


def test_links_point_to_the_review_site(spec):
    text = "\n".join(item.get("texto", "") for item in spec["items"])
    assert f"{SITE}/08_adrs/ADR-002-offline-first-sync/" in text
    assert f"{SITE}/08_adrs/\n" in text or text.endswith(f"{SITE}/08_adrs/")
    assert "github.com" not in text
    assert COMMIT in spec["descripcion"] and DEADLINE in spec["items"][0]["texto"]


def test_source_linking_a_withheld_document_is_rejected(tmp_path):
    path = _modified_source(
        tmp_path,
        lambda d: d["resumen"]["documentos"].append({"titulo": "X", "ruta": "docs/09_evaluation/01_iso42010_compliance_checklist.md"}),
    )
    with pytest.raises(arf.FormError, match="no publica"):
        arf.load_form(path)


def test_no_document_of_the_self_assessment_is_linked(form):
    assert not [path for path in arf.document_paths(form) if path.startswith("docs/09_evaluation")]


def test_consent_comes_first_and_refusing_submits(spec):
    consent = spec["items"][1]
    assert consent["tipo"] == "consentimiento"
    assert "PageNavigationType.SUBMIT" in arf.APPS_SCRIPT and "item.no" in arf.APPS_SCRIPT


def test_email_comes_from_the_form_setting_not_a_question(spec):
    assert ".setCollectEmail(true)" in arf.APPS_SCRIPT
    # Sin EmailCollectionType.VERIFIED: el evaluador escribe el correo sin iniciar sesión.
    assert "VERIFIED" not in arf.APPS_SCRIPT
    titles = [item.get("titulo", "").lower() for item in spec["items"]]
    assert not [title for title in titles if "correo" in title or "código" in title]


def test_form_hides_the_summary():
    assert ".setPublishingSummary(false)" in arf.APPS_SCRIPT


def test_trial_form_is_marked_in_title_and_description(form):
    trial = arf.form_spec(form, COMMIT, DEADLINE, SITE, trial=True)
    assert trial["titulo"].startswith(arf.TRIAL_PREFIX) and trial["descripcion"].startswith(arf.TRIAL_NOTE)
    real = arf.form_spec(form, COMMIT, DEADLINE, SITE)
    assert "PRUEBA" not in real["titulo"] + real["descripcion"]
    assert trial["items"] == real["items"]


def test_generate_writes_script_and_manifest(tmp_path):
    out = tmp_path / "form"
    args = Namespace(form=arf.DEFAULT_FORM, commit=COMMIT, fecha_limite=DEADLINE, output_dir=out, site_url=SITE, prueba=False)
    manifest = arf.generate(args)
    assert (out / "formulario.gs").read_text(encoding="utf-8").startswith("// Generado por scripts/architecture_review_form.py")
    assert json.loads((out / "manifest.json").read_text(encoding="utf-8")) == manifest
    assert manifest["commit"] == COMMIT and manifest["sitio"] == SITE and manifest["fuente_sha256"] == arf.form_sha256(arf.DEFAULT_FORM)


@pytest.mark.parametrize(
    "commit, deadline, site, message",
    [
        ("main", DEADLINE, SITE, "hash"),
        ("FC31D92", DEADLINE, SITE, "hash"),
        (COMMIT, "  ", SITE, "fecha límite"),
        (COMMIT, DEADLINE, "http://revision.example.app", "https"),
    ],
)
def test_generate_rejects_bad_arguments(tmp_path, commit, deadline, site, message):
    args = Namespace(form=arf.DEFAULT_FORM, commit=commit, fecha_limite=deadline, output_dir=tmp_path / "x", site_url=site, prueba=False)
    with pytest.raises(arf.FormError, match=message):
        arf.generate(args)


def test_generate_never_overwrites(tmp_path):
    args = Namespace(form=arf.DEFAULT_FORM, commit=COMMIT, fecha_limite=DEADLINE, output_dir=tmp_path, site_url=SITE, prueba=False)
    with pytest.raises(arf.FormError, match="ya existe"):
        arf.generate(args)


def _modified_source(tmp_path, change):
    data = json.loads(arf.DEFAULT_FORM.read_text(encoding="utf-8"))
    change(data)
    path = tmp_path / "form.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def test_source_with_a_missing_document_is_rejected(tmp_path):
    path = _modified_source(tmp_path, lambda d: d["escenarios"]["lista"][0]["documentos"].append({"titulo": "X", "ruta": "docs/no_existe.md"}))
    with pytest.raises(arf.FormError, match="no_existe"):
        arf.load_form(path)


def test_source_with_repeated_ids_is_rejected(tmp_path):
    def repeat(data):
        data["lista_verificacion"]["grupos"][0]["filas"].append({"id": "5.2-a", "texto": "Repetido."})

    with pytest.raises(arf.FormError, match="mismo ID"):
        arf.load_form(_modified_source(tmp_path, repeat))


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_apps_script_is_valid_javascript(tmp_path, spec):
    copy = tmp_path / "formulario.js"
    copy.write_text(arf.apps_script(spec), encoding="utf-8")
    assert subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True).returncode == 0

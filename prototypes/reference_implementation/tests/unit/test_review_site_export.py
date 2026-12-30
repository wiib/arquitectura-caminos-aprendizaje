"""
Pruebas de la exportación del sitio de la revisión externa de la arquitectura (B-07, `RA-D3`, protocolo v0.5).

Las reglas de la edición se prueban con textos sintéticos. La exportación completa usa el último *commit* que cambió
`thesis/REVIEW_SITE_EDITION.json` o el formulario, con la edición de ese mismo *commit*, y escribe en `tmp_path`. No construye
el HTML (MkDocs no es dependencia del proyecto), no publica nada y no llama a ningún modelo (invariante 10).
"""

import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import review_site_export as rse  # noqa: E402

COUNTS = {"carpeta": 0, "normalizado": 0, "imagen": 0, "autoevaluacion": 0, "fuera": 0, "cabeceras": 0, "referencias_quitadas": 0}
NAMES = {"STK-01": "Docente", "STK-02": "Estudiante"}


def _edition_commit() -> str:
    has_edition = subprocess.run(
        ["git", "-C", str(rse.REPO), "log", "-1", "--format=%H", "--", rse.EDITION_SOURCE], capture_output=True, text=True
    )
    if not has_edition.stdout.strip():
        return ""
    result = subprocess.run(
        ["git", "-C", str(rse.REPO), "log", "-1", "--format=%H", "--", rse.EDITION_SOURCE, rse.FORM_SOURCE], capture_output=True, text=True
    )
    return result.stdout.strip()


EDITION_COMMIT = _edition_commit()
needs_edition = pytest.mark.skipif(not EDITION_COMMIT, reason="El clon no tiene ningún commit con la edición del sitio")


def _counts():
    return dict(COUNTS)


def _sentinel(text):
    return f"{rse.OPEN}{text}{rse.CLOSE}"


# ------------------------------------------------------------------ reglas de la edición
def test_off_site_links_become_markers_that_never_reach_the_site():
    text = rse.rewrite_links("docs/a/page.md", "Ver [plan](../../thesis/PLAN-x.md).", {"docs/a/page.md"}, {"docs/a"}, _counts())
    assert text == f"Ver {_sentinel('plan')}."
    assert rse.violations("docs/a/page.md", text, []) != []


def test_links_that_leave_and_reenter_docs_are_normalized():
    counts = _counts()
    text = rse.rewrite_links("docs/a/page.md", "[x](../../docs/diagrams/x.puml)", {"docs/a/page.md", "docs/diagrams/x.puml"}, {"docs/a", "docs/diagrams"}, counts)
    assert text == "[x](../diagrams/x.puml)" and counts["normalizado"] == 1


def test_links_inside_code_fences_are_left_alone():
    text = "```\n[x](../../thesis/a.md)\n```"
    assert rse.rewrite_links("docs/a/page.md", text, {"docs/a/page.md"}, {"docs/a"}, _counts()) == text


def test_list_items_and_header_fields_that_only_cite_withheld_material_are_dropped():
    text = "\n".join(
        (
            "* **Fecha:** 2026-11-07",
            f"* **Detalle:** {_sentinel('PLAN-x.md')} (`CD-13` a `CD-18`), §2.7",
            "* **Interesados:** Docente",
            f"- {_sentinel('PLAN-y.md')} (`B-D16`),",
            "  §4.2 y §4.3.",
            f"- [ADR-004](ADR-004.md) y {_sentinel('hallazgos')}",
        )
    )
    counts = _counts()
    out = rse.drop_references(text, counts)
    assert out.split("\n") == ["* **Interesados:** Docente", f"- [ADR-004](ADR-004.md) y {_sentinel('hallazgos')}"]
    assert counts["cabeceras"] == 1 and counts["referencias_quitadas"] == 2


def test_parentheses_that_only_cite_withheld_material_are_dropped():
    out = rse.drop_references(f"Un refuerzo por nodo ({_sentinel('hallazgos')}). Y ({_sentinel('x')}, ver §3) fin.", _counts())
    assert out == "Un refuerzo por nodo. Y fin."


def test_a_reference_inside_prose_is_left_for_the_edition_and_fails_the_check():
    text = rse.drop_references(f"Detalle en {_sentinel('PLAN-x.md')} sobre la decisión tomada.", _counts())
    assert rse.SENTINEL.search(text)
    assert any("material no publicado" in found for found in rse.violations("docs/x.md", text, []))


def test_stakeholder_codes_expand_to_their_short_names():
    text = "\n".join(
        (
            "| **STK-01** | **Docente de Áreas STEM** | Usuario |",
            "| **STK-01: Docente** | CRN-01 |",
            "| CRN-03 | Autonomía | STK-02 |",
            "Identificados: STK-01 (docente) y STK-02 (estudiante).",
            "* **Interesados:** Estudiante EGB Superior (STK-02)",
        )
    )
    assert rse.expand_stakeholders(text, NAMES).split("\n") == [
        "| **STK-01** | **Docente de Áreas STEM** | Usuario |",
        "| **Docente** | CRN-01 |",
        "| CRN-03 | Autonomía | Estudiante |",
        "Identificados: Docente y Estudiante.",
        "* **Interesados:** Estudiante EGB Superior",
    ]


def test_stakeholder_names_come_from_the_correspondence_table():
    assert rse.stakeholder_names("| **STK-01: Docente** | a |\n| **STK-05: FinOps / Admin** | b |") == {"STK-01": "Docente", "STK-05": "FinOps / Admin"}


def test_sections_are_removed_or_replaced_whole():
    text = "# T\n\n## 1. A\n\na\n\n### 1.1 B\n\nb\n\n## 2. C\n\nc\n\n## 3. D\n\nd\n"
    out = rse.remove_sections("x.md", text, ["## 3. D"], {"## 1. A": "## 1. A\n\nnuevo\n"})
    assert out == "# T\n\n## 1. A\n\nnuevo\n\n## 2. C\n\nc\n"
    with pytest.raises(rse.ExportError, match="no está la sección"):
        rse.remove_sections("x.md", text, ["## 9. Z"])


def test_changes_must_match_exactly_once():
    assert rse.apply_changes("x.md", "uno dos", [{"de": "dos", "a": "tres"}]) == "uno tres"
    for text in ("uno", "dos dos"):
        with pytest.raises(rse.ExportError, match="aparece"):
            rse.apply_changes("x.md", text, [{"de": "dos", "a": "tres"}])


def test_summary_box_goes_under_the_title():
    out = rse.add_summary("# Título\n\nTexto.\n", ["Uno.", "Dos."])
    assert out.startswith('# Título\n\n!!! abstract "En breve"\n\n    - Uno.\n    - Dos.\n')
    assert rse.add_summary("# T\n", []) == "# T\n"


def test_forbidden_phrases_are_found_also_in_code_blocks():
    text = "Texto limpio.\n```\n{\"note\": \"Aprobada por el autor\"}\n```"
    assert rse.violations("x.md", text, [r"\bautor\b"]) == ['x.md:3: «\\bautor\\b»: {"note": "Aprobada por el autor"}']


def test_working_documents_and_edition_exclusions_are_not_published():
    assert not rse.included("docs/04_llm_contracts/PLAN-prompt-registry.md", [])
    assert not rse.included("docs/04_llm_contracts/FINDINGS-prompt-engineering.md", [])
    assert not rse.included("docs/09_evaluation/01_iso42010_compliance_checklist.md", [])
    assert not rse.included("docs/10_user_interfaces/01_student_mobile_app_ui.md", ["docs/10_user_interfaces/"])
    assert not rse.included("docs/08_adrs/ADR-008-x.md", ["docs/08_adrs/ADR-008-x.md"])
    assert rse.included("docs/08_adrs/ADR-001-two-tier-architecture.md", [])


def test_menu_uses_folder_titles_and_short_labels():
    names = ["docs/00_a.md", "docs/01_req/01_rf.md", "docs/01_req/sub/x.md"]
    titles = {"docs/00_a.md": "Título largo A", "docs/01_req/01_rf.md": "Requisitos Funcionales (RF) del Sistema",
              "docs/01_req/index.md": "Requisitos", "docs/01_req/sub/x.md": "X"}
    nav = rse.nav_yaml(names, titles, {"docs/01_req": "Requisitos", "docs/01_req/sub": "Sub"}, {"docs/01_req/01_rf.md": "Requisitos funcionales"})
    assert nav.split("\n") == [
        "nav:",
        "  - Inicio: index.md",
        '  - "Título largo A": 00_a.md',
        '  - "Requisitos":',
        "    - 01_req/index.md",
        '    - "Requisitos funcionales": 01_req/01_rf.md',
        '    - "Sub":',
        '      - "X": 01_req/sub/x.md',
        "",
    ]


# ------------------------------------------------------------------ exportación completa
@pytest.fixture(scope="module")
def site(tmp_path_factory):
    site_dir = tmp_path_factory.mktemp("sitio")
    source = rse.export(EDITION_COMMIT, site_dir)
    return site_dir, source


def _markdown(site_dir):
    return sorted((site_dir / "docs").rglob("*.md"))


@needs_edition
def test_export_leaves_nothing_pending():
    assert rse.check(EDITION_COMMIT) == []


@needs_edition
def test_self_assessment_working_documents_and_exclusions_are_not_exported(site):
    site_dir, source = site
    docs = site_dir / "docs"
    assert not (docs / "09_evaluation").exists() and not (docs / "10_user_interfaces").exists()
    assert not list(docs.rglob("*.py")) and not list(docs.rglob("PLAN-*")) and not list(docs.rglob("FINDINGS-*"))
    assert not (docs / "08_adrs" / "ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md").exists()
    assert "docs/10_user_interfaces/" in source["excluidos"] and "PLAN-*" in source["excluidos"]


@needs_edition
def test_site_has_no_notes_authors_or_approval_states(site):
    site_dir, _ = site
    edition = json.loads(rse.read_at(EDITION_COMMIT, rse.EDITION_SOURCE))
    patterns = [re.compile(p, re.IGNORECASE) for p in edition["prohibido"]]
    for page in _markdown(site_dir):
        text = page.read_text(encoding="utf-8")
        assert rse.OPEN not in text and "no incluido en este sitio" not in text
        assert not [p.pattern for p in patterns if p.search(text)], page


@needs_edition
def test_every_relative_link_resolves_inside_the_site(site):
    site_dir, _ = site
    docs = site_dir / "docs"
    broken = []
    for page in _markdown(site_dir):
        inside = False
        for line in page.read_text(encoding="utf-8").split("\n"):
            if rse.FENCE.match(line):
                inside = not inside
                continue
            if inside:
                continue
            for match in rse.LINK.finditer(line):
                target = match.group("target")
                if rse.EXTERNAL.match(target):
                    continue
                resolved = (page.parent / target.partition("#")[0]).resolve()
                if not resolved.exists() or docs.resolve() not in [resolved, *resolved.parents]:
                    broken.append(f"{page.relative_to(docs)} → {target}")
    assert broken == []


@needs_edition
def test_architecture_description_keeps_identification_evaluations_and_inconsistencies(site):
    site_dir, _ = site
    text = (site_dir / "docs" / "00_architecture_description.md").read_text(encoding="utf-8")
    assert "## 6. Inconsistencias Conocidas (5.7.1)" in text and "el exceso de 30 MB del presupuesto de diseño sigue abierto" in text
    assert "## 7. Historial" not in text and "tutor" not in text.lower()
    for field in ("**Versión de la DA** | 2.1", "**Fecha** |", "**Estado** | Borrador", "**Autores** | Equipo del proyecto", "**Revisión y aprobación** |"):
        assert field in text  # 5.2-a: los campos que cita la autoevaluación
    assert "Sus resultados están en el repositorio del proyecto." in text  # 5.2-b
    section = text[text.index("## 6. Inconsistencias Conocidas"):]
    assert section.count("| Resuelta") == 3 and section.count("| Abierta en parte") == 2 and section.count("| Aceptada") == 1


@needs_edition
def test_pages_carry_no_summaries_of_their_own(site):
    site_dir, _ = site
    assert not [p for p in _markdown(site_dir) if '!!! abstract "En breve"' in p.read_text(encoding="utf-8")]


@needs_edition
def test_home_page_has_the_reading_guide_and_the_summary(site):
    site_dir, source = site
    home = (site_dir / "docs" / "index.md").read_text(encoding="utf-8")
    assert "## Guía de lectura" in home and "La arquitectura en una página" in home
    assert "| ES-3. Cambio de proveedor del modelo en la nube |" in home
    assert "[ADR-017](08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md) (Decisión, Enmienda y Resultado de la muestra medida)" in home
    assert f"`{source['commit'][:7]}`" in home
    assert not re.search(r"\d+\s*min", home)


@needs_edition
def test_site_is_wide_not_indexed_and_served_as_prebuilt_html(site):
    site_dir, _ = site
    assert (site_dir / "docs" / "robots.txt").read_text(encoding="utf-8") == "User-agent: *\nDisallow: /\n"
    assert 'content="noindex, nofollow"' in (site_dir / "overrides" / "main.html").read_text(encoding="utf-8")
    app = (site_dir / ".do" / "app.yaml").read_text(encoding="utf-8")
    assert "environment_slug: html" in app and "output_dir: site" in app and rse.SITE_REPOSITORY in app
    assert f"domains:\n  - domain: {rse.SITE_DOMAIN}\n    type: PRIMARY\n" in app
    mkdocs = (site_dir / "mkdocs.yml").read_text(encoding="utf-8")
    assert "name: mermaid" in mkdocs and "stylesheets/extra.css" in mkdocs and "toc.integrate" in mkdocs
    assert '- "Requisitos":' in mkdocs and '- "Identificación de la DA": 00_architecture_description.md' in mkdocs
    assert "01 requirements" not in mkdocs and "- 01_requirements:" not in mkdocs
    assert ".md-grid { max-width: 100rem; }" in (site_dir / "docs" / "stylesheets" / "extra.css").read_text(encoding="utf-8")


@needs_edition
def test_source_records_the_commit_and_the_edition(site):
    site_dir, source = site
    assert re.fullmatch(r"[0-9a-f]{40}", source["commit"]) and source["commit"] == EDITION_COMMIT
    assert re.fullmatch(r"[0-9a-f]{64}", source["edicion"]["sha256"])
    assert json.loads((site_dir / rse.MARKER).read_text(encoding="utf-8")) == source


@needs_edition
def test_reexport_replaces_its_own_output(tmp_path):
    rse.export(EDITION_COMMIT, tmp_path)
    (tmp_path / "docs" / "sobrante.md").write_text("x", encoding="utf-8")
    rse.export(EDITION_COMMIT, tmp_path)
    assert not (tmp_path / "docs" / "sobrante.md").exists()


@needs_edition
def test_refuses_a_directory_with_foreign_docs(tmp_path):
    (tmp_path / "docs").mkdir()
    with pytest.raises(rse.ExportError, match="no se sobrescribe"):
        rse.export(EDITION_COMMIT, tmp_path)


@needs_edition
def test_an_edition_that_no_longer_matches_fails_the_export(tmp_path):
    edition = json.loads(rse.read_at(EDITION_COMMIT, rse.EDITION_SOURCE))
    edition["documentos"]["docs/00_architecture_description.md"]["cambios"].append({"de": "texto que no existe", "a": ""})
    path = tmp_path / "edicion.json"
    path.write_text(json.dumps(edition, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(rse.ExportError, match="aparece 0 veces"):
        rse.export(EDITION_COMMIT, tmp_path / "sitio", path)
    assert not (tmp_path / "sitio").exists()


@pytest.mark.parametrize("commit", ["main", "0000000"])
def test_rejects_unknown_or_symbolic_commits(tmp_path, commit):
    with pytest.raises(rse.ExportError):
        rse.export(commit, tmp_path / "x")


def test_form_documents_are_all_published():
    import architecture_review_form as arf

    form = arf.load_form(arf.DEFAULT_FORM)
    assert all(posixpath.normpath(path).startswith("docs/") and rse.included(path) for path in arf.document_paths(form))

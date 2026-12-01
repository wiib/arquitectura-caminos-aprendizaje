"""
Reglas de correspondencia de la descripción arquitectónica (ISO/IEC/IEEE 42010:2011, 5.7.3).

Cada prueba verifica una regla CR-xx declarada en la §5 de la RTM
(``docs/07_traceability/01_requirement_traceability_matrix.md``) leyendo los documentos Markdown de ``docs/``.
Las violaciones conocidas se registran en ``KNOWN_VIOLATIONS`` y en la RTM; si una se corrige o aparece otra, la
prueba falla para que ambos registros se actualicen juntos.
"""

import re
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[4] / "docs"
CATALOG = DOCS / "02_iso42010_framework" / "01_stakeholders_and_concerns.md"
VIEWPOINTS = DOCS / "02_iso42010_framework" / "02_viewpoints_definition.md"
RTM = DOCS / "07_traceability" / "01_requirement_traceability_matrix.md"
C4_VIEWS = {
    "VP-01": DOCS / "06_views" / "01_context_view.md",
    "VP-02": DOCS / "06_views" / "02_container_view.md",
    "VP-03": DOCS / "06_views" / "03_component_view.md",
    "VP-06": DOCS / "06_views" / "04_deployment_view.md",
}

# Violaciones registradas en la RTM §5: regla -> elementos que la violan.
KNOWN_VIOLATIONS: dict = {}  # CR-03 (RNF-14 sin ADR) se corrigió con ADR-022 el 2026-11-23

CRN = re.compile(r"CRN-\d\d")
STK = re.compile(r"STK-\d\d")
REQ = re.compile(r"\bR(?:N)?F-\d\d\b")
ADR = re.compile(r"ADR-\d\d\d")


def _cells(line: str):
    return [cell.strip() for cell in line.strip().strip("|").split(" | ")]


def _section(text: str, start: str, end: str = None) -> str:
    body = text.split(start, 1)[1]
    return body.split(end, 1)[0] if end else body


def _requirement_ids(path: Path, prefix: str):
    return set(re.findall(rf"\*\*({prefix}-\d\d)\*\*", path.read_text(encoding="utf-8")))


def _catalog():
    text = CATALOG.read_text(encoding="utf-8")
    stakeholders = set(re.findall(r"\| \*\*(STK-\d\d)\*\* \|", _section(text, "## 1.", "## 2.")))
    concerns = {}
    for line in _section(text, "## 2.", "## 3.").splitlines():
        match = re.match(r"\| \*\*(CRN-\d\d)\*\* \|", line)
        if match:
            concerns[match.group(1)] = set(STK.findall(_cells(line)[-1]))
    matrix = {}
    for line in _section(text, "## 3.", "## 4.").splitlines():
        match = re.match(r"\| \*\*(STK-\d\d)", line)
        if match:
            cells = _cells(line)
            matrix[match.group(1)] = {"concerns": set(CRN.findall(cells[1])), "requirements": set(REQ.findall(cells[2] + " " + cells[3]))}
    return stakeholders, concerns, matrix


def _viewpoints():
    text = VIEWPOINTS.read_text(encoding="utf-8")
    viewpoints = {}
    for block in re.split(r"\n### (?=VP-0\d)", _section(text, "## 1.", "## 2."))[1:]:
        vp = block[:5]
        fields = dict(re.findall(r"\* \*\*([^:*]+):\*\* (.*)", block))
        viewpoints[vp] = {
            "concerns": set(CRN.findall(fields.get("Preocupaciones Abordadas", ""))),
            "model_kinds": set(re.findall(r"MK-\d\d", fields.get("Tipos de Modelo", ""))),
            "sources": set(re.findall(r"F\d", fields.get("Fuentes", ""))),
            "view": fields.get("Vista", ""),
        }
    matrix = {vp: set() for vp in viewpoints}
    columns = sorted(viewpoints)
    for line in _section(text, "## 2.", "## 3.").splitlines():
        match = re.match(r"\| (CRN-\d\d)", line)
        if match:
            for vp, cell in zip(columns, [cell.strip() for cell in line.strip().strip("|").split("|")][1:]):
                if cell == "✓":
                    matrix[vp].add(match.group(1))
    model_kinds = set(re.findall(r"\| \*\*(MK-\d\d)\*\* \|", _section(text, "## 3.", "## 4.")))
    sources = set(re.findall(r"\*\*\[(F\d)\]\*\*", _section(text, "## 4.")))
    return viewpoints, matrix, model_kinds, sources


def _rtm():
    text = RTM.read_text(encoding="utf-8")
    forward = {}
    for line in _section(text, "## 1.", "## 3.").splitlines():
        match = re.match(r"\| \*\*((?:RF|RNF)-\d\d)\*\* \|", line)
        if match:
            cells = _cells(line)
            crn, component, adr = (cells[2], cells[3], cells[5]) if match.group(1).startswith("RF") else (cells[3], cells[4], cells[5])
            forward[match.group(1)] = {"concerns": set(CRN.findall(crn)), "component": component, "adrs": set(ADR.findall(adr))}
    by_concern = {}
    for line in _section(text, "## 3.", "## 4.").splitlines():
        match = re.match(r"\| \*\*(CRN-\d\d)\*\*", line)
        if match:
            by_concern[match.group(1)] = set(REQ.findall(_cells(line)[1]))
    by_adr = {}
    for line in _section(text, "## 4.", "### 4.1").splitlines():
        match = re.match(r"\| \[(ADR-\d\d\d)\]", line)
        if match:
            by_adr[match.group(1)] = set(REQ.findall(_cells(line)[1]))
    excluded_adrs = set()
    for line in _section(text, "### 4.1", "## 5.").splitlines():
        match = re.match(r"\| \[(ADR-\d\d\d)\]", line)
        if match:
            excluded_adrs.add(match.group(1))
    return forward, by_concern, by_adr, excluded_adrs


def _classify_adrs():
    active, excluded = set(), set()
    for path in sorted((DOCS / "08_adrs").glob("ADR-*.md")):
        adr_id = path.name[:7]
        head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:10])
        # «Extensión experimental»: implementada en el prototipo, sin evaluar y fuera de la arquitectura (ADR-020, RN-D7).
        if re.search(r"\*\*Estado:\*\*.*(No adoptado|Trabajo futuro|Extensión experimental)", head, re.IGNORECASE):
            excluded.add(adr_id)
        else:
            active.add(adr_id)
    return active, excluded

def _all_requirements():
    requirements = DOCS / "01_requirements"
    return _requirement_ids(requirements / "01_functional_requirements.md", "RF") | _requirement_ids(
        requirements / "02_non_functional_requirements.md", "RNF"
    )


def test_cr01_every_concern_is_framed_by_a_viewpoint_and_the_matrix_agrees():
    _, concerns, _ = _catalog()
    viewpoints, matrix, _, _ = _viewpoints()
    framed = set().union(*(vp["concerns"] for vp in viewpoints.values()))
    assert set(concerns) - framed == set()
    assert {vp: data["concerns"] for vp, data in viewpoints.items()} == matrix


@pytest.mark.parametrize("vp", sorted(C4_VIEWS))
def test_cr02_each_c4_view_declares_the_concerns_of_its_viewpoint(vp):
    viewpoints, _, _, _ = _viewpoints()
    header = C4_VIEWS[vp].read_text(encoding="utf-8").split("\n---", 1)[0]
    assert set(CRN.findall(header)) == viewpoints[vp]["concerns"]


def test_cr03_each_requirement_has_concern_component_and_decision():
    forward, _, _, _ = _rtm()
    assert set(forward) == _all_requirements()
    violations = set()
    for requirement, row in forward.items():
        if not row["concerns"]:
            violations.add(f"{requirement}: sin preocupación")
        if not row["component"] or row["component"] == "—":
            violations.add(f"{requirement}: sin componente")
        if not row["adrs"]:
            violations.add(f"{requirement}: sin ADR")
    assert violations == KNOWN_VIOLATIONS.get("CR-03", set())


def test_cr04_every_concern_is_addressed_by_a_requirement():
    _, concerns, _ = _catalog()
    forward, _, _, _ = _rtm()
    addressed = set().union(*(row["concerns"] for row in forward.values()))
    assert set(concerns) - addressed == set()


def test_cr05_every_adr_is_applied_by_a_requirement():
    forward, _, _, excluded_in_rtm = _rtm()
    active_adrs, excluded_adrs = _classify_adrs()
    applied = set().union(*(row["adrs"] for row in forward.values()))
    assert active_adrs - applied == set()
    assert excluded_adrs & applied == set()
    assert excluded_in_rtm == excluded_adrs


def test_cr06_reverse_indexes_match_the_forward_tables():
    _, concerns, _ = _catalog()
    forward, by_concern, by_adr, _ = _rtm()
    expected_concern = {crn: {req for req, row in forward.items() if crn in row["concerns"]} for crn in concerns}
    active_adrs, _ = _classify_adrs()
    expected_adr = {adr: {req for req, row in forward.items() if adr in row["adrs"]} for adr in active_adrs}
    assert by_concern == expected_concern
    assert by_adr == expected_adr

def test_cr07_every_requirement_is_assigned_to_a_stakeholder():
    _, _, matrix = _catalog()
    assigned = set().union(*(row["requirements"] for row in matrix.values()))
    assert _all_requirements() - assigned == set()


def test_cr08_concern_stakeholders_exist_and_match_the_stakeholder_matrix():
    stakeholders, concerns, matrix = _catalog()
    for crn, owners in concerns.items():
        assert owners and owners <= stakeholders, crn
    from_matrix = {crn: {stk for stk, row in matrix.items() if crn in row["concerns"]} for crn in concerns}
    assert from_matrix == concerns


def test_cr09_viewpoints_declare_defined_model_kinds_sources_and_view():
    viewpoints, _, model_kinds, sources = _viewpoints()
    for vp, data in viewpoints.items():
        assert data["model_kinds"] and data["model_kinds"] <= model_kinds, vp
        assert data["sources"] and data["sources"] <= sources, vp
        assert data["view"], vp
    assert model_kinds - set().union(*(vp["model_kinds"] for vp in viewpoints.values())) == set()

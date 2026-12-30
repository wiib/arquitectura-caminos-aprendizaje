#!/usr/bin/env python3
"""
Respuestas de la revisión externa de la arquitectura (ARCHITECTURE_REVIEW_PROTOCOL.md v0.8, B-07). Sin llamadas a
modelos.

1. ``seudonimizar`` (paso 6 del protocolo, §5): lee el CSV que descarga Google Forms y la lista de invitados, los dos
   fuera del repositorio, aplica las reglas de la §3 y escribe en una carpeta nueva de ``data/results/`` las respuestas
   sin correo, con los códigos EA1, EA2… por orden de envío. La tabla correo–código va a un archivo fuera del
   repositorio. Reglas, en este orden:

   - un envío posterior al corte no entra;
   - sin lista (``--confirmado-por-autor N``), el autor confirma que cada envío es de una de las N personas invitadas y
     elegibles; la confirmación queda en ``registro.json``;
   - un correo que no está en la lista de invitados detiene el script (el protocolo pide preguntar a la persona antes de
     abrir sus respuestas); ``--alias`` une un correo con el de la lista y ``--aparte-desconocidos`` lo informa aparte;
   - si un invitado envía más de una vez, cuenta su último envío antes del corte;
   - un envío sin consentimiento no entra;
   - quien marca que participó en el diseño no es elegible: se informa aparte, salvo que el autor corrija ese dato con
     ``--corregir-elegibilidad <marca temporal ISO>`` porque consta que la persona no participó (desviación que se
     registra en la §11 del protocolo y en ``registro.json``);
   - los códigos EA siguen la marca de tiempo del envío que cuenta (§11, 2026-11-30).

2. ``analizar`` (§6.1 y §6.2): resume los juicios por escenario y compara la lista ISO 42010 con la autoevaluación
   leída del *commit* congelado. Agrupar los riesgos y responderlos es trabajo del equipo (§6.1, puntos 2 a 4).

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/architecture_review_responses.py seudonimizar --csv <descarga.csv> \
        --invitados <invitados.csv> --tabla-codigos <fuera del repo>.csv \
        --output-dir ../../data/results/revision_arquitectura_<fecha>
    ../../.venv/bin/python scripts/architecture_review_responses.py analizar \
        --respuestas ../../data/results/revision_arquitectura_<fecha>/respuestas.csv --output <informe>.md
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import architecture_review_form as arf  # noqa: E402

REPO = arf.REPO
PROTOCOL_VERSION = "0.8"
PACKAGE_COMMIT = "e9ca607"
SELF_ASSESSMENT = "docs/09_evaluation/01_iso42010_compliance_checklist.md"
# Corte del protocolo (§5, paso 5): lunes 2026-11-30, 23:59, hora de Ecuador.
DEFAULT_CUTOFF = "2026-11-30T23:59:59-05:00"

TIMESTAMP_COLUMN = "Marca temporal"
EMAIL_COLUMNS = ("Nombre de usuario", "Dirección de correo electrónico", "Email Address", "Username")
CODE_COLUMN = "codigo"
ISO_TIME_COLUMN = "marca_temporal"
REASON_COLUMN = "motivo"
INELIGIBLE_ANSWER = "Sí, participé en su diseño"
JUDGMENT_ORDER = ("Sí", "En parte", "No", "No puedo determinarlo con la documentación")
CANNOT_DETERMINE = "No puedo determinarlo con la documentación"
STATUSES = ("C", "CP", "NC")

# «2026/11/27 9:42:47 p. m. GMT-5»; Google usa espacios finos (U+202F) dentro de «p. m.».
_TIMESTAMP = re.compile(
    r"^(?P<y>\d{4})/(?P<mo>\d{1,2})/(?P<d>\d{1,2})\s+(?P<h>\d{1,2}):(?P<mi>\d{2}):(?P<s>\d{2})"
    r"(?:\s*(?P<ampm>[ap])\.?\s*m\.?)?\s*(?:GMT(?P<tz>[+-]\d{1,2})(?::?(?P<tzm>\d{2}))?)?$",
    re.IGNORECASE,
)


class ResponsesError(ValueError):
    """Las entradas no permiten aplicar las reglas del protocolo."""


# ------------------------------------------------------------------ lectura
def parse_timestamp(text: str, default_tz: timezone = timezone(timedelta(hours=-5))) -> datetime:
    normalized = re.sub(r"[\u202f\u00a0]", " ", text).strip()
    match = _TIMESTAMP.match(normalized)
    if not match:
        raise ResponsesError(f"Marca temporal que no se reconoce: {text!r}.")
    hour = int(match["h"])
    if match["ampm"]:
        if not 1 <= hour <= 12:
            raise ResponsesError(f"Hora fuera de rango en {text!r}.")
        hour = hour % 12 + (12 if match["ampm"].lower() == "p" else 0)
    tz = default_tz
    if match["tz"] is not None:
        sign = -1 if match["tz"].startswith("-") else 1
        tz = timezone(sign * timedelta(hours=abs(int(match["tz"])), minutes=int(match["tzm"] or 0)))
    return datetime(int(match["y"]), int(match["mo"]), int(match["d"]), hour, int(match["mi"]), int(match["s"]), tzinfo=tz)


def read_csv(path: Path) -> Tuple[List[str], List[Dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if len(set(header)) != len(header):
            raise ResponsesError(f"{path.name} tiene columnas repetidas.")
        rows = [dict(zip(header, row)) for row in reader if any(cell.strip() for cell in row)]
    return header, rows


def email_column(header: Sequence[str]) -> str:
    found = [column for column in EMAIL_COLUMNS if column in header]
    if len(found) != 1:
        raise ResponsesError(f"Se esperaba una columna de correo ({', '.join(EMAIL_COLUMNS)}); se encontraron {len(found)}.")
    return found[0]


def normalize_email(text: str) -> str:
    return text.strip().lower()


def read_invitees(path: Path) -> List[str]:
    header, rows = read_csv(path)
    column = next((c for c in header if c.strip().lower() in ("correo", "email", "correo electrónico")), None)
    if column is None:
        raise ResponsesError("La lista de invitados necesita una columna «correo».")
    emails = [normalize_email(row[column]) for row in rows if row[column].strip()]
    if len(emails) != len(set(emails)):
        raise ResponsesError("La lista de invitados repite un correo.")
    return emails


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inside_repo(path: Path) -> bool:
    try:
        path.resolve().relative_to(REPO.resolve())
    except ValueError:
        return False
    return True


# ------------------------------------------------------------------ paso 6
@dataclass
class Selection:
    included: List[Tuple[str, datetime, Dict[str, str]]] = field(default_factory=list)
    apart: List[Tuple[str, datetime, Dict[str, str]]] = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)
    fixed: List[datetime] = field(default_factory=list)


def select(
    header: Sequence[str],
    rows: Sequence[Mapping[str, str]],
    invitees: Sequence[str],
    cutoff: datetime,
    aliases: Mapping[str, str],
    unknown_apart: bool,
    form: Mapping[str, Any],
    eligibility_fixes: Sequence[datetime] = (),
) -> Selection:
    email_col = email_column(header)
    consent = form["consentimiento"]
    participation = next(q["titulo"] for q in form["perfil"]["preguntas"] if q["titulo"].startswith("¿Participó"))
    for column in (TIMESTAMP_COLUMN, consent["pregunta"], participation):
        if column not in header:
            raise ResponsesError(f"Falta la columna «{column}» en el CSV.")

    result = Selection()
    result.counts["envios"] = len(rows)
    invited = set(invitees)
    latest: Dict[str, Tuple[datetime, Dict[str, str]]] = {}
    unknown: List[Tuple[datetime, Dict[str, str]]] = []
    for row in rows:
        moment = parse_timestamp(row[TIMESTAMP_COLUMN])
        if moment > cutoff:
            result.counts["despues_del_corte"] += 1
            continue
        email = normalize_email(row[email_col])
        email = aliases.get(email, email)
        if email not in invited:
            unknown.append((moment, dict(row)))
            continue
        if email in latest:
            result.counts["envios_repetidos_descartados"] += 1
            if moment < latest[email][0]:
                continue
        latest[email] = (moment, dict(row))

    if unknown and not unknown_apart:
        raise ResponsesError(
            f"{len(unknown)} envío(s) con un correo fuera de la lista de invitados. El protocolo (§3) pide preguntar a la "
            "persona antes de abrir sus respuestas: si es un invitado con otro correo, use --alias; si no, "
            "--aparte-desconocidos."
        )
    for moment, row in unknown:
        result.counts["correo_desconocido"] += 1
        result.apart.append(("correo fuera de la lista de invitados", moment, row))

    for email, (moment, row) in sorted(latest.items(), key=lambda item: item[1][0]):
        if row[consent["pregunta"]].strip() != consent["si"]:
            result.counts["sin_consentimiento"] += 1
            continue
        if row[participation].strip() == INELIGIBLE_ANSWER and moment in eligibility_fixes:
            result.counts["elegibilidad_corregida"] += 1
            result.fixed.append(moment)
        elif row[participation].strip() == INELIGIBLE_ANSWER:
            result.counts["no_elegibles"] += 1
            result.apart.append(("participó en el diseño (no elegible, §3)", moment, row))
            continue
        result.included.append((email, moment, row))
    result.counts["incluidos"] = len(result.included)
    return result


def _output_row(header: Sequence[str], email_col: str, code: str, moment: datetime, row: Mapping[str, str]) -> List[str]:
    kept = [row.get(column, "") for column in header if column not in (TIMESTAMP_COLUMN, email_col)]
    return [code, moment.isoformat(), *kept]


def _write_rows(path: Path, columns: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def pseudonymize(args: argparse.Namespace) -> Dict[str, Any]:
    form = arf.load_form(args.form)
    output_dir: Path = args.output_dir
    if output_dir.exists():
        raise ResponsesError(f"{output_dir} ya existe: data/ es de solo lectura y cada registro va en una carpeta nueva.")
    if (args.invitados is None) == (args.confirmado_por_autor is None):
        raise ResponsesError("Use --invitados o --confirmado-por-autor, uno de los dos.")
    for label, path in (("--csv", args.csv), ("--invitados", args.invitados), ("--tabla-codigos", args.tabla_codigos)):
        if path is not None and inside_repo(path):
            raise ResponsesError(f"{label} debe quedar fuera del repositorio: contiene correos (§8).")
    if args.tabla_codigos.exists():
        raise ResponsesError(f"{args.tabla_codigos} ya existe; no se sobrescribe.")

    header, rows = read_csv(args.csv)
    email_col = email_column(header)
    if args.invitados is not None:
        invitees = read_invitees(args.invitados)
        invited_count, check = len(invitees), "lista de invitados fuera del repositorio"
    else:
        invitees = sorted({normalize_email(row[email_col]) for row in rows})
        if len(invitees) > args.confirmado_por_autor:
            raise ResponsesError("Hay más correos distintos que personas invitadas.")
        invited_count, check = args.confirmado_por_autor, "confirmación del autor: cada envío es de una persona invitada y elegible"
    aliases = {}
    for alias in args.alias:
        source, _, target = alias.partition("=")
        if not target:
            raise ResponsesError(f"--alias espera correo_del_formulario=correo_de_la_lista; recibió {alias!r}.")
        aliases[normalize_email(source)] = normalize_email(target)
    cutoff = datetime.fromisoformat(args.corte)
    fixes = [datetime.fromisoformat(text) for text in args.corregir_elegibilidad]
    selection = select(header, rows, invitees, cutoff, aliases, args.aparte_desconocidos, form, fixes)
    unused = [moment.isoformat() for moment in fixes if moment not in selection.fixed]
    if unused:
        raise ResponsesError(f"--corregir-elegibilidad no corresponde a ningún envío que cuente y se declare no elegible: {', '.join(unused)}.")
    if not selection.included:
        raise ResponsesError("Ninguna respuesta cumple las reglas de la §3.")

    columns = [CODE_COLUMN, ISO_TIME_COLUMN, *[c for c in header if c not in (TIMESTAMP_COLUMN, email_col)]]
    included_rows, codes = [], []
    for index, (email, moment, row) in enumerate(selection.included, start=1):
        code = f"EA{index}"
        included_rows.append(_output_row(header, email_col, code, moment, row))
        codes.append([email, code, moment.isoformat()])
    apart_rows = [
        [f"AP{index}", moment.isoformat(), reason, *_output_row(header, email_col, "", moment, row)[2:]]
        for index, (reason, moment, row) in enumerate(selection.apart, start=1)
    ]

    output_dir.mkdir(parents=True)
    _write_rows(output_dir / "respuestas.csv", columns, included_rows)
    if apart_rows:
        _write_rows(output_dir / "aparte.csv", [CODE_COLUMN, ISO_TIME_COLUMN, REASON_COLUMN, *columns[2:]], apart_rows)
    args.tabla_codigos.parent.mkdir(parents=True, exist_ok=True)
    _write_rows(args.tabla_codigos, ["correo", CODE_COLUMN, ISO_TIME_COLUMN], codes)

    record = {
        "protocolo": PROTOCOL_VERSION,
        "commit_paquete": PACKAGE_COMMIT,
        "fuente_formulario_sha256": arf.form_sha256(args.form),
        "corte": cutoff.isoformat(),
        "csv_original_sha256": sha256(args.csv),
        "invitados": invited_count,
        "verificacion_invitados": check,
        **{key: selection.counts.get(key, 0) for key in (
            "envios", "despues_del_corte", "correo_desconocido", "envios_repetidos_descartados",
            "sin_consentimiento", "no_elegibles", "incluidos",
        )},
        "aparte": len(apart_rows),
        "elegibilidad_corregida": [moment.isoformat() for moment in selection.fixed],
        "codigos": [row[0] for row in included_rows],
        "reglas": "ARCHITECTURE_REVIEW_PROTOCOL.md §3, §5 (paso 6) y §11 (orden por la marca de tiempo del envío que cuenta).",
        "nota": "La tabla correo–código, la lista de invitados y el CSV original quedan fuera del repositorio (§8).",
    }
    (output_dir / "registro.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return record


# ------------------------------------------------------------------ análisis §6.1 y §6.2
def self_assessment(commit: str) -> Dict[str, str]:
    """Estado C/CP/NC de cada requisito en la autoevaluación del *commit* congelado."""
    text = subprocess.run(
        ["git", "-C", str(REPO), "show", f"{commit}:{SELF_ASSESSMENT}"], check=True, capture_output=True, text=True
    ).stdout
    return parse_self_assessment(text)


def parse_self_assessment(text: str) -> Dict[str, str]:
    statuses: Dict[str, str] = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not cells[0].startswith("**"):
            continue
        requirement = cells[0].strip("*")
        status = next((cell.strip("*") for cell in cells[1:] if cell.strip("*") in STATUSES), None)
        if status:
            statuses[requirement] = status
    return statuses


def checklist_columns_from_form(form: Mapping[str, Any]) -> Dict[str, str]:
    """Título de la columna de cada requisito: Google la titula «<cuadrícula> [<fila>]»."""
    return {
        row["id"]: f"{arf.CHECKLIST_PREFIX} {group['titulo']} [{arf.grid_row(row)}]"
        for group in form["lista_verificacion"]["grupos"]
        for row in group["filas"]
    }


def checklist_columns(header: Sequence[str], form: Mapping[str, Any]) -> Dict[str, str]:
    columns = checklist_columns_from_form(form)
    missing = [rid for rid, title in columns.items() if title not in header]
    if missing:
        raise ResponsesError(f"Faltan las columnas de los requisitos {', '.join(missing)}.")
    return columns


def scenario_column(header: Sequence[str], scenario_id: str, key: str) -> str:
    prefix = f"[{scenario_id} · {key}]"
    found = [column for column in header if column.startswith(prefix)]
    if len(found) != 1:
        raise ResponsesError(f"Se esperaba una columna {prefix}; se encontraron {len(found)}.")
    return found[0]


def analyze(args: argparse.Namespace) -> Dict[str, Any]:
    form = arf.load_form(args.form)
    header, rows = read_csv(args.respuestas)
    statuses = self_assessment(args.commit)
    columns = checklist_columns(header, form)
    missing = [rid for rid in columns if rid not in statuses]
    if missing:
        raise ResponsesError(f"La autoevaluación no da estado a: {', '.join(missing)}.")
    codes = [row[CODE_COLUMN] for row in rows]

    scenarios = []
    for scenario in form["escenarios"]["lista"]:
        cols = {key: scenario_column(header, scenario["id"], key) for key in arf.SCENARIO_KEYS}
        scenarios.append(
            {
                "id": scenario["id"],
                "titulo": scenario["titulo"],
                "por_evaluador": {
                    row[CODE_COLUMN]: {key: row[cols[key]].strip() for key in arf.SCENARIO_KEYS} for row in rows
                },
            }
        )

    requirements = []
    for rid, column in columns.items():
        ratings = {row[CODE_COLUMN]: row[column].strip() for row in rows}
        matches = sum(1 for value in ratings.values() if value == statuses[rid])
        requirements.append({"id": rid, "autoevaluacion": statuses[rid], "evaluadores": ratings, "coinciden": matches})
    agreement = Counter(
        "todos" if r["coinciden"] == len(codes) else "ninguno" if r["coinciden"] == 0 else "algunos" for r in requirements
    )
    evidence_cols = [f"{arf.CHECKLIST_PREFIX} {form['lista_verificacion'][k]['pregunta']}" for k in ("evidencia_cp_nc", "evidencia_c")]
    closing = [q["titulo"] for q in form["cierre"]["preguntas"]]
    profile = [q["titulo"] for q in form["perfil"]["preguntas"]]
    result = {
        "codigos": codes,
        "commit_autoevaluacion": args.commit,
        "escenarios": scenarios,
        "requisitos": requirements,
        "acuerdo": {key: agreement.get(key, 0) for key in ("todos", "algunos", "ninguno")},
        "perfil": {row[CODE_COLUMN]: {q: row.get(q, "").strip() for q in profile} for row in rows},
        "evidencia": {row[CODE_COLUMN]: {c: row.get(c, "").strip() for c in evidence_cols} for row in rows},
        "cierre": {row[CODE_COLUMN]: {q: row.get(q, "").strip() for q in closing} for row in rows},
    }
    if args.output:
        if args.output.exists():
            raise ResponsesError(f"{args.output} ya existe; el análisis va en un archivo nuevo.")
        args.output.write_text(render_report(result, args.respuestas), encoding="utf-8")
    return result


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\r", "").replace("\n", "<br>")


def render_report(result: Mapping[str, Any], source: Path) -> str:
    codes = result["codigos"]
    lines = [
        "# Revisión externa de la arquitectura: resumen descriptivo",
        "",
        f"Generado por `scripts/architecture_review_responses.py analizar` desde `{source.name}` (*n* = {len(codes)}). "
        f"Autoevaluación leída del *commit* `{result['commit_autoevaluacion']}`. Descriptivo, sin coeficientes de acuerdo "
        "(protocolo §2). La agrupación de riesgos y la respuesta del equipo (§6.1, puntos 2 a 4) no son parte de este "
        "archivo.",
        "",
        "## Perfil",
        "",
    ]
    profile_questions = list(next(iter(result["perfil"].values())).keys()) if codes else []
    lines += ["| Código | " + " | ".join(profile_questions) + " |", "| :--- |" + " :--- |" * len(profile_questions)]
    for code in codes:
        lines.append(f"| {code} | " + " | ".join(_cell(result["perfil"][code][q]) for q in profile_questions) + " |")

    lines += ["", "## Parte 1: escenarios", "", "| Escenario | " + " | ".join(codes) + " |", "| :--- |" + " :--- |" * len(codes)]
    for scenario in result["escenarios"]:
        cells = []
        for code in codes:
            answer = scenario["por_evaluador"][code]
            cells.append(f"{answer['juicio']} · {answer['severidad'].split(':')[0]} · confianza {answer['confianza'].lower()}")
        lines.append(f"| {scenario['id']} | " + " | ".join(cells) + " |")
    undetermined = [
        f"{s['id']} ({code})" for s in result["escenarios"] for code in codes if s["por_evaluador"][code]["juicio"] == CANNOT_DETERMINE
    ]
    lines += ["", f"«No puedo determinarlo» (cuenta como problema de la DA, §6.1): {', '.join(undetermined) or 'ninguno'}."]
    for scenario in result["escenarios"]:
        lines += ["", f"### {scenario['id']}. {scenario['titulo']}", ""]
        for code in codes:
            lines.append(f"- **{code}:** {_cell(scenario['por_evaluador'][code]['respuesta'])}")

    agreement = result["acuerdo"]
    lines += [
        "",
        "## Parte 2: lista ISO 42010",
        "",
        f"Requisitos que coinciden con la autoevaluación en todos los evaluadores: {agreement['todos']}; en algunos: "
        f"{agreement['algunos']}; en ninguno: {agreement['ninguno']} (de {len(result['requisitos'])}).",
        "",
        "| Requisito | Autoevaluación | " + " | ".join(codes) + " |",
        "| :--- | :---: |" + " :---: |" * len(codes),
    ]
    for requirement in result["requisitos"]:
        marks = [
            value if value == requirement["autoevaluacion"] else f"**{value or '—'}**"
            for value in (requirement["evaluadores"][code] for code in codes)
        ]
        lines.append(f"| {requirement['id']} | {requirement['autoevaluacion']} | " + " | ".join(marks) + " |")
    lines += ["", "En negrita, el estado que no coincide con la autoevaluación.", "", "### Evidencia citada", ""]
    for code in codes:
        for question, answer in result["evidencia"][code].items():
            lines.append(f"- **{code}**, {question.removeprefix(arf.CHECKLIST_PREFIX).strip()}: {_cell(answer) or '—'}")

    lines += ["", "## Parte 3: preguntas abiertas", ""]
    for code in codes:
        for question, answer in result["cierre"][code].items():
            lines.append(f"- **{code}**, {question}: {_cell(answer) or '—'}")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ CLI
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--form", type=Path, default=arf.DEFAULT_FORM, help="Fuente del formulario (JSON).")
    sub = parser.add_subparsers(dest="command", required=True)
    pse = sub.add_parser("seudonimizar", help="Paso 6: aplica la §3, asigna EA y quita el correo.")
    pse.add_argument("--csv", type=Path, required=True, help="CSV descargado de Google Forms (fuera del repositorio).")
    pse.add_argument("--invitados", type=Path, help="CSV con una columna «correo» (fuera del repositorio).")
    pse.add_argument("--confirmado-por-autor", type=int, metavar="N",
                     help="Sin lista: el autor confirma que los envíos son de las N personas invitadas.")
    pse.add_argument("--tabla-codigos", type=Path, required=True, help="Archivo nuevo, fuera del repositorio, para la tabla correo–código.")
    pse.add_argument("--output-dir", type=Path, required=True, help="Carpeta nueva en data/results/.")
    pse.add_argument("--corte", default=DEFAULT_CUTOFF, help="Fecha y hora de corte, ISO 8601 con zona.")
    pse.add_argument("--alias", action="append", default=[], help="correo_del_formulario=correo_de_la_lista (repetible).")
    pse.add_argument("--aparte-desconocidos", action="store_true", help="Informa aparte los correos fuera de la lista.")
    pse.add_argument("--corregir-elegibilidad", action="append", default=[], metavar="MARCA",
                     help="Marca temporal ISO de un envío que se declaró participante del diseño y no lo fue (repetible).")
    ana = sub.add_parser("analizar", help="§6.1 y §6.2: resumen descriptivo y comparación con la autoevaluación.")
    ana.add_argument("--respuestas", type=Path, required=True, help="respuestas.csv de seudonimizar.")
    ana.add_argument("--commit", default=PACKAGE_COMMIT, help="Commit del que se lee la autoevaluación.")
    ana.add_argument("--output", type=Path, help="Informe Markdown nuevo.")
    args = parser.parse_args(argv)
    try:
        result = pseudonymize(args) if args.command == "seudonimizar" else analyze(args)
    except ResponsesError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if args.command == "seudonimizar":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"n": len(result["codigos"]), "acuerdo": result["acuerdo"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

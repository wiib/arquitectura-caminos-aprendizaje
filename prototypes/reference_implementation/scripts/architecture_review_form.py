#!/usr/bin/env python3
"""
Formulario de Google de la revisión externa de la arquitectura (ARCHITECTURE_REVIEW_PROTOCOL.md v0.2, B-07).

La fuente es ``thesis/ARCHITECTURE_REVIEW_FORM.json``. De ella salen dos cosas, sin llamadas a modelos:

1. ``generate``: escribe ``formulario.gs``, un Apps Script que crea el formulario en script.google.com, con los enlaces
   apuntando al sitio de la revisión (``review_site_export.py``, exportado desde el *commit* congelado), y un
   ``manifest.json`` con el *commit*, el sitio y el SHA-256 de la fuente.
2. ``instrument``: escribe la versión legible del instrumento (``thesis/ARCHITECTURE_REVIEW_INSTRUMENT.md``), con
   enlaces relativos. Ese archivo no se edita a mano: se cambia la fuente y se vuelve a generar.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/architecture_review_form.py generate --commit <sha> \
        --site-url https://<sitio> --fecha-limite "1 de diciembre de 2026, 23:59" --output-dir <carpeta nueva>
    ../../.venv/bin/python scripts/architecture_review_form.py instrument
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from review_site_export import included  # noqa: E402

REPO = ROOT.parents[1]
DEFAULT_FORM = REPO / "thesis" / "ARCHITECTURE_REVIEW_FORM.json"
DEFAULT_INSTRUMENT = REPO / "thesis" / "ARCHITECTURE_REVIEW_INSTRUMENT.md"
SITE_URL_PATTERN = re.compile(r"^https://[A-Za-z0-9.-]+(?:/[^\s]*)?$")
COMMIT_PATTERN = re.compile(r"^[0-9a-f]{7,40}$")
PENDING = "________"
TRIAL_PREFIX = "[PRUEBA] "
TRIAL_NOTE = "Formulario de prueba para revisar el instrumento. No es el formulario de la revisión: sus respuestas no se usan."
# Prefijos de los títulos: identifican cada respuesta en el CSV que exporta Google Forms.
SCENARIO_KEYS = ("juicio", "respuesta", "severidad", "confianza")
CHECKLIST_PREFIX = "[42010]"


class FormError(ValueError):
    """La fuente o los argumentos no permiten construir el formulario."""


# ------------------------------------------------------------------ fuente
def load_form(path: Path) -> Dict[str, Any]:
    form = json.loads(path.read_text(encoding="utf-8"))
    validate_form(form)
    return form


def validate_form(form: Mapping[str, Any]) -> None:
    scenarios = form["escenarios"]["lista"]
    ids = [scenario["id"] for scenario in scenarios]
    if len(ids) != len(set(ids)):
        raise FormError("Hay escenarios con el mismo ID.")
    rows = [row["id"] for group in form["lista_verificacion"]["grupos"] for row in group["filas"]]
    if len(rows) != len(set(rows)):
        raise FormError("Hay requisitos de la lista de verificación con el mismo ID.")
    missing = [path for path in document_paths(form) if not (REPO / path).exists()]
    if missing:
        raise FormError(f"Documentos que no existen en el repositorio: {', '.join(missing)}.")
    withheld = [path for path in document_paths(form) if not path.startswith("docs/") or not included(path)]
    if withheld:
        raise FormError(f"Documentos que el sitio de la revisión no publica: {', '.join(withheld)}.")


def document_paths(form: Mapping[str, Any]) -> List[str]:
    paths = [doc["ruta"] for doc in form["resumen"]["documentos"]]
    for scenario in form["escenarios"]["lista"]:
        paths.extend(doc["ruta"] for doc in scenario["documentos"])
    return paths


def form_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ------------------------------------------------------------------ texto común a las dos salidas
Linker = Callable[[str], str]


def site_linker(site_url: str) -> Linker:
    """Página del sitio MkDocs (``use_directory_urls``): ``docs/a/b.md`` → ``<sitio>/a/b/``; una carpeta, a su índice."""

    def link(path: str) -> str:
        route = path[len("docs/"):]
        route = route[: -len(".md")] if route.endswith(".md") else route.rstrip("/")
        return f"{site_url.rstrip('/')}/{route}/"

    return link


def relative_linker(path: str) -> str:
    """Enlace relativo desde ``thesis/``, donde vive el instrumento legible."""
    return f"../{path}"


def fill(text: str, values: Mapping[str, str]) -> str:
    return text.format(**values)


def placeholder_values(form: Mapping[str, Any], commit: str, deadline: str, link: Linker) -> Dict[str, str]:
    return {**form["textos"], "commit": commit, "fecha_limite": deadline, "url_da": link("docs/00_architecture_description.md")}


def scenario_text(scenario: Mapping[str, Any], link: Linker, markdown: bool) -> str:
    docs = [
        f"[{doc['titulo']}]({link(doc['ruta'])})" if markdown else f"• {doc['titulo']}: {link(doc['ruta'])}"
        for doc in scenario["documentos"]
    ]
    joiner = ", " if markdown else "\n"
    return "\n".join(
        (
            f"Situación: {scenario['situacion']}",
            "",
            f"Respuesta esperada: {scenario['respuesta_esperada']}",
            "",
            "Documentos sugeridos:" + (" " if markdown else "\n") + joiner.join(docs),
        )
    )


def scenario_title(scenario: Mapping[str, Any], key: str, question: str) -> str:
    return f"[{scenario['id']} · {key}] {question}"


def grid_row(row: Mapping[str, str]) -> str:
    return f"{row['id']} · {row['texto']}"


# ------------------------------------------------------------------ especificación del formulario
def form_spec(form: Mapping[str, Any], commit: str, deadline: str, site_url: str, trial: bool = False) -> Dict[str, Any]:
    link = site_linker(site_url)
    values = placeholder_values(form, commit, deadline, link)
    items: List[Dict[str, Any]] = []

    consent = form["consentimiento"]
    items.append({"tipo": "informacion", "titulo": "Presentación", "texto": fill("\n".join(form["presentacion"]), values)})
    items.append({"tipo": "consentimiento", "titulo": consent["pregunta"], "ayuda": consent["texto"], "si": consent["si"], "no": consent["no"]})

    profile = form["perfil"]
    items.append({"tipo": "seccion", "titulo": profile["titulo"], "texto": profile["texto"]})
    items.extend(dict(question) for question in profile["preguntas"])

    summary = form["resumen"]
    docs = "\n".join(f"• {doc['titulo']}: {link(doc['ruta'])}" for doc in summary["documentos"])
    items.append({"tipo": "seccion", "titulo": summary["titulo"], "texto": "\n".join(summary["texto"]) + "\n\n" + docs})

    part1 = form["escenarios"]
    items.append({"tipo": "seccion", "titulo": part1["titulo"], "texto": "\n\n".join(part1["instrucciones"])})
    for index, scenario in enumerate(part1["lista"]):
        page = {"tipo": "seccion", "titulo": f"{scenario['id']}. {scenario['titulo']}", "texto": scenario_text(scenario, link, markdown=False)}
        # La primera página de escenario reemplaza a la de instrucciones: se unen para no añadir un clic.
        if index == 0:
            items[-1] = {**page, "texto": items[-1]["texto"] + "\n\n" + page["texto"], "titulo": f"{part1['titulo']} — {page['titulo']}"}
        else:
            items.append(page)
        for key in SCENARIO_KEYS:
            spec = part1[key]
            title = scenario_title(scenario, key, spec["pregunta"])
            if key == "respuesta":
                items.append({"tipo": "parrafo", "titulo": title, "ayuda": spec["ayuda"], "obligatorio": True})
            else:
                items.append({"tipo": "opcion", "titulo": title, "opciones": list(spec["opciones"]), "obligatorio": True})

    checklist = form["lista_verificacion"]
    items.append({"tipo": "seccion", "titulo": checklist["titulo"], "texto": fill("\n\n".join(checklist["instrucciones"]), values)})
    for group in checklist["grupos"]:
        items.append(
            {
                "tipo": "cuadricula",
                "titulo": f"{CHECKLIST_PREFIX} {group['titulo']}",
                "filas": [grid_row(row) for row in group["filas"]],
                "columnas": list(checklist["columnas"]),
                "obligatorio": True,
            }
        )
    for key in ("evidencia_cp_nc", "evidencia_c"):
        spec = checklist[key]
        items.append({"tipo": "parrafo", "titulo": f"{CHECKLIST_PREFIX} {spec['pregunta']}", "ayuda": spec["ayuda"], "obligatorio": True})

    closing = form["cierre"]
    items.append({"tipo": "seccion", "titulo": closing["titulo"], "texto": ""})
    items.extend(dict(question) for question in closing["preguntas"])

    description = f"Versión {form['version']} del instrumento · repositorio en el commit {commit}"
    return {
        "titulo": f"{TRIAL_PREFIX}{form['titulo']}" if trial else form["titulo"],
        "descripcion": f"{TRIAL_NOTE}\n\n{description}" if trial else description,
        "confirmacion": form["confirmacion"],
        "items": items,
    }


APPS_SCRIPT = """// Generado por scripts/architecture_review_form.py (B-07). No se edita a mano: se vuelve a generar.
//
// 1. En script.google.com, cree un proyecto, pegue este archivo y ejecute crearFormulario.
// 2. Copie del registro de ejecución el enlace para responder y el de edición.
// 3. Envíe el enlace para responder a cada evaluador invitado, al correo que anotó en la lista de invitados.

const ESPECIFICACION = __ESPECIFICACION__;

function crearFormulario() {
  const spec = ESPECIFICACION;
  const form = FormApp.create(spec.titulo)
    .setDescription(spec.descripcion)
    .setCollectEmail(true)
    .setProgressBar(true)
    .setAllowResponseEdits(false)
    .setShowLinkToRespondAgain(false)
    .setPublishingSummary(false)
    .setConfirmationMessage(spec.confirmacion);
  spec.items.forEach(function (item) { agregarItem(form, item); });
  Logger.log("Responder: " + form.getPublishedUrl());
  Logger.log("Editar: " + form.getEditUrl());
}

function agregarItem(form, item) {
  switch (item.tipo) {
    case "seccion":
      form.addPageBreakItem().setTitle(item.titulo).setHelpText(item.texto);
      break;
    case "informacion":
      form.addSectionHeaderItem().setTitle(item.titulo).setHelpText(item.texto);
      break;
    case "consentimiento": {
      const consentimiento = form.addMultipleChoiceItem().setTitle(item.titulo).setHelpText(item.ayuda).setRequired(true);
      consentimiento.setChoices([
        consentimiento.createChoice(item.si, FormApp.PageNavigationType.CONTINUE),
        consentimiento.createChoice(item.no, FormApp.PageNavigationType.SUBMIT),
      ]);
      break;
    }
    case "corto": {
      const corto = form.addTextItem().setTitle(item.titulo).setRequired(item.obligatorio);
      if (item.ayuda) { corto.setHelpText(item.ayuda); }
      if (item.patron) {
        corto.setValidation(FormApp.createTextValidation().setHelpText(item.error)
          .requireTextMatchesPattern(item.patron).build());
      }
      break;
    }
    case "numero":
      form.addTextItem().setTitle(item.titulo).setRequired(item.obligatorio)
        .setValidation(FormApp.createTextValidation().setHelpText("Escriba un número de minutos.")
          .requireNumberGreaterThan(0).build());
      break;
    case "opcion": {
      const opcion = form.addMultipleChoiceItem().setTitle(item.titulo).setChoiceValues(item.opciones)
        .setRequired(item.obligatorio);
      if (item.ayuda) { opcion.setHelpText(item.ayuda); }
      break;
    }
    case "casillas": {
      const casillas = form.addCheckboxItem().setTitle(item.titulo).setChoiceValues(item.opciones)
        .setRequired(item.obligatorio);
      if (item.ayuda) { casillas.setHelpText(item.ayuda); }
      break;
    }
    case "parrafo": {
      const parrafo = form.addParagraphTextItem().setTitle(item.titulo).setRequired(item.obligatorio);
      if (item.ayuda) { parrafo.setHelpText(item.ayuda); }
      break;
    }
    case "cuadricula":
      form.addGridItem().setTitle(item.titulo).setRows(item.filas).setColumns(item.columnas)
        .setRequired(item.obligatorio);
      break;
    default:
      throw new Error("Tipo de ítem desconocido: " + item.tipo);
  }
}
"""


def apps_script(spec: Mapping[str, Any]) -> str:
    return APPS_SCRIPT.replace("__ESPECIFICACION__", json.dumps(spec, ensure_ascii=False, indent=1))


# ------------------------------------------------------------------ instrumento legible
def _options(options: Sequence[str]) -> str:
    return " / ".join(options)


def render_instrument(form: Mapping[str, Any]) -> str:
    values = placeholder_values(form, f"`{PENDING}`", f"`{PENDING}`", relative_linker)
    part1, checklist, closing = form["escenarios"], form["lista_verificacion"], form["cierre"]
    lines: List[str] = [
        "# Instrumento de Revisión Externa de la Arquitectura",
        "",
        f"- **Versión:** {form['version']}, para el [protocolo](ARCHITECTURE_REVIEW_PROTOCOL.md) v{form['version']}. "
        "Su estado (borrador o congelado) y el *commit* del paquete son los del protocolo.",
        "- **Formato:** un formulario de Google. Este archivo es su versión legible y **no se edita a mano**: se genera "
        "desde [`ARCHITECTURE_REVIEW_FORM.json`](ARCHITECTURE_REVIEW_FORM.json) con "
        "`prototypes/reference_implementation/scripts/architecture_review_form.py instrument`. El mismo script genera "
        "el Apps Script del formulario (`generate`), con los enlaces en el *commit* congelado.",
        "- **Tipos de pregunta:** *opción* (una respuesta), *casillas* (varias), *párrafo* y *corto* (texto), "
        "*cuadrícula* (una opción por fila). Todas son obligatorias salvo las marcadas como opcionales.",
        "- **Correo:** lo recoge Google con la opción «Recopilar direcciones de correo electrónico» del formulario "
        "(el evaluador lo escribe; no necesita iniciar sesión). No es una pregunta del instrumento.",
        "",
        "---",
        "",
        "## Presentación",
        "",
        fill("\n".join(form["presentacion"]), values),
        "",
        f"**{form['consentimiento']['pregunta']}** (*opción*: {form['consentimiento']['si']} / "
        f"{form['consentimiento']['no']}; «{form['consentimiento']['no']}» envía el formulario sin más preguntas)",
        "",
        form["consentimiento"]["texto"],
        "",
        f"## {form['perfil']['titulo']}",
        "",
        form["perfil"]["texto"],
        "",
    ]
    for number, question in enumerate(form["perfil"]["preguntas"], start=1):
        lines.append(_question_line(number, question))
    lines += ["", f"## {form['resumen']['titulo']}", "", "\n".join(form["resumen"]["texto"]), ""]
    lines += [f"- [{doc['titulo']}]({relative_linker(doc['ruta'])})" for doc in form["resumen"]["documentos"]]
    lines += ["", f"## {part1['titulo']}", "", "\n\n".join(part1["instrucciones"]), "", "Para cada escenario:", ""]
    lines += [
        f"1. **{part1['juicio']['pregunta']}** (*opción*: {_options(part1['juicio']['opciones'])})",
        f"2. **{part1['respuesta']['pregunta']}** (*párrafo*). {part1['respuesta']['ayuda']}",
        f"3. **{part1['severidad']['pregunta']}** (*opción*: {_options(part1['severidad']['opciones'])})",
        f"4. **{part1['confianza']['pregunta']}** (*opción*: {_options(part1['confianza']['opciones'])})",
    ]
    for scenario in part1["lista"]:
        lines += ["", f"### {scenario['id']}. {scenario['titulo']}", ""]
        # Las líneas internas (sucesos numerados) quedan como sublista del punto.
        lines += [f"- {line}".replace("\n", "\n  ") for line in scenario_text(scenario, relative_linker, markdown=True).split("\n\n")]
    lines += ["", f"## {checklist['titulo']}", "", fill("\n\n".join(checklist["instrucciones"]), values)]
    for group in checklist["grupos"]:
        lines += ["", f"### {group['titulo']}", "", f"*Cuadrícula*, columnas {_options(checklist['columnas'])}.", ""]
        lines += ["| ID | Requisito (paráfrasis) |", "| :--- | :--- |"]
        lines += [f"| **{row['id']}** | {row['texto']} |" for row in group["filas"]]
    lines += ["", "### Evidencia", ""]
    for number, key in enumerate(("evidencia_cp_nc", "evidencia_c"), start=1):
        spec = checklist[key]
        lines.append(f"{number}. **{spec['pregunta']}** (*párrafo*). {spec['ayuda']}")
    lines += ["", f"## {closing['titulo']}", ""]
    for number, question in enumerate(closing["preguntas"], start=1):
        lines.append(_question_line(number, question))
    lines += ["", f"Mensaje al enviar: «{form['confirmacion']}»", ""]
    return "\n".join(lines)


TYPE_NAMES = {"corto": "corto", "opcion": "opción", "casillas": "casillas", "parrafo": "párrafo", "numero": "corto, un número"}


def _question_line(number: int, question: Mapping[str, Any]) -> str:
    detail = TYPE_NAMES[question["tipo"]]
    if question.get("opciones"):
        detail += ": " + _options(question["opciones"])
    if not question.get("obligatorio", True):
        detail += "; opcional"
    help_text = f" {question['ayuda']}" if question.get("ayuda") else ""
    return f"{number}. **{question['titulo']}** (*{detail}*).{help_text}"


# ------------------------------------------------------------------ órdenes
def generate(args: argparse.Namespace) -> Dict[str, Any]:
    if not COMMIT_PATTERN.match(args.commit):
        raise FormError(f"El commit debe ser un hash en hexadecimal (7 a 40 caracteres): {args.commit}.")
    if not SITE_URL_PATTERN.match(args.site_url):
        raise FormError(f"El sitio debe ser una URL https: {args.site_url}.")
    if not args.fecha_limite.strip():
        raise FormError("Falta la fecha límite.")
    if args.output_dir.exists():
        raise FormError(f"{args.output_dir} ya existe; cada generación va a un directorio nuevo.")
    form = load_form(args.form)
    spec = form_spec(form, args.commit, args.fecha_limite, args.site_url, trial=args.prueba)
    args.output_dir.mkdir(parents=True)
    (args.output_dir / "formulario.gs").write_text(apps_script(spec), encoding="utf-8")
    manifest = {"version": form["version"], "commit": args.commit, "sitio": args.site_url, "prueba": args.prueba, "fuente_sha256": form_sha256(args.form), "items": len(spec["items"])}
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def instrument(args: argparse.Namespace) -> Dict[str, Any]:
    form = load_form(args.form)
    args.output.write_text(render_instrument(form), encoding="utf-8")
    return {"version": form["version"], "salida": str(args.output)}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--form", type=Path, default=DEFAULT_FORM, help="Fuente del formulario (JSON).")
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate", help="Escribe el Apps Script del formulario.")
    gen.add_argument("--commit", required=True, help="Commit congelado del paquete, del que se exportó el sitio.")
    gen.add_argument("--fecha-limite", required=True, help="Fecha límite, tal como la leerá el evaluador.")
    gen.add_argument("--output-dir", type=Path, required=True, help="Directorio nuevo para formulario.gs y manifest.json.")
    gen.add_argument("--site-url", required=True, help="URL https del sitio de la revisión (exportado desde --commit).")
    gen.add_argument("--prueba", action="store_true", help="Marca el formulario como prueba en el título y la descripción.")
    ins = sub.add_parser("instrument", help="Escribe la versión legible del instrumento.")
    ins.add_argument("--output", type=Path, default=DEFAULT_INSTRUMENT)
    args = parser.parse_args(argv)
    try:
        result = generate(args) if args.command == "generate" else instrument(args)
    except FormError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

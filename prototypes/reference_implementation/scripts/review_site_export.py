#!/usr/bin/env python3
"""
Sitio de documentación para la revisión externa de la arquitectura (B-07, protocolo v0.4, `RA-D3`).

``export`` copia ``docs/`` tal como está en un *commit* a un directorio de sitio MkDocs y le aplica la edición del
sitio (``thesis/REVIEW_SITE_EDITION.json``, leída del mismo *commit*):

1. quita la autoevaluación (``docs/09_evaluation/``), los scripts, los documentos de trabajo (``PLAN-*``, ``FINDINGS-*``)
   y lo que la edición excluye;
2. aplica los cambios exactos de cada documento (cada uno debe aparecer una sola vez) y quita o reemplaza las
   secciones listadas;
3. quita las referencias a lo que no se publica: las líneas de cabecera y los puntos de lista que solo remiten a ello,
   y los paréntesis que solo lo citan; cualquier otra referencia hace fallar la exportación;
4. cambia los códigos de interesados (``STK-xx``) por sus nombres cortos (y agrega un recuadro «En breve» si la
   edición lo da);
5. comprueba que no quede ninguna frase prohibida por la edición (autores, tutor, estados de aprobación).

También escribe la portada (guía de lectura con las secciones de la edición y resumen, desde el formulario), el menú, ``mkdocs.yml``, la hoja de estilo,
``requirements.txt``, ``build.sh``, ``.do/app.yaml``, ``robots.txt`` y ``FUENTE.json``. No construye el HTML: eso lo
hace ``build.sh`` en el repositorio del sitio. Sin llamadas a modelos.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/review_site_export.py export --commit <sha> --site-dir <repositorio del sitio>
    ../../.venv/bin/python scripts/review_site_export.py check --commit <sha> --edicion <json>   # lista pendientes
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
SOURCE_REPOSITORY = "wiib/ArquitecturaCaminosAprendizaje"
SITE_REPOSITORY = "wiib/revision-arquitectura"
SITE_DOMAIN = "revision-arquitectura.wiib.me"
SITE_NAME = "Revisión externa de la arquitectura"
FORM_SOURCE = "thesis/ARCHITECTURE_REVIEW_FORM.json"
EDITION_SOURCE = "thesis/REVIEW_SITE_EDITION.json"
EXCLUDED_DIRS = ("docs/09_evaluation/",)
EXCLUDED_SUFFIXES = (".py",)
EXCLUDED_PREFIXES = ("PLAN-", "FINDINGS-")
MARKER = "FUENTE.json"
# Marca interna de una referencia a algo que no se publica; nunca llega al sitio (la exportación falla si queda una).
OPEN, CLOSE = "\u27e6", "\u27e7"
SENTINEL = re.compile(OPEN + "[^" + CLOSE + "]*" + CLOSE)
HEADER_FIELD = re.compile(r"^[*-] \*\*(?P<field>[^*:]+):\*\*\s*(?P<value>.*)$")
LIST_ITEM = re.compile(r"^(?P<indent>\s*)(?:[*-]|\d+\.) ")
# Lo que queda de una línea al quitarle las referencias y que no cuenta como contenido propio: códigos entre
# comillas invertidas, secciones (§2.7), versiones (v1.0) y palabras de enlace.
FILLER_STEPS = (
    re.compile(r"`[^`]*`"),
    re.compile(r"§\s*[\d.]+|\bv\d+(?:\.\d+)*\b"),
    re.compile(r"\b(?:y|e|o|a|al|de|del|la|el|los|las|en|con|ver|fuente|detalle|fases?|plan|hallazgos|referencias)\b", re.IGNORECASE),
)
LETTER = re.compile(r"[^\W\d_]")
STAKEHOLDER_DEFINITION = re.compile(r"^\| \*\*STK-\d+\*\* \|")
STAKEHOLDER_ROW = re.compile(r"^\| \*\*STK-(\d+): ([^*]+)\*\* \|", re.MULTILINE)
# [texto](destino "título") o ![alt](destino). El texto admite un nivel de corchetes (p. ej. `[`código`]`).
LINK = re.compile(r"(?P<bang>!?)\[(?P<text>(?:[^\[\]]|\[[^\[\]]*\])*)\]\((?P<target>[^)\s]+)(?P<title>\s+\"[^\"]*\")?\)")
EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|#|/)", re.IGNORECASE)
FENCE = re.compile(r"^\s*(```|~~~)")

MKDOCS_YML = """# Generado por scripts/review_site_export.py del repositorio de la tesis. No se edita a mano.
site_name: {site_name}
docs_dir: docs
site_dir: site
use_directory_urls: true
theme:
  name: material
  language: es
  custom_dir: overrides
  features:
    - navigation.indexes
    - navigation.top
    - search.highlight
    - toc.integrate
extra_css:
  - stylesheets/extra.css
markdown_extensions:
  - tables
  - admonition
  - attr_list
  - md_in_html
  - toc:
      permalink: true
  - pymdownx.arithmatex:
      generic: true
  - pymdownx.superfences:
      custom_fences:
        - name: mermaid
          class: mermaid
          format: !!python/name:pymdownx.superfences.fence_code_format
extra_javascript:
  - javascripts/mathjax.js
  - https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js
validation:
  links:
    not_found: warn
    anchors: info
"""

MATHJAX_JS = """window.MathJax = {
  tex: { inlineMath: [["\\\\(", "\\\\)"]], displayMath: [["\\\\[", "\\\\]"]], processEscapes: true, processEnvironments: true },
  options: { ignoreHtmlClass: ".*|", processHtmlClass: "arithmatex" }
};
document$.subscribe(() => { MathJax.typesetPromise(); });
"""

EXTRA_CSS = """/* Más ancho para las tablas largas; las celdas se ajustan en lugar de desplazarse. */
.md-grid { max-width: 100rem; }
.md-typeset table:not([class]) { display: table; width: 100%; font-size: .68rem; }
.md-typeset table:not([class]) td, .md-typeset table:not([class]) th { overflow-wrap: anywhere; }
.md-typeset__table { width: 100%; }
"""

OVERRIDE_HTML = """{% extends "base.html" %}
{% block extrahead %}
  <meta name="robots" content="noindex, nofollow">
{% endblock %}
"""

ROBOTS = "User-agent: *\nDisallow: /\n"

REQUIREMENTS = "mkdocs==1.6.1\nmkdocs-material==9.8.2\npymdown-extensions==13.1.2\n"

BUILD_SH = """#!/usr/bin/env bash
# Construye el HTML del sitio en site/. Se versiona site/ porque DigitalOcean lo sirve sin construir.
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/mkdocs build --clean
"""

APP_YAML = """# Especificación de DigitalOcean App Platform: sitio estático ya construido en site/.
name: revision-arquitectura
domains:
  - domain: {site_domain}
    type: PRIMARY
static_sites:
  - name: revision-arquitectura
    github:
      repo: {site_repository}
      branch: main
      deploy_on_push: true
    environment_slug: html
    source_dir: /
    output_dir: site
"""

GITIGNORE = ".venv/\n__pycache__/\n"


class ExportError(ValueError):
    """El *commit* o el directorio de destino no permiten exportar el sitio."""


# ------------------------------------------------------------------ git
def _git(*args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True)
    if result.returncode != 0:
        raise ExportError(f"git {' '.join(args)}: {result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout


def resolve_commit(commit: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        raise ExportError(f"El commit debe ser un hash en hexadecimal (7 a 40 caracteres): {commit}.")
    return _git("rev-parse", "--verify", f"{commit}^{{commit}}").decode().strip()


@functools.lru_cache(maxsize=1)
def _default_exclusions() -> Tuple[str, ...]:
    path = REPO / EDITION_SOURCE
    return tuple(json.loads(path.read_text(encoding="utf-8")).get("excluir", [])) if path.exists() else ()


def included(path: str, exclusions: Optional[Sequence[str]] = None) -> bool:
    """Si el sitio publica la ruta. Sin ``exclusions`` usa las de la edición del árbol de trabajo."""
    extra = tuple(_default_exclusions() if exclusions is None else exclusions)
    return not (
        path.startswith(EXCLUDED_DIRS + extra)
        or path in extra
        or path.endswith(EXCLUDED_SUFFIXES)
        or posixpath.basename(path).startswith(EXCLUDED_PREFIXES)
    )


def list_docs(commit: str, exclusions: Sequence[str]) -> List[str]:
    names = _git("ls-tree", "-r", "--name-only", commit, "--", "docs").decode("utf-8").splitlines()
    return sorted(name for name in names if included(name, exclusions))


def read_at(commit: str, path: str) -> bytes:
    return _git("show", f"{commit}:{path}")


# ------------------------------------------------------------------ enlaces
def directories(files: Iterable[str]) -> Set[str]:
    dirs: Set[str] = set()
    for name in files:
        parent = posixpath.dirname(name)
        while parent:
            dirs.add(parent)
            parent = posixpath.dirname(parent)
    return dirs


def rewrite_links(path: str, text: str, files: Set[str], dirs: Set[str], counts: Dict[str, int]) -> str:
    """Conserva los enlaces internos, apunta las carpetas a su índice y marca lo que no se publica (luego se quita)."""
    base = posixpath.dirname(path)

    def replace(match: "re.Match[str]") -> str:
        target = match.group("target")
        if EXTERNAL.match(target):
            return match.group(0)
        location, _, anchor = target.partition("#")
        resolved = posixpath.normpath(posixpath.join(base, location))
        if resolved in files:
            # Un destino que sale de docs/ y vuelve a entrar («../../docs/x») se rompe cuando docs/ es la raíz del sitio.
            relative = posixpath.relpath(resolved, base)
            if relative == location:
                return match.group(0)
            counts["normalizado"] += 1
            return f"{match.group('bang')}[{match.group('text')}]({relative}{'#' + anchor if anchor else ''}{match.group('title') or ''})"
        if resolved in dirs:
            counts["carpeta"] += 1
            new_target = location.rstrip("/") + "/index.md" + (f"#{anchor}" if anchor else "")
            return f"{match.group('bang')}[{match.group('text')}]({new_target}{match.group('title') or ''})"
        label = match.group("text") or location
        if match.group("bang"):
            counts["imagen"] += 1
        else:
            withheld = (resolved + "/").startswith(EXCLUDED_DIRS) or resolved.startswith(EXCLUDED_DIRS)
            counts["autoevaluacion" if withheld else "fuera"] += 1
        return f"{OPEN}{label}{CLOSE}"

    lines, inside = [], False
    for line in text.split("\n"):
        if FENCE.match(line):
            inside = not inside
            lines.append(line)
        else:
            lines.append(line if inside else LINK.sub(replace, line))
    return "\n".join(lines)


# ------------------------------------------------------------------ edición del sitio
def apply_changes(path: str, text: str, changes: Sequence[Mapping[str, str]]) -> str:
    """Cambios exactos de la edición, sobre el texto del repositorio; cada «de» debe aparecer una sola vez."""
    for change in changes:
        found = text.count(change["de"])
        if found != 1:
            raise ExportError(f"{path}: el cambio «{change['de'][:70]}» aparece {found} veces (debe ser 1).")
        text = text.replace(change["de"], change["a"])
    return text


def remove_sections(path: str, text: str, headings: Sequence[str], replacements: Optional[Mapping[str, str]] = None) -> str:
    """Quita cada sección (desde su título hasta el siguiente título de igual o mayor nivel) o la reemplaza entera."""
    lines = text.split("\n")
    for heading in [*headings, *(replacements or {})]:
        if heading not in lines:
            raise ExportError(f"{path}: no está la sección «{heading}».")
        start = lines.index(heading)
        level = len(heading) - len(heading.lstrip("#"))
        end = start + 1
        while end < len(lines) and not (lines[end].startswith("#") and len(lines[end]) - len(lines[end].lstrip("#")) <= level):
            end += 1
        new = (replacements or {}).get(heading)
        lines[start:end] = new.rstrip("\n").split("\n") + [""] if new is not None else []
    # Un separador «---» que queda al final del documento ya no separa nada.
    while lines and lines[-1].strip() in ("", "---"):
        lines.pop()
    return "\n".join(lines) + "\n"


def _only_references(text: str) -> bool:
    """La línea no dice nada propio fuera de las referencias a lo que no se publica."""
    if not SENTINEL.search(text):
        return False
    rest = SENTINEL.sub("", text)
    for step in FILLER_STEPS:
        rest = step.sub("", rest)
    return not LETTER.search(rest)


def _blocks(lines: List[str]) -> List[Tuple[int, int]]:
    """Rangos [inicio, fin) de cada punto de lista o campo de cabecera con sus líneas de continuación."""
    ranges, index = [], 0
    while index < len(lines):
        match = LIST_ITEM.match(lines[index])
        if not match:
            index += 1
            continue
        indent, end = len(match.group("indent")), index + 1
        while end < len(lines) and lines[end].strip() and not LIST_ITEM.match(lines[end]) and len(lines[end]) - len(lines[end].lstrip()) > indent:
            end += 1
        ranges.append((index, end))
        index = end
    return ranges


def drop_references(text: str, counts: Dict[str, int]) -> str:
    """Quita puntos de lista y campos de cabecera que solo remiten a lo que no se publica, y paréntesis que solo lo citan."""
    lines = text.split("\n")
    for start, end in reversed(_blocks(lines)):
        block = " ".join(lines[start:end])
        field = HEADER_FIELD.match(block)
        body = field.group("value") if field else LIST_ITEM.sub("", block, count=1)
        if field and field.group("field").strip() == "Fecha":
            lines[start:end] = []
            counts["cabeceras"] += 1
        elif _only_references(body):
            lines[start:end] = []
            counts["referencias_quitadas"] += 1
    text = "\n".join(lines)

    def parenthesis(match: "re.Match[str]") -> str:
        if _only_references(match.group(1)):
            counts["referencias_quitadas"] += 1
            return ""
        return match.group(0)

    return re.sub(r"\s*\(([^()]*" + OPEN + r"[^()]*)\)", parenthesis, text)


def stakeholder_names(text: str) -> Dict[str, str]:
    """Nombres cortos de la tabla de correspondencia de interesados (``| **STK-01: Docente** |``)."""
    return {f"STK-{number}": name.strip() for number, name in STAKEHOLDER_ROW.findall(text)}


def expand_stakeholders(text: str, names: Mapping[str, str]) -> str:
    if not names:
        return text
    code = "(" + "|".join(re.escape(key) for key in names) + ")"
    out = []
    for line in text.split("\n"):
        if STAKEHOLDER_DEFINITION.match(line):
            out.append(line)
            continue
        line = re.sub(r"\*\*" + code + r": ([^*]+)\*\*", r"**\2**", line)  # fila de la tabla de correspondencia
        line = re.sub(code + r" \(([^)]+)\)", lambda m: m.group(2)[:1].upper() + m.group(2)[1:], line)  # «STK-01 (docente)»
        line = re.sub(r" \(" + code + r"\)", "", line)  # «Estudiante (STK-02)»
        line = re.sub(code, lambda m: names[m.group(1)], line)
        out.append(line)
    return "\n".join(out)


def add_summary(text: str, bullets: Sequence[str]) -> str:
    """Recuadro «En breve» bajo el título principal."""
    if not bullets:
        return text
    box = ['!!! abstract "En breve"', ""] + [f"    - {bullet}" for bullet in bullets] + [""]
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line.startswith("# "):
            return "\n".join(lines[: index + 1] + [""] + box + lines[index + 1 :])
    return "\n".join(box + lines)


def violations(path: str, text: str, forbidden: Sequence[str]) -> List[str]:
    """Referencias que quedan a lo que no se publica y frases prohibidas por la edición (también en bloques de código)."""
    found = []
    patterns = [re.compile(pattern, re.IGNORECASE) for pattern in forbidden]
    for number, line in enumerate(text.split("\n"), start=1):
        clean = SENTINEL.sub(lambda m: m.group(0)[1:-1], line)
        if SENTINEL.search(line):
            found.append(f"{path}:{number}: referencia a material no publicado: {line.strip()[:160]}")
        for pattern in patterns:
            if pattern.search(clean):
                found.append(f"{path}:{number}: «{pattern.pattern}»: {clean.strip()[:160]}")
    return found


def load_edition(commit: str, edition_path: Optional[Path]) -> Tuple[Dict[str, object], bytes]:
    raw = edition_path.read_bytes() if edition_path else read_at(commit, EDITION_SOURCE)
    return json.loads(raw), raw


# ------------------------------------------------------------------ páginas generadas
def title_of(text: str, fallback: str) -> str:
    for line in text.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def index_page(directory: str, files: Sequence[str], titles: Mapping[str, str], dirs: Set[str], folder_titles: Optional[Mapping[str, str]] = None) -> str:
    names = folder_titles or {}
    name = names.get(directory, posixpath.basename(directory))
    pages = [f for f in files if posixpath.dirname(f) == directory and f.endswith(".md")]
    subdirs = sorted(d for d in dirs if posixpath.dirname(d) == directory and any(f.startswith(d + "/") and f.endswith(".md") for f in files))
    lines = [f"# {name}", ""]
    lines += [f"- [{titles[f]}]({posixpath.basename(f)})" for f in pages]
    lines += [f"- [{names.get(d, posixpath.basename(d))}]({posixpath.basename(d)}/index.md)" for d in subdirs]
    return "\n".join(lines) + "\n"


def _site_link(doc: Mapping[str, str]) -> str:
    route = doc["ruta"][len("docs/"):]
    target = route if route.endswith(".md") else route.rstrip("/") + "/index.md"
    return f"[{doc['titulo']}]({target})"


def home_page(form: Mapping[str, object], commit: str, guide: Optional[Mapping[str, Mapping[str, str]]] = None) -> str:
    """Portada: guía de lectura (documentos de cada escenario y, si la edición los da, las secciones) y resumen."""
    guide = guide or {}
    summary, scenarios = form["resumen"], form["escenarios"]  # type: ignore[index]
    lines = [
        f"# {SITE_NAME}",
        "",
        "Este sitio reúne la descripción arquitectónica (DA) del sistema para la revisión externa.",
        "",
        f"Versión de la documentación: commit `{commit[:7]}` del repositorio del proyecto.",
        "",
        "## Guía de lectura",
        "",
        "No hace falta leerlo todo. Para cada escenario, empiece por las secciones indicadas y siga los enlaces que necesite.",
        "",
        "| Para | Empiece por |",
        "| :--- | :--- |",
        "| Entender el sistema | La sección siguiente y la [identificación de la DA](00_architecture_description.md) |",
    ]
    for scenario in scenarios["lista"]:  # type: ignore[index]
        sections = guide.get(scenario["id"], {})
        docs = "; ".join(
            _site_link(doc) + (f" ({sections[doc['ruta']]})" if doc["ruta"] in sections else "") for doc in scenario["documentos"]
        )
        lines.append(f"| {scenario['id']}. {scenario['titulo']} | {docs} |")
    lines += [
        "| La lista de verificación ISO/IEC/IEEE 42010 | La tabla «Contenido de la DA» de la "
        "[identificación de la DA](00_architecture_description.md), que remite a cada elemento |",
        "",
        f"## {summary['titulo']}",  # type: ignore[index]
        "",
        "\n".join(summary["texto"]),  # type: ignore[index]
        "",
    ]
    lines += [f"- {_site_link(doc)}" for doc in summary["documentos"]]  # type: ignore[index]
    return "\n".join(lines) + "\n"


def nav_yaml(names: Sequence[str], titles: Mapping[str, str], folder_titles: Mapping[str, str], labels: Optional[Mapping[str, str]] = None) -> str:
    """Menú explícito: MkDocs nombra las secciones por la carpeta; aquí llevan los títulos cortos de la edición."""
    labels = labels or {}
    pages = [n for n in names if n.endswith(".md")]

    def section(directory: str, depth: int) -> List[str]:
        pad = "  " * depth
        lines = []
        index = f"{directory}/index.md"
        if index in titles:
            lines.append(f"{pad}- {index[len('docs/'):]}")
        for page in sorted(p for p in pages if posixpath.dirname(p) == directory and p != index):
            lines.append(f"{pad}- {json.dumps(labels.get(page, titles[page]), ensure_ascii=False)}: {page[len('docs/'):]}")
        subdirs = sorted({posixpath.dirname(p) for p in pages if posixpath.dirname(p).startswith(directory + "/")})
        for sub in [d for d in subdirs if posixpath.dirname(d) == directory]:
            label = folder_titles.get(sub, posixpath.basename(sub))
            lines.append(f"{pad}- {json.dumps(label, ensure_ascii=False)}:")
            lines += section(sub, depth + 1)
        return lines

    return "nav:\n  - Inicio: index.md\n" + "\n".join(section("docs", 1)) + "\n"


def site_readme(commit: str) -> str:
    return "\n".join(
        (
            f"# {SITE_NAME}",
            "",
            f"Sitio estático con la documentación arquitectónica de `{SOURCE_REPOSITORY}` en el commit `{commit}`, para",
            "la revisión externa (B-07). **No se edita a mano:** se regenera con",
            "`prototypes/reference_implementation/scripts/review_site_export.py export` en el repositorio de la tesis,",
            "se construye con `./build.sh` y se versiona `site/`, que DigitalOcean App Platform sirve tal cual",
            "(`.do/app.yaml`).",
            "",
            "No incluye `docs/09_evaluation/` (la autoevaluación), los scripts, los documentos de trabajo ni lo que excluye",
            "la edición del sitio (`thesis/REVIEW_SITE_EDITION.json`). `FUENTE.json` registra el commit, la edición y los",
            "cambios aplicados.",
            "",
        )
    )


# ------------------------------------------------------------------ exportación
def prepare_site_dir(site_dir: Path) -> None:
    """Solo se escribe en un directorio vacío, en un clon sin sitio o en uno que ya exportamos (tiene FUENTE.json)."""
    if site_dir.exists():
        managed = (site_dir / MARKER).exists()
        if (site_dir / "docs").exists() and not managed:
            raise ExportError(f"{site_dir} tiene docs/ pero no {MARKER}: no se sobrescribe un directorio ajeno.")
        for generated in ("docs", "site", "overrides"):
            if managed and (site_dir / generated).exists():
                shutil.rmtree(site_dir / generated)
    site_dir.mkdir(parents=True, exist_ok=True)


def render(commit: str, edition: Mapping[str, object]) -> Tuple[Dict[str, bytes], Dict[str, object], List[str]]:
    """Archivos del sitio bajo ``docs/`` (ruta → contenido), contadores y violaciones, sin escribir nada."""
    exclusions = list(edition.get("excluir", []))  # type: ignore[arg-type]
    documents: Mapping[str, Mapping[str, object]] = edition.get("documentos", {})  # type: ignore[assignment]
    forbidden: Sequence[str] = edition.get("prohibido", [])  # type: ignore[assignment]
    names = list_docs(commit, exclusions)
    guide: Mapping[str, Mapping[str, str]] = edition.get("guia", {})  # type: ignore[assignment]
    unknown = sorted((set(documents) | {path for sections in guide.values() for path in sections}) - set(names))
    if unknown:
        raise ExportError(f"La edición menciona documentos que el sitio no publica: {', '.join(unknown)}.")
    files = set(names)
    dirs = directories(names) - {"docs"}
    stakeholders = stakeholder_names(read_at(commit, "docs/02_iso42010_framework/01_stakeholders_and_concerns.md").decode("utf-8"))
    counts = {"carpeta": 0, "normalizado": 0, "imagen": 0, "autoevaluacion": 0, "fuera": 0, "cabeceras": 0, "referencias_quitadas": 0}
    out: Dict[str, bytes] = {}
    found: List[str] = []
    for name in names:
        data = read_at(commit, name)
        if not name.endswith(".md"):
            out[name] = data
            continue
        spec = documents.get(name, {})
        text = apply_changes(name, data.decode("utf-8"), spec.get("cambios", []))  # type: ignore[arg-type]
        text = remove_sections(name, text, spec.get("quitar_secciones", []), spec.get("reemplazar_secciones", {}))  # type: ignore[arg-type]
        text = rewrite_links(name, text, files, dirs, counts)
        text = drop_references(text, counts)
        text = expand_stakeholders(text, stakeholders)
        text = add_summary(text, spec.get("en_breve", []))  # type: ignore[arg-type]
        found += violations(name, text, forbidden)
        out[name] = SENTINEL.sub(lambda m: m.group(0)[1:-1], text).encode("utf-8")
    return out, {"counts": counts, "names": names, "dirs": dirs}, found


def export(commit: str, site_dir: Path, edition_path: Optional[Path] = None) -> Dict[str, object]:
    full = resolve_commit(commit)
    edition, raw_edition = load_edition(full, edition_path)
    form = json.loads(read_at(full, FORM_SOURCE))
    rendered, info, found = render(full, edition)
    if found:
        raise ExportError("La edición deja pendientes:\n" + "\n".join(found))
    names: List[str] = info["names"]  # type: ignore[assignment]
    dirs: Set[str] = info["dirs"]  # type: ignore[assignment]
    counts: Dict[str, int] = info["counts"]  # type: ignore[assignment]
    prepare_site_dir(site_dir)

    titles: Dict[str, str] = {}
    for name, data in rendered.items():
        out = site_dir / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        if name.endswith(".md"):
            titles[name] = title_of(data.decode("utf-8"), posixpath.basename(name))

    generated_indexes = []
    for directory in sorted(dirs):
        index = f"{directory}/index.md"
        has_pages = any(f.startswith(directory + "/") and f.endswith(".md") for f in names)
        if has_pages and index not in rendered:
            (site_dir / index).write_text(index_page(directory, names, titles, dirs, edition.get("carpetas")), encoding="utf-8")  # type: ignore[arg-type]
            generated_indexes.append(index)
    (site_dir / "docs" / "index.md").write_text(home_page(form, full, edition.get("guia")), encoding="utf-8")  # type: ignore[arg-type]
    (site_dir / "docs" / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    (site_dir / "docs" / "javascripts").mkdir(exist_ok=True)
    (site_dir / "docs" / "javascripts" / "mathjax.js").write_text(MATHJAX_JS, encoding="utf-8")
    (site_dir / "docs" / "stylesheets").mkdir(exist_ok=True)
    (site_dir / "docs" / "stylesheets" / "extra.css").write_text(EXTRA_CSS, encoding="utf-8")
    (site_dir / "overrides").mkdir(exist_ok=True)
    (site_dir / "overrides" / "main.html").write_text(OVERRIDE_HTML, encoding="utf-8")
    (site_dir / ".do").mkdir(exist_ok=True)
    (site_dir / ".do" / "app.yaml").write_text(APP_YAML.format(site_repository=SITE_REPOSITORY, site_domain=SITE_DOMAIN), encoding="utf-8")
    for index in generated_indexes:
        titles[index] = title_of((site_dir / index).read_text(encoding="utf-8"), index)
    folder_titles: Mapping[str, str] = edition.get("carpetas", {})  # type: ignore[assignment]
    documents: Mapping[str, Mapping[str, object]] = edition.get("documentos", {})  # type: ignore[assignment]
    labels = {path: str(spec["menu"]) for path, spec in documents.items() if spec.get("menu")}
    nav = nav_yaml(names, titles, folder_titles, labels)
    (site_dir / "mkdocs.yml").write_text(MKDOCS_YML.format(site_name=SITE_NAME) + nav, encoding="utf-8")
    (site_dir / "requirements.txt").write_text(REQUIREMENTS, encoding="utf-8")
    (site_dir / "build.sh").write_text(BUILD_SH, encoding="utf-8")
    (site_dir / "build.sh").chmod(0o755)
    (site_dir / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    (site_dir / "README.md").write_text(site_readme(full), encoding="utf-8")

    source = {
        "repositorio": SOURCE_REPOSITORY,
        "commit": full,
        "edicion": {"ruta": str(edition_path) if edition_path else EDITION_SOURCE, "sha256": hashlib.sha256(raw_edition).hexdigest()},
        "excluidos": [*EXCLUDED_DIRS, *(f"{prefix}*" for prefix in EXCLUDED_PREFIXES), *(f"*{suffix}" for suffix in EXCLUDED_SUFFIXES), *edition.get("excluir", [])],  # type: ignore[misc]
        "archivos": len(names),
        "indices_generados": generated_indexes,
        "enlaces": {
            "a_carpetas_reapuntados": counts["carpeta"],
            "internos_normalizados": counts["normalizado"],
            "a_la_autoevaluacion_quitados": counts["autoevaluacion"],
            "fuera_del_sitio_quitados": counts["fuera"],
            "imagenes_quitadas": counts["imagen"],
        },
        "cabeceras_quitadas": counts["cabeceras"],
        "referencias_quitadas": counts["referencias_quitadas"],
    }
    (site_dir / MARKER).write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return source


def check(commit: str, edition_path: Optional[Path] = None) -> List[str]:
    """Pendientes de la edición (no escribe nada)."""
    full = resolve_commit(commit)
    edition, _ = load_edition(full, edition_path)
    return render(full, edition)[2]


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    exp = sub.add_parser("export", help="Exporta docs/ de un commit al repositorio del sitio.")
    exp.add_argument("--commit", required=True, help="Commit de la documentación (normalmente el congelado).")
    exp.add_argument("--site-dir", type=Path, required=True, help="Clon del repositorio del sitio, o directorio nuevo.")
    exp.add_argument("--edicion", type=Path, help=f"Edición del sitio; por omisión, {EDITION_SOURCE} en el commit.")
    chk = sub.add_parser("check", help="Lista lo que la edición aún deja pendiente, sin escribir nada.")
    chk.add_argument("--commit", required=True)
    chk.add_argument("--edicion", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            pending = check(args.commit, args.edicion)
            print("\n".join(pending) or "Sin pendientes.")
            return 1 if pending else 0
        result = export(args.commit, args.site_dir, args.edicion)
    except ExportError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Construye el corpus de la evaluación de síntesis de voz (AUDIO_SYNTHESIS_PROTOCOL.md §2.4, §6.1 y Anexos C y D;
prerrequisito ``AR2``). Sin llamadas a modelos ni síntesis de audio.

Lee los 12 caminos esqueleto-primero de la muestra regenerada y un archivo con los 24 ítems de notación escritos
por el equipo, y para cada camino toma, en el orden de los nodos:

- ``L1``: el primer ``THEORETICAL_EXPLANATION`` (``text_content``);
- ``L2``: el primer ``WORKED_EXAMPLE`` (``text_content``);
- ``C``: la primera pista (``hints[0]``) del primer ``PRACTICE_EXERCISE``.

Aplica a los 60 ítems la verbalización de ``src/shared/verbalization.py`` y escribe en un directorio nuevo:

- ``corpus.json``: texto original y verbalizado de cada ítem, con su origen y su SHA-256; la misma entrada produce
  el mismo archivo byte a byte;
- ``hojas/``: para cada evaluador, las lecturas esperadas de los ítems ``N`` (sin el texto verbalizado, para no
  anclar la lectura en las reglas) y la revisión del texto verbalizado de ``L1``, ``L2`` y ``C``, con un
  cuadernillo común en Markdown;
- ``manifest.json`` y ``README.md``.

Los SHA-256 de los archivos se calculan con los saltos de línea en LF, como los guarda git, y las salidas se
escriben en LF, así que coinciden en Windows y en Linux.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_audio_corpus.py \
        --sample-dir ../../data/results/regenerated_sample_2026-10-26 \
        --notation-items ../../thesis/audio_corpus/notation_items.json \
        --output-dir ../../data/results/audio_corpus_<fecha>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from manual_skeleton_first_eval import _git_state, _now  # noqa: E402
from src.shared.verbalization import RULES_VERSION, verbalize  # noqa: E402

VERBALIZER = ROOT / "src" / "shared" / "verbalization.py"
BUNDLE = Path("run_1") / "bundle_skeleton_first.json"
PATHS = 12
RATERS = ("evaluador_1", "evaluador_2")

# Categoría → (tipo de artefacto, campo del que sale el texto).
CATEGORIES = {
    "L1": ("THEORETICAL_EXPLANATION", "text_content"),
    "L2": ("WORKED_EXAMPLE", "text_content"),
    "C": ("PRACTICE_EXERCISE", "hints[0]"),
}

# Los 12 tipos del Anexo C; cada uno lleva exactamente dos ítems N.
NOTATION_TYPES = (
    "Fracción con barra",
    "Potencia con superíndice",
    "Desigualdad estricta",
    "Desigualdad no estricta",
    "Número negativo",
    "Decimal con coma",
    "Producto con punto medio",
    "Ecuación",
    "Unidad compuesta",
    "Fórmula química",
    "Notación científica",
    "Multiplicación con paréntesis",
)
SUBJECTS = ("MATHEMATICS", "NATURAL_SCIENCES")

README = """# Corpus de la evaluación de síntesis de voz

Corpus de [`AUDIO_SYNTHESIS_PROTOCOL.md`](../../../thesis/AUDIO_SYNTHESIS_PROTOCOL.md) (§2.4, §6.1 y Anexos C y D),
construido con `scripts/build_audio_corpus.py`. Reglas de verbalización: versión `{rules_version}`.

- **Ítems:** {counts}.
- **Ítems `N`:** cada evaluador escribe en `hojas/lecturas_N_<evaluador>.csv`, por separado, cómo leería en voz
  alta cada texto (por ejemplo, `2/3` → «dos tercios»). La hoja no muestra el texto verbalizado a propósito: la
  lectura no debe partir de las reglas. Si hay más de una lectura válida, se anotan separadas por `;`.
- **Ítems `L1`, `L2` y `C`:** cada evaluador lee `hojas/revision_LC.md` y, en `hojas/revision_LC_<evaluador>.csv`,
  marca `de_acuerdo` con `sí` si leería el texto verbalizado tal como está, o con `no` y la corrección.
- **No mire las hojas del otro evaluador** hasta que ambos terminen. Las diferencias se resuelven por consenso
  (§6.1 del protocolo).
- **No edite `corpus.json`:** es la entrada de la síntesis y su SHA-256 está en `manifest.json`.
"""


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    """SHA-256 con los saltos de línea en LF: en Windows, git entrega los archivos de texto con CRLF."""
    return _sha256_bytes(path.read_bytes().replace(b"\r\n", b"\n"))


def _write_text(path: Path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _relative(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


class CorpusError(ValueError):
    """La muestra o los ítems de notación no cumplen lo que exige el protocolo."""


def _first_artifact(bundle: dict[str, Any], artifact_type: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    for node in bundle["nodes"]:
        for artifact in node["artifacts"]:
            if artifact["artifact_type"] == artifact_type:
                return node, artifact
    return None


def select_sample_items(sample_dir: Path) -> list[dict[str, Any]]:
    """Elige los ítems L1, L2 y C de cada camino según la regla determinista de la §2.4."""
    bundles = sorted(path for path in sample_dir.glob(f"*/{BUNDLE.as_posix()}"))
    if len(bundles) != PATHS:
        raise CorpusError(f"Se esperaban {PATHS} caminos con {BUNDLE.as_posix()} y hay {len(bundles)} en {sample_dir}.")
    items: list[dict[str, Any]] = []
    for category, (artifact_type, field) in CATEGORIES.items():
        for index, path in enumerate(bundles, start=1):
            bundle = json.loads(path.read_text(encoding="utf-8"))
            objective_id = path.parents[1].name
            found = _first_artifact(bundle, artifact_type)
            if found is None:
                raise CorpusError(f"{objective_id}: no tiene ningún artefacto {artifact_type}.")
            node, artifact = found
            payload = artifact["content_payload"]
            if field == "text_content":
                text = payload.get("text_content") or ""
            else:
                hints = payload.get("hints") or []
                text = hints[0] if hints else ""
            if not text.strip():
                raise CorpusError(f"{objective_id}: el primer {artifact_type} no tiene {field}.")
            items.append(
                {
                    "item_id": f"{category}-{index:02d}",
                    "category": category,
                    "subject": bundle["curriculum_metadata"]["subject"],
                    "objective_id": objective_id,
                    "source": {
                        "file": _relative(path, sample_dir),
                        "file_sha256": _sha256_file(path),
                        "node_id": node["node_id"],
                        "artifact_id": artifact["artifact_id"],
                        "field": field,
                    },
                    "text": text,
                }
            )
    return items


def load_notation_items(path: Path) -> tuple[str, list[dict[str, Any]]]:
    """Lee y valida los 24 ítems N: dos por cada tipo del Anexo C, con identificadores N01–N24 únicos."""
    data = json.loads(path.read_text(encoding="utf-8"))
    version = data.get("version")
    raw = data.get("items")
    if not isinstance(version, str) or not version or not isinstance(raw, list):
        raise CorpusError(f"{path}: se esperan las claves 'version' (texto) e 'items' (lista).")
    errors: list[str] = []
    seen: set[str] = set()
    per_type = {name: 0 for name in NOTATION_TYPES}
    items: list[dict[str, Any]] = []
    for position, entry in enumerate(raw, start=1):
        item_id = entry.get("item_id")
        notation_type = entry.get("type")
        subject = entry.get("subject")
        text = entry.get("text")
        if not isinstance(item_id, str) or not re.fullmatch(r"N\d{2}", item_id):
            errors.append(f"ítem {position}: 'item_id' debe tener la forma N01–N24.")
        elif item_id in seen:
            errors.append(f"{item_id}: identificador repetido.")
        else:
            seen.add(item_id)
        if notation_type not in per_type:
            errors.append(f"{item_id}: tipo desconocido {notation_type!r}; use uno del Anexo C.")
        else:
            per_type[notation_type] += 1
        if subject not in SUBJECTS:
            errors.append(f"{item_id}: 'subject' debe ser {' o '.join(SUBJECTS)}.")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{item_id}: 'text' vacío.")
        items.append(
            {
                "item_id": item_id,
                "category": "N",
                "subject": subject,
                "notation_type": notation_type,
                "source": {"file": path.name, "field": "text"},
                "text": text,
            }
        )
    errors.extend(f"{name}: tiene {count} ítems y se esperan 2." for name, count in per_type.items() if count != 2)
    if errors:
        raise CorpusError("Ítems de notación inválidos:\n- " + "\n- ".join(errors))
    return version, sorted(items, key=lambda item: item["item_id"])


def build_corpus(sample_dir: Path, notation_path: Path) -> dict[str, Any]:
    """Arma el corpus completo con el texto verbalizado y los SHA-256; no depende de la hora ni del equipo."""
    notation_version, notation_items = load_notation_items(notation_path)
    items = select_sample_items(sample_dir) + notation_items
    for item in items:
        item["text_sha256"] = _sha256_text(item["text"])
        item["verbalized"] = verbalize(item["text"])
        item["verbalized_sha256"] = _sha256_text(item["verbalized"])
        item["words"] = len(item["text"].split())
        item["verbalized_words"] = len(item["verbalized"].split())
    return {
        "protocol": "thesis/AUDIO_SYNTHESIS_PROTOCOL.md",
        "rules_version": RULES_VERSION,
        "notation_items_version": notation_version,
        "items": items,
    }


def _counts(corpus: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in corpus["items"]:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
    return counts


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def _review_booklet(items: list[dict[str, Any]]) -> str:
    lines = [
        "# Revisión del texto verbalizado (`L1`, `L2` y `C`)",
        "",
        "Para cada ítem: ¿leería en voz alta el texto verbalizado tal como está? Responda en su CSV.",
        "",
    ]
    for item in items:
        lines += [
            f"## {item['item_id']} ({item['objective_id']})",
            "",
            "**Texto original**",
            "",
            "```text",
            item["text"],
            "```",
            "",
            "**Texto verbalizado**",
            "",
            "```text",
            item["verbalized"],
            "```",
            "",
        ]
    return "\n".join(lines)


def write_corpus(corpus: dict[str, Any], output_dir: Path, sources: dict[str, Path]) -> dict[str, Any]:
    """Escribe el corpus, las hojas, el manifiesto y el README en un directorio que aún no existe."""
    if output_dir.exists():
        raise CorpusError(f"Ya existe {output_dir}; use un directorio nuevo.")
    # El estado de git se toma antes de escribir: el directorio de salida ensuciaría el árbol.
    code = _git_state()
    sheets = output_dir / "hojas"
    sheets.mkdir(parents=True)
    _write_text(output_dir / "corpus.json", json.dumps(corpus, ensure_ascii=False, indent=2) + "\n")

    notation = [item for item in corpus["items"] if item["category"] == "N"]
    reviewed = [item for item in corpus["items"] if item["category"] != "N"]
    for rater in RATERS:
        _write_csv(
            sheets / f"lecturas_N_{rater}.csv",
            ["item_id", "texto", "lectura_esperada", "nota"],
            [[item["item_id"], item["text"], "", ""] for item in notation],
        )
        _write_csv(
            sheets / f"revision_LC_{rater}.csv",
            ["item_id", "categoria", "de_acuerdo", "correccion", "nota"],
            [[item["item_id"], item["category"], "", "", ""] for item in reviewed],
        )
    _write_text(sheets / "revision_LC.md", _review_booklet(reviewed))

    counts = _counts(corpus)
    summary = ", ".join(f"{count} `{category}`" for category, count in counts.items())
    _write_text(output_dir / "README.md", README.format(rules_version=corpus["rules_version"], counts=summary))
    manifest = {
        "built_at": _now(),
        "code": code,
        "script": {"path": "scripts/build_audio_corpus.py", "sha256": _sha256_file(Path(__file__))},
        "verbalizer": {
            "path": "src/shared/verbalization.py",
            "rules_version": corpus["rules_version"],
            "sha256": _sha256_file(VERBALIZER),
        },
        "inputs": {name: {"path": path.as_posix(), "sha256": _sha256_file(path)} for name, path in sources.items()},
        "counts": counts,
        "outputs": {
            path.relative_to(output_dir).as_posix(): _sha256_file(path)
            for path in sorted(output_dir.rglob("*"))
            if path.is_file()
        },
    }
    _write_text(output_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--sample-dir", type=Path, required=True, help="Muestra regenerada con los 12 caminos.")
    parser.add_argument("--notation-items", type=Path, required=True, help="JSON con los 24 ítems N.")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directorio nuevo para el corpus.")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        corpus = build_corpus(args.sample_dir, args.notation_items)
        sample_manifest = args.sample_dir / "manifest.json"
        sources = {"notation_items": args.notation_items}
        if sample_manifest.exists():
            sources["sample_manifest"] = sample_manifest
        manifest = write_corpus(corpus, args.output_dir, sources)
    except CorpusError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Corpus escrito en {args.output_dir}: {manifest['counts']} (reglas versión {corpus['rules_version']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

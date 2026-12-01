#!/usr/bin/env python3
"""
Arma los 3 ítems de la corrida de humo de la condición ``N`` (AUDIO_SYNTHESIS_PROTOCOL.md ``AR6``; decisiones 1 y 2 de
``thesis/PLAN-audio-smoke-cloud.md``), fuera de la muestra. Sin llamadas a modelos.

- ``S1``: la frase de prueba de ``AU-D11`` (§2.2 del protocolo).
- ``S2``: el **segundo** ``THEORETICAL_EXPLANATION`` del primer camino de Matemática en orden alfabético.
- ``S3``: el **segundo** ``THEORETICAL_EXPLANATION`` del primer camino de Ciencias Naturales en orden alfabético.

El corpus usa solo el **primero** de cada camino, así que ``S2`` y ``S3`` quedan fuera de la muestra. Escribe un
archivo con la forma de ``corpus.json`` (texto, verbalización con las reglas vigentes, SHA-256 y palabras) que
``run_cloud_tts.py synthesize --corpus`` lee sin cambios. La misma entrada produce el mismo archivo byte a byte.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/build_smoke_items.py \
        --sample-dir ../../data/results/regenerated_sample_2026-10-26 \
        --output ../../data/results/audio_smoke_<fecha>/items_humo.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_audio_corpus import BUNDLE, _relative, _sha256_file, _sha256_text, _write_text  # noqa: E402
from verbalize_notation import RULES_VERSION, verbalize  # noqa: E402

TEST_PHRASE = "Ayer llegó el niño por la calle; ya lleva un año estudiando y resuelve la ecuación 4x menos 3 igual a 9."
SUBJECTS = (("S2", "MATHEMATICS"), ("S3", "NATURAL_SCIENCES"))
ARTIFACT_TYPE = "THEORETICAL_EXPLANATION"


class SmokeItemsError(ValueError):
    """La muestra no permite armar los ítems del humo."""


def _nth_artifact(bundle: dict[str, Any], artifact_type: str, n: int) -> tuple[dict[str, Any], dict[str, Any]] | None:
    found = [(node, artifact) for node in bundle["nodes"] for artifact in node["artifacts"]
             if artifact["artifact_type"] == artifact_type]
    return found[n - 1] if len(found) >= n else None


def _item(item_id: str, category: str, text: str, extra: dict[str, Any]) -> dict[str, Any]:
    verbalized = verbalize(text)
    if "<" in verbalized or ">" in verbalized:
        raise SmokeItemsError(f"{item_id}: el texto verbalizado contiene «<» o «>».")
    return {
        "item_id": item_id,
        "category": category,
        **extra,
        "text": text,
        "text_sha256": _sha256_text(text),
        "verbalized": verbalized,
        "verbalized_sha256": _sha256_text(verbalized),
        "words": len(text.split()),
        "verbalized_words": len(verbalized.split()),
    }


def build_items(sample_dir: Path) -> dict[str, Any]:
    """Los 3 ítems del humo en el orden S1, S2, S3."""
    bundles = sorted(sample_dir.glob(f"*/{BUNDLE.as_posix()}"))
    items = [_item("S1", "S", TEST_PHRASE, {"subject": None, "source": {"file": "AUDIO_SYNTHESIS_PROTOCOL.md §2.2 (AU-D11)"}})]
    for item_id, subject in SUBJECTS:
        for path in bundles:
            bundle = json.loads(path.read_text(encoding="utf-8"))
            if bundle["curriculum_metadata"]["subject"] != subject:
                continue
            found = _nth_artifact(bundle, ARTIFACT_TYPE, 2)
            if found is None:
                raise SmokeItemsError(f"{path.parents[1].name}: no tiene un segundo {ARTIFACT_TYPE}.")
            node, artifact = found
            text = artifact["content_payload"].get("text_content") or ""
            if not text.strip():
                raise SmokeItemsError(f"{path.parents[1].name}: el segundo {ARTIFACT_TYPE} no tiene texto.")
            items.append(_item(item_id, "S", text, {
                "subject": subject,
                "objective_id": path.parents[1].name,
                "source": {
                    "file": _relative(path, sample_dir),
                    "file_sha256": _sha256_file(path),
                    "node_id": node["node_id"],
                    "artifact_id": artifact["artifact_id"],
                    "field": "text_content",
                    "position": 2,
                },
            }))
            break
        else:
            raise SmokeItemsError(f"No hay ningún camino de {subject} en {sample_dir}.")
    return {
        "protocol": "thesis/AUDIO_SYNTHESIS_PROTOCOL.md",
        "plan": "thesis/PLAN-audio-smoke-cloud.md",
        "purpose": "Corrida de humo de la condición N (AR6), fuera de la muestra",
        "rules_version": RULES_VERSION,
        "items": items,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--sample-dir", type=Path, required=True, help="Muestra regenerada con los 12 caminos.")
    parser.add_argument("--output", type=Path, required=True, help="Archivo nuevo para los ítems.")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if args.output.exists():
        print(f"Ya existe {args.output}; use otro archivo.", file=sys.stderr)
        return 1
    try:
        data = build_items(args.sample_dir)
    except SmokeItemsError as exc:
        print(exc, file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    _write_text(args.output, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    summary = ", ".join(f"{item['item_id']} ({item['verbalized_words']} palabras)" for item in data["items"])
    print(f"Ítems del humo en {args.output}: {summary}; reglas versión {data['rules_version']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

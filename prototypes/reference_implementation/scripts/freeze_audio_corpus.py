#!/usr/bin/env python3
"""
Congela el corpus de la evaluación de síntesis de voz (AUDIO_SYNTHESIS_PROTOCOL.md §2.4 y §6.1; cierre de
``AR2``). Sin llamadas a modelos ni síntesis de audio.

Reúne en un directorio nuevo los 60 ítems del corpus verificado con su lectura esperada:

- ``N``: la lectura acordada en el consenso de las lecturas (``consenso_N.csv``);
- ``L1``, ``L2`` y ``C``: el texto verbalizado ya revisado (decisión del 2026-10-29 de ``PLAN-audio-corpus.md``).

Antes de escribir comprueba que:

- el ``corpus.json`` de los dos corpus coincide con el SHA-256 de su ``manifest.json``;
- los dos corpus tienen los mismos ítems y el mismo texto original;
- los consensos cubren los 24 ítems ``N`` y los 36 ítems ``L1``, ``L2`` y ``C``, con decisiones conocidas;
- la verificación cubre exactamente los ítems cuyo texto verbalizado cambió entre el corpus revisado y el
  corpus que se congela, con decisiones conocidas;
- cada corrección acordada (``corregir``) cambió el texto verbalizado y, por tanto, se verificó.

Escribe ``corpus_congelado.json`` (sin la hora, así que la misma entrada produce el mismo archivo byte a byte),
``manifest.json`` con el SHA-256 de cada entrada y de cada salida, y ``README.md``.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/freeze_audio_corpus.py \
        --corpus-dir ../../data/results/audio_corpus_2026-11-03 \
        --reviewed-corpus-dir ../../data/results/audio_corpus_2026-10-30 \
        --consensus-n ../../data/results/audio_corpus_2026-10-30/hojas/consenso_N.csv \
        --consensus-lc ../../data/results/audio_corpus_2026-10-30/hojas/consenso_LC.csv \
        --verification ../../data/results/audio_corpus_2026-11-03/hojas/consenso_verificacion_reglas_3.csv \
        --output-dir ../../data/results/audio_corpus_congelado_<fecha>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_audio_corpus import _sha256_file, _sha256_text, _write_text  # noqa: E402
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402

N_STATES = {"coinciden", "acordado"}
LC_DECISIONS = {"aceptado", "corregir"}
VERIFICATION_DECISIONS = {"coinciden", "acordado"}

README = """# Corpus congelado de la evaluación de síntesis de voz

Corpus de [`AUDIO_SYNTHESIS_PROTOCOL.md`](../../../thesis/AUDIO_SYNTHESIS_PROTOCOL.md) (§2.4 y §6.1) congelado con
`scripts/freeze_audio_corpus.py` (prerrequisito `AR2`). Reglas de verbalización: versión `{rules_version}`.

- **Ítems:** {counts}.
- **`corpus_congelado.json`:** para cada ítem, el texto original, el texto verbalizado que reciben todas las
  condiciones y la lectura esperada, cada uno con su SHA-256, y las decisiones de revisión que lo respaldan.
- **Lectura esperada:** en los ítems `N`, la lectura acordada por los dos integrantes; en `L1`, `L2` y `C`, el texto
  verbalizado revisado.
- **Palabras:** {words}.
- **Entradas:** el corpus `{corpus}`, el corpus revisado `{reviewed}` y los consensos; sus SHA-256 están en
  `manifest.json`.
- **No edite estos archivos.** Un cambio en el corpus, en las lecturas o en las reglas crea un corpus nuevo y una
  versión nueva del protocolo (§12).
"""


class FreezeError(ValueError):
    """El corpus o los consensos no permiten congelar."""


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{key: (value or "").strip() for key, value in row.items()} for row in csv.DictReader(handle)]


def _by_id(rows: list[dict[str, str]], path: Path) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for row in rows:
        item_id = row.get("item_id", "")
        if not item_id:
            raise FreezeError(f"{path.name}: hay una fila sin 'item_id'.")
        if item_id in result:
            raise FreezeError(f"{path.name}: {item_id} está repetido.")
        result[item_id] = row
    return result


def load_corpus(corpus_dir: Path) -> dict[str, Any]:
    """Lee ``corpus.json`` y comprueba su SHA-256 contra el ``manifest.json`` del mismo directorio."""
    corpus_path = corpus_dir / "corpus.json"
    manifest_path = corpus_dir / "manifest.json"
    if not corpus_path.exists() or not manifest_path.exists():
        raise FreezeError(f"{corpus_dir}: faltan corpus.json o manifest.json.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = manifest.get("outputs", {}).get("corpus.json")
    if expected != _sha256_file(corpus_path):
        raise FreezeError(f"{corpus_path}: el SHA-256 no coincide con el de manifest.json.")
    return json.loads(corpus_path.read_text(encoding="utf-8"))


def _check_same_items(corpus: dict[str, Any], reviewed: dict[str, Any]) -> None:
    current = {item["item_id"]: item["text_sha256"] for item in corpus["items"]}
    previous = {item["item_id"]: item["text_sha256"] for item in reviewed["items"]}
    if current.keys() != previous.keys():
        raise FreezeError("Los dos corpus no tienen los mismos ítems.")
    changed_text = sorted(item_id for item_id in current if current[item_id] != previous[item_id])
    if changed_text:
        raise FreezeError(f"El texto original cambió entre los dos corpus: {', '.join(changed_text)}.")


def changed_items(corpus: dict[str, Any], reviewed: dict[str, Any]) -> list[str]:
    """Ítems cuyo texto verbalizado cambió entre el corpus revisado y el que se congela, en el orden del corpus."""
    previous = {item["item_id"]: item["verbalized_sha256"] for item in reviewed["items"]}
    return [item["item_id"] for item in corpus["items"] if item["verbalized_sha256"] != previous[item["item_id"]]]


def build_frozen(
    corpus: dict[str, Any],
    reviewed: dict[str, Any],
    consensus_n: dict[str, dict[str, str]],
    consensus_lc: dict[str, dict[str, str]],
    verification: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Arma el corpus congelado; falla si algún ítem no tiene respaldo en los consensos o en la verificación."""
    _check_same_items(corpus, reviewed)
    items = corpus["items"]
    notation = {item["item_id"] for item in items if item["category"] == "N"}
    others = {item["item_id"] for item in items if item["category"] != "N"}
    errors: list[str] = []

    if set(consensus_n) != notation:
        errors.append("consenso_N no cubre exactamente los ítems N del corpus.")
    if set(consensus_lc) != others:
        errors.append("consenso_LC no cubre exactamente los ítems L1, L2 y C del corpus.")
    for item_id, row in consensus_n.items():
        if row.get("estado") not in N_STATES:
            errors.append(f"{item_id}: estado {row.get('estado')!r} en consenso_N; se espera {sorted(N_STATES)}.")
        if not row.get("lectura_acordada"):
            errors.append(f"{item_id}: consenso_N no tiene lectura acordada.")
    for item_id, row in consensus_lc.items():
        if row.get("decision") not in LC_DECISIONS:
            errors.append(f"{item_id}: decisión {row.get('decision')!r} en consenso_LC; se espera {sorted(LC_DECISIONS)}.")

    changed = changed_items(corpus, reviewed)
    if set(verification) != set(changed):
        missing = sorted(set(changed) - set(verification))
        extra = sorted(set(verification) - set(changed))
        errors.append(
            "La verificación no cubre exactamente los ítems que cambian"
            + (f"; faltan: {', '.join(missing)}" if missing else "")
            + (f"; sobran: {', '.join(extra)}" if extra else "")
            + "."
        )
    for item_id, row in verification.items():
        if row.get("decision") not in VERIFICATION_DECISIONS:
            errors.append(
                f"{item_id}: decisión {row.get('decision')!r} en la verificación; se espera {sorted(VERIFICATION_DECISIONS)}."
            )
    unapplied = sorted(
        item_id for item_id, row in consensus_lc.items() if row.get("decision") == "corregir" and item_id not in changed
    )
    if unapplied:
        errors.append(f"Corrección acordada sin cambio en el texto verbalizado: {', '.join(unapplied)}.")
    if errors:
        raise FreezeError("No se puede congelar:\n- " + "\n- ".join(errors))

    frozen_items = []
    for item in items:
        item_id = item["item_id"]
        if item["category"] == "N":
            row = consensus_n[item_id]
            expected = row["lectura_acordada"]
            review: dict[str, Any] = {"lecturas": row["estado"]}
            source = "lectura_acordada"
        else:
            row = consensus_lc[item_id]
            expected = item["verbalized"]
            review = {"revision": row["decision"]}
            if row.get("correccion_acordada"):
                review["correccion_acordada"] = row["correccion_acordada"]
            source = "texto_verbalizado_revisado"
        if item_id in verification:
            check = verification[item_id]
            review["verificacion"] = check["decision"]
            if check["decision"] != "coinciden" and check.get("motivo"):
                review["motivo_verificacion"] = check["motivo"]
        frozen = {
            key: item[key]
            for key in ("item_id", "category", "subject", "objective_id", "notation_type", "source")
            if key in item
        }
        frozen.update(
            {
                "text": item["text"],
                "text_sha256": item["text_sha256"],
                "verbalized": item["verbalized"],
                "verbalized_sha256": item["verbalized_sha256"],
                "expected_reading": expected,
                "expected_reading_sha256": _sha256_text(expected),
                "expected_reading_source": source,
                "words": item["words"],
                "verbalized_words": item["verbalized_words"],
                "review": review,
            }
        )
        frozen_items.append(frozen)
    return {
        "protocol": corpus["protocol"],
        "rules_version": corpus["rules_version"],
        "notation_items_version": corpus["notation_items_version"],
        "verified_changes": changed,
        "word_totals": word_totals(frozen_items),
        "items": frozen_items,
    }


def word_totals(items: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """Palabras del texto original y del verbalizado: por categoría, en ``L1``+``L2``+``C`` y en total."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        groups.setdefault(item["category"], []).append(item)
    groups["L1+L2+C"] = [item for item in items if item["category"] != "N"]
    groups["total"] = items
    return {
        name: {
            "items": len(members),
            "words": sum(item["words"] for item in members),
            "verbalized_words": sum(item["verbalized_words"] for item in members),
        }
        for name, members in groups.items()
    }


def write_frozen(frozen: dict[str, Any], output_dir: Path, sources: dict[str, Path]) -> dict[str, Any]:
    """Escribe el corpus congelado, el manifiesto y el README en un directorio que aún no existe."""
    if output_dir.exists():
        raise FreezeError(f"Ya existe {output_dir}; use un directorio nuevo.")
    code = _git_state()
    output_dir.mkdir(parents=True)
    _write_text(output_dir / "corpus_congelado.json", json.dumps(frozen, ensure_ascii=False, indent=2) + "\n")
    counts: dict[str, int] = {}
    for item in frozen["items"]:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
    totals = frozen["word_totals"]
    words = (
        f"{totals['L1+L2+C']['words']} en el texto original y {totals['L1+L2+C']['verbalized_words']} en el "
        f"verbalizado para los 36 ítems `L1`, `L2` y `C`; {totals['total']['words']} y "
        f"{totals['total']['verbalized_words']} para los 60"
    )
    _write_text(
        output_dir / "README.md",
        README.format(
            rules_version=frozen["rules_version"],
            counts=", ".join(f"{count} `{category}`" for category, count in counts.items()),
            words=words,
            corpus=sources["corpus"].parent.name,
            reviewed=sources["reviewed_corpus"].parent.name,
        ),
    )
    manifest = {
        "built_at": _now(),
        "code": code,
        "script": {"path": "scripts/freeze_audio_corpus.py", "sha256": _sha256_file(Path(__file__))},
        "rules_version": frozen["rules_version"],
        "inputs": {name: {"path": path.as_posix(), "sha256": _sha256_file(path)} for name, path in sources.items()},
        "counts": counts,
        "word_totals": totals,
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
    parser.add_argument("--corpus-dir", type=Path, required=True, help="Corpus que se congela.")
    parser.add_argument("--reviewed-corpus-dir", type=Path, required=True, help="Corpus en el que se hizo la revisión.")
    parser.add_argument("--consensus-n", type=Path, required=True, help="consenso_N.csv con las lecturas acordadas.")
    parser.add_argument("--consensus-lc", type=Path, required=True, help="consenso_LC.csv con la revisión de L1, L2 y C.")
    parser.add_argument("--verification", type=Path, required=True, help="Consenso de la verificación de los cambios.")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directorio nuevo para el corpus congelado.")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        corpus = load_corpus(args.corpus_dir)
        reviewed = load_corpus(args.reviewed_corpus_dir)
        frozen = build_frozen(
            corpus,
            reviewed,
            _by_id(_read_csv(args.consensus_n), args.consensus_n),
            _by_id(_read_csv(args.consensus_lc), args.consensus_lc),
            _by_id(_read_csv(args.verification), args.verification),
        )
        sources = {
            "corpus": args.corpus_dir / "corpus.json",
            "reviewed_corpus": args.reviewed_corpus_dir / "corpus.json",
            "consensus_n": args.consensus_n,
            "consensus_lc": args.consensus_lc,
            "verification": args.verification,
        }
        manifest = write_frozen(frozen, args.output_dir, sources)
    except FreezeError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(
        f"Corpus congelado en {args.output_dir}: {manifest['counts']} (reglas versión {frozen['rules_version']}; "
        f"{len(frozen['verified_changes'])} ítems verificados tras el cambio de reglas)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

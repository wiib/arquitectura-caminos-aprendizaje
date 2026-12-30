"""
Errores de primer intento del brazo *one-shot* frente al contrato que veía el brazo esqueleto-primero.

Contexto: hasta `bundle-v2` (adenda C del protocolo de evaluación, §13), el prompt *one-shot* solo nombraba el
esquema `LearningPathBundle` y mostraba un ejemplo, mientras que `skeleton-v1` y `node-v1` traían un bloque
`CONTRATO DE SALIDA` con los valores enumerados de `node_type`, `edge_type`, `artifact_type` y `feedback_category`
y los campos `concept_key` y `text_content`. Este script cuenta, en corridas ya hechas, cuántos primeros intentos
*one-shot* fallaron **solo** por esos campos. Es descriptivo: no dice qué habría pasado con el contrato, que es lo
que mide la adenda C.

Límite: el arnés guarda como máximo 10 errores por intento (`failed_attempts[].errors`); en un intento con 10
errores puede haber otros no registrados, así que el conteo de «solo campos del contrato» es una cota superior en
esos casos, que se informan aparte.

Uso (desde ``prototypes/reference_implementation``, sin llamadas a modelos):

    ../../.venv/bin/python scripts/analyze_contract_parity.py \\
        ../../data/results/ab_luna_confirmatoria_2026-11-24 ../../data/results/ab_luna_2026-11-12_corrida2 \\
        --output ../../data/results/paridad_contrato_2026-12-04/contract_field_failures.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

# Campos cuyo valor o presencia enumeraban los contratos de skeleton-v1 y node-v1.
CONTRACT_ENUM_FIELDS = ("node_type", "edge_type", "artifact_type", "feedback_category")
CONTRACT_REQUIRED_FIELDS = ("concept_key", "text_content")
ERROR_LIMIT = 10  # errores por intento que guarda el arnés

_ERROR = re.compile(r"Campo '(?P<path>[^']*)': (?P<message>.*)", re.S)
_INDEX = re.compile(r"\.\d+")


def classify_error(error: str) -> str:
    """Clase del error: ``<campo>:enum``, ``<campo>:required`` (de los contratos) u ``otro:<ruta>``."""
    match = _ERROR.match(error)
    if not match:
        return "otro:sin_ruta"
    path, message = match.group("path"), match.group("message")
    field = path.rsplit(".", 1)[-1]
    if field in CONTRACT_ENUM_FIELDS and " is not one of " in message:
        return f"{field}:enum"
    for required in CONTRACT_REQUIRED_FIELDS:
        if message.startswith(f"'{required}' is a required property"):
            return f"{required}:required"
    return "otro:" + _INDEX.sub(".N", path)


def is_contract_class(label: str) -> bool:
    return not label.startswith("otro:")


def error_kind(label: str) -> str:
    """Tipo de la métrica diagnóstica de la adenda C (§13.2): ``enum`` (valor fuera de los enumerados) u ``other``."""
    return "enum" if label.endswith(":enum") else "other"


def one_shot_records(run_dir: Path) -> Iterable[Dict[str, Any]]:
    """Bloque ``baseline`` de cada ``results.json`` de la corrida (original y reintentos), en orden de ruta."""
    for path in sorted(run_dir.rglob("results.json")):
        baseline = json.loads(path.read_text(encoding="utf-8")).get("baseline") or {}
        yield {"path": str(path.relative_to(run_dir)), "baseline": baseline}


def analyze_run(run_dir: Path) -> Dict[str, Any]:
    with_metrics = first_pass = failed_first = only_contract = truncated = truncated_only_contract = 0
    with_enum_error = only_enum = 0
    classes: Counter = Counter()
    kinds: Counter = Counter({"enum": 0, "other": 0})
    for record in one_shot_records(run_dir):
        metrics = record["baseline"].get("metrics") or {}
        if not metrics:
            continue
        with_metrics += 1
        if metrics.get("regeneration_attempts") == 1:
            first_pass += 1
            continue
        attempts = metrics.get("failed_attempts") or []
        if not attempts or not attempts[0].get("errors"):
            continue
        failed_first += 1
        errors = attempts[0]["errors"]
        labels = [classify_error(error) for error in errors]
        classes.update(labels)
        attempt_kinds = [error_kind(label) for label in labels]
        kinds.update(attempt_kinds)
        with_enum_error += "enum" in attempt_kinds
        only_enum += set(attempt_kinds) == {"enum"}
        hit_limit = len(errors) >= ERROR_LIMIT
        truncated += hit_limit
        if all(is_contract_class(label) for label in labels):
            only_contract += 1
            truncated_only_contract += hit_limit
    return {
        "run_dir": run_dir.name,
        "one_shot_with_metrics": with_metrics,
        "first_pass": first_pass,
        "failed_first_attempt_with_errors": failed_first,
        "failed_only_by_contract_fields": only_contract,
        "of_which_hit_error_limit": truncated_only_contract,
        "failed_first_attempts_hitting_error_limit": truncated,
        "failed_first_attempts_with_an_enum_error": with_enum_error,
        "failed_first_attempts_only_enum_errors": only_enum,
        "errors_by_kind": dict(kinds),
        "error_classes": dict(classes.most_common()),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("run_dirs", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    result = {
        "definition": {
            "contract_enum_fields": list(CONTRACT_ENUM_FIELDS),
            "contract_required_fields": list(CONTRACT_REQUIRED_FIELDS),
            "first_pass": "baseline.metrics.regeneration_attempts == 1",
            "error_limit_per_attempt": ERROR_LIMIT,
            "errors_by_kind": "enum = valor fuera de los enumerados del contrato; other = cualquier otro error de esquema "
            "o de Pydantic (campos obligatorios incluidos)",
        },
        "runs": [analyze_run(run_dir.resolve()) for run_dir in args.run_dirs],
    }
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

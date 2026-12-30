#!/usr/bin/env python3
"""
CLI de las reglas de verbalización de la notación STEM (AUDIO_SYNTHESIS_PROTOCOL.md, ``AU-D4`` y Anexo D).

Las reglas viven en ``src/shared/verbalization.py`` para que el servicio las importe al empaquetar y derive
``speech_text`` (ADR-014 §9); este script solo las expone en la línea de comandos y reexporta ``verbalize`` y
``RULES_VERSION`` para el generador del corpus y las pruebas.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/verbalize_notation.py "x ≥ -2"
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.shared.verbalization import RULES_VERSION, verbalize  # noqa: E402,F401  (reexportadas)


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    print(verbalize(" ".join(argv) if argv else sys.stdin.read()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

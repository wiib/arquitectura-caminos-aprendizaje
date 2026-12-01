#!/usr/bin/env python3
"""
Prepara los archivos de Kokoro-82M para copiarlos al teléfono (condición D1 del protocolo de síntesis de voz, AR4b;
decisión 2 de thesis/PLAN-audio-kokoro-android.md). Sin dependencias fuera de la biblioteca estándar.

Recibe el paquete ``kokoro-multi-lang-v1_0.tar.bz2`` ya descargado del release ``tts-models`` de sherpa-onnx y su
directorio extraído; comprueba el SHA-256 del paquete y escribe ``pesos.json`` en el directorio extraído con el
SHA-256 de cada archivo que usa la app: ``model.onnx``, ``voices.bin``, ``tokens.txt`` y ``espeak-ng-data/``. Luego
imprime el comando ``adb push``. Los pesos no se versionan.

Uso:

    python tools/preparar_kokoro.py --paquete <ruta>/kokoro-multi-lang-v1_0.tar.bz2 --dir <ruta>/kokoro-multi-lang-v1_0
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

# SHA-256 del paquete según la API de GitHub (release tts-models, consultado el 2026-11-05).
PACKAGE_SHA256 = "60703707bc05ccd48d60e1eb723f38b07d6e474795a0b6a588d7220400e0f7a4"
FILES = ("model.onnx", "voices.bin", "tokens.txt")
ESPEAK = "espeak-ng-data"
DEVICE_DIR = "/sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/kokoro"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def weights(model_dir: Path, package: Path) -> dict:
    files = {name: sha256(model_dir / name) for name in FILES}
    for path in sorted((model_dir / ESPEAK).rglob("*")):
        if path.is_file():
            files[path.relative_to(model_dir).as_posix()] = sha256(path)
    return {"paquete": package.name, "paquete_sha256": sha256(package), "archivos": files}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--paquete", type=Path, required=True)
    parser.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    missing = [name for name in (*FILES, ESPEAK) if not (args.dir / name).exists()]
    if missing:
        print(f"Faltan en {args.dir}: {', '.join(missing)}", file=sys.stderr)
        return 1
    data = weights(args.dir, args.paquete)
    if data["paquete_sha256"] != PACKAGE_SHA256:
        print(f"El SHA-256 del paquete no coincide: {data['paquete_sha256']}", file=sys.stderr)
        return 1
    (args.dir / "pesos.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    size = sum((args.dir / name).stat().st_size for name in data["archivos"])
    print(f"pesos.json: {len(data['archivos'])} archivos, {size / 2**20:.1f} MB. Copiar al teléfono:")
    print(f"adb shell mkdir -p {DEVICE_DIR}")
    for name in (*FILES, ESPEAK, "pesos.json"):
        print(f"adb push \"{args.dir / name}\" {DEVICE_DIR}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

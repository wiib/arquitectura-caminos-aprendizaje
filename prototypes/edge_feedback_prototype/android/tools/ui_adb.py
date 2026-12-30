"""
Maneja la app en un emulador o teléfono por adb, buscando los elementos por su texto (PLAN-consumo-material.md, F5).

Cada paso se pasa como argumento y se ejecuta en orden:

    tap:<texto>      toca el primer elemento cuyo texto o descripción contiene <texto>
    type:<texto>     escribe <texto> en el campo que tiene el foco
    wait:<texto>     espera hasta 60 s a que aparezca <texto> en pantalla (falla si no aparece)
    shot:<nombre>    guarda la captura <salida>/<nombre>.png y el árbol de la pantalla <salida>/<nombre>.xml
    back             botón Atrás
    key:<CÓDIGO>     tecla (p. ej. key:ENTER, key:ESCAPE)
    scroll           desliza hacia arriba para ver el resto de la pantalla
    scrollto:<texto> desliza hasta que <texto> aparezca en pantalla
    sleep:<seg>      espera fija

Uso: python -I ui_adb.py --adb <ruta a adb> --out <carpeta> paso1 paso2 ...
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path


class Device:
    def __init__(self, adb: str, out: Path):
        self.adb = adb
        self.out = out

    def run(self, *args: str, binary: bool = False):
        result = subprocess.run([self.adb, *args], capture_output=True, check=True)
        return result.stdout if binary else result.stdout.decode("utf-8", "replace")

    def dump(self) -> ET.Element:
        self.run("shell", "uiautomator", "dump", "/sdcard/ui.xml")
        return ET.fromstring(self.run("shell", "cat", "/sdcard/ui.xml"))

    def find(self, text: str):
        for node in self.dump().iter("node"):
            label = f"{node.get('text', '')} {node.get('content-desc', '')}"
            if text in label:
                return node
        return None

    def tap(self, text: str) -> None:
        node = self.find(text)
        if node is None:
            raise SystemExit(f"No se encontró «{text}» en pantalla")
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds")))
        self.run("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
        time.sleep(1.0)

    def type(self, text: str) -> None:
        self.run("shell", "input", "text", text.replace(" ", "%s"))
        time.sleep(0.5)

    def wait(self, text: str, timeout: float = 60) -> None:
        end = time.time() + timeout
        while time.time() < end:
            if self.find(text) is not None:
                return
            time.sleep(2)
        raise SystemExit(f"«{text}» no apareció en {timeout:.0f} s")

    def shot(self, name: str) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / f"{name}.png").write_bytes(self.run("exec-out", "screencap", "-p", binary=True))
        self.run("shell", "uiautomator", "dump", "/sdcard/ui.xml")
        (self.out / f"{name}.xml").write_text(self.run("shell", "cat", "/sdcard/ui.xml"), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--adb", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("steps", nargs="+")
    args = parser.parse_args()
    device = Device(args.adb, args.out)
    for step in args.steps:
        verb, _, arg = step.partition(":")
        print(f"→ {step}", flush=True)
        if verb == "tap":
            device.tap(arg)
        elif verb == "type":
            device.type(arg)
        elif verb == "wait":
            device.wait(arg)
        elif verb == "shot":
            device.shot(arg)
        elif verb == "back":
            device.run("shell", "input", "keyevent", "KEYCODE_BACK")
            time.sleep(1.0)
        elif verb == "key":
            device.run("shell", "input", "keyevent", f"KEYCODE_{arg}")
            time.sleep(1.0)
        elif verb == "scroll":
            # Desliza de abajo hacia arriba para ver el resto de la pantalla.
            device.run("shell", "input", "swipe", "360", "1000", "360", "350", "300")
            time.sleep(1.0)
        elif verb == "scrollto":
            # Desliza hasta 15 veces hasta que <texto> esté en pantalla.
            for _ in range(15):
                if device.find(arg) is not None:
                    break
                device.run("shell", "input", "swipe", "360", "1000", "360", "350", "300")
                time.sleep(1.0)
            else:
                raise SystemExit(f"«{arg}» no apareció al desplazar la pantalla")
        elif verb == "sleep":
            time.sleep(float(arg))
        else:
            raise SystemExit(f"Paso desconocido: {step}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

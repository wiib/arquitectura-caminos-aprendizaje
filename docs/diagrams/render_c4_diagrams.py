#!/usr/bin/env python3
"""
render_c4_diagrams.py
Extracts and renders C4-PlantUML diagrams from docs/diagrams/c4/ and documentation markdown files to PNG and SVG images.
Supports local rendering via PlantUML CLI or remote via Kroki API.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent.parent
PUML_DIR = DOCS_DIR / "diagrams" / "c4"
VIEWS_DIR = DOCS_DIR / "06_views"
OUTPUT_DIR = DOCS_DIR / "images" / "c4"

# Custom names mapping for markdown documents
MD_DIAGRAM_MAPPING = {
    "06_views/01_context_view.md": [
        "01_c4_context_system"
    ],
    "06_views/02_container_view.md": [
        "02_c4_container_architecture"
    ],
    "06_views/03_component_view.md": [
        "03_c4_component_cloud_service",
        "03_c4_component_mobile_client"
    ],
    "06_views/04_deployment_view.md": [
        "04_c4_deployment_physical"
    ],
    "05_adaptation_engine/02_engine_component_design.md": [
        "05_c4_component_adaptation_engine"
    ]
}


def find_plantuml():
    """Finds plantuml executable or java -jar plantuml.jar."""
    plantuml_bin = shutil.which("plantuml")
    if plantuml_bin and os.path.exists(plantuml_bin):
        return [plantuml_bin]

    # Check if java is available with plantuml.jar in common paths
    java_bin = shutil.which("java")
    if java_bin:
        for jar_path in ["/usr/share/plantuml/plantuml.jar", "/usr/local/bin/plantuml.jar"]:
            if os.path.exists(jar_path):
                return [java_bin, "-jar", jar_path]
    return None


def extract_plantuml_blocks(md_content: str):
    """Extracts ```plantuml blocks from markdown files."""
    pattern = re.compile(r"```plantuml\s*\n(.*?)```", re.DOTALL)
    return pattern.findall(md_content)


def render_local_plantuml(puml_code: str, output_path: Path, plantuml_cmd: list, scale: int = 2):
    """Renders PlantUML code to SVG or PNG using local PlantUML CLI."""
    fmt = output_path.suffix.lstrip(".").lower()
    cmd = list(plantuml_cmd) + ["-pipe", f"-t{fmt}"]
    if fmt == "png":
        cmd.extend(["-scale", str(scale)])

    try:
        res = subprocess.run(
            cmd,
            input=puml_code.encode("utf-8"),
            capture_output=True,
            check=True
        )
        output_path.write_bytes(res.stdout)
        return True, ""
    except subprocess.CalledProcessError as e:
        return False, e.stderr.decode("utf-8", errors="replace") or e.stdout.decode("utf-8", errors="replace")


def render_kroki(puml_code: str, output_path: Path):
    """Renders PlantUML code via remote Kroki API."""
    ext = output_path.suffix.lstrip(".").lower()
    url = f"https://kroki.io/plantuml/{ext}"
    req = urllib.request.Request(
        url,
        data=puml_code.encode("utf-8"),
        headers={
            "Content-Type": "text/plain; charset=utf-8",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Architecture-Renderer/1.0"
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            output_path.write_bytes(response.read())
            return True, ""
    except Exception as e:
        return False, str(e)


def main():
    parser = argparse.ArgumentParser(description="Render C4-PlantUML diagrams to SVG and PNG images.")
    parser.add_argument("--format", choices=["svg", "png", "both"], default="both",
                        help="Output image format (svg, png, or both). Default: both")
    parser.add_argument("--scale", type=int, default=2,
                        help="Scale factor for PNG rendering (default: 2 for high-res).")
    parser.add_argument("--engine", choices=["local", "kroki"], default="local",
                        help="Rendering engine: 'local' (plantuml CLI) or 'kroki' (remote API).")
    parser.add_argument("--output-dir", type=str, default=str(OUTPUT_DIR),
                        help="Target directory for output images.")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    plantuml_cmd = find_plantuml()
    if args.engine == "local" and not plantuml_cmd:
        print("⚠️ No se encontró 'plantuml' local. Cambiando automáticamente al motor Kroki API...")
        engine = "kroki"
    else:
        engine = args.engine

    formats = ["svg", "png"] if args.format == "both" else [args.format]

    print("🚀 Renderizando diagramas C4-PlantUML...")
    print(f"   Motor: {engine} {'(' + ' '.join(plantuml_cmd) + ')' if engine == 'local' and plantuml_cmd else ''}")
    print(f"   Destino: {out_dir}")
    print(f"   Formatos: {', '.join(formats)}")
    print("-" * 60)

    total_rendered = 0
    diagrams_to_render = {}

    # 1. First collect from docs/diagrams/c4/*.puml if present
    if PUML_DIR.exists():
        for puml_file in sorted(PUML_DIR.glob("*.puml")):
            diagrams_to_render[puml_file.stem] = puml_file.read_text(encoding="utf-8")

    # 2. Also check markdown files for any blocks not covered
    for rel_md_path, diagram_names in MD_DIAGRAM_MAPPING.items():
        md_file = DOCS_DIR / rel_md_path
        if not md_file.exists():
            continue
        content = md_file.read_text(encoding="utf-8")
        blocks = extract_plantuml_blocks(content)
        for idx, block in enumerate(blocks):
            name = diagram_names[idx] if idx < len(diagram_names) else f"{md_file.stem}_{idx+1}"
            if name not in diagrams_to_render:
                diagrams_to_render[name] = block

    if not diagrams_to_render:
        print("⚠️ No se encontraron diagramas C4-PlantUML para procesar.")
        sys.exit(0)

    for base_name, puml_code in diagrams_to_render.items():
        for fmt in formats:
            out_file = out_dir / f"{base_name}.{fmt}"
            print(f"⏳ Generando {out_file.name}...", end=" ", flush=True)

            if engine == "local" and plantuml_cmd:
                success, err = render_local_plantuml(puml_code, out_file, plantuml_cmd, scale=args.scale)
            else:
                success, err = render_kroki(puml_code, out_file)

            if success:
                print("✅ Listo")
                total_rendered += 1
            else:
                print(f"❌ Error: {err.strip()}")

    print("-" * 60)
    print(f"🎉 Proceso finalizado. Total de imágenes generadas: {total_rendered}")
    print(f"📁 Las imágenes se encuentran en: {out_dir}")


if __name__ == "__main__":
    main()

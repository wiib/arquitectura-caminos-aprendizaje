"""
Genera el .bundle de prueba de la app con el empaquetador real del servidor (PLAN-consumo-material.md, F1).

Lee el camino `app/src/test/resources/bundle_node_v5_smoke.json` (un LearningPathBundle generado con node-v5), lo
valida con el modelo Pydantic del contrato y lo empaqueta con `BundlePackager.package_bundle`, igual que al aprobar un
borrador en el portal. Así las pruebas JVM de la app leen el formato verdadero (graph.json, artifacts/, manifest.json
y checksums.sha256) y no una imitación.

Uso, desde la raíz del repositorio:

    .venv/bin/python prototypes/edge_feedback_prototype/android/tools/generar_bundle_prueba.py

En Windows: .venv\\Scripts\\python.exe con la misma ruta. Escribe `app/src/test/resources/bundle_node_v5_smoke.bundle`
y muestra su SHA-256. El manifiesto lleva la fecha de creación, así que cada ejecución da otra suma.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ANDROID = Path(__file__).resolve().parents[1]
REPO = ANDROID.parents[2]
REFERENCE = REPO / "prototypes" / "reference_implementation"
SOURCE = ANDROID / "app" / "src" / "test" / "resources" / "bundle_node_v5_smoke.json"
TARGET = SOURCE.with_suffix(".bundle")


def main() -> int:
    sys.path.insert(0, str(REFERENCE))
    from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
    from src.shared.models import LearningPathBundle

    bundle = LearningPathBundle.model_validate_json(SOURCE.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        path, sha256, _ = BundlePackager.package_bundle(
            bundle,
            output_dir=Path(tmp),
            approval={"approved_by": "prueba", "approved_at": "2026-11-14T00:00:00+00:00"},
        )
        shutil.copyfile(path, TARGET)
    print(f"{TARGET.relative_to(REPO)}  sha256={sha256}  nodos={len(bundle.nodes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

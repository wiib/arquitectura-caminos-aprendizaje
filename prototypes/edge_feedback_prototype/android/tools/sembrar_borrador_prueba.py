"""
Carga un camino ya generado como borrador pendiente de revisión, sin llamar a ningún LLM (PLAN-consumo-material.md, F5).

Sirve para la prueba de extremo a extremo del reparto: el docente lo aprueba con la misma ruta que usa el portal
(`POST /api/v1/drafts/{draft_id}/review`), lo asigna a un curso y la app lo recibe al sincronizar. El camino es
`app/src/test/resources/bundle_node_v5_smoke.json` (generado con node-v5 y GPT6 Luna en `data/results/node_v5_smoke_2026-11-07`).

Uso, desde la raíz del repositorio y con el mismo almacenamiento que el servidor (`DRAFTS_STORAGE_DIR`, etc.):

    DRAFTS_STORAGE_DIR=<dir>/drafts BUNDLES_STORAGE_DIR=<dir>/bundles MATERIALS_STORAGE_DIR=<dir>/materials \\
        .venv/bin/python prototypes/edge_feedback_prototype/android/tools/sembrar_borrador_prueba.py docente.demo [camino.json] [destreza]

El segundo argumento, opcional, es otro camino ya generado (p. ej. uno de `data/results/` con espacios MEDIA, para
probar las imágenes); el archivo solo se lee. El tercero, opcional, es el código de la destreza (p. ej. `M.4.1.20`),
que queda en la petición del borrador como si el docente la hubiera elegido en el asistente (ADR-019).

Como en una generación real, el servidor asigna un `bundle_id` nuevo en cada ejecución: dos borradores sembrados con el
mismo archivo son dos caminos distintos. Imprime el `draft_id`, el `bundle_id` y la destreza. No usar contra el
almacenamiento real del servidor.
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

ANDROID = Path(__file__).resolve().parents[1]
REFERENCE = ANDROID.parents[1] / "reference_implementation"
SOURCE = ANDROID / "app" / "src" / "test" / "resources" / "bundle_node_v5_smoke.json"


def main() -> int:
    owner = sys.argv[1] if len(sys.argv) > 1 else "docente.demo"
    source = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else SOURCE
    sys.path.insert(0, str(REFERENCE))
    from src.cloud_generation_service.curriculum_codes import normalize_standard_code
    from src.cloud_generation_service.governance import DraftRepository, MaterialStore, ReviewService
    from src.shared.models import LearningPathBundle

    skill_code = normalize_standard_code(sys.argv[3]) if len(sys.argv) > 3 else None
    bundle = LearningPathBundle.model_validate_json(source.read_text(encoding="utf-8"))
    # El servidor es dueño de la identidad (AGENTS.md §4.2): nunca se reutiliza la del archivo.
    bundle.bundle_id = str(uuid.uuid4())
    bundle.version = 1
    service = ReviewService(DraftRepository(), MaterialStore())
    draft = service.create_draft(
        owner,
        bundle,
        {"origen": "sembrar_borrador_prueba.py", "fuente": source.name, "curriculum_standard_code": skill_code},
        {},
    )
    print(
        f"draft_id={draft.draft_id} bundle_id={draft.bundle.bundle_id} estado={draft.status.value} "
        f"destreza={skill_code or '-'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

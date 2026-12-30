"""
Copia de un camino en un borrador nuevo (ADR-019; PLAN-reutilizar-caminos.md, F3 a F5).

La usan la versión nueva de un camino aprobado (mismo `bundle_id`, versión +1) y, en fases siguientes, las copias de
otro docente («crear mi versión» y el rechazo de una actualización, con un `bundle_id` nuevo). El servidor fija la
identidad (AGENTS.md §4.2) y el borrador nace pendiente de revisión (RU-D8).

Las imágenes pertenecen a un borrador (`MediaAsset.draft_id`): el borrador nuevo recibe copias propias de los archivos
aceptados, con su mismo origen, y sus espacios `MEDIA` apuntan a ellas. El material de referencia se **comparte** con el
borrador nuevo (RU-D9) sin quitárselo al original. Los originales no cambian.

Una copia para otro docente no hereda la petición completa del autor (revisores, modelo, materiales, borrador de
origen), solo sus campos pedagógicos (`PEDAGOGICAL_REQUEST_KEYS`), para no identificarlo (RU-D4).
"""

from typing import Any, Dict, FrozenSet, List, Optional

from src.shared.models import LearningPathBundle, MediaAssetRef, MediaAssetStatus, MediaBlock

from .draft_repository import ReviewableDraft
from .media_store import MediaNotFoundError


PEDAGOGICAL_REQUEST_KEYS: FrozenSet[str] = frozenset({
    "subject", "grade_level", "learning_objective", "bloom_target", "requested_artifact_types", "curriculum_standard_code",
})


def _media_blocks(bundle: LearningPathBundle) -> List[MediaBlock]:
    return [
        block
        for node in bundle.nodes
        for artifact in node.artifacts
        for block in artifact.content_payload.blocks or []
        if isinstance(block, MediaBlock)
    ]


def copy_into_new_draft(
    review_service,
    source: ReviewableDraft,
    *,
    owner_id: str,
    bundle_id: str,
    version: int,
    actor_id: str,
    provenance: Dict[str, Any],
    assigned_reviewer_ids: Optional[List[str]] = None,
    request_keys: Optional[FrozenSet[str]] = None,
    protect_media: bool = False,
) -> ReviewableDraft:
    """
    Borrador pendiente con una copia del camino de `source`, la identidad indicada y su procedencia. Con
    `request_keys`, solo esos campos de la petición del original pasan a la copia. Con `protect_media` (copia para
    otro docente), las imágenes copiadas registran su original y no se regeneran (RU-D3).
    """
    bundle = source.bundle.model_copy(deep=True)
    bundle.bundle_id = bundle_id
    bundle.version = version
    inherited = source.generation_request
    if request_keys is not None:
        inherited = {k: v for k, v in inherited.items() if k in request_keys}
    generation_request = {**inherited, **provenance}
    draft = review_service.create_draft(
        owner_id,
        bundle,
        generation_request,
        {"copied_from": provenance},
        assigned_reviewer_ids=list(assigned_reviewer_ids or []),
    )

    # Material de referencia compartido, no movido: el original conserva su asociación (RU-D9).
    draft.reference_material_ids = list(source.reference_material_ids)
    for material_id in draft.reference_material_ids:
        review_service.materials.share_with_draft(material_id, draft.draft_id)

    copied = bool(draft.reference_material_ids)
    for block in _media_blocks(draft.bundle):
        if block.asset is None:
            continue
        try:
            original = review_service.media.get(block.asset.asset_id)
        except MediaNotFoundError:
            block.asset = None  # un archivo perdido no se arrastra: el espacio queda vacío, como antes de llenarlo
            copied = True
            continue
        if original.status != MediaAssetStatus.ACCEPTED:
            block.asset = None
            copied = True
            continue
        clone = review_service.media.add(
            review_service.media.read_bytes(original),
            draft_id=draft.draft_id,
            artifact_id=original.artifact_id,
            block_id=block.block_id,
            origin=original.origin,
            status=MediaAssetStatus.ACCEPTED,
            created_by=actor_id,
            provenance=original.provenance,
            copied_from_asset_id=original.asset_id if protect_media else None,
        )
        block.asset = MediaAssetRef(asset_id=clone.asset_id)
        copied = True
    if copied:
        draft = review_service.repo.save(draft)
    return draft

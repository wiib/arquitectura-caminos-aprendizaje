"""
Servicio de las imágenes de los espacios MEDIA de un borrador (ADR-015, RF-29).

El docente decide qué espacio se llena y cómo: **genera** una imagen (queda `PENDING_REVIEW`), la **acepta**,
**genera otra** (la anterior queda `REJECTED` y se conserva para la auditoría), **sube** una propia (queda
aceptada: es material del docente, `TEACHER_MANUAL`) o la **quita**. Solo se actúa mientras el borrador es
editable; cada acción deja una instantánea del bundle y una entrada en `media_events` con quién y cuándo.
La máquina de estados del borrador no cambia: la aprobación se bloquea mientras haya una imagen pendiente
(ver `ReviewService._approval_blockers`).
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from src.shared.models import (
    ContentOrigin,
    LearningNode,
    LearningPathBundle,
    MediaAsset,
    MediaAssetRef,
    MediaAssetStatus,
    MediaBlock,
    MediaEvent,
    MediaEventAction,
    MediaKind,
    MediaProvenance,
)
from ..llm.image_base import ImageGenerationError, ImageGenerator
from ..llm.image_prompt import IMAGE_PROMPT_VERSION, build_image_prompt, prompt_sha256
from .draft_repository import ReviewableDraft
from .media_store import MediaNotFoundError, MediaStore
from .review_service import ReviewService

_LIVE = {MediaAssetStatus.PENDING_REVIEW, MediaAssetStatus.ACCEPTED}


class MediaConflictError(Exception):
    """La acción no procede con el estado actual del espacio o del archivo (HTTP 409)."""


class MediaGenerationUnavailableError(Exception):
    """No hay un adaptador de imágenes configurado: se puede subir una imagen, no generarla (HTTP 503)."""


class MediaProviderError(Exception):
    """El proveedor de imágenes falló (HTTP 502)."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def slots_of(bundle: LearningPathBundle) -> List[Tuple[LearningNode, Any, MediaBlock]]:
    """Todos los espacios MEDIA del camino con su nodo y su artefacto."""
    return [
        (node, artifact, block)
        for node in bundle.nodes
        for artifact in node.artifacts
        for block in artifact.content_payload.blocks or []
        if isinstance(block, MediaBlock)
    ]


class MediaService:
    def __init__(
        self,
        reviews: ReviewService,
        store: Optional[MediaStore] = None,
        generator: Optional[ImageGenerator] = None,
    ):
        self.reviews = reviews
        self.store = store or reviews.media
        self.generator = generator

    # ------------------------------------------------------------------ consulta
    def list_assets(self, draft_id: str) -> List[Dict[str, Any]]:
        """Archivos del borrador con el espacio que ocupan; `unplaced` marca los vivos sin espacio (ADR-015 §7)."""
        draft = self.reviews.repo.get(draft_id)
        placed = {block.asset.asset_id: block.block_id for _, _, block in slots_of(draft.bundle) if block.asset}
        items = []
        for asset in self.store.list(draft_id):
            items.append({
                **asset.model_dump(mode="json"),
                "placed_block_id": placed.get(asset.asset_id),
                "unplaced": asset.status in _LIVE and asset.asset_id not in placed,
            })
        return items

    def read_file(self, draft_id: str, asset_id: str) -> Tuple[MediaAsset, bytes]:
        asset = self._asset_of(draft_id, asset_id)
        return asset, self.store.read_bytes(asset)

    # ------------------------------------------------------------------ acciones del docente
    def generate(self, draft_id: str, block_id: str, actor_id: str) -> MediaAsset:
        if self.generator is None:
            raise MediaGenerationUnavailableError("La generación de imágenes no está configurada en este servidor.")
        draft = self._editable(draft_id)
        node, artifact, slot = self._slot(draft, block_id)
        current = self._current(slot)
        if current is not None and current.origin == ContentOrigin.TEACHER_MANUAL:
            raise MediaConflictError(
                f"El espacio '{block_id}' tiene una imagen del docente; quítela antes de generar otra."
            )
        if current is not None and current.copied_from_asset_id is not None:
            raise MediaConflictError(
                f"El espacio '{block_id}' tiene la imagen del camino original; quítela antes de generar otra."
            )

        prompt = build_image_prompt(
            slot.request.description,
            slot.request.purpose,
            node.title,
            draft.bundle.curriculum_metadata.target_level.value,
        )
        try:
            result = self.generator.generate(prompt)
        except ImageGenerationError as exc:
            raise MediaProviderError(str(exc)) from exc

        asset = self.store.add(
            result.data,
            draft_id=draft.draft_id,
            artifact_id=artifact.artifact_id,
            block_id=block_id,
            origin=ContentOrigin.AI_GENERATED,
            status=MediaAssetStatus.PENDING_REVIEW,
            created_by=actor_id,
            provenance=MediaProvenance(
                provider=result.provider,
                model=result.model,
                prompt_version=IMAGE_PROMPT_VERSION,
                prompt_sha256=prompt_sha256(prompt),
                estimated_cost_usd=result.estimated_cost_usd,
                latency_seconds=result.latency_seconds,
            ),
        )
        if current is not None:
            self._close(draft, current, MediaAssetStatus.REJECTED, MediaEventAction.REJECTED, actor_id, block_id,
                        "reemplazada por otra generación")
        slot.asset = MediaAssetRef(asset_id=asset.asset_id)
        self._event(draft, actor_id, MediaEventAction.GENERATED, asset.asset_id, block_id)
        self.reviews._commit(draft, "imagen generada")
        return asset

    def upload(self, draft_id: str, block_id: str, data: bytes, actor_id: str) -> MediaAsset:
        draft = self._editable(draft_id)
        _, artifact, slot = self._slot(draft, block_id)
        current = self._current(slot)

        asset = self.store.add(
            data,
            draft_id=draft.draft_id,
            artifact_id=artifact.artifact_id,
            block_id=block_id,
            origin=ContentOrigin.TEACHER_MANUAL,
            status=MediaAssetStatus.ACCEPTED,
            created_by=actor_id,
        )
        asset.decided_by, asset.decided_at = actor_id, _now()
        self.store.save(asset)
        if current is not None:
            if current.origin == ContentOrigin.AI_GENERATED:
                self._close(draft, current, MediaAssetStatus.REJECTED, MediaEventAction.REJECTED, actor_id, block_id,
                            "reemplazada por una imagen del docente")
            else:
                self._close(draft, current, MediaAssetStatus.REMOVED, MediaEventAction.REMOVED, actor_id, block_id,
                            "reemplazada por otra imagen del docente")
        slot.asset = MediaAssetRef(asset_id=asset.asset_id)
        self._event(draft, actor_id, MediaEventAction.UPLOADED, asset.asset_id, block_id)
        self.reviews._commit(draft, "imagen subida")
        return asset

    def accept(self, draft_id: str, asset_id: str, actor_id: str) -> MediaAsset:
        draft = self._editable(draft_id)
        asset = self._asset_of(draft_id, asset_id)
        if asset.status != MediaAssetStatus.PENDING_REVIEW:
            raise MediaConflictError(f"La imagen está {asset.status.value}; solo se acepta una pendiente de revisión.")
        asset.status, asset.decided_by, asset.decided_at = MediaAssetStatus.ACCEPTED, actor_id, _now()
        self.store.save(asset)
        self._event(draft, actor_id, MediaEventAction.ACCEPTED, asset.asset_id, self._block_of(draft, asset))
        self.reviews._commit(draft, "imagen aceptada")
        return asset

    def remove(self, draft_id: str, block_id: str, actor_id: str) -> MediaAsset:
        draft = self._editable(draft_id)
        _, _, slot = self._slot(draft, block_id)
        current = self._current(slot)
        if current is None:
            raise MediaConflictError(f"El espacio '{block_id}' no tiene imagen.")
        self._close(draft, current, MediaAssetStatus.REMOVED, MediaEventAction.REMOVED, actor_id, block_id)
        slot.asset = None
        self.reviews._commit(draft, "imagen quitada")
        return current

    def discard(self, draft_id: str, asset_id: str, actor_id: str) -> MediaAsset:
        """Descarta un archivo vivo que quedó sin espacio tras una regeneración (ADR-015 §7)."""
        draft = self._editable(draft_id)
        asset = self._asset_of(draft_id, asset_id)
        if asset.status not in _LIVE:
            raise MediaConflictError("Ese archivo ya está descartado.")
        if self._block_of(draft, asset) is not None:
            raise MediaConflictError("El archivo ocupa un espacio; quítelo desde ese espacio.")
        self._close(draft, asset, MediaAssetStatus.REMOVED, MediaEventAction.REMOVED, actor_id, None, "sin espacio")
        self.reviews._commit(draft, "imagen descartada")
        return asset

    def place(self, draft_id: str, asset_id: str, block_id: str, actor_id: str) -> MediaAsset:
        """Coloca un archivo vivo sin espacio en un espacio vacío (ADR-015 §7)."""
        draft = self._editable(draft_id)
        asset = self._asset_of(draft_id, asset_id)
        if asset.status not in _LIVE:
            raise MediaConflictError("Ese archivo está descartado y no se puede colocar.")
        if self._block_of(draft, asset) is not None:
            raise MediaConflictError("El archivo ya ocupa un espacio.")
        _, _, slot = self._slot(draft, block_id)
        if slot.asset is not None:
            raise MediaConflictError(f"El espacio '{block_id}' ya tiene una imagen; quítela primero.")
        slot.asset = MediaAssetRef(asset_id=asset.asset_id)
        self._event(draft, actor_id, MediaEventAction.PLACED, asset.asset_id, block_id)
        self.reviews._commit(draft, "imagen colocada")
        return asset

    # ------------------------------------------------------------------ internos
    def _editable(self, draft_id: str) -> ReviewableDraft:
        draft = self.reviews.repo.get(draft_id)
        self.reviews._require_editable(draft)
        return draft

    @staticmethod
    def _slot(draft: ReviewableDraft, block_id: str) -> Tuple[LearningNode, Any, MediaBlock]:
        for node, artifact, block in slots_of(draft.bundle):
            if block.block_id == block_id:
                if block.media_kind != MediaKind.IMAGE:
                    raise ValueError(
                        f"El espacio '{block_id}' es de video; el video se sube como material final del artefacto."
                    )
                return node, artifact, block
        raise ValueError(f"El borrador no tiene un espacio de medio '{block_id}'.")

    def _current(self, slot: MediaBlock) -> Optional[MediaAsset]:
        if slot.asset is None:
            return None
        try:
            asset = self.store.get(slot.asset.asset_id)
        except MediaNotFoundError:
            return None
        return asset if asset.status in _LIVE else None

    def _asset_of(self, draft_id: str, asset_id: str) -> MediaAsset:
        asset = self.store.get(asset_id)
        if asset.draft_id != draft_id:
            # Un archivo de otro borrador no se revela: se responde como si no existiera.
            raise MediaNotFoundError(asset_id)
        return asset

    @staticmethod
    def _block_of(draft: ReviewableDraft, asset: MediaAsset) -> Optional[str]:
        for _, _, block in slots_of(draft.bundle):
            if block.asset is not None and block.asset.asset_id == asset.asset_id:
                return block.block_id
        return None

    def _close(
        self,
        draft: ReviewableDraft,
        asset: MediaAsset,
        status: MediaAssetStatus,
        action: MediaEventAction,
        actor_id: str,
        block_id: Optional[str],
        detail: Optional[str] = None,
    ) -> None:
        asset.status, asset.decided_by, asset.decided_at = status, actor_id, _now()
        self.store.save(asset)
        self._event(draft, actor_id, action, asset.asset_id, block_id, detail)

    @staticmethod
    def _event(
        draft: ReviewableDraft,
        actor_id: str,
        action: MediaEventAction,
        asset_id: str,
        block_id: Optional[str],
        detail: Optional[str] = None,
    ) -> None:
        draft.media_events.append(
            MediaEvent(actor_id=actor_id, action=action, asset_id=asset_id, block_id=block_id, detail=detail)
        )

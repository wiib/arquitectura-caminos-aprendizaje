"""
Servicio de revisión humana (human-in-the-loop): ningún material llega al empaquetado ni al estudiante
sin la aprobación explícita de un docente o responsable.

Máquina de estados:
    PENDING_REVIEW --APPROVE--------------> APPROVED (terminal, se empaqueta)
    PENDING_REVIEW --REQUEST_CHANGES------> CHANGES_REQUESTED --edición/adjunto--> PENDING_REVIEW
    PENDING_REVIEW --REQUEST_REGENERATION-> REGENERATION_REQUESTED --regenerate--> PENDING_REVIEW
    PENDING_REVIEW | CHANGES_REQUESTED | REGENERATION_REQUESTED --REJECT--> REJECTED (terminal)
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
import logging

from src.shared.models import (
    ArtifactPayload,
    ArtifactType,
    ContentOrigin,
    EducationalArtifact,
    LearningPathBundle,
    MaterialKind,
    MaterialRole,
    MediaAsset,
    MediaAssetStatus,
    MediaBlock,
    MediaEvent,
    MediaEventAction,
    MediaKind,
    ReviewAction,
    ReviewRecord,
    ReviewScopeMode,
    ReviewStatus,
    TextBlock,
    VideoProductionBrief,
    derive_speech_text,
    derive_text_content,
)
from ..config import settings
from ..packaging.bundle_packager import BundlePackager
from ..validation.block_rules import bundle_block_errors, normalize_teacher_blocks, restore_media_assets
from ..validation.schema_validator import SyntacticValidator
from .bundle_editor import RegenerationScope, ScopeViolationError, resolve_scope, splice_units
from .access import AccessDeniedError
from .change_audit import audit_candidate, assert_locality, diff_bundles
from .draft_copy import copy_into_new_draft
from .draft_repository import DraftRepository, ReviewableDraft
from .material_store import MaterialStore
from .media_store import MediaNotFoundError, MediaStore

logger = logging.getLogger(__name__)

_SNAPSHOT_FIELDS = ("revision", "bundle_version", "status", "reason", "saved_at")

RegenerateFn = Callable[
    [ReviewableDraft, str, RegenerationScope], Tuple[LearningPathBundle, Dict[str, Any]]
]

MAX_BUNDLE_MEDIA_BYTES = 400 * 1024 * 1024  # RNF-04: bundles <= 400 MB

_EDITABLE = {ReviewStatus.PENDING_REVIEW, ReviewStatus.CHANGES_REQUESTED}
_REVIEWABLE = {ReviewStatus.PENDING_REVIEW, ReviewStatus.CHANGES_REQUESTED, ReviewStatus.REGENERATION_REQUESTED}
_COMMENT_REQUIRED = {ReviewAction.REQUEST_CHANGES, ReviewAction.REQUEST_REGENERATION, ReviewAction.REJECT}


class InvalidTransitionError(Exception):
    pass


class ApprovalBlockedError(Exception):
    def __init__(self, reasons: List[str]):
        self.reasons = reasons
        super().__init__("; ".join(reasons))


class ReviewService:
    def __init__(
        self,
        repository: Optional[DraftRepository] = None,
        materials: Optional[MaterialStore] = None,
        validator: Optional[SyntacticValidator] = None,
        bundles_dir: Optional[Path] = None,
        media: Optional[MediaStore] = None,
    ):
        self.repo = repository or DraftRepository()
        self.materials = materials or MaterialStore()
        self.media = media or MediaStore()
        self.validator = validator or SyntacticValidator()
        self.bundles_dir = Path(bundles_dir or settings.bundles_storage_dir)

    # ------------------------------------------------------------------ creación
    def create_draft(
        self,
        owner_id: str,
        bundle: LearningPathBundle,
        generation_request: Dict[str, Any],
        generation_metrics: Dict[str, Any],
        reference_material_ids: Optional[List[str]] = None,
        assigned_reviewer_ids: Optional[List[str]] = None,
        source_plan_id: Optional[str] = None,
    ) -> ReviewableDraft:
        draft = ReviewableDraft(
            owner_id=owner_id,
            assigned_reviewer_ids=assigned_reviewer_ids or [],
            bundle=bundle,
            generation_request=generation_request,
            generation_metrics=generation_metrics,
            reference_material_ids=reference_material_ids or [],
            source_plan_id=source_plan_id,
        )
        self.repo.save(draft, reason="creación")
        for mid in draft.reference_material_ids:
            self.materials.attach_to_draft(mid, draft.draft_id)
        return draft

    # ------------------------------------------------------------------ decisiones
    def review(
        self,
        draft_id: str,
        reviewer_id: str,
        action: ReviewAction,
        comment: Optional[str] = None,
        target_node_id: Optional[str] = None,
        target_artifact_id: Optional[str] = None,
        scope_mode: ReviewScopeMode = ReviewScopeMode.FULL_PATH,
        target_node_ids: Optional[List[str]] = None,
        target_artifact_ids: Optional[List[str]] = None,
        target_block_ids: Optional[List[str]] = None,
    ) -> ReviewableDraft:
        draft = self.repo.get(draft_id)
        if draft.status not in _REVIEWABLE:
            raise InvalidTransitionError(f"Un borrador en estado {draft.status.value} ya no admite decisiones.")
        if action in _COMMENT_REQUIRED and not (comment and comment.strip()):
            raise ValueError("Esta decisión requiere un comentario con las instrucciones o el motivo.")
        if action == ReviewAction.APPROVE and draft.status != ReviewStatus.PENDING_REVIEW:
            raise InvalidTransitionError("Solo se puede aprobar un borrador en PENDING_REVIEW (re-envíe tras los cambios).")
        if action == ReviewAction.REQUEST_CHANGES and draft.status != ReviewStatus.PENDING_REVIEW:
            raise InvalidTransitionError("Los cambios solo se solicitan sobre un borrador en PENDING_REVIEW.")
        if action == ReviewAction.REQUEST_REGENERATION and draft.status == ReviewStatus.REGENERATION_REQUESTED:
            raise InvalidTransitionError("La regeneración ya fue solicitada.")

        # El ámbito se valida al solicitarlo: el docente recibe el error antes de gastar una generación.
        scope = RegenerationScope(
            mode=scope_mode if action == ReviewAction.REQUEST_REGENERATION else ReviewScopeMode.FULL_PATH,
            node_ids=list(target_node_ids or ([target_node_id] if target_node_id else [])),
            artifact_ids=list(target_artifact_ids or ([target_artifact_id] if target_artifact_id else [])),
            block_ids=list(dict.fromkeys(target_block_ids or [])),
        )
        if action == ReviewAction.REQUEST_REGENERATION and scope.is_full_path and scope.block_ids:
            raise ScopeViolationError("La regeneración por bloques requiere el ámbito NODES.")
        if not scope.is_full_path:
            scope.replaceable_asset_ids = self._generated_asset_ids(draft)
            resolve_scope(draft.bundle, scope)

        record = ReviewRecord(
            reviewer_id=reviewer_id,
            action=action,
            comment=comment,
            target_node_id=target_node_id,
            target_artifact_id=target_artifact_id,
            scope_mode=scope.mode,
            target_node_ids=scope.node_ids,
            target_artifact_ids=scope.artifact_ids,
            target_block_ids=scope.block_ids,
        )

        if action == ReviewAction.APPROVE:
            self._approve(draft, record)
        else:
            draft.status = {
                ReviewAction.REQUEST_CHANGES: ReviewStatus.CHANGES_REQUESTED,
                ReviewAction.REQUEST_REGENERATION: ReviewStatus.REGENERATION_REQUESTED,
                ReviewAction.REJECT: ReviewStatus.REJECTED,
            }[action]

        draft.review_history.append(record)
        return self.repo.save(draft)

    def _approve(self, draft: ReviewableDraft, record: ReviewRecord) -> None:
        reasons = self._approval_blockers(draft.bundle)
        if reasons:
            raise ApprovalBlockedError(reasons)

        media: Dict[str, bytes] = {}
        for node in draft.bundle.nodes:
            for art in node.artifacts:
                mid = art.content_payload.media_material_id
                if mid:
                    m = self.materials.get(mid)
                    media[f"media/{m.material_id}_{m.filename}"] = self.materials.read_bytes(m)

        package, image_files, image_manifest = self._package_images(draft)
        self._derive_speech_text(package)
        media.update(image_files)

        approval = {
            "approved_by": record.reviewer_id,
            "approved_at": datetime.now(timezone.utc).isoformat(),
            "draft_id": draft.draft_id,
            "review_count": len(draft.review_history) + 1,
        }
        _, sha256, _ = BundlePackager.package_bundle(
            package, output_dir=self.bundles_dir, media_files=media, approval=approval,
            media_assets=image_manifest,
        )
        draft.published_sha256 = sha256
        draft.status = ReviewStatus.APPROVED

    # ------------------------------------------------------------------ imágenes (ADR-015)
    def _generated_asset_ids(self, draft: ReviewableDraft) -> List[str]:
        """
        Imágenes vivas generadas por IA de este borrador: su espacio puede regenerarse (ADR-015 §7). Las copiadas del
        camino de otro docente quedan fuera: se protegen como material del docente (ADR-019, RU-D3).
        """
        return [
            asset.asset_id
            for asset in self.media.list(draft.draft_id)
            if asset.origin == ContentOrigin.AI_GENERATED
            and asset.copied_from_asset_id is None
            and asset.status in (MediaAssetStatus.PENDING_REVIEW, MediaAssetStatus.ACCEPTED)
        ]

    def _discard_orphaned_images(
        self, draft: ReviewableDraft, bundle: LearningPathBundle, replaceable: List[str]
    ) -> List[str]:
        """Tras una regeneración, las imágenes generadas que ya no ocupan un espacio quedan descartadas."""
        referenced = {
            block.asset.asset_id
            for node in bundle.nodes
            for art in node.artifacts
            for block in art.content_payload.blocks or []
            if isinstance(block, MediaBlock) and block.asset is not None
        }
        discarded: List[str] = []
        for asset_id in replaceable:
            if asset_id in referenced:
                continue
            asset = self.media.get(asset_id)
            asset.status, asset.decided_by, asset.decided_at = (
                MediaAssetStatus.REMOVED, "system", datetime.now(timezone.utc)
            )
            self.media.save(asset)
            draft.media_events.append(MediaEvent(
                actor_id="system", action=MediaEventAction.DISCARDED, asset_id=asset_id,
                block_id=asset.block_id, detail="la regeneración dejó vacío el espacio",
            ))
            discarded.append(asset_id)
        return discarded

    def _package_images(self, draft: ReviewableDraft) -> Tuple[LearningPathBundle, Dict[str, bytes], Dict[str, Any]]:
        """
        Copia del bundle para empaquetar: un espacio de imagen sin archivo aceptado se omite y los archivos
        aceptados viajan bajo `media/` con su suma SHA-256 (ADR-015 §6). El borrador conserva sus espacios.
        """
        package = draft.bundle.model_copy(deep=True)
        files: Dict[str, bytes] = {}
        manifest: Dict[str, Any] = {}
        for node in package.nodes:
            for art in node.artifacts:
                blocks = art.content_payload.blocks
                if not blocks:
                    continue
                kept = []
                for block in blocks:
                    if isinstance(block, MediaBlock) and block.media_kind == MediaKind.IMAGE:
                        asset = self._accepted_asset(block)
                        if asset is None:
                            continue
                        path = f"media/{asset.asset_id}.{asset.filename.rsplit('.', 1)[-1]}"
                        files[path] = self.media.read_bytes(asset)
                        manifest[asset.asset_id] = {
                            "path": path,
                            "mime_type": asset.mime_type,
                            "sha256": asset.sha256,
                            "size_bytes": asset.size_bytes,
                            "width": asset.width,
                            "height": asset.height,
                            "origin": asset.origin.value,
                        }
                    kept.append(block)
                art.content_payload.blocks = kept
        return package, files, manifest

    @staticmethod
    def _derive_speech_text(bundle: LearningPathBundle) -> None:
        """
        Deriva `speech_text` de los bloques que se empaquetan (ADR-014 §9, `AU-D13`): el mismo contenido que
        `text_content`, con la notación escrita como palabras. Se calcula sobre la copia empaquetada, después de
        omitir los espacios de imagen sin archivo aceptado. Sin bloques, el campo queda vacío.
        """
        for node in bundle.nodes:
            for art in node.artifacts:
                blocks = art.content_payload.blocks
                art.content_payload.speech_text = derive_speech_text(blocks) if blocks else None

    def _accepted_asset(self, block: MediaBlock) -> Optional[MediaAsset]:
        if block.asset is None:
            return None
        try:
            asset = self.media.get(block.asset.asset_id)
        except MediaNotFoundError:
            return None
        return asset if asset.status == MediaAssetStatus.ACCEPTED else None

    # ------------------------------------------------------------------ publicación (sync downstream)
    def published_catalog(self) -> List[ReviewableDraft]:
        """Última versión aprobada de cada bundle: lo único que puede distribuirse a los móviles (RNF-15)."""
        latest: Dict[str, ReviewableDraft] = {}
        for draft in self.repo.list(ReviewStatus.APPROVED):
            current = latest.get(draft.bundle.bundle_id)
            if current is None or draft.bundle.version > current.bundle.version:
                latest[draft.bundle.bundle_id] = draft
        return list(latest.values())

    def pending_for(self, installed: Dict[str, int]) -> List[ReviewableDraft]:
        """Bundles publicados que el dispositivo no tiene o tiene en una versión anterior."""
        return [
            d for d in self.published_catalog()
            if installed.get(d.bundle.bundle_id, 0) < d.bundle.version
        ]

    # ------------------------------------------------------------------ versiones de un camino (ADR-019)
    def published_versions(self, bundle_id: str) -> List[ReviewableDraft]:
        """Versiones aprobadas de un camino, de la más antigua a la más nueva (una por número de versión)."""
        by_version: Dict[int, ReviewableDraft] = {}
        for draft in self.repo.list(ReviewStatus.APPROVED):
            if draft.bundle.bundle_id != bundle_id:
                continue
            current = by_version.get(draft.bundle.version)
            if current is None or draft.updated_at > current.updated_at:
                by_version[draft.bundle.version] = draft
        return [by_version[v] for v in sorted(by_version)]

    def published_version(self, bundle_id: str, version: int) -> Optional[ReviewableDraft]:
        return next((d for d in self.published_versions(bundle_id) if d.bundle.version == version), None)

    def latest_published_version(self, bundle_id: str) -> Optional[int]:
        versions = self.published_versions(bundle_id)
        return versions[-1].bundle.version if versions else None

    def pending_for_course(
        self, bundle_ids: List[str], pinned_versions: Dict[str, int], installed: Dict[str, int]
    ) -> List[ReviewableDraft]:
        """
        Caminos de un curso que el teléfono no tiene: los propios en su última versión aprobada y los reutilizados en
        la versión que el docente aceptó (RU-D2), aunque el autor haya aprobado otra o esté revisando una nueva.
        """
        latest = {d.bundle.bundle_id: d for d in self.published_catalog()}
        pending = []
        for bundle_id in bundle_ids:
            if bundle_id in pinned_versions:
                draft = self.published_version(bundle_id, pinned_versions[bundle_id])
            else:
                draft = latest.get(bundle_id)
            if draft is not None and installed.get(bundle_id, 0) < draft.bundle.version:
                pending.append(draft)
        return pending

    def create_new_version(self, draft_id: str, user_id: str) -> ReviewableDraft:
        """
        Versión nueva de un camino aprobado (RU-D11): un borrador sucesor del mismo camino con versión +1, pendiente de
        revisión. APPROVED sigue siendo terminal y la versión aprobada se distribuye hasta que se apruebe la nueva.
        """
        source = self.repo.get(draft_id)
        if source.owner_id != user_id:
            raise AccessDeniedError("Solo el autor del camino puede crear una versión nueva.")
        if source.status != ReviewStatus.APPROVED:
            raise InvalidTransitionError("Solo se crea una versión nueva desde un camino aprobado.")
        bundle_id = source.bundle.bundle_id
        if source.bundle.version != self.latest_published_version(bundle_id):
            raise InvalidTransitionError("La versión nueva se crea desde la última versión aprobada del camino.")
        if any(d.bundle.bundle_id == bundle_id and d.status in _REVIEWABLE for d in self.repo.list()):
            raise InvalidTransitionError("Este camino ya tiene una versión nueva en revisión.")
        return copy_into_new_draft(
            self,
            source,
            owner_id=source.owner_id,
            bundle_id=bundle_id,
            version=source.bundle.version + 1,
            actor_id=user_id,
            provenance={"source_draft_id": source.draft_id, "source_version": source.bundle.version},
            assigned_reviewer_ids=source.assigned_reviewer_ids,
        )

    def _approval_blockers(self, bundle: LearningPathBundle) -> List[str]:
        reasons = []
        total_media = 0
        for node in bundle.nodes:
            for art in node.artifacts:
                payload = art.content_payload
                if art.artifact_type == ArtifactType.VIDEO_LESSON and not payload.media_material_id:
                    reasons.append(
                        f"El artefacto de video '{art.artifact_id}' aún no tiene el video final subido por el docente."
                    )
                if payload.media_material_id:
                    try:
                        total_media += self.materials.get(payload.media_material_id).size_bytes
                    except Exception:
                        reasons.append(f"El material '{payload.media_material_id}' de '{art.artifact_id}' no existe.")
        # Imágenes de los espacios MEDIA (ADR-015 §6): ninguna pendiente y dentro del presupuesto.
        image_bytes = 0
        for node in bundle.nodes:
            for art in node.artifacts:
                for block in art.content_payload.blocks or []:
                    if not isinstance(block, MediaBlock) or block.asset is None:
                        continue
                    try:
                        asset = self.media.get(block.asset.asset_id)
                    except MediaNotFoundError:
                        reasons.append(
                            f"La imagen del espacio '{block.block_id}' de '{art.artifact_id}' no existe en el servidor."
                        )
                        continue
                    if asset.status == MediaAssetStatus.PENDING_REVIEW:
                        reasons.append(
                            f"La imagen del espacio '{block.block_id}' de '{art.artifact_id}' sigue pendiente de "
                            "revisión: acéptela, genere otra o quítela."
                        )
                    elif asset.status == MediaAssetStatus.ACCEPTED:
                        image_bytes += asset.size_bytes
        image_budget = settings.media_max_bundle_images_mb * 1024 * 1024
        if image_bytes > image_budget:
            reasons.append(
                f"Las imágenes suman {image_bytes // (1024 * 1024)} MB y exceden el presupuesto de "
                f"{settings.media_max_bundle_images_mb} MB por bundle."
            )
        total_media += image_bytes
        if total_media > MAX_BUNDLE_MEDIA_BYTES:
            reasons.append(
                f"El material multimedia suma {total_media // (1024 * 1024)} MB y excede el máximo de "
                f"{MAX_BUNDLE_MEDIA_BYTES // (1024 * 1024)} MB por bundle (RNF-04)."
            )
        return reasons

    # ------------------------------------------------------------------ edición manual
    def edit_bundle(self, draft_id: str, editor_id: str, edited: LearningPathBundle) -> ReviewableDraft:
        draft = self.repo.get(draft_id)
        self._require_editable(draft)

        is_valid, validated, errors = self.validator.validate_payload(edited.model_dump(mode="json"))
        if not is_valid or validated is None:
            raise ValueError("El material editado no cumple el esquema: " + "; ".join(errors[:5]))

        # Bloques (ADR-014): identidad del servidor, campos derivados y la misma secuencia por tipo.
        normalized = normalize_teacher_blocks(validated, draft.bundle)
        errors = bundle_block_errors(normalized, from_model=False)
        if not errors:
            is_valid, validated, errors = self.validator.validate_payload(normalized.model_dump(mode="json"))
        if errors or validated is None:
            raise ValueError("El material editado no cumple el contrato de bloques: " + "; ".join(errors[:5]))

        previous = {a.artifact_id: a for n in draft.bundle.nodes for a in n.artifacts}
        for node in validated.nodes:
            for art in node.artifacts:
                old = previous.get(art.artifact_id)
                if old is None or old.content_payload != art.content_payload:
                    if art.origin == ContentOrigin.AI_GENERATED:
                        art.origin = ContentOrigin.TEACHER_EDITED

        validated.bundle_id, validated.version = draft.bundle.bundle_id, draft.bundle.version
        draft.bundle = validated
        draft.status = ReviewStatus.PENDING_REVIEW
        return self._commit(draft, "edición manual")

    def attach_final_material(self, draft_id: str, material_id: str, editor_id: str) -> ReviewableDraft:
        """Sustituye el contenido de un artefacto por material definitivo subido manualmente por el docente."""
        draft = self.repo.get(draft_id)
        self._require_editable(draft)
        material = self.materials.get(material_id)
        if material.role != MaterialRole.FINAL or not material.target_artifact_id:
            raise ValueError("Solo el material con rol FINAL y artefacto destino puede adjuntarse.")

        artifact = self._find_artifact(draft.bundle, material.target_artifact_id)
        if material.kind == MaterialKind.TEXT and material.extracted_text and len(material.extracted_text) >= 10:
            artifact.content_payload.text_content = material.extracted_text
            # El texto del docente sustituye el contenido completo: los bloques generados ya no lo describen.
            artifact.content_payload.blocks = None
        else:
            artifact.content_payload.media_material_id = material.material_id
        artifact.origin = ContentOrigin.TEACHER_MANUAL

        self.materials.attach_to_draft(material.material_id, draft.draft_id)
        draft.status = ReviewStatus.PENDING_REVIEW
        return self._commit(draft, "material final adjunto")

    def check_video_brief_replaceable(self, draft: ReviewableDraft, node_id: str, artifact_id: str) -> None:
        """«Rehacer guía» (ADR-021): el ``VIDEO_LESSON`` es del nodo, tiene guía y aún no tiene video final."""
        self._require_editable(draft)
        node = next((n for n in draft.bundle.nodes if n.node_id == node_id), None)
        if node is None:
            raise ValueError(f"El nodo '{node_id}' no existe en el borrador.")
        target = next((a for a in node.artifacts if a.artifact_id == artifact_id), None)
        if target is None or target.artifact_type != ArtifactType.VIDEO_LESSON:
            raise ValueError(f"El nodo '{node_id}' no tiene el video '{artifact_id}'.")
        if target.content_payload.media_material_id:
            raise ValueError(f"El artefacto '{artifact_id}' ya tiene el video final subido por el docente.")
        if target.content_payload.video_brief is None:
            raise ValueError(f"El artefacto '{artifact_id}' no tiene una guía que rehacer.")

    def add_video_lesson(
        self,
        draft_id: str,
        node_id: str,
        brief: VideoProductionBrief,
        artifact_id: Optional[str] = None,
        replace: bool = False,
    ) -> ReviewableDraft:
        """
        Adjunta la guía de producción de un video.

        Si el nodo ya tiene un ``VIDEO_LESSON`` planificado como marcador de posición (creado por
        la materialización por nodo), la guía rellena **ese mismo artefacto** por su ID y no se
        agrega un duplicado. Sin marcador previo se conserva el comportamiento histórico de
        añadir un artefacto nuevo ``vid_*``. Con ``replace`` la guía sustituye a la del
        ``VIDEO_LESSON`` indicado, que debe existir y no tener video final («Rehacer guía», ADR-021).
        """
        draft = self.repo.get(draft_id)
        if replace:
            if artifact_id is None:
                raise ValueError("Rehacer una guía exige indicar su video.")
            self.check_video_brief_replaceable(draft, node_id, artifact_id)
        self._require_editable(draft)
        node = next((n for n in draft.bundle.nodes if n.node_id == node_id), None)
        if node is None:
            raise ValueError(f"El nodo '{node_id}' no existe en el borrador.")
        existing = {a.artifact_id: a for n in draft.bundle.nodes for a in n.artifacts}

        target: Optional[EducationalArtifact] = None
        if artifact_id is not None and artifact_id in existing:
            target = existing[artifact_id]
            if all(artifact.artifact_id != artifact_id for artifact in node.artifacts):
                raise ValueError(
                    f"El artefacto '{artifact_id}' no pertenece al nodo '{node_id}'."
                )
            if target.artifact_type != ArtifactType.VIDEO_LESSON:
                raise ValueError(
                    f"El artefacto '{artifact_id}' no es un VIDEO_LESSON y no admite una guía de video."
                )
            if target.content_payload.media_material_id:
                raise ValueError(
                    f"El artefacto '{artifact_id}' ya tiene el video final subido por el docente."
                )
            if target.content_payload.video_brief is not None and not replace:
                raise ValueError(f"El artefacto '{artifact_id}' ya tiene una guía de video.")
        elif artifact_id is None:
            # Marcador de posición planificado: se rellena antes de considerar añadir otro video.
            target = next(
                (
                    artifact
                    for artifact in node.artifacts
                    if artifact.artifact_type == ArtifactType.VIDEO_LESSON
                    and artifact.content_payload.video_brief is None
                    and artifact.content_payload.media_material_id is None
                ),
                None,
            )

        if target is not None:
            target.content_payload.video_brief = brief
            target.content_payload.text_content = brief.script_summary
            blocks = target.content_payload.blocks or []
            text_block = next((block for block in blocks if isinstance(block, TextBlock)), None)
            if text_block is not None:
                # El resumen del guion ocupa el bloque de texto del video (ADR-014).
                text_block.text = brief.script_summary[:3000]
                target.content_payload.text_content = derive_text_content(blocks)
            return self._commit(draft, "guía de video rehecha" if replace else "guía de video completada")

        artifact_id = artifact_id or f"vid_{node_id}_{sum(1 for i in existing if i.startswith('vid_')) + 1}"
        if artifact_id in existing:
            raise ValueError(f"El artefacto '{artifact_id}' ya existe.")
        node.artifacts.append(
            EducationalArtifact(
                artifact_id=artifact_id,
                artifact_type=ArtifactType.VIDEO_LESSON,
                content_payload=ArtifactPayload(text_content=brief.script_summary, video_brief=brief),
            )
        )
        return self._commit(draft, "guía de video añadida")

    # ------------------------------------------------------------------ regeneración
    def regenerate(self, draft_id: str, regenerate_fn: RegenerateFn) -> ReviewableDraft:
        draft = self.repo.get(draft_id)
        if draft.status != ReviewStatus.REGENERATION_REQUESTED:
            raise InvalidTransitionError("La regeneración solo procede tras una solicitud explícita del revisor.")
        request = next(
            (r for r in reversed(draft.review_history) if r.action == ReviewAction.REQUEST_REGENERATION), None
        )
        instructions = (request.comment if request else "") or ""
        scope = self._scope_of(request)
        scope.replaceable_asset_ids = self._generated_asset_ids(draft)
        replaceable = list(scope.replaceable_asset_ids)
        previous = draft.bundle.model_copy(deep=True)

        attempts = 0
        audit: Dict[str, Any] = {}
        while True:
            attempts += 1
            try:
                candidate, metrics = regenerate_fn(draft, instructions, scope)
                # El modelo no recibe los archivos de los espacios MEDIA: se devuelven antes del empalme
                # para que un espacio intacto no cuente como cambio.
                restored = restore_media_assets(candidate, previous, replaceable)
                if restored:
                    metrics = {**metrics, "media_restored": restored}

                if scope.is_full_path:
                    # El modelo reescribió el camino completo: el servidor solo rescata el material propio.
                    new_bundle, reinserted = self._preserve_manual_material(previous, candidate)
                    if reinserted:
                        metrics = {**metrics, "manual_reinserted": reinserted}
                else:
                    # Modo acotado: solo el ámbito se empalma sobre la versión vigente.
                    audit["candidate"] = audit_candidate(previous, candidate, scope)
                    new_bundle, report = splice_units(previous, candidate, scope)
                    assert_locality(previous, new_bundle, scope)
                    metrics = {**metrics, "splice": report}
                break

            except ScopeViolationError as exc:
                if scope.is_full_path or attempts >= 2:
                    raise
                # Política aprobada: rechazo y un único reintento con la violación explicada.
                logger.warning("Regeneración acotada rechazada; se reintenta una vez: %s", exc)
                audit["retry"] = {"attempts": attempts + 1, "first_error": str(exc)}
                scope = RegenerationScope(
                    mode=scope.mode,
                    node_ids=list(scope.node_ids),
                    artifact_ids=list(scope.artifact_ids),
                    block_ids=list(scope.block_ids),
                    replaceable_asset_ids=list(replaceable),
                    retry_note=(
                        "La respuesta anterior no respetó el ámbito solicitado: "
                        f"{exc} Devuelve exactamente los nodos y artefactos pedidos, con sus "
                        "identificadores y su estructura intactos."
                    ),
                )

        if audit:
            metrics = {**metrics, "scope_audit": {**audit, "attempts": attempts}}
        # Aviso para el portal cuando el modelo devolvió lo mismo; la versión se guarda igual para que la
        # solicitud quede resuelta y auditada.
        metrics = {**metrics, "unchanged": self._same_content(previous, new_bundle)}

        discarded = self._discard_orphaned_images(draft, new_bundle, replaceable)
        if discarded:
            metrics = {**metrics, "media_discarded": discarded}

        new_bundle.bundle_id = draft.bundle.bundle_id
        new_bundle.version = draft.bundle.version + 1
        draft.bundle = new_bundle
        draft.generation_metrics = metrics
        draft.regeneration_count += 1
        draft.status = ReviewStatus.PENDING_REVIEW
        return self._commit(draft, "regeneración")

    @staticmethod
    def _same_content(previous: LearningPathBundle, current: LearningPathBundle) -> bool:
        exclude = {"bundle_id", "version"}
        return previous.model_dump(mode="json", exclude=exclude) == current.model_dump(mode="json", exclude=exclude)

    @staticmethod
    def _scope_of(record: Optional[ReviewRecord]) -> RegenerationScope:
        """Ámbito solicitado en la última petición de regeneración (admite decisiones previas a la fase 3)."""
        if record is None:
            return RegenerationScope()
        node_ids = list(record.target_node_ids)
        artifact_ids = list(record.target_artifact_ids)
        if record.target_node_id and record.target_node_id not in node_ids:
            node_ids.append(record.target_node_id)
        if record.target_artifact_id and record.target_artifact_id not in artifact_ids:
            artifact_ids.append(record.target_artifact_id)
        block_ids = list(record.target_block_ids)
        mode = record.scope_mode if (node_ids or artifact_ids or block_ids) else ReviewScopeMode.FULL_PATH
        return RegenerationScope(mode=mode, node_ids=node_ids, artifact_ids=artifact_ids, block_ids=block_ids)

    @staticmethod
    def _preserve_manual_material(
        previous: LearningPathBundle, new_bundle: LearningPathBundle
    ) -> Tuple[LearningPathBundle, List[str]]:
        """
        Reinserta el material propio del docente que la nueva versión hubiera perdido.

        Si el nodo que lo contenía desapareció, la regeneración se cancela con un error explícito en
        lugar de descartarlo en silencio (hallazgo F1 de `FINDINGS-regeneration.md`).
        """
        manual = {
            a.artifact_id: (n.node_id, a)
            for n in previous.nodes for a in n.artifacts
            if a.origin == ContentOrigin.TEACHER_MANUAL
        }
        if not manual:
            return new_bundle, []

        for node in new_bundle.nodes:
            node.artifacts = [
                manual[a.artifact_id][1].model_copy(deep=True) if a.artifact_id in manual else a
                for a in node.artifacts
            ]

        present = {a.artifact_id for n in new_bundle.nodes for a in n.artifacts}
        reinserted: List[str] = []
        for artifact_id, (node_id, artifact) in manual.items():
            if artifact_id in present:
                continue
            target_node = next((n for n in new_bundle.nodes if n.node_id == node_id), None)
            if target_node is None:
                raise ScopeViolationError(
                    f"La nueva versión eliminó el nodo '{node_id}', que contenía su material propio "
                    f"'{artifact_id}'. Se canceló la regeneración para no perderlo."
                )
            target_node.artifacts.append(artifact.model_copy(deep=True))
            reinserted.append(artifact_id)
        return new_bundle, reinserted

    # ------------------------------------------------------------------ utilidades
    def _commit(self, draft: ReviewableDraft, reason: str) -> ReviewableDraft:
        """Persiste el borrador y registra una instantánea del bundle (historial de versiones, D-07)."""
        return self.repo.save(draft, reason=reason)

    def list_versions(self, draft_id: str) -> List[Dict[str, Any]]:
        return self.repo.list_versions(draft_id)

    def get_version(self, draft_id: str, revision: int) -> Dict[str, Any]:
        return self.repo.get_version(draft_id, revision)

    def diff_versions(
        self,
        draft_id: str,
        from_revision: Optional[int] = None,
        to_revision: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Compara dos revisiones del borrador. Sin argumentos compara la versión vigente con la anterior,
        que es lo que muestra «Cambios de esta versión» (D-07).
        """
        draft = self.repo.get(draft_id)
        to_revision = to_revision if to_revision is not None else draft.revision
        from_revision = from_revision if from_revision is not None else to_revision - 1
        if from_revision > to_revision:
            raise ValueError("La revisión inicial no puede ser posterior a la final.")

        if to_revision == draft.revision:
            current = draft.bundle.model_dump(mode="json")
            to_meta: Dict[str, Any] = {
                "revision": draft.revision,
                "bundle_version": draft.bundle.version,
                "status": draft.status.value,
                "reason": "versión vigente",
                "saved_at": draft.updated_at.isoformat(),
            }
        else:
            snapshot = self.repo.get_version(draft_id, to_revision)
            current = snapshot["bundle"]
            to_meta = {key: snapshot[key] for key in _SNAPSHOT_FIELDS}

        from_revision = from_revision if from_revision is not None else to_revision - 1
        if from_revision < 1:
            empty = diff_bundles(
                LearningPathBundle.model_validate(current), LearningPathBundle.model_validate(current)
            )
            return {"from": None, "to": to_meta, "changes": empty, "is_initial": True}

        snapshot = self.repo.get_version(draft_id, from_revision)
        changes = diff_bundles(
            LearningPathBundle.model_validate(snapshot["bundle"]),
            LearningPathBundle.model_validate(current),
        )
        return {
            "from": {key: snapshot[key] for key in _SNAPSHOT_FIELDS},
            "to": to_meta,
            "changes": changes,
            "is_initial": False,
        }

    @staticmethod
    def _require_editable(draft: ReviewableDraft) -> None:
        if draft.status not in _EDITABLE:
            raise InvalidTransitionError(f"Un borrador en estado {draft.status.value} no es editable.")

    @staticmethod
    def _find_artifact(bundle: LearningPathBundle, artifact_id: str) -> EducationalArtifact:
        for node in bundle.nodes:
            for art in node.artifacts:
                if art.artifact_id == artifact_id:
                    return art
        raise ValueError(f"El artefacto '{artifact_id}' no existe en el borrador.")

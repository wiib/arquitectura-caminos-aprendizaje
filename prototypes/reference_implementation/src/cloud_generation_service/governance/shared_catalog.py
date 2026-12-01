"""
Catálogo compartido de caminos entre docentes, de solo lectura (ADR-019; PLAN-reutilizar-caminos.md, F2).

Un docente ve los caminos de los demás —aprobados y en revisión, nunca los rechazados— para reutilizarlos. El catálogo
no identifica al autor (RU-D4): sus resúmenes no llevan propietario, revisores, borrador ni historial. La destreza se
empareja con el código registrado al generar (`SKILL`) o, en caminos anteriores sin él, con los códigos que recuperó
el RAG (`RELATED`, RU-D5).
"""

import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional

from src.shared.models import ReviewStatus, SubjectArea, TargetGradeLevel

from ..curriculum_codes import normalize_standard_code, standard_codes_in
from .draft_copy import PEDAGOGICAL_REQUEST_KEYS, copy_into_new_draft
from .draft_repository import ReviewableDraft


class SharedPathStatus(str, Enum):
    """Estado visible para otros docentes: aprobado o en revisión (pendiente, con cambios o en regeneración)."""

    APPROVED = "APPROVED"
    IN_REVIEW = "IN_REVIEW"


class SkillMatch(str, Enum):
    SKILL = "SKILL"
    RELATED = "RELATED"


class SharedPathNotFoundError(Exception):
    """El camino no existe o no se comparte (rechazado)."""


_IN_REVIEW = {ReviewStatus.PENDING_REVIEW, ReviewStatus.CHANGES_REQUESTED, ReviewStatus.REGENERATION_REQUESTED}


@dataclass(frozen=True)
class SharedPath:
    """Un camino visto desde el catálogo; el borrador queda dentro y nunca se expone tal cual."""

    draft: ReviewableDraft
    status: SharedPathStatus
    match: Optional[SkillMatch]

    @property
    def skill_code(self) -> Optional[str]:
        return skill_code_of(self.draft)


def skill_code_of(draft: ReviewableDraft) -> Optional[str]:
    """Destreza registrada al generar; los borradores con un valor ilegible se tratan como sin destreza."""
    try:
        return normalize_standard_code(draft.generation_request.get("curriculum_standard_code"))
    except ValueError:
        return None


def shared_status(draft: ReviewableDraft) -> Optional[SharedPathStatus]:
    if draft.status == ReviewStatus.APPROVED:
        return SharedPathStatus.APPROVED
    if draft.status in _IN_REVIEW:
        return SharedPathStatus.IN_REVIEW
    return None


def _match(draft: ReviewableDraft, skill_code: str) -> Optional[SkillMatch]:
    if skill_code_of(draft) == skill_code:
        return SkillMatch.SKILL
    if skill_code in standard_codes_in(draft.bundle.curriculum_metadata.rag_source_references):
        return SkillMatch.RELATED
    return None


def _newer(a: ReviewableDraft, b: ReviewableDraft) -> bool:
    return (a.bundle.version, a.updated_at) > (b.bundle.version, b.updated_at)


def _representatives(drafts: List[ReviewableDraft]) -> List[ReviewableDraft]:
    """
    Un borrador por camino. Un camino tiene un borrador por versión (RU-D11): se muestra su última versión aprobada,
    aunque el autor esté revisando una nueva, y si nunca se aprobó, su versión en revisión más reciente. También
    absorbe los borradores sembrados antes de que el servidor asignara siempre la identidad.
    """
    approved: Dict[str, ReviewableDraft] = {}
    open_: Dict[str, ReviewableDraft] = {}
    for draft in drafts:
        group = approved if draft.status == ReviewStatus.APPROVED else open_
        current = group.get(draft.bundle.bundle_id)
        if current is None or _newer(draft, current):
            group[draft.bundle.bundle_id] = draft
    return list({**open_, **approved}.values())


class SharedCatalog:
    def __init__(self, review_service):
        self.reviews = review_service

    def _shareable(self) -> List[ReviewableDraft]:
        return _representatives([d for d in self.reviews.repo.list() if shared_status(d) is not None])

    def list_for(
        self,
        user_id: str,
        skill_code: Optional[str] = None,
        status: Optional[SharedPathStatus] = None,
        subject: Optional[SubjectArea] = None,
        grade_level: Optional[TargetGradeLevel] = None,
    ) -> List[SharedPath]:
        """Caminos de otros docentes; con destreza, solo los que coinciden (primero los registrados para ella)."""
        code = normalize_standard_code(skill_code)
        found: List[SharedPath] = []
        for draft in self._shareable():
            if draft.owner_id == user_id:
                continue
            path_status = shared_status(draft)
            metadata = draft.bundle.curriculum_metadata
            if status is not None and path_status != status:
                continue
            if subject is not None and metadata.subject != subject:
                continue
            if grade_level is not None and metadata.target_level != grade_level:
                continue
            match = _match(draft, code) if code else None
            if code and match is None:
                continue
            found.append(SharedPath(draft, path_status, match))
        found.sort(key=lambda p: p.draft.updated_at, reverse=True)
        found.sort(key=lambda p: 0 if p.match in (SkillMatch.SKILL, None) else 1)
        return found

    def preview(self, bundle_id: str) -> SharedPath:
        for draft in self._shareable():
            if draft.bundle.bundle_id == bundle_id:
                return SharedPath(draft, shared_status(draft), None)
        raise SharedPathNotFoundError(f"No hay un camino compartido con el identificador {bundle_id}.")

    def fork(self, bundle_id: str, user_id: str) -> ReviewableDraft:
        """
        «Crear mi versión» (RU-D3): otro camino, a nombre de `user_id`, pendiente de revisión, desde la versión que
        muestra el catálogo (la última aprobada o, si nunca se aprobó, la que está en revisión, RU-D6).
        """
        source = self.preview(bundle_id).draft
        return copy_into_new_draft(
            self.reviews,
            source,
            owner_id=user_id,
            bundle_id=str(uuid.uuid4()),
            version=1,
            actor_id=user_id,
            provenance={
                "derived_from": {"bundle_id": bundle_id, "version": source.bundle.version},
                "copy_reason": "OWN_VERSION",
            },
            request_keys=PEDAGOGICAL_REQUEST_KEYS,
            protect_media=True,
        )


def summary_fields(path: SharedPath) -> dict:
    """Campos que se muestran a otros docentes; nada que identifique al autor (RU-D4)."""
    draft = path.draft
    metadata = draft.bundle.curriculum_metadata
    return {
        "bundle_id": draft.bundle.bundle_id,
        "title": metadata.title,
        "learning_objective": metadata.learning_objective,
        "subject": metadata.subject,
        "grade_level": metadata.target_level,
        "bloom_target": metadata.bloom_target,
        "status": path.status,
        "has_approved_version": draft.published_sha256 is not None,
        "version": draft.bundle.version,
        "node_count": len(draft.bundle.nodes),
        "artifact_count": sum(len(node.artifacts) for node in draft.bundle.nodes),
        "curriculum_standard_code": path.skill_code,
        "match": path.match,
        "updated_at": draft.updated_at,
    }


__all__ = [
    "SharedCatalog",
    "SharedPath",
    "SharedPathNotFoundError",
    "SharedPathStatus",
    "SkillMatch",
    "shared_status",
    "skill_code_of",
    "summary_fields",
]

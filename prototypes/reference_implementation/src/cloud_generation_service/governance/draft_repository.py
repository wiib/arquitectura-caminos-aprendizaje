"""
Borrador revisable: contenedor del bundle generado, su estado de revisión y su historial de decisiones.
Persistencia en JSON (un archivo por borrador); sustituible por PostgreSQL sin afectar al ReviewService.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import json
import threading
import uuid

from pydantic import BaseModel, Field

from src.shared.models import LearningPathBundle, MediaEvent, ReviewRecord, ReviewStatus
from ..config import settings


class DraftNotFoundError(Exception):
    pass


class ReviewableDraft(BaseModel):
    draft_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    owner_id: str
    assigned_reviewer_ids: List[str] = Field(default_factory=list, description="Responsables adicionales autorizados a revisar.")
    status: ReviewStatus = ReviewStatus.PENDING_REVIEW
    bundle: LearningPathBundle
    generation_request: Dict[str, Any] = Field(default_factory=dict)
    generation_metrics: Dict[str, Any] = Field(default_factory=dict)
    reference_material_ids: List[str] = Field(default_factory=list)
    source_plan_id: Optional[str] = Field(
        None, description="Plan estructural que originó este borrador materializado (trazabilidad)."
    )
    review_history: List[ReviewRecord] = Field(default_factory=list)
    media_events: List[MediaEvent] = Field(
        default_factory=list,
        description="Historial de las imágenes de los espacios MEDIA: quién hizo qué y cuándo (ADR-015, RNF-15).",
    )
    regeneration_count: int = 0
    revision: int = Field(
        0, ge=0, description="Revisión interna de instantáneas; no coincide necesariamente con bundle.version."
    )
    published_sha256: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


VERSION_RETENTION = 5  # instantáneas conservadas por borrador (decisión del plan de regeneración acotada)


class DraftRepository:
    def __init__(self, base_dir: Path = None):
        self.base_dir = Path(base_dir or settings.drafts_storage_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    @staticmethod
    def _validate_id(draft_id: str) -> str:
        if not draft_id.replace("-", "").isalnum():
            raise DraftNotFoundError(draft_id)
        return draft_id

    def _path(self, draft_id: str) -> Path:
        return self.base_dir / f"{self._validate_id(draft_id)}.json"

    def _snapshots_dir(self, draft_id: str) -> Path:
        return self.base_dir / self._validate_id(draft_id)

    def save(self, draft: ReviewableDraft, reason: Optional[str] = None) -> ReviewableDraft:
        """
        Persiste el borrador. Si se indica `reason`, antes registra una instantánea del bundle
        (historial de versiones para el diff de D-07 y para revertir).
        """
        draft.updated_at = datetime.now(timezone.utc)
        with self._lock:
            if reason:
                draft.revision += 1
                self._write_snapshot(draft, reason)
            self._path(draft.draft_id).write_text(draft.model_dump_json(indent=2), encoding="utf-8")
        return draft

    def _write_snapshot(self, draft: ReviewableDraft, reason: str) -> None:
        directory = self._snapshots_dir(draft.draft_id)
        directory.mkdir(parents=True, exist_ok=True)
        payload = {
            "revision": draft.revision,
            "bundle_version": draft.bundle.version,
            "status": draft.status.value,
            "reason": reason,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "bundle": draft.bundle.model_dump(mode="json"),
        }
        path = directory / f"r{draft.revision:04d}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        for stale in sorted(directory.glob("r*.json"))[:-VERSION_RETENTION]:
            stale.unlink(missing_ok=True)

    def list_versions(self, draft_id: str) -> List[Dict[str, Any]]:
        """Metadatos de las instantáneas conservadas, de la más reciente a la más antigua."""
        directory = self._snapshots_dir(draft_id)
        if not directory.is_dir():
            return []
        versions = []
        for path in sorted(directory.glob("r*.json"), reverse=True):
            payload = json.loads(path.read_text(encoding="utf-8"))
            versions.append({
                key: payload[key]
                for key in ("revision", "bundle_version", "status", "reason", "saved_at")
            })
        return versions

    def get_version(self, draft_id: str, revision: int) -> Dict[str, Any]:
        """Instantánea completa (bundle incluido) de una revisión."""
        path = self._snapshots_dir(draft_id) / f"r{revision:04d}.json"
        if not path.is_file():
            raise DraftNotFoundError(f"{draft_id}#r{revision}")
        return json.loads(path.read_text(encoding="utf-8"))

    def get(self, draft_id: str) -> ReviewableDraft:
        path = self._path(draft_id)
        if not path.exists():
            raise DraftNotFoundError(draft_id)
        return ReviewableDraft.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def list(self, status: Optional[ReviewStatus] = None) -> List[ReviewableDraft]:
        drafts = [
            ReviewableDraft.model_validate(json.loads(p.read_text(encoding="utf-8")))
            for p in self.base_dir.glob("*.json")
        ]
        if status is not None:
            drafts = [d for d in drafts if d.status == status]
        return sorted(drafts, key=lambda d: d.created_at, reverse=True)

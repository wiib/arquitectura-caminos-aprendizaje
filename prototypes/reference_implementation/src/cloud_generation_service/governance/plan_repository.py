"""
Persistencia del plan estructural (``PlanDraft``) con instantáneas de revisión.

Un plan vive en un archivo JSON independiente del borrador de contenido. Cada mutación que
indica una razón deja una instantánea en ``storage/plans/{plan_id}/r{n}.json``; se conservan
las últimas cinco para revisar o revertir cambios sin crecer indefinidamente.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import json
import threading

from pydantic import BaseModel, Field, model_validator

from src.shared.models import PathSkeleton, PlanStatus, ReviewRecord
from ..config import settings


class PlanNotFoundError(Exception):
    pass


class PlanDraft(BaseModel):
    """Plan estructural en revisión, separado del borrador que contiene los artefactos."""

    plan_id: str = Field(..., description="UUID del plan; coincide con plan.plan_id.")
    owner_id: str = Field(..., min_length=1)
    assigned_reviewer_ids: List[str] = Field(
        default_factory=list, description="Responsables adicionales autorizados a revisar y editar."
    )
    status: PlanStatus = PlanStatus.PENDING_PLAN_REVIEW
    plan: PathSkeleton
    generation_request: Dict[str, Any] = Field(default_factory=dict)
    generation_metrics: Dict[str, Any] = Field(default_factory=dict)
    reference_material_ids: List[str] = Field(default_factory=list)
    review_history: List[ReviewRecord] = Field(default_factory=list)
    revision: int = Field(
        0, ge=0, description="Revisión interna de instantáneas; no coincide necesariamente con plan.version."
    )
    materialization_job_id: Optional[str] = None
    materialized_draft_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def _identity_must_match(self) -> "PlanDraft":
        if self.plan.plan_id != self.plan_id:
            raise ValueError("plan_id debe coincidir con plan.plan_id.")
        return self


PLAN_VERSION_RETENTION = 5


class PlanDraftRepository:
    """Repositorio JSON de planes; sustituible por PostgreSQL sin cambiar el servicio."""

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = Path(base_dir or settings.plans_storage_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    @staticmethod
    def _validate_id(plan_id: str) -> str:
        if not plan_id or not plan_id.replace("-", "").isalnum():
            raise PlanNotFoundError(plan_id)
        return plan_id

    def _path(self, plan_id: str) -> Path:
        return self.base_dir / f"{self._validate_id(plan_id)}.json"

    def _snapshots_dir(self, plan_id: str) -> Path:
        return self.base_dir / self._validate_id(plan_id)

    def save(self, plan: PlanDraft, reason: Optional[str] = None) -> PlanDraft:
        """
        Persiste el plan. Si se indica ``reason``, registra antes una instantánea de su estado
        (incluida la versión del esqueleto) y poda las más antiguas.
        """
        plan.updated_at = datetime.now(timezone.utc)
        with self._lock:
            if reason:
                plan.revision += 1
                self._write_snapshot(plan, reason)
            self._path(plan.plan_id).write_text(plan.model_dump_json(indent=2), encoding="utf-8")
        return plan

    def _write_snapshot(self, plan: PlanDraft, reason: str) -> None:
        directory = self._snapshots_dir(plan.plan_id)
        directory.mkdir(parents=True, exist_ok=True)
        payload = {
            "revision": plan.revision,
            "plan_version": plan.plan.version,
            "status": plan.status.value,
            "reason": reason,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "plan": plan.plan.model_dump(mode="json"),
        }
        path = directory / f"r{plan.revision:04d}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        for stale in sorted(directory.glob("r*.json"))[:-PLAN_VERSION_RETENTION]:
            stale.unlink(missing_ok=True)

    def list_versions(self, plan_id: str) -> List[Dict[str, Any]]:
        """Metadatos de las instantáneas conservadas, de la más reciente a la más antigua."""
        directory = self._snapshots_dir(plan_id)
        if not directory.is_dir():
            return []
        versions = []
        for path in sorted(directory.glob("r*.json"), reverse=True):
            payload = json.loads(path.read_text(encoding="utf-8"))
            versions.append(
                {
                    key: payload[key]
                    for key in ("revision", "plan_version", "status", "reason", "saved_at")
                }
            )
        return versions

    def get_version(self, plan_id: str, revision: int) -> Dict[str, Any]:
        """Instantánea completa del esqueleto en una revisión."""
        path = self._snapshots_dir(plan_id) / f"r{revision:04d}.json"
        if not path.is_file():
            raise PlanNotFoundError(f"{plan_id}#r{revision}")
        return json.loads(path.read_text(encoding="utf-8"))

    def get(self, plan_id: str) -> PlanDraft:
        path = self._path(plan_id)
        if not path.exists():
            raise PlanNotFoundError(plan_id)
        return PlanDraft.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def list(self, status: Optional[PlanStatus] = None) -> List[PlanDraft]:
        plans = [
            PlanDraft.model_validate(json.loads(path.read_text(encoding="utf-8")))
            for path in self.base_dir.glob("*.json")
        ]
        if status is not None:
            plans = [plan for plan in plans if plan.status == status]
        return sorted(plans, key=lambda plan: plan.created_at, reverse=True)

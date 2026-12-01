"""
Persistencia JSON de trabajos de materialización.

Cada trabajo vive en ``storage/plans/{plan_id}/jobs/{job_id}.json``. El subdirectorio ``jobs``
no interfiere con las instantáneas ``r{n}.json`` del plan ni con el listado de planes.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional
import json
import threading

from ..config import settings
from .job_models import MaterializationJob


class MaterializationJobNotFoundError(Exception):
    pass


class MaterializationJobRepository:
    """Repositorio sustituible por PostgreSQL sin cambiar el servicio de materialización."""

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = Path(base_dir or settings.plans_storage_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    @staticmethod
    def _validate_id(value: str) -> str:
        if not value or not value.replace("-", "").isalnum():
            raise MaterializationJobNotFoundError(value)
        return value

    def _jobs_dir(self, plan_id: str) -> Path:
        return self.base_dir / self._validate_id(plan_id) / "jobs"

    def _path(self, plan_id: str, job_id: str) -> Path:
        return self._jobs_dir(plan_id) / f"{self._validate_id(job_id)}.json"

    def save(self, job: MaterializationJob) -> MaterializationJob:
        job.touch()
        with self._lock:
            directory = self._jobs_dir(job.plan_id)
            directory.mkdir(parents=True, exist_ok=True)
            self._path(job.plan_id, job.job_id).write_text(
                job.model_dump_json(indent=2), encoding="utf-8"
            )
        return job

    def get(self, plan_id: str, job_id: str) -> MaterializationJob:
        path = self._path(plan_id, job_id)
        if not path.is_file():
            raise MaterializationJobNotFoundError(f"{plan_id}/{job_id}")
        return MaterializationJob.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def list_for_plan(self, plan_id: str) -> List[MaterializationJob]:
        directory = self._jobs_dir(plan_id)
        if not directory.is_dir():
            return []
        jobs = [
            MaterializationJob.model_validate(json.loads(path.read_text(encoding="utf-8")))
            for path in directory.glob("*.json")
        ]
        return sorted(jobs, key=lambda job: job.created_at, reverse=True)

    def latest_for_plan(self, plan_id: str) -> MaterializationJob:
        jobs = self.list_for_plan(plan_id)
        if not jobs:
            raise MaterializationJobNotFoundError(plan_id)
        return jobs[0]

    def delete(self, plan_id: str, job_id: str) -> None:
        with self._lock:
            self._path(plan_id, job_id).unlink(missing_ok=True)

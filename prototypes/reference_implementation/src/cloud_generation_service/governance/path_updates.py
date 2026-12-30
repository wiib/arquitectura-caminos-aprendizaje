"""
Avisos de versión nueva de los caminos reutilizados (ADR-019, RU-D2, RU-D8 a RU-D10; PLAN-reutilizar-caminos.md, F4).

Un docente que usa tal como está el camino de otro queda fijado en una versión (`Course.reused_versions`). Cuando el
autor aprueba una versión más nueva, el docente ve un aviso con los cambios:

* **Aceptar:** todos sus cursos con ese camino pasan a la versión nueva; sigue siendo un solo camino.
* **Rechazar:** se crea una copia a su nombre, en borrador, desde la versión que tenía (otro camino, con identidad
  nueva); sus cursos siguen en esa versión del original hasta que asigne la copia aprobada (RU-D10), y no se vuelve a
  avisar hasta que haya una versión aún más nueva (`Course.declined_versions`).

Los avisos no se guardan: se calculan a partir de los cursos y de las versiones aprobadas. No identifican al autor.
"""

import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List

from .change_audit import diff_bundles
from .course_service import Course, CourseService
from .draft_copy import PEDAGOGICAL_REQUEST_KEYS, copy_into_new_draft
from .draft_repository import ReviewableDraft


class PathUpdateNotFoundError(Exception):
    """El docente no tiene una actualización pendiente para ese camino."""


@dataclass
class PathUpdate:
    bundle_id: str
    current_version: int
    new_version: int
    current: ReviewableDraft
    latest: ReviewableDraft
    courses: List[Course] = field(default_factory=list)

    def view(self) -> Dict[str, Any]:
        return {
            "kind": "PATH_UPDATE",
            "bundle_id": self.bundle_id,
            "title": self.latest.bundle.curriculum_metadata.title,
            "current_version": self.current_version,
            "new_version": self.new_version,
            "courses": [{"course_id": c.course_id, "name": c.name} for c in self.courses],
            "changes": diff_bundles(self.current.bundle, self.latest.bundle),
            "published_at": self.latest.updated_at,
        }


class PathUpdateService:
    def __init__(self, review_service, course_service: CourseService):
        self.reviews = review_service
        self.courses = course_service

    def pending_for(self, user_id: str) -> List[PathUpdate]:
        updates: Dict[str, PathUpdate] = {}
        for course in self.courses.list_for(user_id):
            for bundle_id, pinned in course.reused_versions.items():
                latest = self.reviews.latest_published_version(bundle_id)
                declined = course.declined_versions.get(bundle_id, 0)
                if latest is None or latest <= max(pinned, declined):
                    continue
                update = updates.get(bundle_id)
                if update is None:
                    update = updates[bundle_id] = PathUpdate(bundle_id, pinned, latest, None, None)
                # Con cursos fijados en versiones distintas, el aviso parte de la más reciente que el docente aceptó.
                update.current_version = max(update.current_version, pinned)
                update.courses.append(course)
        for update in updates.values():
            update.current = self.reviews.published_version(update.bundle_id, update.current_version)
            update.latest = self.reviews.published_version(update.bundle_id, update.new_version)
        return [u for u in updates.values() if u.current is not None and u.latest is not None]

    def _pending(self, user_id: str, bundle_id: str) -> PathUpdate:
        for update in self.pending_for(user_id):
            if update.bundle_id == bundle_id:
                return update
        raise PathUpdateNotFoundError(f"No hay una actualización pendiente del camino {bundle_id}.")

    def accept(self, user_id: str, bundle_id: str) -> List[Course]:
        update = self._pending(user_id, bundle_id)
        for course in update.courses:
            course.reused_versions[bundle_id] = update.new_version
            course.declined_versions.pop(bundle_id, None)
            self.courses.repo.save(course)
        return update.courses

    def reject(self, user_id: str, bundle_id: str) -> ReviewableDraft:
        update = self._pending(user_id, bundle_id)
        copy = copy_into_new_draft(
            self.reviews,
            update.current,
            owner_id=user_id,
            bundle_id=str(uuid.uuid4()),
            version=1,
            actor_id=user_id,
            provenance={
                "derived_from": {"bundle_id": bundle_id, "version": update.current_version},
                "copy_reason": "UPDATE_DECLINED",
                "declined_version": update.new_version,
            },
            request_keys=PEDAGOGICAL_REQUEST_KEYS,
            protect_media=True,
        )
        for course in update.courses:
            course.declined_versions[bundle_id] = update.new_version
            self.courses.repo.save(course)
        return copy

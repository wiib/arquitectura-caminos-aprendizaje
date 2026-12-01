"""
Cursos del docente con su código de clase y los caminos asignados (D-03 del portal; E-01 de la app del estudiante).

El docente crea un curso y recibe un código de clase de 6 caracteres que entrega a sus estudiantes. El teléfono se
vincula con ese código y, al sincronizar, recibe solo los caminos publicados que el docente asignó al curso
(PLAN-consumo-material.md, CM-D10). El código no identifica a ningún estudiante: el servidor solo conoce el
`client_id` seudónimo del teléfono (RNF-14).

Persistencia en JSON (un archivo por curso), como los borradores; sustituible por una base sin afectar a las rutas.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional
import json
import re
import secrets
import threading
import uuid

from pydantic import BaseModel, Field, field_validator

from ..config import settings
from .access import AccessDeniedError, assert_owner_or_reviewer

# Sin 0/O, 1/I/L ni otras letras que se confunden al dictar o copiar el código.
CLASS_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CLASS_CODE_LENGTH = 6
_CLASS_CODE_RE = re.compile(rf"^[{CLASS_CODE_ALPHABET}]{{{CLASS_CODE_LENGTH}}}$")


class CourseNotFoundError(Exception):
    pass


class ClassCodeNotFoundError(Exception):
    """Ningún curso tiene ese código: el estudiante lo escribió mal o el docente lo regeneró."""


class BundleNotPublishedError(Exception):
    """El camino no tiene ninguna versión aprobada: no se puede asignar a un curso (RNF-15)."""


def normalize_class_code(code: str) -> str:
    """Mayúsculas y sin espacios ni guiones, como lo teclearía un estudiante; ValueError si no puede ser un código."""
    normalized = re.sub(r"[\s-]", "", code or "").upper()
    if not _CLASS_CODE_RE.match(normalized):
        raise ValueError(
            f"El código de clase tiene {CLASS_CODE_LENGTH} letras o números (sin 0, O, 1, I ni L)."
        )
    return normalized


class Course(BaseModel):
    course_id: str
    name: str = Field(..., min_length=1, max_length=80)
    class_code: str
    owner_id: str
    bundle_ids: List[str] = Field(default_factory=list, description="Caminos asignados, por bundle_id.")
    reused_versions: Dict[str, int] = Field(
        default_factory=dict,
        description="Caminos de otros docentes usados tal como están (ADR-019): bundle_id → versión aceptada. Los "
        "propios no aparecen y reciben siempre su última versión aprobada.",
    )
    declined_versions: Dict[str, int] = Field(
        default_factory=dict,
        description="Última versión de un camino reutilizado cuya actualización el docente rechazó (ADR-019, RU-D10): "
        "no se vuelve a avisar hasta que haya una más nueva.",
    )
    created_at: datetime
    updated_at: datetime

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("El nombre del curso no puede estar vacío.")
        return value


class CourseRepository:
    def __init__(self, base_dir: Optional[Path] = None):
        # La carpeta se crea al guardar el primer curso: sincronizar sin código no toca el disco.
        self.base_dir = Path(base_dir or settings.courses_storage_dir)
        self._lock = threading.Lock()

    def _path(self, course_id: str) -> Path:
        if not course_id.replace("-", "").isalnum():
            raise CourseNotFoundError(course_id)
        return self.base_dir / f"{course_id}.json"

    def save(self, course: Course) -> Course:
        course.updated_at = datetime.now(timezone.utc)
        with self._lock:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            self._path(course.course_id).write_text(course.model_dump_json(indent=2), encoding="utf-8")
        return course

    def get(self, course_id: str) -> Course:
        path = self._path(course_id)
        if not path.is_file():
            raise CourseNotFoundError(course_id)
        return Course.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def list(self) -> List[Course]:
        courses = [Course.model_validate(json.loads(p.read_text(encoding="utf-8"))) for p in self.base_dir.glob("*.json")]
        return sorted(courses, key=lambda c: c.created_at)


class CourseService:
    """
    Reglas de los cursos. `published_bundle_ids` entrega los `bundle_id` con al menos una versión aprobada y
    `bundle_access` comprueba que el docente puede asignar ese camino como propio (propietario o revisor del borrador
    publicado). Con `latest_published_version`, un camino aprobado de otro docente se asigna tal como está y el curso
    queda fijado en su última versión aprobada (ADR-019, RU-D2 y RU-D6); sin él, se rechaza como antes.
    """

    def __init__(
        self,
        repository: CourseRepository,
        published_bundle_ids: Callable[[], set[str]],
        bundle_access: Callable[[str, str], None],
        code_generator: Optional[Callable[[], str]] = None,
        latest_published_version: Optional[Callable[[str], Optional[int]]] = None,
    ):
        self.repo = repository
        self._published = published_bundle_ids
        self._bundle_access = bundle_access
        self._new_code = code_generator or self._random_code
        self._latest_version = latest_published_version

    @staticmethod
    def _random_code() -> str:
        return "".join(secrets.choice(CLASS_CODE_ALPHABET) for _ in range(CLASS_CODE_LENGTH))

    def _unique_code(self) -> str:
        taken = {c.class_code for c in self.repo.list()}
        for _ in range(100):
            code = self._new_code()
            if code not in taken:
                return code
        raise RuntimeError("No se pudo generar un código de clase único.")

    def _owned(self, course_id: str, user_id: str) -> Course:
        course = self.repo.get(course_id)
        if course.owner_id != user_id:
            raise AccessDeniedError("No tiene acceso a este curso.")
        return course

    def create(self, name: str, owner_id: str) -> Course:
        now = datetime.now(timezone.utc)
        course = Course(
            course_id=str(uuid.uuid4()), name=name, class_code=self._unique_code(), owner_id=owner_id,
            created_at=now, updated_at=now,
        )
        return self.repo.save(course)

    def list_for(self, owner_id: str) -> List[Course]:
        return [c for c in self.repo.list() if c.owner_id == owner_id]

    def get_for(self, course_id: str, user_id: str) -> Course:
        return self._owned(course_id, user_id)

    def regenerate_code(self, course_id: str, user_id: str) -> Course:
        """El código anterior deja de funcionar: los teléfonos vinculados con él deben ingresar el nuevo."""
        course = self._owned(course_id, user_id)
        course.class_code = self._unique_code()
        return self.repo.save(course)

    def assign(self, course_id: str, bundle_id: str, user_id: str) -> Course:
        course = self._owned(course_id, user_id)
        if bundle_id not in self._published():
            raise BundleNotPublishedError(f"El camino {bundle_id} no tiene ninguna versión aprobada.")
        try:
            self._bundle_access(bundle_id, user_id)
        except AccessDeniedError:
            # Camino de otro docente: se usa tal como está, en la versión aprobada de este momento.
            version = self._latest_version(bundle_id) if self._latest_version else None
            if version is None:
                raise
            if bundle_id not in course.reused_versions:
                course.reused_versions[bundle_id] = version
        if bundle_id not in course.bundle_ids:
            course.bundle_ids.append(bundle_id)
        return self.repo.save(course)

    def unassign(self, course_id: str, bundle_id: str, user_id: str) -> Course:
        """Los teléfonos que ya lo instalaron lo conservan; solo deja de llegar a quien no lo tenga."""
        course = self._owned(course_id, user_id)
        course.bundle_ids = [b for b in course.bundle_ids if b != bundle_id]
        course.reused_versions.pop(bundle_id, None)
        course.declined_versions.pop(bundle_id, None)
        return self.repo.save(course)

    def by_code(self, class_code: str) -> Course:
        code = normalize_class_code(class_code)
        for course in self.repo.list():
            if course.class_code == code:
                return course
        raise ClassCodeNotFoundError(code)


def published_bundle_access(review_service) -> Callable[[str, str], None]:
    """Acceso a un camino publicado: el del propietario o de un revisor de su última versión aprobada."""

    def check(bundle_id: str, user_id: str) -> None:
        for draft in review_service.published_catalog():
            if draft.bundle.bundle_id == bundle_id:
                assert_owner_or_reviewer(draft.owner_id, draft.assigned_reviewer_ids, user_id, resource_label="camino")
                return
        raise BundleNotPublishedError(f"El camino {bundle_id} no tiene ninguna versión aprobada.")

    return check

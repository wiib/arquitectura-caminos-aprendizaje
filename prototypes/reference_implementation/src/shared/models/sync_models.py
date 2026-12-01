"""
Modelos Pydantic v2 del protocolo de sincronización downstream (nube -> móvil).
Al recuperar la conexión a internet, el móvil informa su catálogo local de bundles y recibe
la lista de bundles aprobados pendientes de descargar (nuevos o versiones más recientes).
"""

from typing import List, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class InstalledBundleRef(BaseModel):
    """Bundle presente en la base local del dispositivo."""
    bundle_id: str = Field(..., min_length=1)
    version: int = Field(..., ge=1)


class DownstreamSyncRequest(BaseModel):
    """Catálogo local que el móvil envía al reconectarse."""
    client_id: str = Field(..., description="UUID seudonimizado del estudiante o terminal.")
    installed_bundles: List[InstalledBundleRef] = Field(default_factory=list)
    class_code: Optional[str] = Field(
        None,
        description=(
            "Código de clase con que se vinculó el teléfono (E-01, D-03). Con código, el servidor entrega solo los "
            "caminos asignados a ese curso; sin código, todos los publicados (comportamiento anterior)."
        ),
    )


class ClassLink(BaseModel):
    """Respuesta al validar un código de clase: lo mínimo para que el estudiante confirme su curso (RNF-14)."""
    class_code: str
    course_name: str
    assigned_bundles: int = Field(..., ge=0, description="Caminos asignados al curso con una versión aprobada.")


class PendingBundle(BaseModel):
    """Bundle aprobado por un docente que el dispositivo aún no tiene (o tiene en una versión anterior)."""
    bundle_id: str
    version: int = Field(..., ge=1)
    payload_sha256: str = Field(..., min_length=64, max_length=64, description="SHA-256 del archivo .bundle completo.")
    curriculum_unit: str
    download_url: str


class DownstreamSyncResponse(BaseModel):
    client_id: str
    pending_bundles: List[PendingBundle] = Field(default_factory=list)
    checked_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

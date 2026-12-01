"""
Materialización de un esqueleto aprobado: ensamblado del bundle y entrega al flujo de revisión.

La estructura del camino queda congelada en el ``PathSkeleton``. Este paquete solo incorpora
contenido ya validado por nodo y crea el ``ReviewableDraft``; no edita nodos ni aristas.
"""

from .assembly import (
    BundleAssemblyError,
    assemble_bundle,
    create_materialized_draft,
    splice_node_into_skeleton,
)
from .job_models import (
    MaterializationJob,
    MaterializationJobStatus,
    MaterializationTotals,
    NodeJobState,
    NodeJobStatus,
)
from .job_repository import MaterializationJobNotFoundError, MaterializationJobRepository
from .service import MaterializationConflictError, MaterializationService

__all__ = [
    "BundleAssemblyError",
    "assemble_bundle",
    "create_materialized_draft",
    "splice_node_into_skeleton",
    "MaterializationJob",
    "MaterializationJobStatus",
    "MaterializationTotals",
    "NodeJobState",
    "NodeJobStatus",
    "MaterializationJobNotFoundError",
    "MaterializationJobRepository",
    "MaterializationConflictError",
    "MaterializationService",
]

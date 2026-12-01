"""
Ensamblado determinista de un ``LearningPathBundle`` a partir de un esqueleto aprobado.

El esqueleto es la única fuente de estructura. Las respuestas por nodo solo aportan contenido;
este módulo comprueba que cada nodo conserve exactamente sus artefactos planificados y entrega
el bundle resultante al flujo de revisión docente existente.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence
import uuid

from pydantic import ValidationError

from src.shared.models import (
    EducationalArtifact,
    LearningNode,
    LearningPathBundle,
    NodeArtifactsPayload,
    PathSkeleton,
    SkeletonNode,
)
from ..governance.draft_repository import ReviewableDraft
from ..governance.plan_repository import PlanDraft
from ..governance.review_service import ReviewService
from ..validation.node_validator import NodeArtifactValidator
from ..validation.schema_validator import SyntacticValidator


class BundleAssemblyError(ValueError):
    """El contenido materializado no puede ensamblarse sin romper el esqueleto aprobado."""


def _normalize_node_payload(
    node: SkeletonNode,
    payload: Any,
    *,
    validator: Optional[NodeArtifactValidator] = None,
) -> List[EducationalArtifact]:
    """
    Aplica las mismas garantías de identidad de la materialización y devuelve los artefactos
    normalizados en el orden del plan. No modifica el nodo ni el esqueleto.
    """
    if isinstance(payload, dict):
        unknown = set(payload) - {"node_id", "artifacts"}
        if unknown:
            raise BundleAssemblyError(
                "La respuesta del nodo contiene campos estructurales no permitidos: "
                + ", ".join(sorted(unknown))
                + "."
            )

    if isinstance(payload, NodeArtifactsPayload):
        node_payload = payload
    else:
        try:
            node_payload = NodeArtifactsPayload.model_validate(payload)
        except ValidationError as exc:
            details = "; ".join(
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in exc.errors()
            )
            raise BundleAssemblyError(
                f"El nodo '{node.node_id}' no tiene una salida válida: {details}"
            ) from exc

    is_valid, normalized, errors, _ = (validator or NodeArtifactValidator()).validate(
        node_payload, node=node
    )
    if not is_valid or normalized is None:
        raise BundleAssemblyError(
            f"El nodo '{node.node_id}' no coincide con el esqueleto: " + "; ".join(errors[:8])
        )
    return list(normalized.artifacts)


def splice_node_into_skeleton(
    plan: PathSkeleton,
    node_id: str,
    payload: Any,
    *,
    validator: Optional[NodeArtifactValidator] = None,
) -> List[EducationalArtifact]:
    """
    Guarda de empalme: acepta solo el contenido de un nodo planificado.

    No es un editor estructural. Un nodo desconocido, un artefacto extra/omitido, un tipo
    cambiado o un campo ``nodes``/``edges`` en la respuesta se rechazan antes de tocar el plan.
    """
    node = next((item for item in plan.nodes if item.node_id == node_id), None)
    if node is None:
        raise BundleAssemblyError(f"El nodo '{node_id}' no pertenece al esqueleto.")
    return _normalize_node_payload(node, payload, validator=validator)


def assemble_bundle(
    plan: PathSkeleton,
    contents: Mapping[str, Sequence[EducationalArtifact]],
    *,
    validator: Optional[SyntacticValidator] = None,
) -> LearningPathBundle:
    """
    Construye el bundle final sin alterar la estructura aprobada.

    ``contents`` asocia cada ``node_id`` con sus artefactos materializados. Todos los nodos
    deben tener al menos un artefacto y el conjunto debe coincidir con el plan. El resultado se
    valida con el mismo ``SyntacticValidator`` que usa la generación one-shot.
    """
    plan_node_ids = [node.node_id for node in plan.nodes]
    extra_node_ids = sorted(set(contents) - set(plan_node_ids))
    if extra_node_ids:
        raise BundleAssemblyError(
            "Hay contenido para nodos que no existen en el esqueleto: "
            + ", ".join(extra_node_ids)
            + "."
        )

    nodes: List[LearningNode] = []
    for skeleton_node in plan.nodes:
        raw_artifacts = list(contents.get(skeleton_node.node_id, []))
        if not raw_artifacts:
            raise BundleAssemblyError(
                f"El nodo '{skeleton_node.node_id}' no tiene artefactos materializados; "
                "un bundle nunca contiene nodos vacíos."
            )
        artifacts = _normalize_node_payload(skeleton_node, {
            "node_id": skeleton_node.node_id,
            "artifacts": raw_artifacts,
        })
        nodes.append(
            LearningNode(
                node_id=skeleton_node.node_id,
                title=skeleton_node.title,
                node_type=skeleton_node.node_type,
                bloom_level=skeleton_node.bloom_level,
                concept_key=skeleton_node.concept_key,
                mastery_threshold=skeleton_node.mastery_threshold,
                artifacts=artifacts,
            )
        )

    bundle = LearningPathBundle(
        bundle_id=str(uuid.uuid4()),
        version=1,
        curriculum_metadata=plan.curriculum_metadata.model_copy(deep=True),
        nodes=nodes,
        edges=[edge.model_copy(deep=True) for edge in plan.edges],
    )
    is_valid, validated, errors = (validator or SyntacticValidator()).validate_payload(
        bundle.model_dump(mode="json")
    )
    if not is_valid or validated is None:
        raise BundleAssemblyError(
            "El bundle ensamblado no cumple el esquema formal: " + "; ".join(errors[:8])
        )
    return validated


def create_materialized_draft(
    plan_draft: PlanDraft,
    contents: Mapping[str, Sequence[EducationalArtifact]],
    *,
    review_service: ReviewService,
    job_id: str,
    node_metrics: Optional[Mapping[str, Any]] = None,
    totals: Optional[Mapping[str, Any]] = None,
    validator: Optional[SyntacticValidator] = None,
    bundle: Optional[LearningPathBundle] = None,
) -> ReviewableDraft:
    """
    Ensambla el bundle y lo entrega a ``ReviewService.create_draft`` con trazabilidad completa.

    El borrador conserva la solicitud original del plan, el ``source_plan_id``, la versión del
    esqueleto y el identificador del trabajo de materialización. Las métricas por nodo se
    guardan en ``generation_metrics["per_node"]`` y el agregado del camino (tokens, latencia y
    costo) en ``generation_metrics["totals"]``. Si el llamador ya ensambló el bundle, puede
    pasarlo en ``bundle`` para evitar una segunda validación.
    """
    if not job_id or not job_id.strip():
        raise ValueError("El trabajo de materialización requiere un job_id no vacío.")

    bundle = bundle or assemble_bundle(plan_draft.plan, contents, validator=validator)
    generation_request: Dict[str, Any] = dict(plan_draft.generation_request)
    generation_request.update(
        {
            "source_plan_id": plan_draft.plan_id,
            "plan_version": plan_draft.plan.version,
            "materialization_job_id": job_id,
        }
    )
    generation_metrics = {
        "per_node": dict(node_metrics or {}),
        "materialization_job_id": job_id,
        "plan_version": plan_draft.plan.version,
    }
    if totals is not None:
        generation_metrics["totals"] = dict(totals)

    return review_service.create_draft(
        owner_id=plan_draft.owner_id,
        bundle=bundle,
        generation_request=generation_request,
        generation_metrics=generation_metrics,
        reference_material_ids=list(plan_draft.reference_material_ids),
        assigned_reviewer_ids=list(plan_draft.assigned_reviewer_ids),
        source_plan_id=plan_draft.plan_id,
    )

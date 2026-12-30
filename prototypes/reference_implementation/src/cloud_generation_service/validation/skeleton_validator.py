"""
Normalización y validación del contrato intermedio ``PathSkeleton``.

El modelo propone una ``SkeletonProposal`` con etiquetas locales; este módulo convierte esa
propuesta en un esqueleto canónico con identificadores asignados por el servidor y aplica las
reglas estructurales que protegen la revisión docente y la futura materialización por nodo.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Sequence, Tuple
import json
import logging
import uuid

import jsonschema
from pydantic import BaseModel, ValidationError

from src.shared.models import (
    ArtifactType,
    BloomLevel,
    CurriculumMetadata,
    EdgeType,
    LearningEdge,
    NodeType,
    PathSkeleton,
    PlannedArtifact,
    SkeletonNode,
    SkeletonProposal,
)
from ..graph_utils import GraphCycleError, GraphError, GraphReferenceError, topological_sort

logger = logging.getLogger(__name__)

_SCHEMAS_DIR = Path(__file__).resolve().parent.parent.parent / "shared" / "schemas"
_PATH_SCHEMA = _SCHEMAS_DIR / "path_skeleton.json"
_PROPOSAL_SCHEMA = _SCHEMAS_DIR / "skeleton_proposal.json"

_BLOOM_ORDER = {
    BloomLevel.REMEMBER: 0,
    BloomLevel.UNDERSTAND: 1,
    BloomLevel.APPLY: 2,
    BloomLevel.ANALYZE: 3,
    BloomLevel.EVALUATE: 4,
    BloomLevel.CREATE: 5,
}


class SkeletonNormalizationError(Exception):
    """La propuesta no puede convertirse en un esqueleto canónico seguro."""

    def __init__(self, errors: Sequence[str]):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors) or "Propuesta de esqueleto inválida.")


class SkeletonGenerationExhaustedError(Exception):
    """El modelo agotó los reintentos sin producir un esqueleto válido."""


def _enum_value(value: Any) -> Any:
    return value.value if isinstance(value, Enum) else value


def _as_payload(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, BaseModel):
        return payload.model_dump(mode="json")
    if isinstance(payload, dict):
        return payload
    raise TypeError("El payload del esqueleto debe ser un diccionario o un modelo Pydantic.")


def _schema_errors(schema: Dict[str, Any], payload: Dict[str, Any]) -> List[str]:
    validator_cls = jsonschema.validators.validator_for(schema)
    validator = validator_cls(schema, format_checker=jsonschema.FormatChecker())
    errors = []
    for error in sorted(validator.iter_errors(payload), key=lambda item: str(item.path)):
        path = ".".join(str(part) for part in error.path) if error.path else "root"
        errors.append(f"Campo '{path}': {error.message}")
    return errors


def _pydantic_errors(exc: ValidationError) -> List[str]:
    return [
        f"Error Pydantic en '{'.'.join(str(part) for part in item['loc'])}': {item['msg']}"
        for item in exc.errors()
    ]


def _request_value(request: Any, *names: str, default: Any = None) -> Any:
    if isinstance(request, BaseModel):
        data = request.model_dump(mode="json")
    elif isinstance(request, dict):
        data = request
    else:
        data = {name: getattr(request, name) for name in names if hasattr(request, name)}
    for name in names:
        value = data.get(name)
        if value is not None and value != "":
            return value
    return default


def _rag_references(rag_context: Any) -> List[str]:
    if not isinstance(rag_context, dict):
        return []
    references: List[str] = []
    for fragment in rag_context.get("retrieved_fragments", []) or []:
        code = fragment.get("curriculum_standard_code") if isinstance(fragment, dict) else None
        if code and code not in references:
            references.append(code)
    return references


def normalize_proposal(proposal: Any, request: Any, rag_context: Any) -> PathSkeleton:
    """
    Convierte una propuesta del modelo en el esqueleto canónico.

    El servidor asigna ``plan_id``, ``node_id`` y ``artifact_id``; las aristas se reescriben
    desde ``node_key``. La metadata curricular se toma de la solicitud y las referencias RAG
    de los fragmentos recuperados, nunca de valores propuestos por el modelo.
    """
    try:
        proposal_obj = proposal if isinstance(proposal, SkeletonProposal) else SkeletonProposal.model_validate(
            _as_payload(proposal)
        )
    except ValidationError as exc:
        raise SkeletonNormalizationError(_pydantic_errors(exc)) from exc
    except (TypeError, ValueError) as exc:
        raise SkeletonNormalizationError([str(exc) or "La propuesta de esqueleto no es válida."]) from exc

    node_keys = [node.node_key for node in proposal_obj.nodes]
    duplicate_keys = sorted({key for key in node_keys if node_keys.count(key) > 1})
    if duplicate_keys:
        raise SkeletonNormalizationError(
            [f"La propuesta repite las etiquetas locales de nodo: {', '.join(duplicate_keys)}."]
        )

    node_id_by_key = {
        node.node_key: f"node_{index:02d}"
        for index, node in enumerate(proposal_obj.nodes, start=1)
    }

    canonical_nodes: List[SkeletonNode] = []
    for node_index, node in enumerate(proposal_obj.nodes, start=1):
        artifacts = [
            PlannedArtifact(
                artifact_id=f"art_{node_index:02d}_{artifact_index:02d}",
                artifact_type=artifact.artifact_type,
                purpose=artifact.purpose,
            )
            for artifact_index, artifact in enumerate(node.planned_artifacts, start=1)
        ]
        canonical_nodes.append(
            SkeletonNode(
                node_id=node_id_by_key[node.node_key],
                title=node.title,
                node_type=node.node_type,
                bloom_level=node.bloom_level,
                concept_key=node.concept_key,
                mastery_threshold=node.mastery_threshold,
                rationale=node.rationale,
                planned_artifacts=artifacts,
            )
        )

    errors: List[str] = []
    canonical_edges: List[LearningEdge] = []
    for edge in proposal_obj.edges:
        if edge.source_node_key not in node_id_by_key:
            errors.append(f"La arista referencia una etiqueta de origen inexistente: '{edge.source_node_key}'.")
            continue
        if edge.target_node_key not in node_id_by_key:
            errors.append(f"La arista referencia una etiqueta de destino inexistente: '{edge.target_node_key}'.")
            continue
        canonical_edges.append(
            LearningEdge(
                source_node_id=node_id_by_key[edge.source_node_key],
                target_node_id=node_id_by_key[edge.target_node_key],
                edge_type=edge.edge_type,
                trigger_condition=edge.trigger_condition,
            )
        )
    if errors:
        raise SkeletonNormalizationError(errors)

    subject = _request_value(request, "subject")
    target_level = _request_value(request, "target_level", "grade_level")
    learning_objective = _request_value(request, "learning_objective")
    bloom_target = _request_value(request, "bloom_target")
    missing = [
        name
        for name, value in (
            ("subject", subject),
            ("target_level/grade_level", target_level),
            ("learning_objective", learning_objective),
            ("bloom_target", bloom_target),
        )
        if not value
    ]
    if missing:
        raise SkeletonNormalizationError(
            [f"La solicitud no define los metadatos requeridos: {', '.join(missing)}."]
        )

    try:
        return PathSkeleton(
            plan_id=str(uuid.uuid4()),
            version=1,
            curriculum_metadata=CurriculumMetadata(
                title=proposal_obj.title,
                subject=subject,
                target_level=target_level,
                learning_objective=learning_objective,
                bloom_target=bloom_target,
                rag_source_references=_rag_references(rag_context),
            ),
            nodes=canonical_nodes,
            edges=canonical_edges,
        )
    except ValidationError as exc:
        raise SkeletonNormalizationError(_pydantic_errors(exc)) from exc


class SkeletonValidator:
    """
    Valida propuestas y esqueletos canónicos con JSON Schema, Pydantic y reglas de dominio.

    Devuelve ``(is_valid, obj, errors, warnings)``. Los errores bloquean la generación o la
    aprobación; las advertencias se muestran al docente sin impedir la edición manual.
    """

    def __init__(
        self,
        path_schema: Path = _PATH_SCHEMA,
        proposal_schema: Path = _PROPOSAL_SCHEMA,
    ):
        self.path_schema = self._load_schema(path_schema)
        self.proposal_schema = self._load_schema(proposal_schema)

    @staticmethod
    def _load_schema(path: Path) -> Dict[str, Any]:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def validate(
        self,
        payload: Any,
        *,
        mode: str = "canonical",
        strict: bool = True,
        bloom_target: Any = None,
        requested_artifact_types: Optional[Sequence[Any]] = None,
    ) -> Tuple[bool, Optional[Any], List[str], List[str]]:
        if mode not in {"proposal", "canonical"}:
            raise ValueError("El modo de validación debe ser 'proposal' o 'canonical'.")

        data = _as_payload(payload)
        schema = self.proposal_schema if mode == "proposal" else self.path_schema
        errors = _schema_errors(schema, data)
        if errors:
            return False, None, errors, []

        model = SkeletonProposal if mode == "proposal" else PathSkeleton
        try:
            obj = model.model_validate(data)
        except ValidationError as exc:
            return False, None, _pydantic_errors(exc), []

        if mode == "proposal":
            nodes = [
                SimpleNamespace(
                    node_id=node.node_key,
                    node_type=node.node_type,
                    bloom_level=node.bloom_level,
                    concept_key=node.concept_key,
                    planned_artifacts=node.planned_artifacts,
                )
                for node in obj.nodes
            ]
            edges = [
                LearningEdge(
                    source_node_id=edge.source_node_key,
                    target_node_id=edge.target_node_key,
                    edge_type=edge.edge_type,
                    trigger_condition=edge.trigger_condition,
                )
                for edge in obj.edges
            ]
            effective_bloom = bloom_target
        else:
            nodes = list(obj.nodes)
            edges = list(obj.edges)
            effective_bloom = bloom_target or obj.curriculum_metadata.bloom_target

        semantic_errors, warnings = self._semantic_checks(
            nodes,
            edges,
            strict=strict,
            bloom_target=effective_bloom,
            requested_artifact_types=requested_artifact_types,
            check_artifact_ids=mode == "canonical",
        )
        errors.extend(semantic_errors)
        return not errors, obj if not errors else None, errors, warnings

    def _semantic_checks(
        self,
        nodes: Sequence[Any],
        edges: Sequence[LearningEdge],
        *,
        strict: bool,
        bloom_target: Any,
        requested_artifact_types: Optional[Sequence[Any]],
        check_artifact_ids: bool,
    ) -> Tuple[List[str], List[str]]:
        errors: List[str] = []
        warnings: List[str] = []

        node_ids = [node.node_id for node in nodes]
        if len(node_ids) != len(set(node_ids)):
            errors.append("El plan contiene identificadores de nodo duplicados.")

        if check_artifact_ids:
            artifact_ids = [artifact.artifact_id for node in nodes for artifact in node.planned_artifacts]
            duplicated_artifacts = sorted({item for item in artifact_ids if artifact_ids.count(item) > 1})
            if duplicated_artifacts:
                errors.append(
                    "El plan contiene identificadores de artefacto duplicados: "
                    + ", ".join(duplicated_artifacts)
                    + "."
                )

        valid_ids = set(node_ids)
        seen_edges = set()
        for edge in edges:
            if edge.source_node_id not in valid_ids:
                errors.append(f"La arista referencia un nodo de origen inexistente: '{edge.source_node_id}'.")
            if edge.target_node_id not in valid_ids:
                errors.append(f"La arista referencia un nodo de destino inexistente: '{edge.target_node_id}'.")
            if edge.source_node_id == edge.target_node_id:
                errors.append(f"La arista '{edge.source_node_id}' -> '{edge.target_node_id}' es un auto-lazo.")
            key = (edge.source_node_id, edge.target_node_id, edge.edge_type)
            if key in seen_edges:
                errors.append(
                    f"La arista '{edge.source_node_id}' -> '{edge.target_node_id}' "
                    f"({edge.edge_type.value}) está repetida."
                )
            seen_edges.add(key)
            if (
                edge.edge_type in {EdgeType.REMEDIATION_BRANCH, EdgeType.ACCELERATION_SHORTCUT}
                and edge.trigger_condition is None
            ):
                errors.append(
                    f"La arista '{edge.source_node_id}' -> '{edge.target_node_id}' de tipo "
                    f"{edge.edge_type.value} requiere trigger_condition."
                )

        try:
            topological_sort(node_ids, edges)
        except (GraphCycleError, GraphReferenceError, GraphError) as exc:
            errors.append(str(exc))

        if len(nodes) < 3:
            message = f"El plan debe tener al menos 3 nodos; tiene {len(nodes)}."
            (errors if strict else warnings).append(message)
        if len(nodes) > 8:
            errors.append(f"El plan admite como máximo 8 nodos; tiene {len(nodes)}.")

        if bloom_target:
            try:
                target = BloomLevel(_enum_value(bloom_target))
            except (ValueError, TypeError):
                errors.append(f"El nivel de Bloom objetivo no es válido: '{bloom_target}'.")
                target = None
            if target is not None:
                levels = [BloomLevel(_enum_value(node.bloom_level)) for node in nodes]
                if target not in levels:
                    errors.append(f"Ningún nodo alcanza el nivel de Bloom objetivo '{target.value}'.")
                above = [
                    node.node_id
                    for node, level in zip(nodes, levels)
                    if _BLOOM_ORDER[level] > _BLOOM_ORDER[target]
                ]
                if above:
                    errors.append(
                        "Los nodos superan el nivel de Bloom objetivo "
                        f"'{target.value}': {', '.join(above)}."
                    )

        requested = [_enum_value(item) for item in (requested_artifact_types or [])]
        present = {_enum_value(artifact.artifact_type) for node in nodes for artifact in node.planned_artifacts}
        missing_types = [item for item in requested if item not in present]
        if missing_types:
            message = "Faltan los tipos de artefacto solicitados: " + ", ".join(missing_types) + "."
            (errors if strict else warnings).append(message)

        if ArtifactType.FORMATIVE_ASSESSMENT.value not in present:
            if not requested:
                errors.append("El plan debe incluir al menos una evaluación formativa.")
            elif ArtifactType.FORMATIVE_ASSESSMENT.value not in requested:
                warnings.append(
                    "El plan no incluye una evaluación formativa; se recomienda añadir una para "
                    "comprobar el dominio del nodo."
                )

        concept_groups: Dict[str, List[Any]] = {}
        for node in nodes:
            concept_groups.setdefault(node.concept_key, []).append(node)
        for concept_key, group in concept_groups.items():
            if len(group) < 2:
                continue
            standards = [node for node in group if node.node_type == NodeType.STANDARD]
            branches = [node for node in group if node.node_type in {NodeType.REMEDIATION, NodeType.ACCELERATION}]
            allowed = len(standards) == 1 and len(branches) == len(group) - 1
            if not allowed:
                warnings.append(
                    f"Los nodos {', '.join(node.node_id for node in group)} comparten la clave conceptual "
                    f"'{concept_key}'. Solo se permite entre un nodo estándar y su remediación o aceleración."
                )

        # Nodos de apoyo (RF-16): el motor solo puede remediar un nodo que tenga una rama de refuerzo o un
        # nodo REMEDIATION con su misma clave conceptual; sin ellos el estudiante solo recibe pistas para reintentar.
        remediation_sources = {
            edge.source_node_id for edge in edges if edge.edge_type == EdgeType.REMEDIATION_BRANCH
        }
        remediated_concepts = {node.concept_key for node in nodes if node.node_type == NodeType.REMEDIATION}
        for node in nodes:
            if node.node_type != NodeType.STANDARD:
                continue
            try:
                level = BloomLevel(_enum_value(node.bloom_level))
            except (ValueError, TypeError):
                continue
            if _BLOOM_ORDER[level] < _BLOOM_ORDER[BloomLevel.APPLY]:
                continue
            if node.node_id in remediation_sources or node.concept_key in remediated_concepts:
                continue
            title = getattr(node, "title", None)
            label = f"'{title}' ({node.node_id})" if title else f"'{node.node_id}'"
            warnings.append(
                f"El nodo {label} no tiene un nodo de refuerzo: si el estudiante no alcanza el dominio, "
                "solo recibirá pistas para reintentar."
            )

        if len(nodes) > 1:
            components = self._component_count(node_ids, edges)
            if components > 1:
                warnings.append(
                    f"El plan tiene {components} componentes desconectados; revise si todos los nodos "
                    "son alcanzables desde el inicio."
                )
            # La cadena principal excluye los nodos de apoyo: a un refuerzo o una aceleración se llega por su
            # rama, no por prerrequisitos, aunque el modelo los liste al final.
            main_chain = [
                node.node_id
                for node in nodes
                if node.node_type not in {NodeType.REMEDIATION, NodeType.ACCELERATION}
            ]
            if len(main_chain) > 1 and not self._has_prerequisite_path(main_chain[0], main_chain[-1], edges):
                warnings.append(
                    "No existe un camino de prerrequisitos desde el primer nodo hasta el último."
                )

        return errors, warnings

    @staticmethod
    def _component_count(node_ids: Sequence[str], edges: Sequence[LearningEdge]) -> int:
        adjacency = {node_id: set() for node_id in node_ids}
        for edge in edges:
            if edge.source_node_id not in adjacency or edge.target_node_id not in adjacency:
                continue
            adjacency[edge.source_node_id].add(edge.target_node_id)
            adjacency[edge.target_node_id].add(edge.source_node_id)
        visited = set()
        components = 0
        for node_id in node_ids:
            if node_id in visited:
                continue
            components += 1
            stack = [node_id]
            while stack:
                current = stack.pop()
                if current in visited:
                    continue
                visited.add(current)
                stack.extend(adjacency.get(current, set()) - visited)
        return components

    @staticmethod
    def _has_prerequisite_path(source: str, target: str, edges: Sequence[LearningEdge]) -> bool:
        if source == target:
            return True
        adjacency: Dict[str, List[str]] = {}
        for edge in edges:
            if edge.edge_type == EdgeType.PREREQUISITE:
                adjacency.setdefault(edge.source_node_id, []).append(edge.target_node_id)
        stack = list(adjacency.get(source, []))
        visited = set()
        while stack:
            current = stack.pop()
            if current == target:
                return True
            if current in visited:
                continue
            visited.add(current)
            stack.extend(adjacency.get(current, []))
        return False


class SkeletonLoopController:
    """Ejecuta el bucle de generación del esqueleto con reparación guiada por validación."""

    def __init__(self, validator: Optional[SkeletonValidator] = None):
        self.validator = validator or SkeletonValidator()

    def generate_with_retry_loop(
        self,
        llm_client: Any,
        initial_messages: List[Dict[str, str]],
        *,
        request: Any,
        rag_context: Any,
        max_retries: int,
    ) -> Tuple[PathSkeleton, Dict[str, Any]]:
        warnings_out: List[str] = []
        bloom_target = _request_value(request, "bloom_target")
        requested_types = _request_value(request, "requested_artifact_types", default=[]) or []

        def validate(raw_payload: Dict[str, Any]):
            is_valid, proposal, errors, _ = self.validator.validate(
                raw_payload,
                mode="proposal",
                strict=True,
                bloom_target=bloom_target,
                requested_artifact_types=requested_types,
            )
            if not is_valid or proposal is None:
                return False, None, errors
            try:
                skeleton = normalize_proposal(proposal, request, rag_context)
            except SkeletonNormalizationError as exc:
                return False, None, exc.errors
            is_valid, canonical, errors, warnings = self.validator.validate(
                skeleton,
                mode="canonical",
                strict=True,
                bloom_target=bloom_target,
                requested_artifact_types=requested_types,
            )
            if not is_valid or canonical is None:
                return False, None, errors
            warnings_out[:] = warnings
            return True, canonical, []

        # Importación local para mantener el módulo de validación sintáctica independiente.
        from .schema_validator import generate_with_retry_loop

        skeleton, metrics = generate_with_retry_loop(
            llm_client,
            list(initial_messages),
            validate_fn=validate,
            max_retries=max_retries,
            exhausted_error=SkeletonGenerationExhaustedError,
            repair_label="esqueleto",
        )
        return skeleton, {**metrics, "validation_warnings": list(warnings_out)}

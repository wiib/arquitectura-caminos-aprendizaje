"""
Estado de continuidad determinista entre los nodos de un camino aprobado.

El materializador recibe, para cada nodo, un resumen de lo ya construido: conceptos enseñados,
errores conceptuales ya ejercitados, aristas de prerrequisito relevantes y un extracto acotado
del nodo inmediatamente anterior. Nada de eso lo redacta el modelo: se deriva del esqueleto
aprobado y de los artefactos ya validados, de modo que la continuidad es reproducible y auditable.

``ContinuityState`` se usa tanto para construir el prompt por nodo como para registrar la
observabilidad del trabajo de materialización en las métricas del nodo.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

from src.shared.models import EducationalArtifact, PathSkeleton

from .graph_utils import topological_sort

DEFAULT_MAX_EXCERPT_CHARS = 900


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


@dataclass(frozen=True)
class ContinuityState:
    """Resumen inmutable del contexto ya construido antes del nodo actual."""

    concept_keys: Tuple[str, ...] = ()
    misconceptions: Tuple[str, ...] = ()
    prerequisite_edges: Tuple[Dict[str, Any], ...] = ()
    previous_node_id: Optional[str] = None
    previous_generated: bool = False
    previous_excerpt: str = ""

    def as_prompt_dict(self) -> Dict[str, Any]:
        """Forma que consume ``build_node_messages`` dentro de ``<estado_previo>``."""
        return {
            "concept_keys": list(self.concept_keys),
            "misconceptions": list(self.misconceptions),
            "prerequisite_edges": [dict(edge) for edge in self.prerequisite_edges],
            "previous_node_id": self.previous_node_id,
            "previous_generated": self.previous_generated,
            "previous_excerpt": self.previous_excerpt,
        }

    def as_metrics(self) -> Dict[str, Any]:
        """
        Resumen apto para las métricas del trabajo.

        No duplica el extracto completo: el contenido ya vive en los artefactos del nodo, así que
        basta con registrar su longitud para auditar cuánto contexto recibió el materializador.
        """
        return {
            "concept_keys": list(self.concept_keys),
            "misconceptions": list(self.misconceptions),
            "prerequisite_edge_count": len(self.prerequisite_edges),
            "previous_node_id": self.previous_node_id,
            "previous_generated": self.previous_generated,
            "previous_excerpt_chars": len(self.previous_excerpt),
        }


def build_continuity_state(
    plan: PathSkeleton,
    node_id: str,
    completed_artifacts: Optional[Mapping[str, Sequence[EducationalArtifact]]] = None,
    *,
    max_excerpt_chars: int = DEFAULT_MAX_EXCERPT_CHARS,
) -> ContinuityState:
    """
    Deriva el estado de continuidad de ``node_id`` sin intervención del modelo.

    Recorre el orden topológico del esqueleto y usa solo los nodos anteriores que ya tienen
    artefactos validados. Un nodo sin contenido todavía no aporta conceptos ni errores, de modo
    que una reanudación parcial produce el mismo estado que una ejecución completa equivalente.
    """
    by_id = {node.node_id: node for node in plan.nodes}
    if node_id not in by_id:
        raise ValueError(f"El nodo '{node_id}' no pertenece al esqueleto.")

    ordered_ids = topological_sort([node.node_id for node in plan.nodes], plan.edges)
    position = ordered_ids.index(node_id)
    prior_ids = ordered_ids[:position]
    previous_id = prior_ids[-1] if prior_ids else None
    completed = completed_artifacts or {}

    concept_keys: list[str] = []
    misconceptions: list[str] = []
    for prior_id in prior_ids:
        artifacts = completed.get(prior_id, [])
        if not artifacts:
            continue
        concept_key = by_id[prior_id].concept_key
        if concept_key not in concept_keys:
            concept_keys.append(concept_key)
        for artifact in artifacts:
            rubric = artifact.content_payload.assessment_rubric
            if rubric is None:
                continue
            for option in rubric.options:
                label = (option.misconception_type or "").strip()
                if not option.is_correct and label and label not in misconceptions:
                    misconceptions.append(label)

    prerequisite_edges: list[Dict[str, Any]] = []
    for edge in plan.edges:
        if _enum_value(edge.edge_type) != "PREREQUISITE":
            continue
        if edge.source_node_id not in prior_ids:
            continue
        if edge.target_node_id not in prior_ids and edge.target_node_id != node_id:
            continue
        entry: Dict[str, Any] = {
            "source_node_id": edge.source_node_id,
            "target_node_id": edge.target_node_id,
        }
        if edge.trigger_condition is not None:
            entry["trigger_condition"] = {
                "operator": _enum_value(edge.trigger_condition.operator),
                "mastery_value": edge.trigger_condition.mastery_value,
            }
        prerequisite_edges.append(entry)

    previous_artifacts = completed.get(previous_id, []) if previous_id else []
    excerpt = "\n".join(
        f"[{artifact.artifact_id} / {_enum_value(artifact.artifact_type)}] "
        f"{artifact.content_payload.text_content.strip()}"
        for artifact in previous_artifacts
    )
    if len(excerpt) > max_excerpt_chars:
        excerpt = excerpt[:max_excerpt_chars].rstrip() + "…"

    return ContinuityState(
        concept_keys=tuple(concept_keys),
        misconceptions=tuple(misconceptions),
        prerequisite_edges=tuple(prerequisite_edges),
        previous_node_id=previous_id,
        previous_generated=bool(previous_artifacts),
        previous_excerpt=excerpt,
    )

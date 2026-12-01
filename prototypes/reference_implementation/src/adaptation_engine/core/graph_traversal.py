"""
Motor de navegación y ramificación sobre el Grafo Acíclico Dirigido (DAG).
Aplica las reglas deterministas de avance estándar, bifurcación remedial y aceleración.
"""

from typing import Optional, List
from enum import Enum
from dataclasses import dataclass

from src.shared.models import LearningPathBundle, LearningNode, NodeType, EdgeType
from .remediation_stack import RemediationManager


class TransitionType(str, Enum):
    STANDARD_ADVANCE = "STANDARD_ADVANCE"
    REMEDIATION_INJECTED = "REMEDIATION_INJECTED"
    ACCELERATION_JUMP = "ACCELERATION_JUMP"
    RETRY_WITH_HINT = "RETRY_WITH_HINT"
    WORKED_EXAMPLE_UNLOCKED = "WORKED_EXAMPLE_UNLOCKED"
    UNIT_COMPLETED = "UNIT_COMPLETED"


@dataclass
class TraversalDecision:
    next_node_id: str
    transition_type: TransitionType
    recommended_template_category: str
    remediation_depth: int


class GraphTraversalService:
    """
    Resuelve el recorrido del grafo adaptativo para el estudiante en tiempo constante O(1).
    """

    THETA_PASS: float = 0.70
    THETA_ACCEL: float = 0.95

    @classmethod
    def resolve_next_step(
        cls,
        bundle: LearningPathBundle,
        current_node_id: str,
        student_uuid: str,
        updated_mastery: float,
        diagnosed_misconception: Optional[str],
        attempts_count: int,
        misconception_count: int,
        remediation_mgr: RemediationManager
    ) -> TraversalDecision:
        current_node = next((n for n in bundle.nodes if n.node_id == current_node_id), None)
        if not current_node:
            raise ValueError(f"Nodo {current_node_id} no existe en el bundle.")

        depth = remediation_mgr.get_current_depth(student_uuid)

        # 1. CASO ACELERACIÓN: Dominio sobresaliente (>= 0.95)
        if updated_mastery >= cls.THETA_ACCEL:
            accel_edge = next(
                (e for e in bundle.edges if e.source_node_id == current_node_id and e.edge_type == EdgeType.ACCELERATION_SHORTCUT),
                None
            )
            if accel_edge:
                return TraversalDecision(
                    next_node_id=accel_edge.target_node_id,
                    transition_type=TransitionType.ACCELERATION_JUMP,
                    recommended_template_category="CORRECT_REINFORCEMENT",
                    remediation_depth=depth
                )

        # 2. CASO APROBACIÓN ESTÁNDAR: Superó el umbral del nodo (>= 0.70)
        if updated_mastery >= current_node.mastery_threshold:
            # Si el alumno estaba en un sub-nodo remedial, desapilar y retornar al tronco
            if current_node.node_type == NodeType.REMEDIATION:
                return_node_id = remediation_mgr.pop_remediation(student_uuid)
                new_depth = remediation_mgr.get_current_depth(student_uuid)
                if return_node_id:
                    return TraversalDecision(
                        next_node_id=return_node_id,
                        transition_type=TransitionType.STANDARD_ADVANCE,
                        recommended_template_category="CORRECT_REINFORCEMENT",
                        remediation_depth=new_depth
                    )

            # Buscar siguiente nodo estándar por arista PREREQUISITE
            next_edge = next(
                (e for e in bundle.edges if e.source_node_id == current_node_id and e.edge_type == EdgeType.PREREQUISITE),
                None
            )
            if next_edge:
                return TraversalDecision(
                    next_node_id=next_edge.target_node_id,
                    transition_type=TransitionType.STANDARD_ADVANCE,
                    recommended_template_category="CORRECT_REINFORCEMENT",
                    remediation_depth=depth
                )
            else:
                return TraversalDecision(
                    next_node_id=current_node_id,
                    transition_type=TransitionType.UNIT_COMPLETED,
                    recommended_template_category="GENERAL_ENCOURAGEMENT",
                    remediation_depth=depth
                )

        # 3. CASO REMEDIACIÓN: Falla reiterada (intentos >= 2 o misconception recurrente >= 2)
        if attempts_count >= 2 or misconception_count >= 2:
            if remediation_mgr.is_max_depth_reached(student_uuid):
                # Profundidad máxima alcanzada: desbloquear ejemplo resuelto paso a paso
                return TraversalDecision(
                    next_node_id=current_node_id,
                    transition_type=TransitionType.WORKED_EXAMPLE_UNLOCKED,
                    recommended_template_category="MISCONCEPTION_REMEDIATION",
                    remediation_depth=depth
                )

            # Buscar arista remedial explícita o sub-nodo de remediación disponible en el bundle
            rem_edge = next(
                (e for e in bundle.edges if e.source_node_id == current_node_id and e.edge_type == EdgeType.REMEDIATION_BRANCH),
                None
            )
            rem_node_id = rem_edge.target_node_id if rem_edge else None

            if not rem_node_id:
                # Buscar nodo con node_type=REMEDIATION que coincida con el concepto
                rem_node = next(
                    (n for n in bundle.nodes if n.node_type == NodeType.REMEDIATION and n.concept_key == current_node.concept_key),
                    None
                )
                if rem_node:
                    rem_node_id = rem_node.node_id

            if rem_node_id:
                # Determinar cuál sería el siguiente nodo estándar de retorno
                next_std_edge = next(
                    (e for e in bundle.edges if e.source_node_id == current_node_id and e.edge_type == EdgeType.PREREQUISITE),
                    None
                )
                return_target = next_std_edge.target_node_id if next_std_edge else current_node_id
                
                remediation_mgr.push_remediation(student_uuid, rem_node_id, return_target)
                new_depth = remediation_mgr.get_current_depth(student_uuid)

                return TraversalDecision(
                    next_node_id=rem_node_id,
                    transition_type=TransitionType.REMEDIATION_INJECTED,
                    recommended_template_category="MISCONCEPTION_REMEDIATION",
                    remediation_depth=new_depth
                )

        # 4. CASO REINTENTO GUIADO EN EL NODO ACTUAL
        return TraversalDecision(
            next_node_id=current_node_id,
            transition_type=TransitionType.RETRY_WITH_HINT,
            recommended_template_category="SOCRATIC_HINT",
            remediation_depth=depth
        )

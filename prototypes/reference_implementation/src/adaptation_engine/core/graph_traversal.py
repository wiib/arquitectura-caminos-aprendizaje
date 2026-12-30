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
    next_node_id: Optional[str]  # None: el camino termina tras el ejemplo resuelto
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
        remediation_mgr: RemediationManager,
        is_correct: bool = False,
        hints_used: int = 0
    ) -> TraversalDecision:
        """
        Decide el siguiente paso del estudiante (ADR-023):

        1. Aceleración: dominio >= 0.95, sin pistas y con atajo de aceleración en el nodo.
        2. Avance: respuesta correcta, o dominio >= umbral del nodo. Desde un nodo de remediación, retorna al tronco.
        3. Remediación: solo tras una respuesta incorrecta, con los intentos agotados (>= 2) o el mismo error
           conceptual dos veces. Cada nodo desvía a su refuerzo una sola vez. Si la pila ya tiene profundidad 2, el
           nodo ya desvió al estudiante antes o no tiene remediación disponible, desbloquea el ejemplo resuelto y el estudiante continúa por el tronco principal. Si no hay un siguiente
           nodo estándar, ``next_node_id`` es None: el camino termina tras el ejemplo.
        4. En otro caso, reintento guiado con pista en el mismo nodo.
        """
        current_node = next((n for n in bundle.nodes if n.node_id == current_node_id), None)
        if not current_node:
            raise ValueError(f"Nodo {current_node_id} no existe en el bundle.")

        depth = remediation_mgr.get_current_depth(student_uuid)

        # 1. CASO ACELERACIÓN: Dominio sobresaliente (>= 0.95) sin pistas
        if updated_mastery >= cls.THETA_ACCEL and hints_used == 0:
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

        # 2. CASO AVANCE: respuesta correcta o dominio >= umbral del nodo (0.70 por defecto)
        if is_correct or updated_mastery >= current_node.mastery_threshold:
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

        # 3. CASO REMEDIACIÓN: respuesta incorrecta con falla reiterada (intentos >= 2 o misconception recurrente >= 2)
        if attempts_count >= 2 or misconception_count >= 2:
            if (
                remediation_mgr.is_max_depth_reached(student_uuid)
                or remediation_mgr.was_remediated_from(student_uuid, current_node_id)
            ):
                # Profundidad máxima o refuerzo ya hecho desde este nodo: ejemplo resuelto y continuación por el
                # tronco. Sin el segundo límite, un nodo sin siguiente estándar con un refuerzo de lectura formaba un
                # ciclo sin fin (ADR-023, ampliación del 2026-12-20).
                return cls._worked_example_exit(bundle, current_node_id, student_uuid, remediation_mgr)

            # Buscar arista remedial explícita o sub-nodo de remediación disponible en el bundle
            rem_edge = next(
                (e for e in bundle.edges if e.source_node_id == current_node_id and e.edge_type == EdgeType.REMEDIATION_BRANCH),
                None
            )
            rem_node_id = rem_edge.target_node_id if rem_edge else None

            if not rem_node_id:
                # Buscar nodo con node_type=REMEDIATION que coincida con el concepto
                rem_node = next(
                    (
                        n for n in bundle.nodes
                        if n.node_type == NodeType.REMEDIATION
                        and n.concept_key == current_node.concept_key
                        and n.node_id != current_node_id
                    ),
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
                
                remediation_mgr.push_remediation(student_uuid, rem_node_id, return_target, origin_node_id=current_node_id)
                new_depth = remediation_mgr.get_current_depth(student_uuid)

                return TraversalDecision(
                    next_node_id=rem_node_id,
                    transition_type=TransitionType.REMEDIATION_INJECTED,
                    recommended_template_category="MISCONCEPTION_REMEDIATION",
                    remediation_depth=new_depth
                )

            # Sin remediación disponible: ejemplo resuelto y continuación por el tronco, en lugar de un reintento sin fin
            return cls._worked_example_exit(bundle, current_node_id, student_uuid, remediation_mgr)

        # 4. CASO REINTENTO GUIADO EN EL NODO ACTUAL
        return TraversalDecision(
            next_node_id=current_node_id,
            transition_type=TransitionType.RETRY_WITH_HINT,
            recommended_template_category="SOCRATIC_HINT",
            remediation_depth=depth
        )

    @classmethod
    def advance_without_assessment(
        cls,
        bundle: LearningPathBundle,
        current_node_id: str,
        student_uuid: str,
        remediation_mgr: RemediationManager
    ) -> TraversalDecision:
        """
        Avance desde un nodo sin evaluación (solo lectura: explicación, analogía, ejemplo resuelto), igual que
        ``advanceWithoutAssessment`` en Android (ADR-023, ampliación del 2026-12-20). El estudiante marca el nodo como
        leído y no cambia su dominio. Desde un nodo de remediación vuelve al tronco con la pila; en otro caso sigue por
        la arista PREREQUISITE. Sin siguiente nodo, la unidad termina.
        """
        current_node = next((n for n in bundle.nodes if n.node_id == current_node_id), None)
        if not current_node:
            raise ValueError(f"Nodo {current_node_id} no existe en el bundle.")

        if current_node.node_type == NodeType.REMEDIATION:
            return_node_id = remediation_mgr.pop_remediation(student_uuid)
            if return_node_id:
                return TraversalDecision(
                    next_node_id=return_node_id,
                    transition_type=TransitionType.STANDARD_ADVANCE,
                    recommended_template_category="GENERAL_ENCOURAGEMENT",
                    remediation_depth=remediation_mgr.get_current_depth(student_uuid)
                )

        depth = remediation_mgr.get_current_depth(student_uuid)
        next_edge = next(
            (e for e in bundle.edges if e.source_node_id == current_node_id and e.edge_type == EdgeType.PREREQUISITE),
            None
        )
        if next_edge:
            return TraversalDecision(
                next_node_id=next_edge.target_node_id,
                transition_type=TransitionType.STANDARD_ADVANCE,
                recommended_template_category="GENERAL_ENCOURAGEMENT",
                remediation_depth=depth
            )
        return TraversalDecision(
            next_node_id=current_node_id,
            transition_type=TransitionType.UNIT_COMPLETED,
            recommended_template_category="GENERAL_ENCOURAGEMENT",
            remediation_depth=depth
        )

    @staticmethod
    def _worked_example_exit(
        bundle: LearningPathBundle,
        current_node_id: str,
        student_uuid: str,
        remediation_mgr: RemediationManager
    ) -> TraversalDecision:
        """
        Remediación agotada: desbloquea el ejemplo resuelto y continúa por el tronco principal (especificación §3).
        Si el estudiante estaba en una remediación, vacía la pila y sigue al nodo estándar posterior al punto del
        tronco desde el que se desvió; si no, sigue por la arista PREREQUISITE del nodo actual. Sin siguiente nodo
        estándar, el camino termina (``next_node_id`` = None) en lugar de volver al nodo que no logró superar.
        """
        outermost = remediation_mgr.unwind(student_uuid)
        if outermost is not None:
            # return_node_id == origin_node_id indica que el nodo de origen no tenía siguiente nodo estándar
            ends_here = outermost.return_node_id == outermost.origin_node_id
            next_node_id = None if ends_here else outermost.return_node_id
        else:
            next_edge = next(
                (e for e in bundle.edges if e.source_node_id == current_node_id and e.edge_type == EdgeType.PREREQUISITE),
                None
            )
            next_node_id = next_edge.target_node_id if next_edge else None
        return TraversalDecision(
            next_node_id=next_node_id,
            transition_type=TransitionType.WORKED_EXAMPLE_UNLOCKED,
            recommended_template_category="MISCONCEPTION_REMEDIATION",
            remediation_depth=remediation_mgr.get_current_depth(student_uuid)
        )

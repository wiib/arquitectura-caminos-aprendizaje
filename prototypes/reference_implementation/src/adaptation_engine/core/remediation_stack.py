"""
Gestor de la Pila de Remediación pedagógica del estudiante.
Controla la profundidad máxima (D_max = 2) y el retorno seguro al tronco principal.
"""

from typing import List, Optional
from dataclasses import dataclass, field


@dataclass
class RemediationFrame:
    remediation_node_id: str
    return_node_id: str
    depth: int
    origin_node_id: Optional[str] = None  # nodo del que se desvió al estudiante


class RemediationManager:
    """
    Administra la pila de ejecución de sub-nodos de remediación.
    Evita bucles de desvío indefinidos acotando la profundidad a un máximo de 2.
    """

    MAX_DEPTH: int = 2

    def __init__(self):
        # Mapeo student_uuid -> List[RemediationFrame]
        self._stacks: dict[str, List[RemediationFrame]] = {}
        # Nodos que ya desviaron al estudiante a su refuerzo (un refuerzo por nodo, ADR-023)
        self._remediated_origins: dict[str, set[str]] = {}

    def was_remediated_from(self, student_uuid: str, origin_node_id: str) -> bool:
        """Indica si el nodo ya desvió al estudiante a un refuerzo; cada nodo lo hace una sola vez (ADR-023)."""
        return origin_node_id in self._remediated_origins.get(student_uuid, set())

    def get_current_depth(self, student_uuid: str) -> int:
        return len(self._stacks.get(student_uuid, []))

    def is_max_depth_reached(self, student_uuid: str) -> bool:
        return self.get_current_depth(student_uuid) >= self.MAX_DEPTH

    def push_remediation(
        self,
        student_uuid: str,
        remediation_node_id: str,
        return_node_id: str,
        origin_node_id: Optional[str] = None
    ) -> bool:
        """
        Apila un nuevo sub-nodo de remediación si no se ha alcanzado la profundidad máxima.
        Retorna True si fue apilado, False si se alcanzó D_max.
        """
        stack = self._stacks.setdefault(student_uuid, [])
        if len(stack) >= self.MAX_DEPTH:
            return False

        stack.append(RemediationFrame(
            remediation_node_id=remediation_node_id,
            return_node_id=return_node_id,
            depth=len(stack) + 1,
            origin_node_id=origin_node_id
        ))
        if origin_node_id is not None:
            self._remediated_origins.setdefault(student_uuid, set()).add(origin_node_id)
        return True

    def pop_remediation(self, student_uuid: str) -> Optional[str]:
        """
        Desapila el marco actual al aprobar la remediación y retorna el nodo al que debe regresar.
        """
        stack = self._stacks.get(student_uuid, [])
        if not stack:
            return None
        frame = stack.pop()
        return frame.return_node_id

    def unwind(self, student_uuid: str) -> Optional[RemediationFrame]:
        """
        Vacía la pila del estudiante y retorna su marco más externo, el de la primera desviación desde el tronco
        principal. Retorna None si la pila estaba vacía. Se usa cuando la remediación se agota y el estudiante debe
        continuar por el tronco (ADR-023).
        """
        stack = self._stacks.get(student_uuid, [])
        if not stack:
            return None
        outermost = stack[0]
        stack.clear()
        return outermost

    def peek_return_node(self, student_uuid: str) -> Optional[str]:
        stack = self._stacks.get(student_uuid, [])
        if not stack:
            return None
        return stack[-1].return_node_id

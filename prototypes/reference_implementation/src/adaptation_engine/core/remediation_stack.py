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


class RemediationManager:
    """
    Administra la pila de ejecución de sub-nodos de remediación.
    Evita bucles de desvío indefinidos acotando la profundidad a un máximo de 2.
    """

    MAX_DEPTH: int = 2

    def __init__(self):
        # Mapeo student_uuid -> List[RemediationFrame]
        self._stacks: dict[str, List[RemediationFrame]] = {}

    def get_current_depth(self, student_uuid: str) -> int:
        return len(self._stacks.get(student_uuid, []))

    def is_max_depth_reached(self, student_uuid: str) -> bool:
        return self.get_current_depth(student_uuid) >= self.MAX_DEPTH

    def push_remediation(self, student_uuid: str, remediation_node_id: str, return_node_id: str) -> bool:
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
            depth=len(stack) + 1
        ))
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

    def peek_return_node(self, student_uuid: str) -> Optional[str]:
        stack = self._stacks.get(student_uuid, [])
        if not stack:
            return None
        return stack[-1].return_node_id

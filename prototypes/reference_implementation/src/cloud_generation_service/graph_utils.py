"""
Utilidades deterministas para grafos dirigidos de caminos de aprendizaje.

Vive fuera de ``governance`` para que la capa de validación pueda usarla sin importar el
paquete de gobernanza completo (evita ciclos de importación).
"""

from collections import deque
from typing import Any, List, Sequence


class GraphError(ValueError):
    """Error base de las operaciones sobre el grafo."""


class GraphReferenceError(GraphError):
    """Una arista referencia un nodo que no existe."""


class GraphCycleError(GraphError):
    """El grafo contiene un ciclo o un auto-lazo."""


def topological_sort(node_ids: Sequence[str], edges: Sequence[Any]) -> List[str]:
    """
    Devuelve los nodos en un orden topológico estable.

    Las aristas deben exponer ``source_node_id`` y ``target_node_id``. Se conserva el orden
    de ``node_ids`` para los nodos listos, de modo que dos ejecuciones con la misma entrada
    produzcan el mismo resultado.
    """
    ids = list(node_ids)
    if len(ids) != len(set(ids)):
        raise GraphError("El grafo contiene identificadores de nodo duplicados.")

    valid = set(ids)
    indegree = {node_id: 0 for node_id in ids}
    adjacency = {node_id: [] for node_id in ids}

    for edge in edges:
        source = edge.source_node_id
        target = edge.target_node_id
        if source not in valid:
            raise GraphReferenceError(f"La arista referencia un nodo inexistente: '{source}'.")
        if target not in valid:
            raise GraphReferenceError(f"La arista referencia un nodo inexistente: '{target}'.")
        if source == target:
            raise GraphCycleError(f"La arista '{source}' -> '{target}' es un auto-lazo.")
        adjacency[source].append(target)
        indegree[target] += 1

    queue = deque(node_id for node_id in ids if indegree[node_id] == 0)
    ordered: List[str] = []
    while queue:
        current = queue.popleft()
        ordered.append(current)
        for target in adjacency[current]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)

    if len(ordered) != len(ids):
        remaining = [node_id for node_id in ids if node_id not in ordered]
        raise GraphCycleError(
            "El grafo contiene un ciclo entre los nodos: " + ", ".join(remaining) + "."
        )
    return ordered

"""
Edición determinista del camino de aprendizaje (fase 3 de la regeneración acotada, D-07).

Responsabilidades:

* `RegenerationScope`: ámbito declarado por el docente (camino completo, nodos/artefactos concretos o
  bloques de un artefacto).
* `subgraph_bundle`: extrae el subgrafo que se enviará al modelo (solo lo solicitado).
* `splice_units`: empalma la respuesta del modelo sobre la versión vigente. **El servidor decide qué
  cambia**: lo que queda fuera del ámbito no pasa por el modelo y, por construcción, no puede cambiar.

Garantías de `splice_units` en modo NODES:

1. Solo se aceptan nodos y artefactos declarados en el ámbito; cualquier identificador desconocido o
   ausente en la respuesta es un error, nunca un cambio silencioso.
2. `concept_key` de un nodo en ámbito no puede cambiar (los identificadores son inmutables).
3. Los artefactos con origen `TEACHER_MANUAL` nunca se sobrescriben ni se eliminan.
4. Las aristas internas al ámbito las propone el modelo; las que cruzan el límite se conservan. El
   resultado debe seguir siendo un grafo acíclico dirigido.
5. Con bloques en el ámbito (ADR-014, `B-D12`) solo cambian esos bloques de un único artefacto, cada uno con
   la misma clase (y el mismo rol o tipo de medio); el resto del artefacto viene de la versión vigente.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Set, Tuple

from src.shared.models import (
    ContentOrigin,
    EducationalArtifact,
    LearningEdge,
    LearningPathBundle,
    LearningNode,
    MediaBlock,
    ReviewScopeMode,
    derive_assessment_rubric,
    derive_text_content,
)
from ..validation.block_rules import block_token
from .graph import GraphCycleError, GraphError, GraphReferenceError, topological_sort


class ScopeViolationError(Exception):
    """El ámbito pedido o la respuesta del modelo impiden un empalme seguro."""


@dataclass
class RegenerationScope:
    """Ámbito de una regeneración solicitada por el docente."""
    mode: ReviewScopeMode = ReviewScopeMode.FULL_PATH
    node_ids: List[str] = field(default_factory=list)
    artifact_ids: List[str] = field(default_factory=list)
    # Bloques de un único artefacto (regeneración por bloque, `B-D12`).
    block_ids: List[str] = field(default_factory=list)
    # Explicación automática añadida al prompt en el reintento único del auditor (fase 4).
    retry_note: str = ""
    # Imágenes generadas por IA (ADR-015 §7): su espacio puede regenerarse y empieza vacío. Cualquier otro
    # archivo de un espacio MEDIA (el del docente) lo protege.
    replaceable_asset_ids: List[str] = field(default_factory=list)

    @property
    def is_full_path(self) -> bool:
        return self.mode == ReviewScopeMode.FULL_PATH

    def as_dict(self) -> Dict[str, Any]:
        return {
            "mode": self.mode.value,
            "node_ids": list(self.node_ids),
            "artifact_ids": list(self.artifact_ids),
            "block_ids": list(self.block_ids),
        }


def _artifacts_by_id(bundle: LearningPathBundle) -> Dict[str, Tuple[LearningNode, EducationalArtifact]]:
    return {a.artifact_id: (n, a) for n in bundle.nodes for a in n.artifacts}


def _assert_acyclic(nodes: List[LearningNode], edges: List[LearningEdge]) -> None:
    """El camino debe seguir siendo un DAG tras el empalme (Kahn compartido con el esqueleto)."""
    try:
        topological_sort([n.node_id for n in nodes], edges)
    except (GraphCycleError, GraphReferenceError, GraphError) as exc:
        raise ScopeViolationError(
            f"La edición propuesta introduciría un ciclo en el camino de aprendizaje: {exc}"
        ) from exc


def resolve_scope(bundle: LearningPathBundle, scope: RegenerationScope) -> Tuple[Set[str], Set[str]]:
    """
    Valida el ámbito contra la versión vigente y devuelve (nodos objetivo, artefactos objetivo).

    Un artefacto declarado sin su nodo añade su nodo. Un artefacto con nodo declarado se respeta.
    """
    nodes_by_id = {n.node_id: n for n in bundle.nodes}
    artifacts = _artifacts_by_id(bundle)

    unknown_nodes = [node_id for node_id in scope.node_ids if node_id not in nodes_by_id]
    if unknown_nodes:
        raise ScopeViolationError(f"El camino no contiene los nodos indicados: {', '.join(sorted(unknown_nodes))}.")

    unknown_artifacts = [art_id for art_id in scope.artifact_ids if art_id not in artifacts]
    if unknown_artifacts:
        raise ScopeViolationError(
            f"El camino no contiene los artefactos indicados: {', '.join(sorted(unknown_artifacts))}."
        )

    scoped_artifacts = set(scope.artifact_ids)
    if scope.block_ids:
        scoped_artifacts = {block_scope_artifact(bundle, scope).artifact_id}

    target_nodes = set(scope.node_ids)
    for artifact_id in scoped_artifacts:
        target_nodes.add(artifacts[artifact_id][0].node_id)

    if not target_nodes:
        raise ScopeViolationError("El ámbito NODES requiere al menos un nodo o artefacto.")

    return target_nodes, scoped_artifacts


def block_scope_artifact(bundle: LearningPathBundle, scope: RegenerationScope) -> EducationalArtifact:
    """
    Valida los bloques del ámbito y devuelve el único artefacto que los contiene.

    Rechaza bloques desconocidos, bloques de dos artefactos, nodos o artefactos declarados que no sean los
    de esos bloques, material `TEACHER_MANUAL` y espacios MEDIA con un archivo que no sea una imagen generada
    (ADR-015 §7: el archivo del docente no se sobrescribe; el docente lo quita primero).
    """
    owners: Dict[str, Tuple[LearningNode, EducationalArtifact, Any]] = {
        block.block_id: (node, artifact, block)
        for node in bundle.nodes
        for artifact in node.artifacts
        for block in artifact.content_payload.blocks or []
        if block.block_id
    }
    unknown = [block_id for block_id in scope.block_ids if block_id not in owners]
    if unknown:
        raise ScopeViolationError(f"El camino no contiene los bloques indicados: {', '.join(sorted(unknown))}.")

    artifact_ids = sorted({owners[block_id][1].artifact_id for block_id in scope.block_ids})
    if len(artifact_ids) > 1:
        raise ScopeViolationError(
            "La regeneración por bloques admite bloques de un solo artefacto; se indicaron bloques de "
            f"{', '.join(artifact_ids)}."
        )
    node, artifact, _ = owners[scope.block_ids[0]]
    if any(node_id != node.node_id for node_id in scope.node_ids) or any(
        artifact_id != artifact.artifact_id for artifact_id in scope.artifact_ids
    ):
        raise ScopeViolationError(
            f"Con bloques en el ámbito solo se admiten su nodo '{node.node_id}' y su artefacto "
            f"'{artifact.artifact_id}'."
        )
    if artifact.origin == ContentOrigin.TEACHER_MANUAL:
        raise ScopeViolationError(
            f"El artefacto '{artifact.artifact_id}' es material propio del docente y no se regenera."
        )
    with_asset = [
        block_id for block_id in scope.block_ids
        if isinstance(owners[block_id][2], MediaBlock)
        and owners[block_id][2].asset is not None
        and owners[block_id][2].asset.asset_id not in scope.replaceable_asset_ids
    ]
    if with_asset:
        raise ScopeViolationError(
            f"El espacio de medio {', '.join(with_asset)} ya tiene un archivo; quítelo antes de regenerarlo."
        )
    return artifact


def subgraph_bundle(bundle: LearningPathBundle, scope: RegenerationScope) -> LearningPathBundle:
    """
    Subgrafo que se envía al modelo: solo los nodos del ámbito (con todos sus artefactos) y las aristas
    internas al ámbito. Conserva identidad y metadatos para que el modelo no los invente.
    """
    target_nodes, scoped_artifacts = resolve_scope(bundle, scope)
    nodes = [n.model_copy(deep=True) for n in bundle.nodes if n.node_id in target_nodes]
    if scope.block_ids:
        # Por bloques el modelo ve solo el artefacto que los contiene; el resto del nodo no viaja.
        for node in nodes:
            node.artifacts = [a for a in node.artifacts if a.artifact_id in scoped_artifacts]
    edges = [
        e.model_copy(deep=True)
        for e in bundle.edges
        if e.source_node_id in target_nodes and e.target_node_id in target_nodes
    ]
    return bundle.model_copy(deep=True, update={"nodes": nodes, "edges": edges})


def _merge_artifact(
    previous: EducationalArtifact,
    candidate: EducationalArtifact,
    preserved_manual: List[str],
    updated: List[str],
) -> EducationalArtifact:
    """El material manual del docente nunca se sobrescribe; el resto lo reemplaza el modelo."""
    if previous.origin == ContentOrigin.TEACHER_MANUAL:
        if candidate != previous:
            preserved_manual.append(previous.artifact_id)
        return previous.model_copy(deep=True)
    if candidate != previous:
        updated.append(previous.artifact_id)
    return candidate.model_copy(deep=True)


def _merge_blocks(
    previous: EducationalArtifact,
    candidate: EducationalArtifact,
    block_ids: List[str],
    updated_blocks: List[str],
) -> EducationalArtifact:
    """Toma de la respuesta solo los bloques pedidos; el resto del artefacto viene de la versión vigente."""
    returned = {block.block_id: block for block in candidate.content_payload.blocks or []}
    wanted = set(block_ids)
    missing = [
        block.block_id
        for block in previous.content_payload.blocks or []
        if block.block_id in wanted and block.block_id not in returned
    ]
    if missing:
        raise ScopeViolationError(f"La respuesta del modelo omite los bloques solicitados: {', '.join(missing)}.")

    merged = previous.model_copy(deep=True)
    blocks = []
    for block in merged.content_payload.blocks or []:
        if block.block_id not in wanted:
            blocks.append(block)
            continue
        new = returned[block.block_id]
        if block_token(new) != block_token(block):
            raise ScopeViolationError(
                f"El modelo cambió la clase del bloque '{block.block_id}': {block_token(block)} -> "
                f"{block_token(new)}. Un bloque regenerado conserva su clase y su rol."
            )
        if new != block:
            updated_blocks.append(block.block_id)
        blocks.append(new.model_copy(deep=True))
    payload = merged.content_payload
    payload.blocks = blocks
    payload.text_content = derive_text_content(blocks)
    payload.assessment_rubric = derive_assessment_rubric(blocks)
    return merged


def splice_units(
    previous: LearningPathBundle,
    regenerated: LearningPathBundle,
    scope: RegenerationScope,
) -> Tuple[LearningPathBundle, Dict[str, Any]]:
    """
    Devuelve el bundle resultante de aplicar sobre `previous` únicamente el ámbito declarado.

    Todo nodo fuera del ámbito se copia literalmente desde `previous`.
    """
    target_nodes, scoped_artifacts = resolve_scope(previous, scope)
    candidates = {n.node_id: n for n in regenerated.nodes}

    missing = sorted(node_id for node_id in target_nodes if node_id not in candidates)
    if missing:
        raise ScopeViolationError(f"La respuesta del modelo omite los nodos solicitados: {', '.join(missing)}.")

    updated_nodes: List[LearningNode] = []
    updated_artifacts: List[str] = []
    updated_blocks: List[str] = []
    preserved_manual: List[str] = []

    for node in previous.nodes:
        if node.node_id not in target_nodes:
            updated_nodes.append(node.model_copy(deep=True))
            continue

        candidate = candidates[node.node_id]
        if candidate.concept_key != node.concept_key:
            raise ScopeViolationError(
                f"El modelo cambió la clave conceptual del nodo '{node.node_id}': "
                f"'{node.concept_key}' -> '{candidate.concept_key}'."
            )

        merged = node.model_copy(deep=True)
        if scope.block_ids:
            # Por bloques: el nodo conserva sus campos y sus demás artefactos.
            (artifact_id,) = scoped_artifacts
            returned = {a.artifact_id: a for a in candidate.artifacts}
            if artifact_id not in returned:
                raise ScopeViolationError(f"La respuesta del modelo omite el artefacto solicitado: {artifact_id}.")
            merged.artifacts = [
                _merge_blocks(a, returned[artifact_id], scope.block_ids, updated_blocks)
                if a.artifact_id == artifact_id
                else a.model_copy(deep=True)
                for a in node.artifacts
            ]
            if updated_blocks:
                updated_artifacts.append(artifact_id)
        elif scoped_artifacts:
            # Solo los artefactos declarados pueden cambiar; el resto del nodo se conserva.
            in_scope = {a.artifact_id for a in node.artifacts} & scoped_artifacts
            returned = {a.artifact_id: a for a in candidate.artifacts}
            absent = sorted(in_scope - returned.keys())
            if absent:
                raise ScopeViolationError(
                    f"La respuesta del modelo omite los artefactos solicitados: {', '.join(absent)}."
                )
            merged.artifacts = [
                _merge_artifact(a, returned[a.artifact_id], preserved_manual, updated_artifacts)
                if a.artifact_id in in_scope
                else a.model_copy(deep=True)
                for a in node.artifacts
            ]
        else:
            # Nodo completo en ámbito: el modelo decide sus campos y artefactos, salvo el material
            # manual (se reinserta) y salvo los identificadores existentes que el modelo reescribe.
            merged.title = candidate.title
            merged.node_type = candidate.node_type
            merged.bloom_level = candidate.bloom_level
            merged.mastery_threshold = candidate.mastery_threshold
            if not candidate.artifacts:
                raise ScopeViolationError(f"El modelo devolvió el nodo '{node.node_id}' sin artefactos.")
            returned = {a.artifact_id: a for a in candidate.artifacts}
            merged_artifacts: List[EducationalArtifact] = []
            for new_artifact in candidate.artifacts:
                before = next((a for a in node.artifacts if a.artifact_id == new_artifact.artifact_id), None)
                if before is not None:
                    merged_artifacts.append(
                        _merge_artifact(before, new_artifact, preserved_manual, updated_artifacts)
                    )
                elif new_artifact.origin == ContentOrigin.TEACHER_MANUAL:
                    # El modelo no puede fabricar material marcado como propio del docente.
                    raise ScopeViolationError(
                        f"El modelo marcó como material del docente el artefacto '{new_artifact.artifact_id}'."
                    )
                else:
                    updated_artifacts.append(new_artifact.artifact_id)
                    merged_artifacts.append(new_artifact.model_copy(deep=True))
            for old_artifact in node.artifacts:
                if old_artifact.artifact_id in returned or old_artifact.origin != ContentOrigin.TEACHER_MANUAL:
                    continue
                preserved_manual.append(old_artifact.artifact_id)
                merged_artifacts.append(old_artifact.model_copy(deep=True))
            if not merged_artifacts:
                raise ScopeViolationError(f"El nodo '{node.node_id}' quedaría sin artefactos tras el empalme.")
            merged.artifacts = merged_artifacts

        updated_nodes.append(merged)

    # Aristas: las internas al ámbito las propone el modelo; las que cruzan el límite se conservan. Por
    # bloques el ámbito es un artefacto y las aristas no cambian.
    edge_scope = set() if scope.block_ids else target_nodes
    kept_edges = [
        e.model_copy(deep=True)
        for e in previous.edges
        if not (e.source_node_id in edge_scope and e.target_node_id in edge_scope)
    ]
    proposed_edges = [
        e.model_copy(deep=True)
        for e in regenerated.edges
        if e.source_node_id in edge_scope and e.target_node_id in edge_scope
    ]

    edges: List[LearningEdge] = []
    seen: Set[Tuple[str, str, str]] = set()
    existing_nodes = {n.node_id for n in updated_nodes}
    for edge in kept_edges + proposed_edges:
        if edge.source_node_id not in existing_nodes or edge.target_node_id not in existing_nodes:
            raise ScopeViolationError(
                f"La edición propuesta usa una arista con nodos inexistentes: "
                f"{edge.source_node_id} -> {edge.target_node_id}."
            )
        key = (edge.source_node_id, edge.target_node_id, edge.edge_type.value)
        if key in seen:
            continue
        seen.add(key)
        edges.append(edge)

    _assert_acyclic(updated_nodes, edges)

    result = previous.model_copy(deep=True, update={"nodes": updated_nodes, "edges": edges})
    report = {
        "scope": scope.as_dict(),
        "nodes_updated": sorted(target_nodes),
        "artifacts_updated": sorted(set(updated_artifacts)),
        "blocks_updated": updated_blocks,
        "manual_preserved": sorted(set(preserved_manual)),
        "edge_count": len(edges),
    }
    return result, report


__all__ = [
    "RegenerationScope",
    "ScopeViolationError",
    "resolve_scope",
    "splice_units",
    "subgraph_bundle",
]

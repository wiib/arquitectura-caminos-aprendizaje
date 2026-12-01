"""
Auditoría de cambios del camino de aprendizaje (fase 4 de la regeneración acotada, D-07).

Dos responsabilidades:

* `diff_bundles`: describe qué cambió entre dos versiones (lo consume la vista «Cambios de esta
  versión» y el endpoint `GET /drafts/{id}/diff`).
* `verify_locality` / `assert_locality`: comprobación de defensa en profundidad sobre el resultado del
  empalme. Si el empalme tuviera un fallo, la regeneración falla en voz alta en lugar de entregar cambios
  fuera del ámbito.

El auditor **no** intenta hacer local una regeneración de camino completo: en ese modo todo el camino está
en el ámbito. La garantía de localidad la da `bundle_editor.splice_units`; el auditor la verifica.
"""

from typing import Any, Dict, List, Optional, Set, Tuple

from src.shared.models import ContentOrigin, LearningPathBundle, ReviewScopeMode

from .bundle_editor import RegenerationScope, ScopeViolationError, resolve_scope

_NODE_FIELDS = ("title", "node_type", "bloom_level", "concept_key", "mastery_threshold")
_PAYLOAD_FIELDS = (
    "text_content",
    "hints",
    "assessment_rubric",
    "static_templates",
    "video_brief",
    "media_material_id",
    "rich_content",
    "blocks",
    "speech_text",
)


def _nodes_by_id(bundle: LearningPathBundle) -> Dict[str, Any]:
    return {node.node_id: node for node in bundle.nodes}


def _artifacts_by_id(bundle: LearningPathBundle) -> Dict[str, Any]:
    return {artifact.artifact_id: (node, artifact) for node in bundle.nodes for artifact in node.artifacts}


def _edge_keys(bundle: LearningPathBundle) -> Set[Tuple[str, str, str]]:
    return {(e.source_node_id, e.target_node_id, e.edge_type.value) for e in bundle.edges}


def _edge_dict(key: Tuple[str, str, str]) -> Dict[str, str]:
    return {"source_node_id": key[0], "target_node_id": key[1], "edge_type": key[2]}


def _artifact_changed_fields(previous: Any, current: Any) -> List[str]:
    fields: List[str] = []
    if previous.artifact_type != current.artifact_type:
        fields.append("artifact_type")
    if previous.origin != current.origin:
        fields.append("origin")
    for field in _PAYLOAD_FIELDS:
        if getattr(previous.content_payload, field) != getattr(current.content_payload, field):
            fields.append(field)
    return fields


def _block_changes(previous: Any, current: Any) -> Optional[Dict[str, Any]]:
    """Cambios del cuerpo por bloques de un artefacto, por `block_id` (ADR-014)."""
    before = {block.block_id: block for block in previous.content_payload.blocks or []}
    after = {block.block_id: block for block in current.content_payload.blocks or []}
    if before == after and list(before) == list(after):
        return None
    common = [block_id for block_id in before if block_id in after]
    return {
        "added": [block_id for block_id in after if block_id not in before],
        "removed": [block_id for block_id in before if block_id not in after],
        "modified": [block_id for block_id in common if before[block_id] != after[block_id]],
        "reordered": common != [block_id for block_id in after if block_id in before],
    }


def diff_bundles(previous: LearningPathBundle, current: LearningPathBundle) -> Dict[str, Any]:
    """Describe los cambios entre dos versiones en términos que la interfaz puede mostrar sin jerga."""
    previous_nodes, current_nodes = _nodes_by_id(previous), _nodes_by_id(current)
    previous_artifacts, current_artifacts = _artifacts_by_id(previous), _artifacts_by_id(current)

    nodes_added = [
        {"node_id": node_id, "title": current_nodes[node_id].title}
        for node_id in current_nodes
        if node_id not in previous_nodes
    ]
    nodes_removed = [
        {"node_id": node_id, "title": previous_nodes[node_id].title}
        for node_id in previous_nodes
        if node_id not in current_nodes
    ]
    nodes_modified = []
    for node_id, before in previous_nodes.items():
        after = current_nodes.get(node_id)
        if after is None:
            continue
        fields = [field for field in _NODE_FIELDS if getattr(before, field) != getattr(after, field)]
        if [a.artifact_id for a in before.artifacts] != [a.artifact_id for a in after.artifacts]:
            fields.append("artifacts")
        if fields:
            nodes_modified.append({"node_id": node_id, "title": after.title, "fields": fields})

    artifacts_added = [
        {"artifact_id": artifact_id, "node_id": node.node_id, "artifact_type": artifact.artifact_type.value}
        for artifact_id, (node, artifact) in current_artifacts.items()
        if artifact_id not in previous_artifacts
    ]
    artifacts_removed = [
        {"artifact_id": artifact_id, "node_id": node.node_id, "artifact_type": artifact.artifact_type.value}
        for artifact_id, (node, artifact) in previous_artifacts.items()
        if artifact_id not in current_artifacts
    ]
    artifacts_modified = []
    for artifact_id, (_, before) in previous_artifacts.items():
        after = current_artifacts.get(artifact_id)
        if after is None:
            continue
        fields = _artifact_changed_fields(before, after[1])
        if fields:
            entry = {
                "artifact_id": artifact_id,
                "node_id": after[0].node_id,
                "artifact_type": after[1].artifact_type.value,
                "fields": fields,
            }
            if "blocks" in fields:
                entry["blocks"] = _block_changes(before, after[1])
            artifacts_modified.append(entry)

    previous_edges, current_edges = _edge_keys(previous), _edge_keys(current)
    edges_added = [_edge_dict(key) for key in sorted(current_edges - previous_edges)]
    edges_removed = [_edge_dict(key) for key in sorted(previous_edges - current_edges)]

    counts = {
        "nodes_added": len(nodes_added),
        "nodes_removed": len(nodes_removed),
        "nodes_modified": len(nodes_modified),
        "artifacts_added": len(artifacts_added),
        "artifacts_removed": len(artifacts_removed),
        "artifacts_modified": len(artifacts_modified),
        "edges_added": len(edges_added),
        "edges_removed": len(edges_removed),
    }
    return {
        "is_empty": not any(counts.values()),
        "counts": counts,
        "nodes_added": nodes_added,
        "nodes_removed": nodes_removed,
        "nodes_modified": nodes_modified,
        "artifacts_added": artifacts_added,
        "artifacts_removed": artifacts_removed,
        "artifacts_modified": artifacts_modified,
        "edges_added": edges_added,
        "edges_removed": edges_removed,
    }


def audit_candidate(
    previous: LearningPathBundle, candidate: LearningPathBundle, scope: RegenerationScope
) -> Dict[str, Any]:
    """
    Qué trajo el modelo fuera del ámbito y el empalme descartó. Se registra en las métricas para que la
    divergencia sea visible, nunca silenciosa.
    """
    if scope.mode == ReviewScopeMode.FULL_PATH:
        return {"mode": scope.mode.value}

    target_nodes, scoped_artifacts = resolve_scope(previous, scope)
    known = {node.node_id for node in previous.nodes}
    ignored_nodes = sorted(
        node.node_id for node in candidate.nodes if node.node_id not in target_nodes
    )
    ignored_edges = [
        _edge_dict(key)
        for key in _edge_keys(candidate)
        if key[0] not in target_nodes or key[1] not in target_nodes
    ]
    report = {
        "mode": scope.mode.value,
        "ignored_nodes": ignored_nodes,
        "ignored_edges": ignored_edges,
        "invented_nodes": sorted(node_id for node_id in ignored_nodes if node_id not in known),
        "discarded": bool(ignored_nodes or ignored_edges),
    }
    if scope.block_ids:
        # Bloques que el modelo tocó fuera de los pedidos: el empalme los descarta.
        before = _artifacts_by_id(previous).get(next(iter(scoped_artifacts)))
        after = _artifacts_by_id(candidate).get(before[1].artifact_id) if before else None
        ignored_blocks: List[str] = []
        if before and after:
            returned = {block.block_id: block for block in after[1].content_payload.blocks or []}
            ignored_blocks = [
                block.block_id
                for block in before[1].content_payload.blocks or []
                if block.block_id not in scope.block_ids and returned.get(block.block_id) != block
            ]
        report["ignored_blocks"] = ignored_blocks
        report["discarded"] = report["discarded"] or bool(ignored_blocks)
    return report


def verify_locality(
    previous: LearningPathBundle, result: LearningPathBundle, scope: RegenerationScope
) -> List[str]:
    """
    Comprueba que el resultado solo difiere de la versión anterior dentro del ámbito declarado.
    Devuelve la lista de violaciones (vacía si el empalme es correcto).
    """
    if scope.mode == ReviewScopeMode.FULL_PATH:
        return []

    target_nodes, scoped_artifacts = resolve_scope(previous, scope)
    violations: List[str] = []

    previous_nodes, result_nodes = _nodes_by_id(previous), _nodes_by_id(result)
    if set(previous_nodes) != set(result_nodes):
        violations.append(
            f"cambió el conjunto de nodos: {sorted(set(result_nodes) - set(previous_nodes))} añadidos, "
            f"{sorted(set(previous_nodes) - set(result_nodes))} eliminados"
        )
        return violations

    for node_id, before in previous_nodes.items():
        after = result_nodes[node_id]
        if node_id not in target_nodes:
            if after != before:
                violations.append(f"nodo fuera del ámbito modificado: '{node_id}'")
            continue
        if scope.block_ids:
            violations.extend(_block_scope_violations(before, after, scope.block_ids))
            continue
        if not scoped_artifacts:
            continue
        previous_artifacts = {a.artifact_id: a for a in before.artifacts}
        result_artifacts = {a.artifact_id: a for a in after.artifacts}
        for artifact_id, artifact in previous_artifacts.items():
            if artifact_id in scoped_artifacts:
                continue
            if result_artifacts.get(artifact_id) != artifact:
                violations.append(
                    f"artefacto fuera del ámbito modificado: '{artifact_id}' en el nodo '{node_id}'"
                )

    # Las aristas que cruzan el límite del ámbito deben conservarse intactas.
    previous_edges, result_edges = _edge_keys(previous), _edge_keys(result)
    edge_scope = set() if scope.block_ids else target_nodes
    for key in previous_edges:
        if key[0] in edge_scope and key[1] in edge_scope:
            continue
        if key not in result_edges:
            violations.append(f"se perdió una arista fuera del ámbito: {key[0]} -> {key[1]}")

    return violations


def _block_scope_violations(before: Any, after: Any, block_ids: List[str]) -> List[str]:
    """Con bloques en el ámbito, el nodo solo puede diferir en esos bloques y en los campos que derivan."""
    if after.model_copy(update={"artifacts": []}) != before.model_copy(update={"artifacts": []}):
        return [f"campos del nodo '{before.node_id}' modificados en una regeneración por bloques"]
    derived = {"blocks", "text_content", "assessment_rubric"}
    violations: List[str] = []
    result_artifacts = {a.artifact_id: a for a in after.artifacts}
    for artifact in before.artifacts:
        current = result_artifacts.get(artifact.artifact_id)
        if current is None:
            violations.append(f"se perdió el artefacto '{artifact.artifact_id}'")
            continue
        blocks_before = artifact.content_payload.blocks or []
        if not any(block.block_id in block_ids for block in blocks_before):
            if current != artifact:
                violations.append(f"artefacto fuera del ámbito modificado: '{artifact.artifact_id}'")
            continue
        fields_before = artifact.content_payload.model_dump(exclude=derived)
        if current.content_payload.model_dump(exclude=derived) != fields_before or current.model_dump(
            exclude={"content_payload"}
        ) != artifact.model_dump(exclude={"content_payload"}):
            violations.append(f"campos del artefacto '{artifact.artifact_id}' modificados fuera de los bloques")
        blocks_after = current.content_payload.blocks or []
        if [b.block_id for b in blocks_after] != [b.block_id for b in blocks_before]:
            violations.append(f"cambió la lista de bloques de '{artifact.artifact_id}'")
            continue
        for old, new in zip(blocks_before, blocks_after):
            if old.block_id not in block_ids and new != old:
                violations.append(f"bloque fuera del ámbito modificado: '{old.block_id}'")
    return violations


def assert_locality(
    previous: LearningPathBundle, result: LearningPathBundle, scope: RegenerationScope
) -> None:
    """Falla en voz alta si el empalme dejó cambios fuera del ámbito (defensa en profundidad)."""
    violations = verify_locality(previous, result, scope)
    if violations:
        raise ScopeViolationError(
            "El empalme habría cambiado partes fuera del ámbito solicitado: " + "; ".join(violations) + "."
        )


__all__ = ["audit_candidate", "assert_locality", "diff_bundles", "verify_locality"]

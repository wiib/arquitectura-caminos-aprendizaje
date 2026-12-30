"""
Ítems de juicio: un ítem por nodo (dimensiones 1, 3, 4, 5 y 7) y uno por camino (2 y 6).

Cada ítem lleva los mensajes renderizados (lo único que ve el juez) y, aparte, los metadatos ocultos al juez:
modelo, brazo, objetivo y repetición, el resultado determinista de corrección y el número de palabras del
camino. La selección de caminos sigue §6.1: una repetición por objetivo y modelo, elegida con semilla fija.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

from . import render
from .deterministic import check_node
from .prompts import (
    PROMPT_ID_JUDGE_NODE,
    PROMPT_ID_JUDGE_PATH,
    PROMPT_VERSION_JUDGE_NODE,
    PROMPT_VERSION_JUDGE_PATH,
    build_node_messages,
    build_path_messages,
)

ARM_FILES = {"skeleton_first": "bundle_skeleton_first.json", "one_shot": "bundle_one_shot.json"}


def items_for_path(bundle: Dict[str, Any], rag_context: Dict[str, Any], *, path_key: str, meta: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Ítems de un camino: uno por nodo y uno por el camino completo."""
    reference = render.render_reference(rag_context)
    outline = render.render_header(bundle) + "\n" + render.render_outline(bundle)
    words = render.word_count(bundle)
    labels_by_node = render.node_labels(bundle)
    items: List[Dict[str, Any]] = []
    for node in bundle.get("nodes") or []:
        pairs = render.artifact_labels(bundle, node)
        labels = [label for label, _ in pairs]
        has_assessment = any((artifact.get("content_payload") or {}).get("assessment_rubric") for _, artifact in pairs)
        items.append(
            {
                "item_id": f"{path_key}::{labels_by_node[node['node_id']]}",
                "kind": "node",
                "path_key": path_key,
                "node_label": labels_by_node[node["node_id"]],
                "artifact_labels": labels,
                "has_assessment": bool(has_assessment),
                "deterministic": check_node(node, labels),
                "word_count": words,
                "prompt_id": PROMPT_ID_JUDGE_NODE,
                "prompt_version": PROMPT_VERSION_JUDGE_NODE,
                "messages": build_node_messages(
                    reference=reference,
                    outline=outline,
                    node_text=render.render_node(bundle, node),
                    artifact_labels=labels,
                    has_assessment=bool(has_assessment),
                ),
                **meta,
            }
        )
    items.append(
        {
            "item_id": f"{path_key}::camino",
            "kind": "path",
            "path_key": path_key,
            "word_count": words,
            "prompt_id": PROMPT_ID_JUDGE_PATH,
            "prompt_version": PROMPT_VERSION_JUDGE_PATH,
            "messages": build_path_messages(reference=reference, path_text=render.render_path(bundle)),
            **meta,
        }
    )
    return items


def discover_paths(run_dir: Path, arms: Sequence[str] = ("skeleton_first",)) -> List[Dict[str, Any]]:
    """Caminos con contenido persistido bajo ``run_dir`` (``**/results.json`` junto a sus bundles)."""
    found = []
    for results_path in sorted(run_dir.glob("**/results.json")):
        results = json.loads(results_path.read_text(encoding="utf-8"))
        config = results.get("config") or {}
        rag_path = results_path.parent / "rag_context.json"
        for arm in arms:
            bundle_path = results_path.parent / ARM_FILES[arm]
            if not bundle_path.exists() or not rag_path.exists():
                continue
            found.append(
                {
                    "dir": results_path.parent,
                    "arm": arm,
                    "model": config.get("model"),
                    "objective_id": config.get("objective_id"),
                    "run_index": config.get("run_index"),
                    "bundle_path": bundle_path,
                    "rag_path": rag_path,
                }
            )
    return found


def select_one_repetition(paths: Sequence[Dict[str, Any]], *, seed: int) -> List[Dict[str, Any]]:
    """Una repetición por objetivo, modelo y brazo, elegida al azar con semilla fija (§6.1)."""
    groups: Dict[tuple, List[Dict[str, Any]]] = {}
    for path in paths:
        groups.setdefault((path["objective_id"], path["model"], path["arm"]), []).append(path)
    rng = random.Random(seed)
    chosen = []
    for key in sorted(groups, key=lambda item: tuple(str(part) for part in item)):
        candidates = sorted(groups[key], key=lambda path: path["run_index"] or 0)
        chosen.append(rng.choice(candidates))
    return chosen


def build_items(paths: Iterable[Dict[str, Any]], *, root: Path) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for path in paths:
        bundle = json.loads(path["bundle_path"].read_text(encoding="utf-8"))
        rag = json.loads(path["rag_path"].read_text(encoding="utf-8"))
        path_key = f"{path['dir'].relative_to(root).as_posix()}::{path['arm']}"
        meta = {
            "model": path["model"],
            "arm": path["arm"],
            "objective_id": path["objective_id"],
            "run_index": path["run_index"],
            "seeded_error": None,
        }
        items.extend(items_for_path(bundle, rag, path_key=path_key, meta=meta))
    return items


def write_items(items: Sequence[Dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for item in items:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def read_items(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def visible_text(item: Dict[str, Any]) -> str:
    """Lo que el juez ve de un ítem (para comprobar que no se filtran metadatos)."""
    return item["messages"]["system"] + "\n" + item["messages"]["user"]


def leaked_metadata(item: Dict[str, Any], forbidden: Optional[Iterable[str]] = None) -> List[str]:
    """Cadenas prohibidas que aparecen en el texto visible: modelo, proveedor o brazo."""
    text = visible_text(item).lower()
    candidates = list(forbidden or [])
    for key in ("model", "arm"):
        value = item.get(key)
        if value:
            candidates.append(str(value))
            candidates.extend(part for part in str(value).replace(":", " ").split() if len(part) > 3)
    return sorted({value for value in candidates if value and value.lower() in text})

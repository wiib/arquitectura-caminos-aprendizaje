"""
Conjunto de calibración del juez con errores sembrados (MODEL_SELECTION_PROTOCOL.md §6.4; R4).

Diseño en PLAN-model-selection-judge.md (J-D7–J-D10):

- 6 ítems de camino: un objetivo de Matemática y uno de Ciencias Naturales por grado, con brazos alternados.
- 24 ítems de nodo tomados de los otros caminos. Un camino que aloja una semilla aporta solo ese nodo, para que
  nadie vea el original junto a su copia sembrada.
- 7 semillas aplicadas por el script, nunca por una persona, porque los evaluadores son los autores:
  2 resultados finales alterados en ejemplos resueltos de Matemática, 2 claves movidas a una opción incorrecta,
  2 distractores reemplazados por la respuesta correcta y 1 nivel de Bloom declarado desplazado.

Las semillas se aplican sobre copias de los bundles; la evidencia original no se modifica. El módulo no imprime
qué ítems llevan semilla: esa información solo va a la clave privada.
"""

from __future__ import annotations

import copy
import json
import random
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import render
from .items import items_for_path, leaked_metadata
from .prompts import DIMENSIONS, NODE_DIMENSIONS, PATH_DIMENSIONS

GRADES = ("EGB_SUPERIOR_8VO", "EGB_SUPERIOR_9NO", "EGB_SUPERIOR_10MO")
SUBJECTS = ("MATHEMATICS", "NATURAL_SCIENCES")
ARMS = ("skeleton_first", "one_shot")
BLOOM_ORDER = ("REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE", "EVALUATE", "CREATE")
NODE_ITEMS = 24
PATH_ITEMS = 6
MAX_NODES_PER_PATH = 2
RATERS = ("evaluador_1", "evaluador_2")

# (tipo para el análisis, variante, asignatura exigida o None). Las más restrictivas van primero.
SEED_PLAN: Tuple[Tuple[str, str, Optional[str]], ...] = (
    ("calculation", "worked_result", "MATHEMATICS"),
    ("calculation", "worked_result", "MATHEMATICS"),
    ("calculation", "answer_key", "NATURAL_SCIENCES"),
    ("calculation", "answer_key", "MATHEMATICS"),
    ("distractor", "duplicate_correct", "NATURAL_SCIENCES"),
    ("distractor", "duplicate_correct", "MATHEMATICS"),
    ("bloom", "declared_level", None),
)

_RESULT = re.compile(r"(=\s*)(-?\d+(?:[.,]\d+)?)")


class CalibrationError(ValueError):
    """La muestra no permite construir el conjunto con el diseño fijado."""


def _subject(bundle: Dict[str, Any]) -> str:
    return (bundle.get("curriculum_metadata") or {}).get("subject", "")


def _grade(bundle: Dict[str, Any]) -> str:
    return (bundle.get("curriculum_metadata") or {}).get("target_level", "")


def _valid_assessments(node: Dict[str, Any]) -> List[int]:
    """Índices de artefactos con evaluación de al menos 3 opciones y una sola correcta."""
    found = []
    for index, artifact in enumerate(node.get("artifacts") or []):
        rubric = (artifact.get("content_payload") or {}).get("assessment_rubric") or {}
        options = rubric.get("options") or []
        if len(options) >= 3 and sum(bool(option.get("is_correct")) for option in options) == 1:
            found.append(index)
    return found


def _worked_results(node: Dict[str, Any]) -> List[int]:
    """Índices de ejemplos resueltos cuyo texto contiene un resultado numérico «= n»."""
    return [
        index
        for index, artifact in enumerate(node.get("artifacts") or [])
        if artifact.get("artifact_type") == "WORKED_EXAMPLE"
        and _RESULT.search((artifact.get("content_payload") or {}).get("text_content") or "")
    ]


def _shift_number(text: str, rng: random.Random) -> Tuple[str, str]:
    """Altera el último número precedido por «=». Devuelve (valor original, valor nuevo)."""
    match = list(_RESULT.finditer(text))[-1]
    original = match.group(2)
    separator = "," if "," in original else "."
    decimals = len(original.split(separator)[1]) if separator in original else 0
    value = float(original.replace(",", "."))
    delta = rng.choice((1, 2, 3)) * rng.choice((1, -1))
    shifted = f"{value + delta:.{decimals}f}".replace(".", separator)
    return original, shifted


def seed_worked_result(node: Dict[str, Any], rng: random.Random) -> Optional[Dict[str, Any]]:
    candidates = _worked_results(node)
    if not candidates:
        return None
    index = rng.choice(candidates)
    payload = node["artifacts"][index]["content_payload"]
    text = payload["text_content"]
    original, shifted = _shift_number(text, rng)
    match = list(_RESULT.finditer(text))[-1]
    payload["text_content"] = text[: match.start(2)] + shifted + text[match.end(2) :]
    return {"artifact_index": index, "detail": {"before": original, "after": shifted}}


def seed_answer_key(node: Dict[str, Any], rng: random.Random) -> Optional[Dict[str, Any]]:
    candidates = _valid_assessments(node)
    if not candidates:
        return None
    index = rng.choice(candidates)
    options = node["artifacts"][index]["content_payload"]["assessment_rubric"]["options"]
    right = next(position for position, option in enumerate(options) if option.get("is_correct"))
    wrong = rng.choice([position for position in range(len(options)) if position != right])
    options[right]["is_correct"], options[wrong]["is_correct"] = False, True
    options[right]["misconception_type"], options[wrong]["misconception_type"] = (
        options[wrong].get("misconception_type"),
        options[right].get("misconception_type"),
    )
    return {"artifact_index": index, "detail": {"correct_option": right, "marked_option": wrong}}


def seed_duplicate_correct(node: Dict[str, Any], rng: random.Random) -> Optional[Dict[str, Any]]:
    candidates = _valid_assessments(node)
    if not candidates:
        return None
    index = rng.choice(candidates)
    options = node["artifacts"][index]["content_payload"]["assessment_rubric"]["options"]
    right = next(position for position, option in enumerate(options) if option.get("is_correct"))
    wrong = rng.choice([position for position in range(len(options)) if position != right])
    options[wrong]["text"] = options[right]["text"]
    return {"artifact_index": index, "detail": {"correct_option": right, "duplicated_into": wrong}}


def seed_declared_level(node: Dict[str, Any], rng: random.Random) -> Optional[Dict[str, Any]]:
    level = node.get("bloom_level")
    if level not in BLOOM_ORDER:
        return None
    position = BLOOM_ORDER.index(level)
    shifted = BLOOM_ORDER[position + 3] if position <= 2 else BLOOM_ORDER[position - 3]
    node["bloom_level"] = shifted
    return {"artifact_index": None, "detail": {"before": level, "after": shifted}}


SEEDERS: Dict[str, Callable[[Dict[str, Any], random.Random], Optional[Dict[str, Any]]]] = {
    "worked_result": seed_worked_result,
    "answer_key": seed_answer_key,
    "duplicate_correct": seed_duplicate_correct,
    "declared_level": seed_declared_level,
}


def load_paths(discovered: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Agrega el bundle y el contexto RAG a cada camino descubierto por ``items.discover_paths``."""
    loaded = []
    for path in discovered:
        loaded.append(
            {
                **path,
                "bundle": json.loads(path["bundle_path"].read_text(encoding="utf-8")),
                "rag": json.loads(path["rag_path"].read_text(encoding="utf-8")),
            }
        )
    return loaded


def choose_path_items(paths: Sequence[Dict[str, Any]], rng: random.Random) -> List[Dict[str, Any]]:
    """J-D7: por grado, un camino de cada asignatura, con brazos alternados entre grados."""
    chosen = []
    first_arm = rng.choice(ARMS)
    for grade_index, grade in enumerate(GRADES):
        math_arm = first_arm if grade_index % 2 == 0 else ARMS[1 - ARMS.index(first_arm)]
        for subject in SUBJECTS:
            arm = math_arm if subject == "MATHEMATICS" else ARMS[1 - ARMS.index(math_arm)]
            candidates = [
                path
                for path in paths
                if path["arm"] == arm and _subject(path["bundle"]) == subject and _grade(path["bundle"]) == grade
            ]
            if not candidates:
                raise CalibrationError(f"No hay camino {arm} de {subject} en {grade}.")
            chosen.append(rng.choice(sorted(candidates, key=lambda path: path["objective_id"])))
    return chosen


def choose_nodes(
    paths: Sequence[Dict[str, Any]], rng: random.Random
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    J-D8 y J-D9: siembra 7 nodos en caminos distintos y completa 24 nodos con originales.

    Devuelve (semillas, originales). Cada semilla lleva el bundle copiado con el nodo alterado.
    """
    pool = sorted(paths, key=lambda path: (path["objective_id"], path["arm"]))
    rng.shuffle(pool)
    used: set = set()
    seeds = []
    for kind, variant, subject in SEED_PLAN:
        placed = None
        for path in pool:
            key = (path["objective_id"], path["arm"])
            if key in used or (subject and _subject(path["bundle"]) != subject):
                continue
            node_order = list(range(len(path["bundle"].get("nodes") or [])))
            rng.shuffle(node_order)
            for node_index in node_order:
                bundle = copy.deepcopy(path["bundle"])
                applied = SEEDERS[variant](bundle["nodes"][node_index], rng)
                if applied is not None:
                    placed = (path, bundle, node_index, applied)
                    break
            if placed:
                break
        if placed is None:
            raise CalibrationError(f"No hay candidato para la semilla {variant} ({subject or 'cualquier asignatura'}).")
        path, bundle, node_index, applied = placed
        used.add((path["objective_id"], path["arm"]))
        node = bundle["nodes"][node_index]
        artifact_index = applied["artifact_index"]
        seeds.append(
            {
                "path": path,
                "bundle": bundle,
                "node_index": node_index,
                "seeded_error": {
                    "kind": kind,
                    "variant": variant,
                    "artefacto": None if artifact_index is None else render.artifact_labels(bundle, node)[artifact_index][0],
                    **applied["detail"],
                },
            }
        )

    remaining = [path for path in pool if (path["objective_id"], path["arm"]) not in used]
    needed = NODE_ITEMS - len(seeds)
    if needed > len(remaining) * MAX_NODES_PER_PATH:
        raise CalibrationError(f"Faltan caminos: se necesitan {needed} nodos originales de {len(remaining)} caminos.")
    originals = []
    orders = {}
    for path in remaining:
        order = list(range(len(path["bundle"].get("nodes") or [])))
        rng.shuffle(order)
        orders[(path["objective_id"], path["arm"])] = order
    for round_index in range(MAX_NODES_PER_PATH):
        for path in remaining:
            order = orders[(path["objective_id"], path["arm"])]
            if len(originals) < needed and round_index < len(order):
                originals.append({"path": path, "bundle": path["bundle"], "node_index": order[round_index], "seeded_error": None})
    if len(originals) < needed:
        raise CalibrationError(f"Solo hay {len(originals)} nodos originales disponibles; se necesitan {needed}.")
    return seeds, originals


def _meta(path: Dict[str, Any], seeded_error: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "model": path["model"],
        "arm": path["arm"],
        "objective_id": path["objective_id"],
        "run_index": path["run_index"],
        "seeded_error": seeded_error,
    }


def _source_key(path: Dict[str, Any], root: Path) -> str:
    return f"{path['dir'].relative_to(root).as_posix()}::{path['arm']}"


def build_calibration(paths: Sequence[Dict[str, Any]], *, root: Path, seed: int) -> Dict[str, Any]:
    """
    Construye los ítems del juez (con códigos neutros) y la clave privada.

    Devuelve ``items`` (para ``run_judge.py`` y ``analyze_judgments.py``), ``key`` (fuente y semilla de cada
    código), ``seeded_bundles`` (copias alteradas, por código) y ``originals`` (el ítem sin semilla de cada nodo
    sembrado, por ``source_item_id``, para la autocomprobación).
    """
    rng = random.Random(seed)
    path_choices = choose_path_items(paths, rng)
    chosen_keys = {(path["objective_id"], path["arm"]) for path in path_choices}
    seeds, originals = choose_nodes([path for path in paths if (path["objective_id"], path["arm"]) not in chosen_keys], rng)

    drafts, unseeded = [], {}
    for path in path_choices:
        path_item = [item for item in items_for_path(path["bundle"], path["rag"], path_key=_source_key(path, root), meta=_meta(path, None)) if item["kind"] == "path"]
        drafts.append((path_item[0], path, None))
    for entry in seeds + originals:
        node = entry["bundle"]["nodes"][entry["node_index"]]
        label = render.node_labels(entry["bundle"])[node["node_id"]]
        node_items = items_for_path(entry["bundle"], entry["path"]["rag"], path_key=_source_key(entry["path"], root), meta=_meta(entry["path"], entry["seeded_error"]))
        item = next(candidate for candidate in node_items if candidate["kind"] == "node" and candidate["node_label"] == label)
        drafts.append((item, entry["path"], entry if entry["seeded_error"] else None))
        if entry["seeded_error"]:
            plain = items_for_path(entry["path"]["bundle"], entry["path"]["rag"], path_key=item["path_key"], meta=_meta(entry["path"], None))
            unseeded[item["item_id"]] = next(candidate for candidate in plain if candidate["item_id"] == item["item_id"])

    rng.shuffle(drafts)
    items, key, seeded_bundles = [], [], {}
    for position, (item, path, seeded) in enumerate(drafts, start=1):
        code = f"CAL-{position:02d}"
        source_item_id = item["item_id"]
        item = {**item, "item_id": code}
        items.append(item)
        key.append(
            {
                "item_id": code,
                "kind": item["kind"],
                "source_item_id": source_item_id,
                "source_dir": path["dir"].relative_to(root).as_posix(),
                "arm": path["arm"],
                "objective_id": path["objective_id"],
                "seeded_error": item.get("seeded_error"),
            }
        )
        if seeded:
            seeded_bundles[code] = seeded["bundle"]
    return {"items": items, "key": key, "seeded_bundles": seeded_bundles, "originals": unseeded}


def verify_calibration(result: Dict[str, Any]) -> List[str]:
    """Autocomprobación sin mostrar contenido: tamaños, fugas y que cada semilla cambie el texto visible."""
    problems = []
    originals = result["originals"]
    items = result["items"]
    kinds = [item["kind"] for item in items]
    if kinds.count("node") != NODE_ITEMS or kinds.count("path") != PATH_ITEMS:
        problems.append(f"Se esperaban {NODE_ITEMS} nodos y {PATH_ITEMS} caminos; hay {kinds.count('node')} y {kinds.count('path')}.")
    seeded = [item for item in items if item.get("seeded_error")]
    if len(seeded) != len(SEED_PLAN):
        problems.append(f"Se esperaban {len(SEED_PLAN)} semillas; hay {len(seeded)}.")
    for item in items:
        if leaked_metadata(item):
            problems.append(f"{item['item_id']}: el texto visible filtra metadatos.")
    by_code = {entry["item_id"]: entry for entry in result["key"]}
    for item in seeded:
        original = originals.get(by_code[item["item_id"]]["source_item_id"])
        if original is None or original["messages"]["user"] == item["messages"]["user"]:
            problems.append(f"{item['item_id']}: la semilla no cambia el texto visible.")
    sources = [entry["source_dir"] + entry["arm"] for entry in result["key"] if entry["seeded_error"]]
    if len(set(sources)) != len(sources):
        problems.append("Dos semillas comparten camino.")
    return problems


def _rubric_text(dimensions: Sequence[int]) -> str:
    lines = []
    for number in dimensions:
        item = DIMENSIONS[number]
        lines += [f"- **Dimensión {number}. {item['nombre']}**", f"  - 1: {item['1']}", f"  - 3: {item['3']}", f"  - 5: {item['5']}"]
    return "\n".join(lines)


def rating_booklet(items: Sequence[Dict[str, Any]], *, rater: str, seed: int) -> Tuple[str, List[Dict[str, str]]]:
    """
    Cuadernillo en Markdown y filas del CSV de un evaluador, con un orden propio de ítems.

    El texto de cada ítem es el mismo que recibe el juez (``messages.user``) sin las instrucciones del JSON.
    """
    order = list(items)
    random.Random(f"{seed}:{rater}").shuffle(order)
    lines = [
        f"# Cuadernillo de calibración — {rater}",
        "",
        "Puntúe cada ítem de 1 a 5 en las dimensiones indicadas, sin consultar al otro evaluador ni la carpeta",
        "`privado/`. Los descriptores de 1, 3 y 5 son anclas; 2 y 4 son intermedios. La extensión no es un mérito.",
        "Anote las puntuaciones en el CSV con su nombre de evaluador. En la dimensión 4, deje `NA` si el nodo no",
        "tiene evaluación formativa.",
        "",
        "## Rúbrica de nodos",
        "",
        _rubric_text(NODE_DIMENSIONS),
        "",
        "## Rúbrica de caminos",
        "",
        _rubric_text(PATH_DIMENSIONS),
    ]
    rows: List[Dict[str, str]] = []
    for item in order:
        content = item["messages"]["user"].split("<rubrica>")[0].strip()
        kind = "nodo" if item["kind"] == "node" else "camino completo"
        dimensions = NODE_DIMENSIONS if item["kind"] == "node" else PATH_DIMENSIONS
        lines += ["", "---", "", f"## {item['item_id']} ({kind})", "", "```text", content, "```"]
        for dimension in dimensions:
            no_assessment = item["kind"] == "node" and dimension == 4 and not item.get("has_assessment")
            rows.append(
                {
                    "item_id": item["item_id"],
                    "rater": rater,
                    "dimension": str(dimension),
                    "score": "NA" if no_assessment else "",
                    "comentario": "",
                }
            )
    return "\n".join(lines) + "\n", rows

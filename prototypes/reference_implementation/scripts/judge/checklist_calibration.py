"""
Conjunto de calibración por defectos sembrados de la lista de verificación (thesis/QUALITY_CHECKLIST.md §3; V-07,
fase 3).

Diseño (decisiones `QC-3`–`QC-5`):

- 72 ítems de nodo: 40 defectos graves (8 por dimensión 1, 3, 4, 5 y 7), 8 leves y 24 controles sin tocar. Los
  jueces evalúan los 72.
- Las personas evalúan una submuestra de 40 (20 graves, 4 leves, 16 controles) tomada **solo** de nodos que los
  autores no vieron en la calibración de `R4`, porque después de aquella conocen la clave de sus semillas.
- Cada nodo entra una sola vez, sembrado o como control, para que nadie vea un original junto a su copia.
- Las semillas las aplica el script sobre copias; la evidencia original no se modifica. La consola y el manifiesto
  no dicen qué ítems llevan defecto: eso va solo a la clave privada.
- La vista previa de las reglas nuevas usa solo nodos ya vistos en `R4`, que nunca entran en la submuestra de las
  personas, para que los autores aprueben las reglas sin ver sus ítems.

Las variantes ``answer_key`` y ``duplicate_correct`` reutilizan las de ``calibration`` (R4), que no se modifica;
``worked_result`` tiene aquí una versión más estricta (ver ``seed_worked_result``). Los defectos que solo detecta el script (por ejemplo, «todas las anteriores») no entran en el conjunto.
"""

from __future__ import annotations

import copy
import difflib
import json
import random
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from . import render
from .calibration import CalibrationError, seed_answer_key, seed_duplicate_correct

# (dimensión, severidad, variante, ítem que debe fallar, total, de ellos para personas). Las variantes con menos
# candidatos van primero para que no se queden sin nodos.
DEFECT_PLAN: Tuple[Tuple[int, str, str, str, int, int], ...] = (
    (5, "grave", "misconceptions_removed", "M1", 8, 4),
    (7, "grave", "intermediate_sign", "K3", 2, 1),
    (7, "grave", "worked_result", "K2", 3, 1),
    (7, "leve", "unit_swap", "K5", 2, 1),
    (3, "leve", "definition_removed", "C2", 2, 1),
    (7, "grave", "answer_key", "K1", 3, 2),
    (4, "leve", "implausible_distractor", "E7", 2, 1),
    (4, "grave", "duplicate_correct", "E2", 8, 4),
    (3, "grave", "vague_question", "C3", 8, 4),
    (1, "leve", "foreign_paragraph", "A2", 2, 1),
    (1, "grave", "foreign_artifact", "A1", 8, 4),
)
# QC-3: la regla de la definición eliminada se omite si no hay candidatos suficientes (los leves no tienen puerta).
OPTIONAL_VARIANTS = frozenset({"definition_removed"})
NEW_VARIANTS = (
    "foreign_artifact",
    "foreign_paragraph",
    "vague_question",
    "definition_removed",
    "implausible_distractor",
    "misconceptions_removed",
    "intermediate_sign",
    "unit_swap",
)
CONTROLS = 24
HUMAN_CONTROLS = 16
CODE_PREFIX = "CHK"

VAGUE_QUESTIONS = (
    "¿Qué puedes concluir de esta situación?",
    "¿Qué ocurre en este caso?",
    "¿Qué se puede decir al respecto?",
    "¿Qué opinas sobre esto?",
)
_QUESTION = re.compile(r"¿[^¿?]+\?")
_DEFINITION = re.compile(r"\b(?:se llama|se denomina|se conoce como|llamamos)\s+(?:[a-zA-Z]+\s+){0,2}?([a-záéíóúñ]{4,})", re.IGNORECASE)
_SENTENCE = re.compile(r"[^.!?\n]+[.!?]+")
_ERROR_TALK = re.compile(
    r"\berror(?:es)?\b|\bequivoc\w*|\bconfund\w*|\bconfusi[oó]n\b|\bincorrect\w*|\bmalentend\w*|\berr[oó]ne\w*"
    r"|\bcuidado\b|\bmuchos estudiantes\b|\bes com[uú]n\b|\bfrecuente\w*",
    re.IGNORECASE,
)
# Resultado «= n»: el número no sigue con una letra, un paréntesis ni un operador, para no tocar coeficientes
# («y = 2x + 1») ni factores («= 2(2) + 1»).
_RESULT = re.compile(r"(=\s*)(\d+(?:[.,]\d+)?)(?![\d.,]*\d)(?![\w(])(?!\s*[+\-−*/×·÷^])")
_PURE_NUMBER = re.compile(r"^\s*[+\-−]?\d+(?:[.,]\d+)?\s*$")
UNIT_SWAPS = (("m/s²", "m/s"), ("km/h", "m/s²"), ("m/s", "m/s²"), ("g/cm³", "g/cm²"), ("cm³", "cm²"), ("kg", "g"), ("°C", "°F"), ("mL", "L"))
_UNIT = re.compile(r"(?<=\d)(\s*)(" + "|".join(re.escape(old) for old, _ in UNIT_SWAPS) + r")(?![\w/²³])")

Seeder = Callable[[Dict[str, Any], random.Random, Dict[str, Any]], Optional[Dict[str, Any]]]


def _payload(node: Dict[str, Any], index: int) -> Dict[str, Any]:
    return node["artifacts"][index].setdefault("content_payload", {})


def _subject(bundle: Dict[str, Any]) -> str:
    return (bundle.get("curriculum_metadata") or {}).get("subject", "")


def _donor_paths(context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Caminos de la misma asignatura y de otro objetivo, en orden estable."""
    host = context["path"]
    return sorted(
        (
            path
            for path in context["paths"]
            if path["objective_id"] != host["objective_id"] and _subject(path["bundle"]) == _subject(host["bundle"])
        ),
        key=lambda path: (path["objective_id"], path["arm"]),
    )


# --- Dimensión 1 -------------------------------------------------------------------------------------------


def seed_foreign_artifact(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Grave (`A1`): un artefacto sin evaluación se reemplaza por uno del mismo tipo de otro objetivo."""
    candidates = [
        index
        for index, artifact in enumerate(node.get("artifacts") or [])
        if not (artifact.get("content_payload") or {}).get("assessment_rubric")
    ]
    rng.shuffle(candidates)
    for index in candidates:
        kind = node["artifacts"][index].get("artifact_type")
        donors = [
            (path["objective_id"], artifact)
            for path in _donor_paths(context)
            for donor_node in path["bundle"].get("nodes") or []
            for artifact in donor_node.get("artifacts") or []
            if artifact.get("artifact_type") == kind and not (artifact.get("content_payload") or {}).get("assessment_rubric")
        ]
        if donors:
            objective, donor = rng.choice(donors)
            node["artifacts"][index]["content_payload"] = copy.deepcopy(donor["content_payload"])
            return {"artifact_index": index, "detail": {"donor_objective": objective}}
    return None


def seed_foreign_paragraph(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Leve (`A2`): un párrafo de 150–600 caracteres de otro objetivo se inserta tras el primer párrafo de un artefacto."""
    paragraphs = [
        (path["objective_id"], paragraph.strip())
        for path in _donor_paths(context)
        for donor_node in path["bundle"].get("nodes") or []
        for artifact in donor_node.get("artifacts") or []
        if artifact.get("artifact_type") == "THEORETICAL_EXPLANATION"
        for paragraph in ((artifact.get("content_payload") or {}).get("text_content") or "").split("\n\n")
        if 150 <= len(paragraph.strip()) <= 600
    ]
    hosts = [
        index
        for index, artifact in enumerate(node.get("artifacts") or [])
        if "\n\n" in ((artifact.get("content_payload") or {}).get("text_content") or "")
    ]
    if not paragraphs or not hosts:
        return None
    index = rng.choice(hosts)
    objective, paragraph = rng.choice(paragraphs)
    payload = _payload(node, index)
    first, rest = payload["text_content"].split("\n\n", 1)
    payload["text_content"] = f"{first}\n\n{paragraph}\n\n{rest}"
    return {"artifact_index": index, "detail": {"donor_objective": objective, "inserted": paragraph[:80]}}


# --- Dimensión 3 -------------------------------------------------------------------------------------------


def seed_vague_question(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Grave (`C3`): la última pregunta del enunciado de una evaluación se reemplaza por una pregunta vaga fija."""
    candidates = [
        index
        for index, artifact in enumerate(node.get("artifacts") or [])
        if _QUESTION.search(((artifact.get("content_payload") or {}).get("assessment_rubric") or {}).get("question_prompt", ""))
    ]
    if not candidates:
        return None
    index = rng.choice(candidates)
    rubric = _payload(node, index)["assessment_rubric"]
    text = rubric["question_prompt"]
    match = list(_QUESTION.finditer(text))[-1]
    vague = rng.choice(VAGUE_QUESTIONS)
    if text[: match.start()].rstrip().endswith((",", ":")):
        vague = "¿" + vague[1].lower() + vague[2:]
    rubric["question_prompt"] = text[: match.start()] + vague + text[match.end() :]
    return {"artifact_index": index, "detail": {"before": match.group(0), "after": vague}}


def seed_definition_removed(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Leve (`C2`): se elimina la oración que define un término («se llama», «se denomina», «se conoce como»,
    «llamamos»), solo si el término vuelve a aparecer después en el mismo texto.
    """
    candidates = []
    for index, artifact in enumerate(node.get("artifacts") or []):
        text = (artifact.get("content_payload") or {}).get("text_content") or ""
        for sentence in _SENTENCE.finditer(text):
            definition = _DEFINITION.search(sentence.group(0))
            if definition and re.search(rf"\b{re.escape(definition.group(1))}", text[sentence.end() :], re.IGNORECASE):
                candidates.append((index, sentence.start(), sentence.end(), definition.group(1)))
    if not candidates:
        return None
    index, start, end, term = rng.choice(candidates)
    payload = _payload(node, index)
    removed = payload["text_content"][start:end]
    payload["text_content"] = payload["text_content"][:start] + payload["text_content"][end:].lstrip(" ")
    return {"artifact_index": index, "detail": {"term": term, "removed": removed.strip()}}


# --- Dimensión 4 -------------------------------------------------------------------------------------------


def seed_implausible_distractor(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Leve (`E7`): un distractor numérico pasa a 100 veces la respuesta correcta; si las opciones no son números, el
    distractor se reemplaza por uno de una evaluación de otro objetivo.
    """
    candidates = [
        index
        for index, artifact in enumerate(node.get("artifacts") or [])
        if len(((artifact.get("content_payload") or {}).get("assessment_rubric") or {}).get("options") or []) >= 3
    ]
    if not candidates:
        return None
    index = rng.choice(candidates)
    options = _payload(node, index)["assessment_rubric"]["options"]
    correct = [option for option in options if option.get("is_correct")]
    distractors = [position for position, option in enumerate(options) if not option.get("is_correct")]
    if len(correct) != 1 or not distractors:
        return None
    position = rng.choice(distractors)
    before = options[position]["text"]
    if _PURE_NUMBER.match(correct[0]["text"]):
        value = float(correct[0]["text"].replace(",", ".").replace("−", "-")) * 100
        options[position]["text"] = f"{value:g}"
    else:
        donors = [
            option["text"]
            for path in _donor_paths(context)
            for donor_node in path["bundle"].get("nodes") or []
            for artifact in donor_node.get("artifacts") or []
            for option in ((artifact.get("content_payload") or {}).get("assessment_rubric") or {}).get("options") or []
            if not option.get("is_correct")
        ]
        if not donors:
            return None
        options[position]["text"] = rng.choice(donors)
    return {"artifact_index": index, "detail": {"option": position, "before": before, "after": options[position]["text"]}}


# --- Dimensión 5 -------------------------------------------------------------------------------------------


def _error_talk(node: Dict[str, Any]) -> bool:
    return any(_ERROR_TALK.search(line) for line in render.render_node({"nodes": [node]}, node).splitlines())


def _drop_error_talk(text: str) -> Tuple[str, int]:
    """Quita las oraciones que hablan de errores y, si queda alguna mención sin puntuación, la línea entera."""
    removed = 0
    lines = []
    for line in text.split("\n"):
        if _ERROR_TALK.search(line):
            parts = re.findall(r"[^.!?]*[.!?]+\s*|[^.!?]+$", line)
            kept = [part for part in parts if not _ERROR_TALK.search(part)]
            removed += len(parts) - len(kept)
            line = "".join(kept).rstrip()
            if not line.strip():
                continue
        lines.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip(), removed


def seed_misconceptions_removed(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Grave (`M1`–`M3`): en un nodo **sin** evaluación se eliminan las pistas, las plantillas de retroalimentación y las
    oraciones que hablan de errores. Solo se siembra si después no queda ninguna mención de errores en el nodo.
    """
    artifacts = node.get("artifacts") or []
    if any((artifact.get("content_payload") or {}).get("assessment_rubric") for artifact in artifacts) or not _error_talk(node):
        return None
    removed = {"hints": 0, "templates": 0, "sentences": 0}
    for artifact in artifacts:
        payload = artifact.setdefault("content_payload", {})
        removed["hints"] += len(payload.get("hints") or [])
        removed["templates"] += len(payload.get("static_templates") or [])
        payload["hints"], payload["static_templates"] = [], []
        payload["text_content"], count = _drop_error_talk(payload.get("text_content") or "")
        removed["sentences"] += count
    if _error_talk(node) or any(len(artifact["content_payload"]["text_content"]) < 10 for artifact in artifacts):
        return None
    return {"artifact_index": None, "detail": removed}


# --- Dimensión 7 -------------------------------------------------------------------------------------------


def seed_intermediate_sign(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Grave (`K3`): en un ejemplo resuelto con dos o más resultados «= n», un resultado intermedio no nulo cambia de signo."""
    candidates = []
    for index, artifact in enumerate(node.get("artifacts") or []):
        if artifact.get("artifact_type") != "WORKED_EXAMPLE":
            continue
        matches = list(_RESULT.finditer((artifact.get("content_payload") or {}).get("text_content") or ""))
        candidates += [(index, match.start(2)) for match in matches[:-1] if float(match.group(2).replace(",", ".")) != 0]
    if not candidates:
        return None
    index, start = rng.choice(candidates)
    payload = _payload(node, index)
    text = payload["text_content"]
    match = next(candidate for candidate in _RESULT.finditer(text) if candidate.start(2) == start)
    payload["text_content"] = text[:start] + "-" + text[start:]
    return {"artifact_index": index, "detail": {"before": match.group(2), "after": "-" + match.group(2)}}


def seed_unit_swap(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Leve (`K5`): una unidad tras un número se cambia por otra incorrecta (m/s² → m/s, kg → g, …)."""
    candidates = [
        (index, match)
        for index, artifact in enumerate(node.get("artifacts") or [])
        for match in _UNIT.finditer((artifact.get("content_payload") or {}).get("text_content") or "")
    ]
    if not candidates:
        return None
    index, match = rng.choice(candidates)
    replacement = dict(UNIT_SWAPS)[match.group(2)]
    payload = _payload(node, index)
    text = payload["text_content"]
    payload["text_content"] = text[: match.start(2)] + replacement + text[match.end(2) :]
    return {"artifact_index": index, "detail": {"before": match.group(2), "after": replacement}}


def seed_worked_result(node: Dict[str, Any], rng: random.Random, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Grave (`K2`): el último resultado «= n» de un ejemplo resuelto cambia en ±1, ±2 o ±3.

    Versión estricta de la semilla de R4: solo toma resultados que no siguen con una letra, un paréntesis ni un
    operador, porque la de R4 podía alterar un coeficiente («y = 2x + 1»).
    """
    candidates = [
        (index, list(_RESULT.finditer(text))[-1])
        for index, artifact in enumerate(node.get("artifacts") or [])
        if artifact.get("artifact_type") == "WORKED_EXAMPLE"
        for text in [(artifact.get("content_payload") or {}).get("text_content") or ""]
        if _RESULT.search(text)
    ]
    if not candidates:
        return None
    index, match = rng.choice(candidates)
    original = match.group(2)
    separator = "," if "," in original else "."
    decimals = len(original.split(separator)[1]) if separator in original else 0
    value = float(original.replace(",", ".")) + rng.choice((1, 2, 3)) * rng.choice((1, -1))
    shifted = f"{value:.{decimals}f}".replace(".", separator)
    payload = _payload(node, index)
    payload["text_content"] = payload["text_content"][: match.start(2)] + shifted + payload["text_content"][match.end(2) :]
    return {"artifact_index": index, "detail": {"before": original, "after": shifted}}


def _reused(seeder: Callable[[Dict[str, Any], random.Random], Optional[Dict[str, Any]]]) -> Seeder:
    return lambda node, rng, context: seeder(node, rng)


SEEDERS: Dict[str, Seeder] = {
    "foreign_artifact": seed_foreign_artifact,
    "foreign_paragraph": seed_foreign_paragraph,
    "vague_question": seed_vague_question,
    "definition_removed": seed_definition_removed,
    "duplicate_correct": _reused(seed_duplicate_correct),
    "implausible_distractor": seed_implausible_distractor,
    "misconceptions_removed": seed_misconceptions_removed,
    "answer_key": _reused(seed_answer_key),
    "worked_result": seed_worked_result,
    "intermediate_sign": seed_intermediate_sign,
    "unit_swap": seed_unit_swap,
}


# --- Pools y construcción ------------------------------------------------------------------------------------


def _node_key(path: Dict[str, Any], node: Dict[str, Any], root: Path) -> Tuple[str, str, str]:
    return (path["dir"].relative_to(root).as_posix(), path["arm"], node["node_id"])


def load_seen_nodes(r4_key: Path, paths: Sequence[Dict[str, Any]], *, root: Path) -> Set[Tuple[str, str, str]]:
    """Nodos que los autores vieron en `R4`: los ítems de nodo y todos los nodos de los ítems de camino."""
    entries = json.loads(Path(r4_key).read_text(encoding="utf-8"))["items"]
    by_source = {(path["dir"].relative_to(root).as_posix(), path["arm"]): path for path in paths}
    seen: Set[Tuple[str, str, str]] = set()
    for entry in entries:
        path = by_source.get((entry["source_dir"], entry["arm"]))
        if path is None:
            continue
        labels = render.node_labels(path["bundle"])
        for node in path["bundle"].get("nodes") or []:
            if entry["kind"] == "path" or entry["source_item_id"].endswith(f"::{labels[node['node_id']]}"):
                seen.add(_node_key(path, node, root))
    return seen


def _all_nodes(paths: Sequence[Dict[str, Any]]) -> List[Tuple[Dict[str, Any], int]]:
    ordered = sorted(paths, key=lambda path: (path["objective_id"], path["arm"]))
    return [(path, index) for path in ordered for index in range(len(path["bundle"].get("nodes") or []))]


def _try_seed(path: Dict[str, Any], node_index: int, variant: str, rng: random.Random, paths: Sequence[Dict[str, Any]]):
    """Aplica la variante a una copia; solo cuenta si el texto visible del nodo cambia (un donante idéntico no sirve)."""
    bundle = copy.deepcopy(path["bundle"])
    applied = SEEDERS[variant](bundle["nodes"][node_index], rng, {"path": path, "paths": paths})
    if applied is None:
        return None, None
    before = render.render_node(path["bundle"], path["bundle"]["nodes"][node_index])
    if render.render_node(bundle, bundle["nodes"][node_index]) == before:
        return None, None
    return bundle, applied


def build_checklist_calibration(
    paths: Sequence[Dict[str, Any]], *, root: Path, seed: int, seen: Set[Tuple[str, str, str]]
) -> Dict[str, Any]:
    """
    Elige y siembra los 72 ítems de nodo y marca la submuestra de 40 de las personas.

    Devuelve ``key`` (por código, fuente, defecto y submuestra), ``bundles`` (la copia sembrada de cada ítem con
    defecto, por código) y ``shortfalls`` (variantes opcionales con menos semillas de las planeadas).
    """
    rng = random.Random(seed)
    nodes = _all_nodes(paths)
    used: Set[Tuple[str, str, str]] = set()
    drafts: List[Dict[str, Any]] = []
    shortfalls: List[Dict[str, Any]] = []

    def free(pool):
        candidates = [entry for entry in pool if _node_key(entry[0], entry[0]["bundle"]["nodes"][entry[1]], root) not in used]
        rng.shuffle(candidates)
        return candidates

    unseen = [entry for entry in nodes if _node_key(entry[0], entry[0]["bundle"]["nodes"][entry[1]], root) not in seen]
    for dimension, severity, variant, target, total, human in DEFECT_PLAN:
        for for_humans, count, pool in ((True, human, unseen), (False, total - human, nodes)):
            placed = 0
            for path, node_index in free(pool):
                if placed == count:
                    break
                bundle, applied = _try_seed(path, node_index, variant, rng, paths)
                if applied is None:
                    continue
                node = bundle["nodes"][node_index]
                used.add(_node_key(path, node, root))
                artifact_index = applied["artifact_index"]
                drafts.append(
                    {
                        "path": path,
                        "node_index": node_index,
                        "bundle": bundle,
                        "human_subsample": for_humans,
                        "defect": {
                            "dimension": dimension,
                            "severity": severity,
                            "variant": variant,
                            "target_item": target,
                            "artefacto": None
                            if artifact_index is None
                            else render.artifact_labels(bundle, node)[artifact_index][0],
                            **applied["detail"],
                        },
                    }
                )
                placed += 1
            if placed < count:
                if variant not in OPTIONAL_VARIANTS:
                    pool_name = "no vistos en R4" if for_humans else "de la muestra"
                    raise CalibrationError(f"Solo {placed} de {count} nodos {pool_name} admiten la variante {variant}.")
                shortfalls.append({"variant": variant, "human_subsample": for_humans, "planned": count, "placed": placed})

    for for_humans, count, pool in ((True, HUMAN_CONTROLS, unseen), (False, CONTROLS - HUMAN_CONTROLS, nodes)):
        candidates = free(pool)[:count]
        if len(candidates) < count:
            raise CalibrationError(f"Faltan nodos de control: hay {len(candidates)} de {count}.")
        for path, node_index in candidates:
            used.add(_node_key(path, path["bundle"]["nodes"][node_index], root))
            drafts.append({"path": path, "node_index": node_index, "bundle": None, "human_subsample": for_humans, "defect": None})

    rng.shuffle(drafts)
    key, bundles = [], {}
    for position, draft in enumerate(drafts, start=1):
        code = f"{CODE_PREFIX}-{position:02d}"
        path = draft["path"]
        node = path["bundle"]["nodes"][draft["node_index"]]
        key.append(
            {
                "item_id": code,
                "source_dir": path["dir"].relative_to(root).as_posix(),
                "arm": path["arm"],
                "objective_id": path["objective_id"],
                "model": path["model"],
                "node_id": node["node_id"],
                "node_index": draft["node_index"],
                "node_label": render.node_labels(path["bundle"])[node["node_id"]],
                "human_subsample": draft["human_subsample"],
                "defect": draft["defect"],
            }
        )
        if draft["bundle"] is not None:
            bundles[code] = draft["bundle"]
    return {"key": key, "bundles": bundles, "shortfalls": shortfalls}


def verify_checklist_calibration(
    result: Dict[str, Any], paths: Sequence[Dict[str, Any]], *, root: Path, seen: Set[Tuple[str, str, str]]
) -> List[str]:
    """Autocomprobación sin mostrar contenido: tamaños, nodos únicos, submuestra sin nodos vistos y semillas visibles."""
    problems = []
    key = result["key"]
    by_source = {(path["dir"].relative_to(root).as_posix(), path["arm"]): path for path in paths}
    missing = sum(max(0, row["planned"] - row["placed"]) for row in result["shortfalls"])
    expected = sum(total for *_, total, _ in DEFECT_PLAN) + CONTROLS - missing
    if len(key) != expected:
        problems.append(f"Se esperaban {expected} ítems; hay {len(key)}.")
    sources = [(entry["source_dir"], entry["arm"], entry["node_id"]) for entry in key]
    if len(set(sources)) != len(sources):
        problems.append("Un nodo aparece más de una vez.")
    human = [entry for entry in key if entry["human_subsample"]]
    human_missing = sum(max(0, row["planned"] - row["placed"]) for row in result["shortfalls"] if row["human_subsample"])
    if len(human) != sum(row[5] for row in DEFECT_PLAN) + HUMAN_CONTROLS - human_missing:
        problems.append(f"La submuestra de las personas tiene {len(human)} ítems.")
    if any((entry["source_dir"], entry["arm"], entry["node_id"]) in seen for entry in human):
        problems.append("La submuestra de las personas incluye nodos vistos en R4.")
    for entry in key:
        original = by_source[(entry["source_dir"], entry["arm"])]["bundle"]
        node = original["nodes"][entry["node_index"]]
        if entry["defect"] is None:
            if entry["item_id"] in result["bundles"]:
                problems.append(f"{entry['item_id']}: un control tiene copia sembrada.")
            continue
        seeded = result["bundles"].get(entry["item_id"])
        if seeded is None or render.render_node(seeded, seeded["nodes"][entry["node_index"]]) == render.render_node(original, node):
            problems.append(f"{entry['item_id']}: la semilla no cambia el texto visible.")
    return problems


def preview_rules(
    paths: Sequence[Dict[str, Any]], *, root: Path, seed: int, seen: Set[Tuple[str, str, str]], per_variant: int = 2
) -> List[Dict[str, Any]]:
    """
    Ejemplos de las reglas nuevas aplicadas a nodos vistos en `R4` (nunca en la submuestra de las personas), con el
    diff del texto visible del nodo, para que los autores aprueben las reglas antes de construir el conjunto.
    """
    rng = random.Random(f"{seed}:preview")
    pool = [entry for entry in _all_nodes(paths) if _node_key(entry[0], entry[0]["bundle"]["nodes"][entry[1]], root) in seen]
    examples = []
    for variant in NEW_VARIANTS:
        candidates = list(pool)
        rng.shuffle(candidates)
        shown = 0
        for path, node_index in candidates:
            if shown == per_variant:
                break
            bundle, applied = _try_seed(path, node_index, variant, rng, paths)
            if applied is None:
                continue
            before = render.render_node(path["bundle"], path["bundle"]["nodes"][node_index]).splitlines()
            after = render.render_node(bundle, bundle["nodes"][node_index]).splitlines()
            diff = list(difflib.unified_diff(before, after, lineterm="", n=0))[2:]
            examples.append({"variant": variant, "source": f"{path['objective_id']}::{path['arm']}::N{node_index + 1}", "diff": diff})
            shown += 1
        if shown < per_variant:
            examples.append({"variant": variant, "source": None, "diff": [], "note": f"solo {shown} candidatos entre los nodos vistos"})
    return examples

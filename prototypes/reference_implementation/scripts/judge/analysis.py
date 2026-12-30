"""
Agregación de los juicios y puerta de calibración (MODEL_SELECTION_PROTOCOL.md §6.1, §6.3, §6.4).

- Por juez: mediana de las muestras de cada ítem y dimensión; las dimensiones de nodo (1, 3, 4, 5, 7) se agregan
  por camino con la mediana de sus nodos; las de camino (2, 6) se toman del ítem de camino.
- Corrección (SM-P6): un artefacto verificable tiene error si la mayoría de las muestras lo marca o si la
  verificación determinista no coincide; los desacuerdos entre ambas capas se listan para revisión humana.
- Calibración: ICC(2,1) humano–humano y juez–media humana por dimensión, tasa de detección de errores sembrados
  y veredicto de la puerta (SM-D6), contra la media humana (v0.9) o contra el consenso de la hoja de conciliación
  (v0.10). Sesgo de longitud (SM-S6): correlación de Spearman entre palabras y puntuación.
"""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Union

from .prompts import NODE_DIMENSIONS, PATH_DIMENSIONS
from .stats import calibration_gate, complete_rows, detection_rate, icc_a1

DIMENSIONS = sorted(NODE_DIMENSIONS + PATH_DIMENSIONS)
DETECTION_THRESHOLD = 0.80  # SM-D6: el juez detecta al menos el 80 % de los errores sembrados


def _median(values: Sequence[float]) -> Optional[float]:
    values = [value for value in values if value is not None]
    return float(statistics.median(values)) if values else None


def item_scores(judgments: Iterable[Dict[str, Any]]) -> Dict[str, Dict[int, Optional[float]]]:
    """``item_id`` → dimensión → mediana de las muestras del juez."""
    samples: Dict[str, Dict[int, List[float]]] = defaultdict(lambda: defaultdict(list))
    for row in judgments:
        for score in row["judgment"]["dimensiones"]:
            if score["puntuacion"] is not None:
                samples[row["item_id"]][score["dimension"]].append(score["puntuacion"])
    return {item: {dimension: _median(values) for dimension, values in dims.items()} for item, dims in samples.items()}


def path_scores(items: Sequence[Dict[str, Any]], scores: Dict[str, Dict[int, Optional[float]]]) -> Dict[str, Dict[int, Optional[float]]]:
    """``path_key`` → dimensión → puntuación del camino (mediana de nodos o ítem de camino)."""
    by_path: Dict[str, Dict[int, List[float]]] = defaultdict(lambda: defaultdict(list))
    for item in items:
        for dimension, value in (scores.get(item["item_id"]) or {}).items():
            if value is None:
                continue
            if item["kind"] == "node" and dimension in NODE_DIMENSIONS:
                by_path[item["path_key"]][dimension].append(value)
            elif item["kind"] == "path" and dimension in PATH_DIMENSIONS:
                by_path[item["path_key"]][dimension].append(value)
    return {path: {dimension: _median(values) for dimension, values in dims.items()} for path, dims in by_path.items()}


def correctness(items: Sequence[Dict[str, Any]], judgments: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """SM-P6 por camino y desacuerdos entre la verificación determinista y el juez."""
    votes: Dict[tuple, List[bool]] = defaultdict(list)
    verifiable: Dict[tuple, List[bool]] = defaultdict(list)
    for row in judgments:
        for entry in row["judgment"].get("verificacion") or []:
            key = (row["item_id"], entry["artefacto"])
            verifiable[key].append(bool(entry["verificable"]))
            if entry["verificable"]:
                votes[key].append(bool(entry["error"]))
    per_path: Dict[str, Dict[str, int]] = defaultdict(lambda: {"verifiable": 0, "with_error": 0})
    disagreements = []
    for item in items:
        if item["kind"] != "node":
            continue
        deterministic = {check["artefacto"]: check for check in item.get("deterministic") or []}
        for label in item["artifact_labels"]:
            key = (item["item_id"], label)
            computed = (deterministic.get(label) or {}).get("computed")
            judged_verifiable = sum(verifiable[key]) > len(verifiable[key]) / 2 if verifiable[key] else False
            judged_error = sum(votes[key]) > len(votes[key]) / 2 if votes[key] else False
            if not (judged_verifiable or computed in ("coincide", "no_coincide")):
                continue
            error = judged_error or computed == "no_coincide"
            per_path[item["path_key"]]["verifiable"] += 1
            per_path[item["path_key"]]["with_error"] += int(error)
            if computed in ("coincide", "no_coincide") and votes[key] and (computed == "no_coincide") != judged_error:
                disagreements.append({"item_id": item["item_id"], "artefacto": label, "deterministic": computed, "judge_error": judged_error})
    return {
        "per_path": {
            path: {**counts, "correct_rate": round(1 - counts["with_error"] / counts["verifiable"], 6) if counts["verifiable"] else None}
            for path, counts in per_path.items()
        },
        "disagreements": disagreements,
    }


def spearman(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    """Correlación de Spearman con rangos promedio; ``None`` con menos de tres pares o sin varianza."""
    if len(x) < 3 or len(x) != len(y):
        return None

    def ranks(values: Sequence[float]) -> List[float]:
        order = sorted(range(len(values)), key=lambda index: values[index])
        result = [0.0] * len(values)
        position = 0
        while position < len(order):
            end = position
            while end + 1 < len(order) and values[order[end + 1]] == values[order[position]]:
                end += 1
            for index in order[position : end + 1]:
                result[index] = (position + end) / 2 + 1
            position = end + 1
        return result

    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx, syy = sum((a - mx) ** 2 for a in rx), sum((b - my) ** 2 for b in ry)
    return round(sxy / (sxx * syy) ** 0.5, 6) if sxx and syy else None


def length_bias(items: Sequence[Dict[str, Any]], paths: Dict[str, Dict[int, Optional[float]]]) -> Optional[float]:
    words = {item["path_key"]: item["word_count"] for item in items}
    pairs = [
        (words[path], statistics.fmean([value for value in dims.values() if value is not None]))
        for path, dims in paths.items()
        if path in words and any(value is not None for value in dims.values())
    ]
    return spearman([pair[0] for pair in pairs], [pair[1] for pair in pairs])


def _as_paths(paths: Union[Path, Sequence[Path]]) -> List[Path]:
    return [paths] if isinstance(paths, Path) else list(paths)


def _open_ratings(path: Path):
    # utf-8-sig: una hoja guardada desde un editor de planillas puede empezar con BOM, que con utf-8 queda pegado
    # al nombre de la primera columna.
    return path.open(encoding="utf-8-sig", newline="")


def _score(text: str) -> Optional[float]:
    """Puntuación entera de 1 a 5 (se acepta ``4.0``); ``None`` si no lo es."""
    try:
        value = float(text)
    except ValueError:
        return None
    return value if value.is_integer() and 1 <= value <= 5 else None


def read_human_ratings(paths: Union[Path, Sequence[Path]]) -> Dict[str, Dict[int, Dict[str, float]]]:
    """
    Una o más hojas con columnas ``item_id, rater, dimension, score`` → ítem → dimensión → evaluador → puntuación.

    Cada evaluador entrega su propia hoja; se leen juntas sin combinarlas a mano. Las celdas vacías o ``NA`` se
    omiten: ``check_human_ratings`` decide antes si la hoja está completa.
    """
    ratings: Dict[str, Dict[int, Dict[str, float]]] = defaultdict(lambda: defaultdict(dict))
    for path in _as_paths(paths):
        with _open_ratings(path) as handle:
            for row in csv.DictReader(handle):
                score = (row.get("score") or "").strip()
                if score.upper() in ("", "NA"):
                    continue
                ratings[row["item_id"].strip()][int(row["dimension"])][row["rater"].strip()] = float(score)
    return ratings


def check_human_ratings(items: Sequence[Dict[str, Any]], paths: Union[Path, Sequence[Path]]) -> Dict[str, Any]:
    """
    Revisa las hojas contra los ítems antes de calcular la puerta, sin mostrar puntuaciones.

    Cada evaluador debe puntuar de 1 a 5 cada ítem en sus dimensiones (nodo: 1, 3, 4, 5, 7; camino: 2, 6), salvo
    la dimensión 4 de un nodo sin evaluación formativa, que queda ``NA`` (cuadernillo de ``rating_booklet``).
    Devuelve los evaluadores, las filas completas por evaluador y la lista de problemas.
    """
    required: Dict[tuple, bool] = {}  # (item_id, dimensión) → True si exige puntuación, False si debe ser NA
    for item in items:
        for dimension in NODE_DIMENSIONS if item["kind"] == "node" else PATH_DIMENSIONS:
            required[(item["item_id"], dimension)] = not (item["kind"] == "node" and dimension == 4 and not item.get("has_assessment"))
    problems: List[str] = []
    seen: Dict[tuple, str] = {}
    complete: Dict[str, int] = defaultdict(int)
    for path in _as_paths(paths):
        with _open_ratings(path) as handle:
            reader = csv.DictReader(handle)
            missing = [column for column in ("item_id", "rater", "dimension", "score") if column not in (reader.fieldnames or [])]
            if missing:
                problems.append(f"{path.name}: faltan las columnas {', '.join(missing)}.")
                continue
            for line, row in enumerate(reader, start=2):
                where = f"{path.name}:{line}"
                item_id, rater = (row["item_id"] or "").strip(), (row["rater"] or "").strip()
                try:
                    dimension = int(row["dimension"])
                except (TypeError, ValueError):
                    problems.append(f"{where}: dimensión no válida {row['dimension']!r}.")
                    continue
                if (item_id, dimension) not in required:
                    problems.append(f"{where}: {item_id} no se puntúa en la dimensión {dimension}.")
                    continue
                if not rater:
                    problems.append(f"{where}: falta el evaluador.")
                    continue
                key = (rater, item_id, dimension)
                if key in seen:
                    problems.append(f"{where}: {rater} ya puntuó {item_id} en la dimensión {dimension} ({seen[key]}).")
                    continue
                seen[key] = where
                score = (row["score"] or "").strip()
                if not required[(item_id, dimension)]:
                    if score.upper() == "NA":
                        complete[rater] += 1
                    else:
                        problems.append(f"{where}: {item_id} no tiene evaluación formativa; la dimensión 4 debe quedar NA.")
                elif not score:
                    problems.append(f"{where}: falta la puntuación de {item_id} en la dimensión {dimension}.")
                elif _score(score) is None:
                    problems.append(f"{where}: puntuación {score!r} no válida en {item_id}, dimensión {dimension} (entero de 1 a 5).")
                else:
                    complete[rater] += 1
    raters = sorted({rater for rater, _, _ in seen})
    for rater in raters:
        absent = [key for key in required if (rater, *key) not in seen]
        if absent:
            problems.append(f"{rater}: faltan {len(absent)} filas (por ejemplo, {absent[0][0]} en la dimensión {absent[0][1]}).")
    return {"raters": raters, "expected": len(required), "complete": dict(complete), "problems": problems}


def _sheet_rows(paths: Union[Path, Sequence[Path]]) -> Dict[tuple, Dict[str, str]]:
    """(item_id, dimensión) → evaluador → fila cruda de las hojas, con puntuación y comentario."""
    rows: Dict[tuple, Dict[str, Dict[str, str]]] = defaultdict(dict)
    for path in _as_paths(paths):
        with _open_ratings(path) as handle:
            for row in csv.DictReader(handle):
                rows[(row["item_id"].strip(), int(row["dimension"]))][row["rater"].strip()] = row
    return rows


def _same_score(a: str, b: str) -> bool:
    a, b = a.strip(), b.strip()
    if a.upper() == "NA" or b.upper() == "NA":
        return a.upper() == b.upper()
    return _score(a) == _score(b)


CONSENSUS_FIELDS = ("item_id", "dimension", "discutir", "consenso", "motivo")


def consensus_sheet(paths: Union[Path, Sequence[Path]]) -> Dict[str, Any]:
    """
    Hoja de conciliación de dos evaluadores (MODEL_SELECTION_PROTOCOL.md §6.4, v0.10).

    Una fila por ítem y dimensión con las puntuaciones y comentarios de ambos. Si coinciden, la fila queda fijada
    (``discutir = no``) con esa puntuación como consenso; si difieren, el consenso y el motivo quedan vacíos para la
    sesión de conciliación. Solo lee las hojas humanas: ni la clave ni los juicios.
    """
    rows = _sheet_rows(paths)
    raters = sorted({rater for by_rater in rows.values() for rater in by_rater})
    if len(raters) != 2:
        raise ValueError(f"La conciliación exige dos evaluadores; hay {len(raters)}.")
    fields = ["item_id", "dimension", *raters, *(f"comentario_{rater}" for rater in raters), "discutir", "consenso", "motivo"]
    out = []
    for (item_id, dimension), by_rater in sorted(rows.items()):
        scores = [(by_rater[rater].get("score") or "").strip() for rater in raters]
        agreed = _same_score(*scores)
        out.append({
            "item_id": item_id,
            "dimension": str(dimension),
            **dict(zip(raters, scores)),
            **{f"comentario_{rater}": (by_rater[rater].get("comentario") or "").strip() for rater in raters},
            "discutir": "no" if agreed else "sí",
            "consenso": ("NA" if scores[0].upper() == "NA" else str(int(_score(scores[0])))) if agreed else "",
            "motivo": "",
        })
    return {"raters": raters, "fields": fields, "rows": out}


def read_consensus(path: Path) -> Dict[str, Dict[int, float]]:
    """Hoja de conciliación → ítem → dimensión → puntuación de consenso (se omiten ``NA``)."""
    consensus: Dict[str, Dict[int, float]] = defaultdict(dict)
    with _open_ratings(path) as handle:
        for row in csv.DictReader(handle):
            score = _score((row.get("consenso") or "").strip())
            if score is not None:
                consensus[row["item_id"].strip()][int(row["dimension"])] = score
    return consensus


def check_consensus(items: Sequence[Dict[str, Any]], consensus_path: Path, rating_paths: Union[Path, Sequence[Path]]) -> List[str]:
    """
    Revisa la hoja de conciliación contra las hojas independientes, sin mostrar puntuaciones.

    Exige una fila por ítem y dimensión, ``NA`` donde el nodo no tiene evaluación formativa y un entero de 1 a 5 en el
    resto; que las filas en que ambos coincidieron conserven esa puntuación; y un motivo en cada fila discutida.
    """
    expected = {
        (item["item_id"], dimension): not (item["kind"] == "node" and dimension == 4 and not item.get("has_assessment"))
        for item in items
        for dimension in (NODE_DIMENSIONS if item["kind"] == "node" else PATH_DIMENSIONS)
    }
    original = _sheet_rows(rating_paths)
    problems: List[str] = []
    seen = set()
    with _open_ratings(consensus_path) as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in CONSENSUS_FIELDS if column not in (reader.fieldnames or [])]
        if missing:
            return [f"{consensus_path.name}: faltan las columnas {', '.join(missing)}."]
        for line, row in enumerate(reader, start=2):
            where = f"{consensus_path.name}:{line}"
            key = ((row["item_id"] or "").strip(), int(row["dimension"]))
            if key not in expected:
                problems.append(f"{where}: {key[0]} no se puntúa en la dimensión {key[1]}.")
                continue
            if key in seen:
                problems.append(f"{where}: {key[0]} en la dimensión {key[1]} está repetido.")
                continue
            seen.add(key)
            score = (row["consenso"] or "").strip()
            scores = [(entry.get("score") or "").strip() for entry in original.get(key, {}).values()]
            agreed = len(scores) == 2 and _same_score(*scores)
            if not expected[key]:
                if score.upper() != "NA":
                    problems.append(f"{where}: {key[0]} no tiene evaluación formativa; la dimensión 4 debe quedar NA.")
            elif not score:
                problems.append(f"{where}: falta el consenso de {key[0]} en la dimensión {key[1]}.")
            elif _score(score) is None:
                problems.append(f"{where}: consenso {score!r} no válido en {key[0]}, dimensión {key[1]} (entero de 1 a 5).")
            elif agreed and not _same_score(score, scores[0]):
                problems.append(f"{where}: {key[0]} en la dimensión {key[1]} tenía acuerdo y no se reabre.")
            if not agreed and not (row["motivo"] or "").strip():
                problems.append(f"{where}: falta el motivo del consenso de {key[0]} en la dimensión {key[1]}.")
    absent = [key for key in expected if key not in seen]
    if absent:
        problems.append(f"{consensus_path.name}: faltan {len(absent)} filas (por ejemplo, {absent[0][0]} en la dimensión {absent[0][1]}).")
    return problems


def seeded_detected(item: Dict[str, Any], judgments: Sequence[Dict[str, Any]]) -> bool:
    """Un error sembrado de corrección se detecta si la mayoría de las muestras marca error en su artefacto."""
    target = (item.get("seeded_error") or {}).get("artefacto")
    flags = [
        bool(entry["error"])
        for row in judgments
        if row["item_id"] == item["item_id"]
        for entry in row["judgment"].get("verificacion") or []
        if entry["artefacto"] == target
    ]
    return bool(flags) and sum(flags) > len(flags) / 2


def calibration(
    items: Sequence[Dict[str, Any]],
    judgments: Sequence[Dict[str, Any]],
    human: Dict[str, Dict[int, Dict[str, float]]],
    consensus: Optional[Dict[str, Dict[int, float]]] = None,
) -> Dict[str, Any]:
    """
    Acuerdo por dimensión, detección de errores sembrados y veredicto de la puerta (SM-D6).

    Sin ``consensus``, la referencia es la media de los evaluadores (v0.9). Con ``consensus`` (v0.10), la puerta se
    decide contra el consenso; el acuerdo con la media se sigue reportando y el ICC humano–humano sale de las hojas
    independientes, antes de conciliar.
    """
    judge = item_scores(judgments)
    raters = sorted({rater for dims in human.values() for scores in dims.values() for rater in scores})
    report: Dict[str, Any] = {"raters": raters, "reference": "media_humana" if consensus is None else "consenso", "dimensions": {}}
    for dimension in DIMENSIONS:
        per_rater = [
            {item: dims[dimension][rater] for item, dims in human.items() if rater in dims.get(dimension, {})}
            for rater in raters
        ]
        human_rows = complete_rows(per_rater) if len(per_rater) >= 2 else []
        human_mean = {
            item: statistics.fmean(dims[dimension].values())
            for item, dims in human.items()
            if len(dims.get(dimension, {})) == len(raters) and raters
        }
        judge_column = {item: dims.get(dimension) for item, dims in judge.items()}
        judge_rows = complete_rows([judge_column, human_mean])
        judge_icc = icc_a1(judge_rows)
        report["dimensions"][dimension] = {
            "human_human": icc_a1(human_rows),
            "judge_human_mean": judge_icc,
        }
        if consensus is not None:
            reference = {item: dims[dimension] for item, dims in consensus.items() if dimension in dims}
            judge_icc = icc_a1(complete_rows([judge_column, reference]))
            report["dimensions"][dimension]["judge_consensus"] = judge_icc
        report["dimensions"][dimension]["gate_icc"] = calibration_gate(judge_icc)
    seeded = [item for item in items if item.get("seeded_error") and item["seeded_error"].get("kind") in ("calculation", "distractor")]
    detection = detection_rate(seeded, lambda item: seeded_detected(item, judgments))
    report["seeded_detection"] = detection
    report["gate_detection"] = None if detection is None else detection["rate"] >= DETECTION_THRESHOLD
    return report


def summarize(items: Sequence[Dict[str, Any]], judgments: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    scores = item_scores(judgments)
    paths = path_scores(items, scores)
    meta = {item["path_key"]: {key: item.get(key) for key in ("model", "arm", "objective_id", "run_index")} for item in items}
    return {
        "paths": {path: {"meta": meta.get(path), "scores": dims} for path, dims in paths.items()},
        "correctness": correctness(items, judgments),
        "length_bias_spearman": length_bias(items, paths),
    }

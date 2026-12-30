"""
Revisión humana de los errores de corrección (MODEL_SELECTION_PROTOCOL.md §6.3, v0.11; prerrequisito R8).

Las marcas de los jueces no cuentan por sí solas: eligen qué artefactos revisa el equipo. Un artefacto entra a
revisión si es verificable y la mayoría de las muestras de al menos un juez lo marca con error, o si la verificación
determinista no coincide. El equipo revisa cada caso con un código neutro, sin modelo, brazo ni ruta del camino, y
`SM-P6` cuenta solo los errores que la revisión confirma (`SM-D9`).

Este módulo no llama a modelos: lee los ítems de `build_judge_items.py` y las salidas de `run_judge.py`.
"""

from __future__ import annotations

import csv
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

DECISIONS = ("error", "sin_error", "dudoso")
SHEET_FIELDS = ["caso", "artefacto", "jueces_que_marcan", "determinista", "decision", "motivo", "revisor"]
DETERMINISTIC_CHECKED = ("coincide", "no_coincide")


class ReviewError(ValueError):
    """Material de revisión inconsistente: se detiene antes de escribir o de calcular."""


def _majority(flags: Sequence[bool]) -> bool:
    return bool(flags) and sum(flags) > len(flags) / 2


def judge_votes(judgments: Iterable[Mapping[str, Any]]) -> Dict[tuple, Dict[str, Any]]:
    """
    Votos de un juez por (ítem, artefacto): muestras, cuántas lo dan por verificable y cuántas marcan error.

    Una marca de error solo cuenta en una muestra que también lo da por verificable, como en la §6.3.
    """
    samples_per_item: Dict[str, int] = defaultdict(int)
    votes: Dict[tuple, Dict[str, Any]] = defaultdict(lambda: {"verifiable": 0, "error": 0, "details": []})
    for row in judgments:
        samples_per_item[row["item_id"]] += 1
        for entry in row["judgment"].get("verificacion") or []:
            vote = votes[(row["item_id"], entry["artefacto"])]
            if entry.get("verificable"):
                vote["verifiable"] += 1
                if entry.get("error"):
                    vote["error"] += 1
                    vote["details"].append(
                        {"sample": row.get("sample"), "solucion_propia": entry.get("solucion_propia", ""), "detalle": entry.get("detalle", "")}
                    )
    for (item_id, _), vote in votes.items():
        vote["samples"] = samples_per_item[item_id]
    return dict(votes)


def classify(items: Sequence[Mapping[str, Any]], judges: Mapping[str, Sequence[Mapping[str, Any]]]) -> List[Dict[str, Any]]:
    """
    Artefactos verificables de los ítems de nodo, con lo que dice cada juez y si entran a revisión.

    ``judges`` mapea el nombre de cada juez a sus juicios (filas de ``judgments.jsonl``). Un artefacto es
    verificable si la verificación determinista lo calculó o si la mayoría de las muestras de al menos un juez lo da
    por verificable; los demás no cuentan en `SM-P6`.
    """
    votes = {name: judge_votes(rows) for name, rows in judges.items()}
    artifacts: List[Dict[str, Any]] = []
    for item in items:
        if item.get("kind") != "node":
            continue
        deterministic = {check["artefacto"]: check for check in item.get("deterministic") or []}
        for label in item.get("artifact_labels") or []:
            check = deterministic.get(label) or {"computed": "no_aplica"}
            computed = check.get("computed")
            per_judge = {}
            for name, judge in votes.items():
                vote = judge.get((item["item_id"], label))
                samples = vote["samples"] if vote else 0
                per_judge[name] = {
                    "verifiable": bool(vote) and vote["verifiable"] > samples / 2,
                    "flags_error": bool(vote) and vote["error"] > samples / 2,
                    "details": vote["details"] if vote else [],
                }
            verifiable = computed in DETERMINISTIC_CHECKED or any(j["verifiable"] for j in per_judge.values())
            if not verifiable:
                continue
            flagged_by = sorted(name for name, j in per_judge.items() if j["flags_error"])
            artifacts.append(
                {
                    "item_id": item["item_id"],
                    "path_key": item["path_key"],
                    "artefacto": label,
                    "model": item.get("model"),
                    "arm": item.get("arm"),
                    "objective_id": item.get("objective_id"),
                    "run_index": item.get("run_index"),
                    "deterministic": check,
                    "flagged_by": flagged_by,
                    "judge_details": {name: per_judge[name]["details"] for name in flagged_by},
                    "to_review": bool(flagged_by) or computed == "no_coincide",
                }
            )
    return artifacts


def _node_text(item: Mapping[str, Any]) -> str:
    match = re.search(r"<nodo>\n(.*?)\n</nodo>", item["messages"]["user"], re.S)
    if not match:
        raise ReviewError(f"El ítem {item['item_id']} no tiene el bloque <nodo> del prompt del juez.")
    return match.group(1)


def _deterministic_text(check: Mapping[str, Any]) -> str:
    computed = check.get("computed")
    if computed == "no_coincide":
        return f"no coincide (ecuación {check.get('equation')}: esperado {check.get('expected')}, marcado {check.get('marked')})"
    if computed == "coincide":
        return f"coincide (ecuación {check.get('equation')}: {check.get('expected')})"
    return "no calculable"


def forbidden_strings(items: Sequence[Mapping[str, Any]]) -> List[str]:
    """Modelo, brazo y ruta de cada camino: no pueden aparecer en la hoja ni en el cuadernillo."""
    values = set()
    for item in items:
        for key in ("model", "arm", "path_key"):
            value = item.get(key)
            if not value:
                continue
            values.add(str(value))
            values.update(part for part in re.split(r"[:/_\s]+", str(value)) if len(part) > 3 and not part.isdigit())
    # Fragmentos comunes del vocabulario de la revisión que no identifican a nadie.
    return sorted(v for v in values if v.lower() not in {"run", "first", "shot", "skeleton", "node", "path"})


def _appears(value: str, text: str) -> bool:
    """``value`` como palabra completa (así «model» no coincide con «modelo»)."""
    return re.search(r"(?<![\w-])" + re.escape(value) + r"(?![\w-])", text, re.I) is not None


def build_review(
    items: Sequence[Mapping[str, Any]], judges: Mapping[str, Sequence[Mapping[str, Any]]], *, seed: int
) -> Dict[str, Any]:
    """
    Hoja, cuadernillo y clave de la revisión.

    Los casos se barajan con ``seed`` y reciben códigos ``R001``…; la hoja y el cuadernillo no llevan modelo, brazo,
    objetivo ni ruta del camino. La clave (código → ítem y metadatos) se guarda aparte y no se abre hasta puntuar.
    """
    by_id = {item["item_id"]: item for item in items}
    artifacts = classify(items, judges)
    cases = [artifact for artifact in artifacts if artifact["to_review"]]
    random.Random(seed).shuffle(cases)
    rows, sections, key = [], [], {}
    for index, case in enumerate(cases, start=1):
        code = f"R{index:03d}"
        flagged = ", ".join(case["flagged_by"]) or "ninguno"
        rows.append(
            {
                "caso": code,
                "artefacto": case["artefacto"],
                "jueces_que_marcan": flagged,
                "determinista": case["deterministic"].get("computed"),
                "decision": "",
                "motivo": "",
                "revisor": "",
            }
        )
        lines = [f"## {code} · artefacto {case['artefacto']}", "", f"**Verificación determinista:** {_deterministic_text(case['deterministic'])}", ""]
        for name in case["flagged_by"]:
            lines.append(f"**{name}** lo marca con error en {len(case['judge_details'][name])} muestra(s):")
            for detail in case["judge_details"][name]:
                lines.append(f"- Solución propia: {detail['solucion_propia'] or '—'}. Detalle: {detail['detalle'] or '—'}")
            lines.append("")
        lines += ["**Nodo (tal como lo vio el juez):**", "", "```text", _node_text(by_id[case["item_id"]]), "```", ""]
        sections.append("\n".join(lines))
        key[code] = {k: case[k] for k in ("item_id", "path_key", "artefacto", "model", "arm", "objective_id", "run_index", "flagged_by")}
        key[code]["deterministic"] = case["deterministic"].get("computed")
    booklet = "\n".join(
        [
            "# Revisión de errores de corrección (§6.3)",
            "",
            f"{len(cases)} casos. Para cada uno, decida en la hoja si el artefacto indicado tiene un error matemático o "
            "científico: `error`, `sin_error` o `dudoso` (los dudosos los deciden ambos integrantes), con un motivo de "
            "una línea. Las marcas de los jueces orientan; no deciden.",
            "",
            *sections,
        ]
    )
    visible = booklet + "\n" + "\n".join(str(row) for row in rows)
    leaks = [value for value in forbidden_strings(items) if _appears(value, visible)]
    if leaks:
        raise ReviewError(f"El material de revisión deja ver metadatos ocultos: {', '.join(leaks[:5])}.")
    return {
        "rows": rows,
        "booklet": booklet,
        "key": key,
        "counts": {
            "verifiable": len(artifacts),
            "to_review": len(cases),
            "by_deterministic_only": sum(1 for c in cases if not c["flagged_by"]),
        },
    }


def write_sheet(rows: Sequence[Mapping[str, Any]], path: Path) -> None:
    # utf-8-sig: la hoja se abre en un editor de planillas.
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SHEET_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def read_sheet(path: Path) -> List[Dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(handle)]


def check_sheet(rows: Sequence[Mapping[str, str]], key: Mapping[str, Any]) -> List[str]:
    """Problemas de la hoja completada: casos faltantes o extra, decisiones inválidas o dudosas, motivos vacíos."""
    problems = []
    seen = set()
    for row in rows:
        code = row.get("caso", "")
        if code not in key:
            problems.append(f"{code or '(sin código)'}: no está en la clave.")
            continue
        if code in seen:
            problems.append(f"{code}: aparece más de una vez.")
        seen.add(code)
        decision = row.get("decision", "")
        if decision not in DECISIONS:
            problems.append(f"{code}: decisión «{decision}»; use error, sin_error o dudoso.")
        elif decision == "dudoso":
            problems.append(f"{code}: sigue dudoso; lo deciden ambos integrantes.")
        if not row.get("motivo"):
            problems.append(f"{code}: falta el motivo.")
    missing = sorted(set(key) - seen)
    if missing:
        problems.append(f"Faltan {len(missing)} casos (por ejemplo, {missing[0]}).")
    return problems


def score(
    items: Sequence[Mapping[str, Any]],
    judges: Mapping[str, Sequence[Mapping[str, Any]]],
    key: Mapping[str, Any],
    rows: Sequence[Mapping[str, str]],
) -> Dict[str, Any]:
    """
    `SM-P6` por camino y por modelo con los errores confirmados, y el reporte de la §6.3.

    Un artefacto verificable tiene error solo si su caso quedó como ``error``; los que no entraron a revisión y los
    descartados cuentan como correctos. La proporción por modelo agrega sus artefactos verificables (`SM-G2`).
    """
    problems = check_sheet(rows, key)
    if problems:
        raise ReviewError("La hoja no está lista: " + " ".join(problems[:5]))
    decision = {row["caso"]: row for row in rows}
    confirmed = {(entry["item_id"], entry["artefacto"]) for code, entry in key.items() if decision[code]["decision"] == "error"}
    artifacts = classify(items, judges)
    reviewed_keys = {(entry["item_id"], entry["artefacto"]) for entry in key.values()}
    expected_keys = {(a["item_id"], a["artefacto"]) for a in artifacts if a["to_review"]}
    if reviewed_keys != expected_keys:
        raise ReviewError("La clave no corresponde a estos ítems y juicios: vuelva a construir la revisión.")

    per_path: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"verifiable": 0, "confirmed_errors": 0})
    per_model: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"paths": set(), "verifiable": 0, "confirmed_errors": 0, "reviewed": 0, "discarded": 0})
    for artifact in artifacts:
        is_error = (artifact["item_id"], artifact["artefacto"]) in confirmed
        path = per_path[artifact["path_key"]]
        path.update(model=artifact["model"], arm=artifact["arm"], objective_id=artifact["objective_id"], run_index=artifact["run_index"])
        path["verifiable"] += 1
        path["confirmed_errors"] += int(is_error)
        model = per_model[artifact["model"]]
        model["paths"].add(artifact["path_key"])
        model["verifiable"] += 1
        model["confirmed_errors"] += int(is_error)
        if artifact["to_review"]:
            model["reviewed"] += 1
            model["discarded"] += int(not is_error)

    per_judge = {name: {"flagged": 0, "confirmed": 0, "discarded": 0} for name in judges}
    per_judge["determinista"] = {"flagged": 0, "confirmed": 0, "discarded": 0}
    reasons = []
    for code, entry in sorted(key.items()):
        is_error = decision[code]["decision"] == "error"
        sources = list(entry["flagged_by"]) + (["determinista"] if entry["deterministic"] == "no_coincide" else [])
        for source in sources:
            per_judge[source]["flagged"] += 1
            per_judge[source]["confirmed" if is_error else "discarded"] += 1
        reasons.append({"caso": code, "model": entry["model"], "decision": decision[code]["decision"], "motivo": decision[code]["motivo"], "fuentes": sources})

    def rate(counts: Mapping[str, int]) -> Optional[float]:
        return round(1 - counts["confirmed_errors"] / counts["verifiable"], 6) if counts["verifiable"] else None

    return {
        "rule": "MODEL_SELECTION_PROTOCOL.md §6.3 v0.11 (SM-D9): solo errores confirmados por el equipo",
        "per_path": {path: {**counts, "sm_p6": rate(counts)} for path, counts in sorted(per_path.items())},
        "per_model": {
            model: {
                "paths": len(counts["paths"]),
                "verifiable": counts["verifiable"],
                "confirmed_errors": counts["confirmed_errors"],
                "reviewed": counts["reviewed"],
                "discarded": counts["discarded"],
                "sm_p6": rate(counts),
            }
            for model, counts in sorted(per_model.items(), key=lambda pair: str(pair[0]))
        },
        "per_source": per_judge,
        "reasons": reasons,
        "limitation": "Un error que ningún juez marca y que la verificación determinista no cubre no se cuenta: SM-P6 es una cota superior.",
    }

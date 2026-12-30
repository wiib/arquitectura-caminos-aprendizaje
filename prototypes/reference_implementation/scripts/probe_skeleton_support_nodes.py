"""
Medición exploratoria de los nodos de apoyo del esqueleto: `skeleton-v1` frente a `skeleton-v2`.

Genera solo el esqueleto (sin materializar nodos) de cada objetivo del conjunto dorado con cada versión del
prompt y cuenta los nodos de refuerzo y aceleración y la cobertura de refuerzo de los nodos estándar de nivel
APPLY o superior (FINDINGS-nodos-de-apoyo.md §1.3). Es exploratoria: no forma parte del protocolo de evaluación.

Por defecto **no** hace llamadas reales: imprime el plan de la corrida. Con ``--execute`` llama al modelo
(``--model``, o el modelo por defecto del catálogo) y escribe en ``--output-dir``, que no debe existir.

Uso:
    python scripts/probe_skeleton_support_nodes.py --output-dir ../../data/results/nodos_de_apoyo_luna_<fecha>
    python scripts/probe_skeleton_support_nodes.py --output-dir ... --model openai:gpt-6-luna --execute
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from manual_skeleton_first_eval import (  # noqa: E402
    _build_generator,
    _cloud_descriptor,
    _exception_payload,
    _generation_metrics,
    _git_state,
    _now,
    _structure_summary,
)
from src.cloud_generation_service.config import settings  # noqa: E402
from src.cloud_generation_service.llm.prompt_registry import PROMPT_ID_SKELETON, prompt_metadata  # noqa: E402
from src.cloud_generation_service.llm.skeleton_prompt import (  # noqa: E402
    SKELETON_PROMPT_VERSIONS,
    build_skeleton_messages,
)
from src.cloud_generation_service.rag.retriever import CurriculumRetriever  # noqa: E402

DEFAULT_GOLDEN_SET = REPO_ROOT / "data" / "results" / "golden_set_2026-10-21.json"
HIGH_BLOOM = {"APPLY", "ANALYZE", "EVALUATE", "CREATE"}
SUPPORT_WARNING = "no tiene un nodo de refuerzo"
AUTH_ERROR = "AuthenticationError"


def support_summary(structure: Dict[str, Any]) -> Dict[str, Any]:
    """Nodos de apoyo de un esqueleto resumido por `_structure_summary`."""
    nodes = structure["nodes"]
    edges = structure["edges"]
    types = Counter(node["node_type"] for node in nodes)
    remediation_sources = {edge["source"] for edge in edges if edge["type"] == "REMEDIATION_BRANCH"}
    remediated_concepts = {node["concept_key"] for node in nodes if node["node_type"] == "REMEDIATION"}
    high = [node for node in nodes if node["node_type"] == "STANDARD" and node["bloom_level"] in HIGH_BLOOM]
    covered = [
        node
        for node in high
        if node["node_id"] in remediation_sources or node["concept_key"] in remediated_concepts
    ]
    return {
        "node_count": len(nodes),
        "standard": types["STANDARD"],
        "remediation": types["REMEDIATION"],
        "acceleration": types["ACCELERATION"],
        "checkpoint": types["CHECKPOINT"],
        "high_standard": len(high),
        "high_standard_covered": len(covered),
    }


def aggregate(rows: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Resumen por versión: validez, nodos de apoyo, cobertura APPLY+, tokens y tiempo."""
    by_version: Dict[str, List[Dict[str, Any]]] = {}
    for row in rows:
        by_version.setdefault(row["prompt_version"], []).append(row)
    summary: Dict[str, Dict[str, Any]] = {}
    for version, items in sorted(by_version.items()):
        ok = [item for item in items if item["ok"]]
        supports = [item["support"] for item in ok]
        high = sum(support["high_standard"] for support in supports)
        covered = sum(support["high_standard_covered"] for support in supports)
        remediation_counts = Counter(min(support["remediation"], 3) for support in supports)
        summary[version] = {
            "runs": len(items),
            "valid": len(ok),
            "mean_nodes": round(sum(s["node_count"] for s in supports) / len(supports), 2) if supports else None,
            "paths_by_remediation_count": {
                ("3+" if count == 3 else str(count)): remediation_counts[count] for count in sorted(remediation_counts)
            },
            "paths_with_acceleration": sum(1 for s in supports if s["acceleration"] > 0),
            "high_standard": high,
            "high_standard_covered": covered,
            "coverage": round(covered / high, 3) if high else None,
            "mean_completion_tokens": _mean(item["metrics"].get("completion_tokens") for item in ok),
            "mean_wall_ms": _mean(item["wall_ms"] for item in ok),
            "mean_attempts": _mean(item["metrics"].get("regeneration_attempts") for item in ok),
            "paths_with_support_warning": sum(
                1 for item in ok if any(SUPPORT_WARNING in w for w in item["metrics"].get("validation_warnings", []))
            ),
        }
    return summary


def _mean(values: Iterable[Any]) -> Optional[float]:
    numbers = [value for value in values if isinstance(value, (int, float))]
    return round(sum(numbers) / len(numbers), 1) if numbers else None


def schedule(objectives: List[Dict[str, Any]], versions: List[str], repeats: int) -> List[Dict[str, Any]]:
    """Alterna el orden de las versiones por objetivo y repetición para no confundir versión con tiempo."""
    plan = []
    for repeat in range(1, repeats + 1):
        for index, objective in enumerate(objectives):
            order = versions if (index + repeat) % 2 == 0 else list(reversed(versions))
            for version in order:
                plan.append({"objective": objective, "prompt_version": version, "run_index": repeat})
    return plan


def _request(objective: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "subject": objective["subject"],
        "grade_level": objective["grade_level"],
        "learning_objective": objective["learning_objective"],
        "bloom_target": objective["bloom_target"],
        "model_preference": None,
        "reference_material_ids": [],
        "reviewer_ids": ["manual-eval"],
        "requested_artifact_types": list(objective["requested_artifact_types"]),
    }


def run_one(generator, retriever, item: Dict[str, Any]) -> Dict[str, Any]:
    objective = item["objective"]
    version = item["prompt_version"]
    request = _request(objective)
    row: Dict[str, Any] = {
        "objective_id": objective["objective_id"],
        "prompt_version": version,
        "run_index": item["run_index"],
        "started_at": _now(),
    }
    rag_context = retriever.retrieve_context(
        request["learning_objective"], top_k=3, subject=request["subject"], grade_level=request["grade_level"]
    )
    row["rag_codes"] = [fragment.get("curriculum_standard_code") for fragment in rag_context["retrieved_fragments"]]
    messages = build_skeleton_messages(
        subject=request["subject"],
        grade_level=request["grade_level"],
        learning_objective=request["learning_objective"],
        bloom_target=request["bloom_target"],
        rag_context=rag_context,
        requested_artifact_types=request["requested_artifact_types"],
        prompt_version=version,
    )
    started = time.perf_counter()
    try:
        skeleton, metrics = generator.generate_skeleton(
            messages,
            None,
            request=request,
            rag_context=rag_context,
            max_retries=settings.max_regeneration_retries,
            prompt_version=version,
        )
    except Exception as exc:  # la corrida sigue; el fallo queda registrado
        row.update({"ok": False, "wall_ms": int((time.perf_counter() - started) * 1000), "error": _exception_payload(exc)})
        return row
    structure = _structure_summary(skeleton)
    row.update(
        {
            "ok": True,
            "wall_ms": int((time.perf_counter() - started) * 1000),
            "metrics": _generation_metrics(metrics),
            "structure": structure,
            "support": support_summary(structure),
        }
    )
    return row


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--golden-set", type=Path, default=DEFAULT_GOLDEN_SET)
    parser.add_argument("--model", default=None, help="ID del catálogo (proveedor:modelo); por defecto el del servicio.")
    parser.add_argument("--versions", nargs="+", default=list(SKELETON_PROMPT_VERSIONS), choices=SKELETON_PROMPT_VERSIONS)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--objectives", nargs="*", default=None, help="IDs de objetivo; por defecto los 12.")
    parser.add_argument("--execute", action="store_true", help="Hace llamadas reales al modelo (tienen costo).")
    args = parser.parse_args(argv)

    golden = json.loads(args.golden_set.read_text(encoding="utf-8"))
    objectives = [
        objective
        for objective in golden["objectives"]
        if not args.objectives or objective["objective_id"] in args.objectives
    ]
    plan = schedule(objectives, args.versions, args.repeats)
    descriptor = _cloud_descriptor(args.model)
    print(
        f"Plan: {len(plan)} esqueletos ({len(objectives)} objetivos × {len(args.versions)} versiones × "
        f"{args.repeats} repeticiones) con {descriptor.model_id}."
    )
    if not args.execute:
        print("Modo de prueba: no se hicieron llamadas. Agregue --execute para ejecutar la corrida.")
        return 0
    if args.output_dir.exists():
        print(f"El directorio de salida ya existe: {args.output_dir}. Use uno nuevo.", file=sys.stderr)
        return 2

    args.output_dir.mkdir(parents=True)
    manifest = {
        "kind": "exploratory",
        "purpose": "Nodos de apoyo del esqueleto: skeleton-v1 frente a skeleton-v2 (FINDINGS-nodos-de-apoyo.md).",
        "started_at": _now(),
        "model": descriptor.model_id,
        "golden_set": str(args.golden_set.relative_to(REPO_ROOT)) if args.golden_set.is_relative_to(REPO_ROOT) else str(args.golden_set),
        "versions": {version: prompt_metadata(PROMPT_ID_SKELETON, version) for version in args.versions},
        "repeats": args.repeats,
        "objectives": [objective["objective_id"] for objective in objectives],
        "max_regeneration_retries": settings.max_regeneration_retries,
        "max_tokens_skeleton": settings.max_tokens_for("skeleton"),
        "send_sampling_params": settings.send_sampling_params,
        "code": _git_state(),
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    generator = _build_generator(args.model)
    retriever = CurriculumRetriever()
    rows = []
    with (args.output_dir / "results.jsonl").open("w", encoding="utf-8") as handle:
        for position, item in enumerate(plan, start=1):
            row = run_one(generator, retriever, item)
            rows.append(row)
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            status = (
                f"{row['support']['remediation']} refuerzos, cobertura "
                f"{row['support']['high_standard_covered']}/{row['support']['high_standard']}"
                if row["ok"]
                else "FALLÓ"
            )
            print(f"[{position}/{len(plan)}] {row['objective_id']} {row['prompt_version']}: {status}")
            if not row["ok"] and AUTH_ERROR in row["error"].get("error", ""):
                # Una clave inválida o vencida hace fallar todas las llamadas: se corta la corrida.
                print("La clave del proveedor fue rechazada (AuthenticationError); se detiene la corrida.", file=sys.stderr)
                manifest["aborted"] = "AuthenticationError"
                break

    summary = aggregate(rows)
    (args.output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest["finished_at"] = _now()
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 3 if manifest.get("aborted") else 0


if __name__ == "__main__":
    raise SystemExit(main())

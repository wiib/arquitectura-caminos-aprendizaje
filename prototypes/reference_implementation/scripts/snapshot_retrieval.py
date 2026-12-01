#!/usr/bin/env python3
"""
Instantánea de la recuperación curricular para los objetivos de un conjunto dorado (PLAN-curriculum-expansion.md,
Fase 0 y Fase 2). Determinista y sin llamadas a modelos.

Para cada objetivo llama a ``CurriculumRetriever.retrieve_context`` con los mismos argumentos que las rutas de
generación (``api/curriculum_routes.py`` y ``api/plan_routes.py``: ``top_k=3``, asignatura y grado del objetivo) y
registra los códigos recuperados con su puntuación. También guarda la clasificación completa dentro de la asignatura
(antes del umbral relativo y de la preferencia de grado) para explicar después cualquier cambio en el top-3 cuando
crezca el corpus (los pesos TF-IDF dependen de todo el corpus).

Escribe en ``--output-dir`` (carpeta nueva; no sobrescribe):

- ``snapshot.json``: metadatos (commit, huellas SHA-256 del conjunto dorado, de las semillas y del código de
  recuperación) y los resultados por objetivo;
- ``RESUMEN.md``: tabla legible con el top-3 y si el código esperado queda primero.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/snapshot_retrieval.py \\
        --output-dir ../../data/results/retrieval_snapshot_<fecha>_antes
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
sys.path.insert(0, str(ROOT))

from src.cloud_generation_service.config import settings  # noqa: E402
from src.cloud_generation_service.rag.retriever import CurriculumRetriever  # noqa: E402

DEFAULT_GOLDEN_SET = REPO_ROOT / "data" / "results" / "golden_set_2026-10-21.json"
RETRIEVAL_CODE = (
    ROOT / "src" / "cloud_generation_service" / "rag" / "retriever.py",
    ROOT / "src" / "cloud_generation_service" / "rag" / "vector_store.py",
)
TOP_K = 3  # el mismo valor que usan las rutas de generación del camino y del esqueleto


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _git(*args: str) -> Optional[str]:
    try:
        result = subprocess.run(
            ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()


def _subject_ranking(retriever: CurriculumRetriever, query: str, subject: str) -> List[Dict[str, Any]]:
    """Clasificación completa dentro de la asignatura, sin umbral ni preferencia de grado."""
    store = retriever.vector_store
    ranked = store.similarity_search(query, top_k=len(store.documents))
    return [
        {
            "code": doc.get("curriculum_standard_code"),
            "grade_level": doc.get("grade_level"),
            "score": score,
        }
        for doc, score in ranked
        if (doc.get("subject") or "").upper() == subject.upper()
    ]


def build_snapshot(golden_set_path: Path, data_dir: Path, top_k: int = TOP_K) -> Dict[str, Any]:
    golden = json.loads(golden_set_path.read_text(encoding="utf-8"))
    retriever = CurriculumRetriever(data_dir=data_dir)

    seed_files = []
    for path in sorted(data_dir.glob("*.json")):
        entries = json.loads(path.read_text(encoding="utf-8"))
        seed_files.append({
            "path": _relative(path),
            "sha256": _sha256(path),
            "entries": len(entries) if isinstance(entries, list) else None,
        })

    objectives = []
    for objective in golden["objectives"]:
        query = objective["learning_objective"]
        subject = objective["subject"]
        grade = objective["grade_level"]
        expectations = objective.get("rag_expectations") or {}
        expected = list(expectations.get("expected_codes") or [])
        allowed = set(expectations.get("allowed_codes") or [])

        context = retriever.retrieve_context(query, top_k=top_k, subject=subject, grade_level=grade)
        fragments = context["retrieved_fragments"]
        top = [
            {
                "rank": rank,
                "code": fragment["curriculum_standard_code"],
                "fragment_id": fragment["fragment_id"],
                "score": fragment["relevance_score"],
            }
            for rank, fragment in enumerate(fragments, start=1)
        ]
        codes = [item["code"] for item in top]
        ranking = _subject_ranking(retriever, query, subject)
        expected_scores = [entry["score"] for entry in ranking if entry["code"] in expected]
        other_scores = [entry["score"] for entry in ranking if entry["code"] not in expected]
        objectives.append({
            "objective_id": objective["objective_id"],
            "subject": subject,
            "grade_level": grade,
            "learning_objective": query,
            "expected_codes": expected,
            "top_k": top,
            "expected_first": bool(codes) and codes[0] in expected,
            "expected_in_top_k": any(code in expected for code in codes),
            "all_in_allowed_codes": bool(allowed) and all(code in allowed for code in codes),
            # Sin la preferencia de grado: ¿gana el código esperado solo por puntuación, y por cuánto?
            "expected_first_by_score": bool(ranking) and ranking[0]["code"] in expected,
            "score_margin": (
                round(max(expected_scores) - max(other_scores, default=0.0), 4) if expected_scores else None
            ),
            "subject_ranking": ranking,
        })

    return {
        "schema_version": "retrieval_snapshot.v1",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": {
            "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
            "commit": _git("rev-parse", "HEAD"),
            "tracked_changes": bool(_git("status", "--porcelain", "--untracked-files=no")),
        },
        "golden_set": {"path": _relative(golden_set_path), "sha256": _sha256(golden_set_path)},
        "corpus": {
            "data_dir": _relative(data_dir),
            "seed_files": seed_files,
            "indexed_fragments": len(retriever.vector_store.documents),
            "pdf_files": sorted(_relative(path) for path in data_dir.glob("*.pdf")),
        },
        "retrieval_code": [{"path": _relative(path), "sha256": _sha256(path)} for path in RETRIEVAL_CODE],
        "call": {
            "method": "CurriculumRetriever.retrieve_context",
            "top_k": top_k,
            "subject": "objetivo.subject (filtro estricto)",
            "grade_level": "objetivo.grade_level (preferencia)",
            "relevance_floor": "0.3 × mejor puntuación (heurística de rag/retriever.py)",
            "same_as": ["api/curriculum_routes.py", "api/plan_routes.py"],
        },
        "summary": {
            "objectives": len(objectives),
            "expected_first": sum(item["expected_first"] for item in objectives),
            "expected_in_top_k": sum(item["expected_in_top_k"] for item in objectives),
            "expected_first_by_score": sum(item["expected_first_by_score"] for item in objectives),
            "min_score_margin": min(
                (item["score_margin"] for item in objectives if item["score_margin"] is not None), default=None
            ),
            "all_in_allowed_codes": sum(item["all_in_allowed_codes"] for item in objectives),
        },
        "objectives": objectives,
    }


def passes_regression(snapshot: Dict[str, Any]) -> bool:
    """
    Criterio de regresión de la ampliación (PLAN-curriculum-expansion.md, enmienda del 2026-11-12): cada objetivo
    conserva su código esperado primero por puntuación y dentro del top-k de la ruta. La preferencia de grado puede
    anteponer otro código del mismo grado del objetivo; eso se informa, pero no es una regresión.
    """
    return all(item["expected_first_by_score"] and item["expected_in_top_k"] for item in snapshot["objectives"])


def render_summary(snapshot: Dict[str, Any]) -> str:
    summary = snapshot["summary"]
    git = snapshot["git"]
    lines = [
        "# Instantánea de la recuperación curricular",
        "",
        f"- Fecha (UTC): {snapshot['created_at']}",
        f"- Rama y commit: `{git['branch']}` @ `{(git['commit'] or '')[:7]}`"
        + (" (con cambios sin confirmar en archivos seguidos)" if git["tracked_changes"] else ""),
        f"- Conjunto dorado: `{snapshot['golden_set']['path']}`",
        f"- Corpus: {snapshot['corpus']['indexed_fragments']} fragmentos en "
        + ", ".join(f"`{Path(item['path']).name}` ({item['entries']})" for item in snapshot["corpus"]["seed_files"]),
        f"- Llamada: `retrieve_context(objetivo, top_k={snapshot['call']['top_k']}, subject, grade_level)`, "
        "igual que las rutas de generación. Sin llamadas a modelos.",
        f"- Código esperado en primer lugar: {summary['expected_first']} de {summary['objectives']}; "
        f"en el top-{snapshot['call']['top_k']}: {summary['expected_in_top_k']}; "
        f"todos los recuperados dentro de `allowed_codes`: {summary['all_in_allowed_codes']}; "
        f"primero solo por puntuación (sin preferencia de grado): {summary['expected_first_by_score']}; "
        f"margen mínimo sobre el mejor código no esperado: {summary['min_score_margin']}.",
        "",
        "El top-3 sigue el orden que devuelve el recuperador: primero el mismo grado y luego el resto, cada grupo",
        "por puntuación. El margen es la puntuación del código esperado menos la del mejor código no esperado de la",
        "misma asignatura, sin umbral ni preferencia de grado.",
        "",
        "| Objetivo | Esperado | Top-3 (puntuación) | Primero | Margen |",
        "| :--- | :--- | :--- | :---: | ---: |",
    ]
    for item in snapshot["objectives"]:
        top = "; ".join(f"`{entry['code']}` ({entry['score']:.4f})" for entry in item["top_k"]) or "—"
        lines.append(
            f"| `{item['objective_id']}` | {', '.join(f'`{code}`' for code in item['expected_codes'])} | {top} | "
            f"{'sí' if item['expected_first'] else '**no**'} | {item['score_margin']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--golden-set", type=Path, default=DEFAULT_GOLDEN_SET)
    parser.add_argument("--data-dir", type=Path, default=settings.curriculum_data_dir)
    parser.add_argument("--output-dir", type=Path, required=True, help="Carpeta nueva; no se sobrescribe.")
    args = parser.parse_args(argv)

    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        parser.error(f"La carpeta de salida ya existe y no está vacía: {args.output_dir}")

    snapshot = build_snapshot(args.golden_set, args.data_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "snapshot.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.output_dir / "RESUMEN.md").write_text(render_summary(snapshot), encoding="utf-8")

    summary = snapshot["summary"]
    print(
        f"{summary['objectives']} objetivos; código esperado primero en {summary['expected_first']}, "
        f"primero por puntuación en {summary['expected_first_by_score']} y dentro del top-{TOP_K} en "
        f"{summary['expected_in_top_k']}; salida en {args.output_dir}"
    )
    return 0 if passes_regression(snapshot) else 1


if __name__ == "__main__":
    raise SystemExit(main())

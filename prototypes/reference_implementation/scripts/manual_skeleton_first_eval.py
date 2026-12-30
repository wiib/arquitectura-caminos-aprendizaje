#!/usr/bin/env python3
"""
Evaluación manual del pipeline esqueleto-primero con un modelo real del catálogo.

Este arnés NO forma parte de la suite automática: realiza llamadas reales, cuesta dinero y
requiere la clave del proveedor del modelo. Ejecuta el flujo completo sobre un objetivo:

1. esqueleto (``generate_skeleton``) → plan aprobado;
2. materialización por nodo (``MaterializationService``) → borrador;
3. aprobación y empaquetado del bundle;
4. baseline one-shot con el mismo objetivo, modelo y temperatura (se omite con
   ``--arms skeleton_first``, como en la selección de modelos, SM-D1).

``--model`` elige el modelo por ID del catálogo (``proveedor:modelo``); sin él se usa el modelo por
defecto. El nivel BACK queda desactivado para que solo responda el modelo evaluado.

Guarda ``results.json`` con métricas, estructura y contenido de muestra, y junto a él el contenido completo
que necesita la evaluación semántica: ``bundle_skeleton_first.json``, ``bundle_one_shot.json`` (si se ejecuta
el brazo) y ``rag_context.json``, cada uno con su SHA-256 en ``results["artifacts_files"]``. No guarda media
ni el almacenamiento del pipeline, que vive en un directorio temporal.

Si un brazo termina en fallo, su bloque recibe ``failed_arm_usage``: los *tokens* y el costo de todas las llamadas
que hizo, reparaciones incluidas (adenda B del protocolo de evaluación, §12.6). Un brazo exitoso no cambia.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/manual_skeleton_first_eval.py \
        --output-dir ../../data/results/skeleton_first_manual_2026-10-20
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import platform
import re
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cloud_generation_service.config import settings
from src.cloud_generation_service.governance import (
    DraftRepository,
    MaterialStore,
    PlanDraftRepository,
    PlanReviewService,
    ReviewService,
)
from src.cloud_generation_service.llm.base import MalformedStructuredResponseError
from src.cloud_generation_service.llm.client_factory import build_text_client
from src.cloud_generation_service.llm.model_catalog import ModelCatalog
from src.cloud_generation_service.llm.openai_compatible_client import UnavailableTextClient
from src.cloud_generation_service.llm.pricing import pricing_config
from src.cloud_generation_service.llm.prompt_registry import (
    PROMPT_ID_GENERATION,
    PROMPT_ID_NODE,
    PROMPT_ID_SKELETON,
    PROMPTS,
    prompt_metadata,
)
from src.cloud_generation_service.llm.prompt_templates import build_generation_messages
from src.cloud_generation_service.llm.skeleton_prompt import build_skeleton_messages
from src.cloud_generation_service.llm.tiered_generation import TieredGenerationService
from src.cloud_generation_service.materialization import (
    MaterializationJobRepository,
    MaterializationService,
)
from src.cloud_generation_service.rag.retriever import CurriculumRetriever
from src.cloud_generation_service.validation.schema_validator import SyntacticValidator
from src.shared.models import (
    ArtifactType,
    BloomLevel,
    LearningPathBundle,
    PathSkeleton,
    PlanStatus,
    ReviewAction,
    SubjectArea,
    TargetGradeLevel,
)

OBJECTIVE = (
    "Resolver problemas cotidianos mediante ecuaciones lineales de primer grado aplicando "
    "las propiedades de la igualdad."
)
REQUESTED_TYPES = [
    ArtifactType.THEORETICAL_EXPLANATION,
    ArtifactType.CONTEXTUAL_ANALOGY,
    ArtifactType.WORKED_EXAMPLE,
    ArtifactType.PRACTICE_EXERCISE,
    ArtifactType.FORMATIVE_ASSESSMENT,
]
ACTOR = "manual-eval"
_METRIC_KEYS = (
    "total_tokens_consumed",
    "prompt_tokens",
    "completion_tokens",
    "reasoning_tokens",
    "text_completion_tokens",
    "estimated_cost_usd",
    "total_generation_time_ms",
    "cache_hit_tokens",
    "cache_miss_tokens",
)


def _ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _prompt_audit(messages: List[Dict[str, str]]) -> Dict[str, Any]:
    serialized = json.dumps(messages, ensure_ascii=False)
    return {
        "message_count": len(messages),
        "characters": len(serialized),
        "sha256": hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
    }


def _git_state() -> Dict[str, Any]:
    """Commit y limpieza del árbol para que cada corrida sea reproducible."""
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
        dirty = bool(
            subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
            ).strip()
        )
        return {"commit": commit, "dirty": dirty}
    except Exception:
        return {"commit": None, "dirty": None}


def _exception_payload(exc: Exception) -> Dict[str, Any]:
    """Error estructurado; conserva los errores por intento si el bucle los expone."""
    payload: Dict[str, Any] = {
        "error": f"{type(exc).__name__}: {exc}",
        "traceback": traceback.format_exc(),
    }
    failed = getattr(exc, "failed_attempts", None)
    if failed:
        payload["failed_attempts"] = list(failed)
    return payload


def _cost_breakdown(prompt_tokens: int, completion_tokens: int, descriptor, cache_hit_tokens: int = 0) -> Dict[str, Any]:
    """
    Desglose orientativo entrada/salida con la tarifa de caché del descriptor y, si el proveedor tiene franja
    horaria, a tarifa de punta. El costo registrado (`cost_usd`) suma el de cada llamada con su franja (R7).
    """
    hit = min(cache_hit_tokens, prompt_tokens)
    cached_price = descriptor.cached_input_cost_per_million_usd
    if cached_price is None:
        cached_price = descriptor.input_cost_per_million_usd
    prompt_usd = ((prompt_tokens - hit) * descriptor.input_cost_per_million_usd + hit * cached_price) / 1_000_000
    completion_usd = completion_tokens / 1_000_000 * descriptor.output_cost_per_million_usd
    total = prompt_usd + completion_usd
    return {
        "prompt_usd": round(prompt_usd, 6),
        "completion_usd": round(completion_usd, 6),
        "total_usd": round(total, 6),
        "output_share": round(completion_usd / total, 4) if total else 0.0,
    }


def path_first_pass(skeleton_first: Dict[str, Any]) -> bool:
    """
    Un camino es de primera pasada si el esqueleto y todos los nodos no necesitaron reparación.

    Por nodo cuenta tanto el bucle de reparación (``metrics.regeneration_attempts``) como los reintentos
    del trabajo de materialización (``attempts``): un nodo reparado dentro del bucle conserva
    ``attempts == 1`` y antes se contaba por error como primera pasada. Es la misma regla que el brazo
    one-shot (``regeneration_attempts == 1``).
    """
    skeleton = skeleton_first.get("skeleton") or {}
    materialization = skeleton_first.get("materialization") or {}
    if (skeleton.get("metrics", {}).get("regeneration_attempts") or 0) != 1:
        return False
    if not materialization.get("ok"):
        return False
    nodes = materialization.get("per_node") or []
    return bool(nodes) and all(
        node.get("attempts") == 1 and (node.get("metrics") or {}).get("regeneration_attempts") == 1
        for node in nodes
    )


def _generation_metrics(metrics: Dict[str, Any]) -> Dict[str, Any]:
    summary = {key: metrics.get(key, 0) for key in _METRIC_KEYS}
    summary.update(
        {
            "regeneration_attempts": metrics.get("regeneration_attempts"),
            "validation_passed": metrics.get("validation_passed"),
            "tier_used": metrics.get("tier_used"),
            "model_used": metrics.get("model_used"),
            "prompt_id": metrics.get("prompt_id"),
            "prompt_version": metrics.get("prompt_version"),
            "prompt_sha256": metrics.get("prompt_sha256"),
            "truncated_calls": metrics.get("truncated_calls", 0),
            "params_sent": metrics.get("params_sent"),
            "params_documented_ignored": metrics.get("params_documented_ignored"),
            "reasoning_mode": metrics.get("reasoning_mode"),
            "served_model": metrics.get("served_model"),
            "max_tokens_param": metrics.get("max_tokens_param"),
            "finish_reasons": list(metrics.get("finish_reasons", [])),
            "price_periods": list(metrics.get("price_periods", [])),
            "max_call_completion_tokens": metrics.get("max_call_completion_tokens", 0),
            "validation_warnings": list(metrics.get("validation_warnings", [])),
            "tier_trace": metrics.get("tier_trace", []),
            "failed_attempts": list(metrics.get("failed_attempts", [])),
        }
    )
    return summary


def _structure_summary(plan: PathSkeleton) -> Dict[str, Any]:
    return {
        "plan_id": plan.plan_id,
        "title": plan.curriculum_metadata.title,
        "node_count": len(plan.nodes),
        "edge_count": len(plan.edges),
        "artifact_count": sum(len(node.planned_artifacts) for node in plan.nodes),
        "nodes": [
            {
                "node_id": node.node_id,
                "title": node.title,
                "node_type": node.node_type.value,
                "bloom_level": node.bloom_level.value,
                "concept_key": node.concept_key,
                "mastery_threshold": node.mastery_threshold,
                "artifacts": [
                    {
                        "artifact_id": artifact.artifact_id,
                        "artifact_type": artifact.artifact_type.value,
                        "purpose": artifact.purpose,
                    }
                    for artifact in node.planned_artifacts
                ],
            }
            for node in plan.nodes
        ],
        "edges": [
            {
                "source": edge.source_node_id,
                "target": edge.target_node_id,
                "type": edge.edge_type.value,
            }
            for edge in plan.edges
        ],
        "rag_source_references": list(plan.curriculum_metadata.rag_source_references),
    }


def _bundle_summary(bundle: LearningPathBundle) -> Dict[str, Any]:
    artifacts = [artifact for node in bundle.nodes for artifact in node.artifacts]
    return {
        "bundle_id": bundle.bundle_id,
        "version": bundle.version,
        "node_count": len(bundle.nodes),
        "edge_count": len(bundle.edges),
        "artifact_count": len(artifacts),
        "artifact_types": sorted({artifact.artifact_type.value for artifact in artifacts}),
        "word_count": sum(
            len(artifact.content_payload.text_content.split()) for artifact in artifacts
        ),
        "nodes": [
            {
                "node_id": node.node_id,
                "title": node.title,
                "bloom_level": node.bloom_level.value,
                "concept_key": node.concept_key,
                "artifacts": [
                    {
                        "artifact_id": artifact.artifact_id,
                        "artifact_type": artifact.artifact_type.value,
                        "characters": len(artifact.content_payload.text_content),
                    }
                    for artifact in node.artifacts
                ],
            }
            for node in bundle.nodes
        ],
        "edges": [
            {
                "source": edge.source_node_id,
                "target": edge.target_node_id,
                "type": edge.edge_type.value,
            }
            for edge in bundle.edges
        ],
    }


def _artifact_samples(bundle: LearningPathBundle, limit: int = 3, chars: int = 700) -> List[Dict[str, Any]]:
    samples: List[Dict[str, Any]] = []
    for node in bundle.nodes:
        for artifact in node.artifacts:
            if len(samples) >= limit:
                return samples
            text = artifact.content_payload.text_content.strip()
            samples.append(
                {
                    "node_id": node.node_id,
                    "artifact_id": artifact.artifact_id,
                    "artifact_type": artifact.artifact_type.value,
                    "excerpt": text[:chars],
                }
            )
    return samples


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-záéíóúñ0-9]+", text.lower()))


def _duplicate_metrics(bundle: LearningPathBundle) -> Dict[str, Any]:
    """Similitud Jaccard exploratoria entre artefactos; no sustituye una revisión pedagógica."""
    texts = [
        artifact.content_payload.text_content
        for node in bundle.nodes
        for artifact in node.artifacts
    ]
    scores: List[float] = []
    for left, right in itertools.combinations(texts, 2):
        a, b = _tokens(left), _tokens(right)
        if not a or not b:
            continue
        scores.append(len(a & b) / len(a | b))
    high = [score for score in scores if score >= 0.5]
    return {
        "pair_count": len(scores),
        "mean_jaccard": round(sum(scores) / len(scores), 4) if scores else 0.0,
        "max_jaccard": round(max(scores), 4) if scores else 0.0,
        "pairs_over_0_5": len(high),
        "pairs_over_0_5_rate": round(len(high) / len(scores), 4) if scores else 0.0,
        "note": "Métrica exploratoria: Jaccard de tokens sobre el texto de los artefactos.",
    }


class TimedGenerator:
    """Envuelve el generador real para medir la llamada por nodo y auditar sus prompts."""

    def __init__(self, inner: TieredGenerationService):
        self.inner = inner
        self.node_wall_ms: Dict[str, int] = {}
        self.prompt_audits: Dict[str, Dict[str, Any]] = {}

    def generate_node_artifacts(
        self, messages, *, plan, node_id, model_preference=None, max_retries=3, prompt_version=None
    ):
        self.prompt_audits[node_id] = _prompt_audit(messages)
        started = time.perf_counter()
        payload, metrics = self.inner.generate_node_artifacts(
            messages,
            plan=plan,
            node_id=node_id,
            model_preference=model_preference,
            max_retries=max_retries,
            prompt_version=prompt_version,
        )
        self.node_wall_ms[node_id] = self.node_wall_ms.get(node_id, 0) + _ms(started)
        return payload, metrics


# Campos de uso que se suman por llamada en ``failed_arm_usage``.
USAGE_FIELDS = (
    "prompt_tokens",
    "completion_tokens",
    "reasoning_tokens",
    "total_tokens",
    "cache_hit_tokens",
    "cache_miss_tokens",
)


class UsageLedger:
    """
    Registro de cada llamada al cliente de texto, etiquetada con el brazo en curso (``arm``).

    El generador del servicio descarta los intentos de un brazo que termina en fallo (el enrutador de niveles solo
    conserva el tipo de la excepción), así que el arnés los cuenta en el cliente. Solo se usa para describir un
    brazo fallido; los brazos exitosos siguen informando sus métricas como siempre.
    """

    def __init__(self) -> None:
        self.arm: Optional[str] = None
        self.calls: List[Dict[str, Any]] = []

    def record(
        self, metrics: Optional[Dict[str, Any]], *, malformed: bool = False, error: Optional[str] = None
    ) -> None:
        entry: Dict[str, Any] = {"arm": self.arm, "malformed": malformed, "error": error}
        for field in USAGE_FIELDS:
            entry[field] = int((metrics or {}).get(field, 0) or 0)
        entry["estimated_cost_usd"] = float((metrics or {}).get("estimated_cost_usd", 0) or 0)
        self.calls.append(entry)

    def usage(self, arm: str) -> Dict[str, Any]:
        """Suma de las llamadas de ``arm``: *tokens*, costo con la tarifa del cliente y errores que propagaron."""
        calls = [call for call in self.calls if call["arm"] == arm]
        usage: Dict[str, Any] = {"calls": len(calls)}
        for field in USAGE_FIELDS:
            usage[field] = sum(call[field] for call in calls)
        usage["estimated_cost_usd"] = round(sum(call["estimated_cost_usd"] for call in calls), 6)
        usage["malformed_responses"] = sum(1 for call in calls if call["malformed"])
        usage["call_errors"] = [call["error"] for call in calls if call["error"]]
        usage["note"] = (
            "Todas las llamadas del brazo fallido, reparaciones incluidas; costo con la tarifa del cliente "
            "(estimated_cost_usd) y tokens para el costo sin descuento por caché (adenda B, §12.6)."
        )
        return usage


class RecordingTextClient:
    """
    Envoltorio transparente del cliente de texto: delega todo y anota cada ``invoke_structured_generation`` en el
    registro, también las respuestas mal formadas (que el bucle repara) y las excepciones que propagan (transporte,
    límite de tasa). Devuelve exactamente lo mismo que el cliente envuelto.
    """

    def __init__(self, inner: Any, ledger: UsageLedger) -> None:
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_ledger", ledger)

    def __getattr__(self, name: str) -> Any:
        return getattr(object.__getattribute__(self, "_inner"), name)

    def __setattr__(self, name: str, value: Any) -> None:
        setattr(object.__getattribute__(self, "_inner"), name, value)

    def invoke_structured_generation(self, messages):
        inner = object.__getattribute__(self, "_inner")
        ledger = object.__getattribute__(self, "_ledger")
        try:
            payload, metrics = inner.invoke_structured_generation(messages)
        except MalformedStructuredResponseError as exc:
            ledger.record(getattr(exc, "metrics", None), malformed=True)
            raise
        except Exception as exc:
            ledger.record(None, error=f"{type(exc).__name__}: {str(exc)[:500]}")
            raise
        ledger.record(metrics)
        return payload, metrics


def attach_failed_arm_usage(results: Dict[str, Any], ledger: UsageLedger) -> None:
    """
    Añade ``failed_arm_usage`` al bloque de cada brazo que terminó en fallo (``ok`` falso). Un brazo exitoso u omitido
    (``ok`` verdadero o ``None``) no se toca, así que su ``results.json`` queda igual que antes.
    """
    for arm, key in (("skeleton_first", "skeleton_first"), ("one_shot", "baseline")):
        block = results.get(key)
        if isinstance(block, dict) and block.get("ok") is False:
            block["failed_arm_usage"] = ledger.usage(arm)


def _cloud_descriptor(model: Optional[str] = None):
    """Descriptor del modelo cloud evaluado (``None`` = modelo por defecto del catálogo)."""
    return ModelCatalog.from_settings(settings).resolve_cloud(model)


def _evaluation_catalog(model: Optional[str] = None) -> ModelCatalog:
    """Catálogo configurado cuyo modelo por defecto es el evaluado: toda llamada sin preferencia lo usa."""
    catalog = ModelCatalog.from_settings(settings)
    return ModelCatalog(catalog.list(), catalog.resolve_cloud(model).model_id)


def _build_generator(
    model: Optional[str] = None, ledger: Optional[UsageLedger] = None
) -> TieredGenerationService:
    """
    Generador real que no imprime los prompts completos en consola (solo se auditan).

    El nivel BACK queda desactivado: en una evaluación solo responde el modelo cloud evaluado. Con ``ledger``,
    cada cliente se envuelve en ``RecordingTextClient`` para contar las llamadas de un brazo fallido.
    """
    catalog = _evaluation_catalog(model)

    def cloud_factory(model_id: Optional[str] = None):
        client = build_text_client(catalog.resolve_cloud(model_id))
        # Los clientes compatibles OpenAI imprimen el prompt; Gemini no imprime y no tiene el hook.
        if hasattr(client, "_print_messages_to_console"):
            client._print_messages_to_console = lambda messages: None
        if ledger is not None:
            return RecordingTextClient(client, ledger)
        return client

    return TieredGenerationService(
        catalog=catalog,
        back_client_factory=lambda: UnavailableTextClient(),
        cloud_client_factory=cloud_factory,
    )


def _request_payload(args: argparse.Namespace) -> Dict[str, Any]:
    return {
        "subject": args.subject,
        "grade_level": args.grade,
        "learning_objective": args.objective,
        "bloom_target": args.bloom,
        "model_preference": None,
        "reference_material_ids": [],
        "reviewer_ids": [ACTOR],
        "requested_artifact_types": [artifact.value for artifact in REQUESTED_TYPES],
    }


def _run_skeleton_phase(generator, rag_context, request):
    messages = build_skeleton_messages(
        subject=request["subject"],
        grade_level=request["grade_level"],
        learning_objective=request["learning_objective"],
        bloom_target=request["bloom_target"],
        rag_context=rag_context,
        teacher_reference_text="",
        requested_artifact_types=request["requested_artifact_types"],
        prompt_version=settings.skeleton_prompt_version,
    )
    started = time.perf_counter()
    skeleton, metrics = generator.generate_skeleton(
        messages,
        None,
        request=request,
        rag_context=rag_context,
        max_retries=settings.max_regeneration_retries,
        prompt_version=settings.skeleton_prompt_version,
    )
    wall_ms = _ms(started)
    return {
        "ok": True,
        "wall_ms": wall_ms,
        "prompt": _prompt_audit(messages),
        "metrics": _generation_metrics(metrics),
        "structure": _structure_summary(skeleton),
    }, skeleton, metrics


def _run_materialization_phase(
    *, timed, retriever, tmp_dir: Path, plan_service, review_service
):
    materials = MaterialStore(tmp_dir / "materials", max_upload_mb=1)
    jobs = MaterializationJobRepository(tmp_dir / "plans")
    service = MaterializationService(
        plan_service=plan_service,
        review_service=review_service,
        generator=timed,
        job_repository=jobs,
        retriever=retriever,
        materials=materials,
    )
    started = time.perf_counter()
    job = service.start(plan_service_draft_id(plan_service))
    completed = service.run(job.plan_id, job.job_id)
    wall_ms = _ms(started)

    draft = review_service.repo.get(completed.draft_id) if completed.draft_id else None
    approval = None
    if draft is not None:
        approval_started = time.perf_counter()
        try:
            approved = review_service.review(draft.draft_id, ACTOR, ReviewAction.APPROVE)
            approval = {
                "ok": True,
                "wall_ms": _ms(approval_started),
                "status": approved.status.value,
                "published_sha256": approved.published_sha256,
            }
        except Exception as exc:  # la aprobación puede bloquearse por video sin subir
            approval = {
                "ok": False,
                "wall_ms": _ms(approval_started),
                "error": f"{type(exc).__name__}: {exc}",
            }

    per_node = []
    for node_id in completed.order:
        state = completed.nodes[node_id]
        metrics = state.metrics or {}
        continuity = metrics.get("continuity", {})
        per_node.append(
            {
                "node_id": node_id,
                "status": state.status.value,
                "attempts": state.attempts,
                "artifacts": [artifact.artifact_id for artifact in state.artifacts],
                "wall_ms": timed.node_wall_ms.get(node_id, 0),
                "prompt": timed.prompt_audits.get(node_id),
                "metrics": _generation_metrics(metrics),
                "continuity": continuity,
                "error": state.error,
            }
        )

    return {
        "ok": completed.status.value == "COMPLETED",
        "wall_ms": wall_ms,
        "job_id": completed.job_id,
        "status": completed.status.value,
        "error": completed.error,
        "totals": completed.totals.model_dump(),
        "per_node": per_node,
        "draft": {
            "draft_id": draft.draft_id if draft else None,
            "status": draft.status.value if draft else None,
            "source_plan_id": draft.source_plan_id if draft else None,
            "bundle": _bundle_summary(draft.bundle) if draft else None,
            "duplicate_metrics": _duplicate_metrics(draft.bundle) if draft else None,
            "samples": _artifact_samples(draft.bundle) if draft else [],
        },
        "approval": approval,
        # Contenido completo para la evaluación semántica; `main` lo escribe aparte y lo quita de results.json.
        "_bundle_payload": draft.bundle.model_dump(mode="json") if draft else None,
    }


def plan_service_draft_id(plan_service) -> str:
    """El plan recién creado es el único del repositorio temporal."""
    plans = plan_service.repo.list()
    if len(plans) != 1:
        raise RuntimeError(f"Se esperaba un único plan en el repositorio temporal; hay {len(plans)}.")
    return plans[0].plan_id


def _run_baseline_phase(generator, rag_context, request):
    messages = build_generation_messages(
        subject=request["subject"],
        grade_level=request["grade_level"],
        learning_objective=request["learning_objective"],
        bloom_target=request["bloom_target"],
        rag_context=rag_context,
        requested_artifact_types=request["requested_artifact_types"],
        prompt_version=settings.generation_prompt_version,
    )
    started = time.perf_counter()
    bundle, metrics = generator.generate_bundle(messages, None, prompt_version=settings.generation_prompt_version)
    wall_ms = _ms(started)
    is_valid, _, errors = SyntacticValidator().validate_payload(bundle.model_dump(mode="json"))
    return {
        "ok": is_valid,
        "wall_ms": wall_ms,
        "prompt": _prompt_audit(messages),
        "metrics": _generation_metrics(metrics),
        "bundle": _bundle_summary(bundle),
        "schema_errors": errors,
        "duplicate_metrics": _duplicate_metrics(bundle),
        "samples": _artifact_samples(bundle),
        "_bundle_payload": bundle.model_dump(mode="json"),
    }


def _write_payload(output_dir: Path, name: str, payload: Any) -> Dict[str, Any]:
    """Escribe un JSON de contenido junto a results.json y devuelve su nombre y SHA-256."""
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    (output_dir / name).write_text(text, encoding="utf-8")
    return {"file": name, "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def persist_content(results: Dict[str, Any], rag_context: Dict[str, Any], output_dir: Path) -> Dict[str, Any]:
    """
    Separa el contenido completo de cada brazo y el contexto RAG en archivos propios.

    El juez (R3) y la evaluación de expertos necesitan el texto íntegro de los artefactos, que el
    resumen de ``results.json`` no conserva. Quita las cargas internas ``_bundle_payload`` del resultado.
    """
    files: Dict[str, Any] = {"rag_context": _write_payload(output_dir, "rag_context.json", rag_context)}
    materialization = (results.get("skeleton_first") or {}).get("materialization") or {}
    payload = materialization.pop("_bundle_payload", None)
    if payload is not None:
        files["skeleton_first"] = _write_payload(output_dir, "bundle_skeleton_first.json", payload)
    baseline_payload = (results.get("baseline") or {}).pop("_bundle_payload", None)
    if baseline_payload is not None:
        files["one_shot"] = _write_payload(output_dir, "bundle_one_shot.json", baseline_payload)
    return files


def _verified_count(metrics: Dict[str, Any]) -> int:
    return 1 if metrics.get("validation_passed") else 0


def _skeleton_first_summary(skeleton_first: Dict[str, Any], descriptor) -> Dict[str, Any]:
    """Métricas del camino esqueleto-primero completo; requiere que la materialización haya terminado."""
    skeleton = skeleton_first["skeleton"]["metrics"]
    materialization = skeleton_first["materialization"]
    totals = materialization["totals"]
    nodes = materialization["per_node"]
    bundle = materialization["draft"]["bundle"] or {}

    sf_words = bundle.get("word_count", 0)
    sf_artifacts = bundle.get("artifact_count", 0)
    sf_cost = round(skeleton["estimated_cost_usd"] + totals["estimated_cost_usd"], 6)
    sf_prompt = skeleton["prompt_tokens"] + totals["prompt_tokens"]
    sf_completion = skeleton["completion_tokens"] + totals["completion_tokens"]
    sf = {
        "tokens": skeleton["total_tokens_consumed"] + totals["total_tokens"],
        "prompt_tokens": sf_prompt,
        "completion_tokens": sf_completion,
        "reasoning_tokens": skeleton["reasoning_tokens"] + totals["reasoning_tokens"],
        "cost_usd": sf_cost,
        "cost_breakdown": _cost_breakdown(
            sf_prompt, sf_completion, descriptor, skeleton["cache_hit_tokens"] + totals["cache_hit_tokens"]
        ),
        "generation_ms": skeleton["total_generation_time_ms"] + totals["total_generation_time_ms"],
        "wall_ms": skeleton_first["skeleton"]["wall_ms"] + materialization["wall_ms"],
        "attempts": (skeleton["regeneration_attempts"] or 0) + totals["attempts"],
        "path_first_pass": path_first_pass(skeleton_first),
        "cache_hit_tokens": skeleton["cache_hit_tokens"] + totals["cache_hit_tokens"],
        "cache_miss_tokens": skeleton["cache_miss_tokens"] + totals["cache_miss_tokens"],
        "node_count": skeleton_first["skeleton"]["structure"]["node_count"],
        "artifact_count": sf_artifacts,
        "words": sf_words,
        "words_per_artifact": round(sf_words / sf_artifacts, 1) if sf_artifacts else 0,
        "cost_per_artifact": round(sf_cost / sf_artifacts, 6) if sf_artifacts else None,
        "cost_per_1k_words": round(sf_cost / sf_words * 1000, 6) if sf_words else None,
        "avg_node_ms": round(
            sum(node["metrics"]["total_generation_time_ms"] for node in nodes) / len(nodes), 1
        )
        if nodes
        else 0,
        # SM-D3: respuestas cortadas por la cota de salida (también cuentan como intentos fallidos).
        "truncated_calls": (skeleton.get("truncated_calls") or 0)
        + sum((node.get("metrics") or {}).get("truncated_calls") or 0 for node in nodes),
        # SM-S1: petición síncrona más lenta (plan y nodo) frente a RNF-02.
        "skeleton_wall_ms": skeleton_first["skeleton"]["wall_ms"],
        "slowest_node_ms": max((node.get("wall_ms") or 0 for node in nodes), default=0),
    }
    return sf


def _comparison(
    skeleton_first: Dict[str, Any], baseline: Dict[str, Any], descriptor, *, arms: str = "both"
) -> Dict[str, Any]:
    if arms == "skeleton_first":
        if not skeleton_first.get("ok"):
            return {"available": False, "reason": "El camino esqueleto-primero no terminó correctamente."}
        return {
            "available": True,
            "skeleton_first": _skeleton_first_summary(skeleton_first, descriptor),
            "one_shot": None,
            "ratios": None,
        }
    if not skeleton_first.get("ok") or not baseline.get("ok"):
        return {"available": False, "reason": "Alguna fase no terminó correctamente."}

    sf = _skeleton_first_summary(skeleton_first, descriptor)
    one = baseline["metrics"]
    one_bundle = baseline["bundle"]
    one_words = one_bundle.get("word_count", 0)
    one_artifacts = one_bundle.get("artifact_count", 0)
    one_cost = one["estimated_cost_usd"]
    one_shot = {
        "tokens": one["total_tokens_consumed"],
        "prompt_tokens": one["prompt_tokens"],
        "completion_tokens": one["completion_tokens"],
        "reasoning_tokens": one["reasoning_tokens"],
        "cost_usd": one_cost,
        "cost_breakdown": _cost_breakdown(one["prompt_tokens"], one["completion_tokens"], descriptor, one["cache_hit_tokens"]),
        "generation_ms": one["total_generation_time_ms"],
        "wall_ms": baseline["wall_ms"],
        "attempts": one["regeneration_attempts"] or 0,
        "path_first_pass": (one["regeneration_attempts"] or 0) == 1
        and bool(one.get("validation_passed")),
        "cache_hit_tokens": one["cache_hit_tokens"],
        "cache_miss_tokens": one["cache_miss_tokens"],
        "node_count": one_bundle["node_count"],
        "artifact_count": one_artifacts,
        "words": one_words,
        "words_per_artifact": round(one_words / one_artifacts, 1) if one_artifacts else 0,
        "cost_per_artifact": round(one_cost / one_artifacts, 6) if one_artifacts else None,
        "cost_per_1k_words": round(one_cost / one_words * 1000, 6) if one_words else None,
    }
    ratios = {}
    for key in ("tokens", "cost_usd", "generation_ms", "wall_ms", "cost_per_1k_words", "cost_per_artifact"):
        base = one_shot.get(key)
        ratios[key] = round(sf[key] / base, 4) if base and sf.get(key) is not None else None
    return {
        "available": True,
        "skeleton_first": sf,
        "one_shot": one_shot,
        "ratios": ratios,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / ".." / ".." / "data" / "results" / f"skeleton_first_manual_{datetime.now():%Y%m%dT%H%M%S}",
        help="Directorio donde se guarda results.json.",
    )
    parser.add_argument("--objective-id", default="math-linear-equations-9no")
    parser.add_argument("--objective", default=OBJECTIVE)
    parser.add_argument("--subject", default=SubjectArea.MATHEMATICS.value)
    parser.add_argument("--grade", default=TargetGradeLevel.EGB_SUPERIOR_9NO.value)
    parser.add_argument("--bloom", default=BloomLevel.APPLY.value)
    parser.add_argument(
        "--cache-state",
        choices=["cold", "warm", "unknown", "cold_expected", "warm_expected"],
        default="unknown",
        help="Estado de caché esperado para esta corrida (se registra, no se controla).",
    )
    parser.add_argument("--run-index", type=int, default=1)
    parser.add_argument(
        "--model",
        default=None,
        help="ID del catálogo del modelo evaluado (proveedor:modelo); por defecto, el modelo del catálogo.",
    )
    parser.add_argument(
        "--arms",
        choices=["both", "skeleton_first"],
        default="both",
        help="«both» ejecuta el par A/B; «skeleton_first» solo el camino esqueleto-primero (SM-D1).",
    )
    parser.add_argument(
        "--arm-order",
        choices=["skeleton_first", "baseline_first"],
        default="skeleton_first",
        help="Orden de los brazos dentro del par; el runner A/B lo contrabalancea.",
    )
    args = parser.parse_args()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        descriptor = _cloud_descriptor(args.model)
    except ValueError as exc:
        print(f"Modelo no válido: {exc}", file=sys.stderr)
        return 2
    if not descriptor.api_key:
        print(
            f"El proveedor del modelo {descriptor.model_id} no tiene clave configurada; "
            "no se puede ejecutar la evaluación.",
            file=sys.stderr,
        )
        return 2

    request = _request_payload(args)
    results: Dict[str, Any] = {
        "run_id": output_dir.name,
        "started_at": _now(),
        "config": {
            "objective_id": args.objective_id,
            "objective": request["learning_objective"],
            "subject": request["subject"],
            "grade_level": request["grade_level"],
            "bloom_target": request["bloom_target"],
            "requested_artifact_types": request["requested_artifact_types"],
            "run_index": args.run_index,
            "cache_state": args.cache_state,
            "arm_order": args.arm_order,
            "arms": args.arms,
            "code": _git_state(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "model": descriptor.model_id,
            "provider": descriptor.provider.value,
            "base_url": descriptor.base_url,
            "temperature": settings.temperature,
            # SM-D8: con `false` no se envía muestreo; lo enviado y lo ignorado queda en cada llamada.
            "send_sampling_params": settings.send_sampling_params,
            "ignored_sampling_params": list(descriptor.ignored_sampling_params),
            "reasoning_mode": descriptor.reasoning_mode,
            "max_regeneration_retries": settings.max_regeneration_retries,
            "max_tokens": settings.llm_max_tokens,
            # SM-D3: cota explícita por tipo de llamada (vacía = la global).
            "max_tokens_by_call": {
                "skeleton": settings.max_tokens_for("skeleton"),
                "node": settings.max_tokens_for("node"),
            },
            "input_cost_per_million_usd": descriptor.input_cost_per_million_usd,
            "output_cost_per_million_usd": descriptor.output_cost_per_million_usd,
            **pricing_config(descriptor),
            "back_tier_configured": bool(settings.back_llm_base_url and settings.back_llm_model),
            "back_tier_used": False,
            "prompt_versions": {
                "skeleton": settings.skeleton_prompt_version,
                "node": settings.node_prompt_version,
                "one_shot": settings.generation_prompt_version,
            },
            # Versión y huella de cada prompt registrado (docs/04_llm_contracts/prompt_registry.json).
            "prompt_registry": {
                prompt_id: prompt_metadata(
                    prompt_id,
                    {
                        PROMPT_ID_NODE: settings.node_prompt_version,
                        PROMPT_ID_SKELETON: settings.skeleton_prompt_version,
                        PROMPT_ID_GENERATION: settings.generation_prompt_version,
                    }.get(prompt_id),
                )
                for prompt_id in PROMPTS
            },
            "pricing_note": (
                "Costo orientativo del modelo: "
                f"${descriptor.input_cost_per_million_usd}/M tokens de entrada y "
                f"${descriptor.output_cost_per_million_usd}/M de salida"
                + (" (tarifa de punta; ver off_peak)" if descriptor.off_peak else "")
                + "."
            ),
        },
    }

    retriever = CurriculumRetriever()
    rag_context = retriever.retrieve_context(
        request["learning_objective"],
        top_k=3,
        subject=request["subject"],
        grade_level=request["grade_level"],
    )
    results["rag"] = {
        "fragment_count": len(rag_context["retrieved_fragments"]),
        "fragments": [
            {
                "curriculum_standard_code": fragment.get("curriculum_standard_code"),
                "official_source": fragment.get("official_source"),
                "relevance_score": fragment.get("relevance_score"),
                "documented_misconceptions": fragment.get("documented_misconceptions", []),
                "content_text": fragment.get("content_text", "")[:500],
            }
            for fragment in rag_context["retrieved_fragments"]
        ],
    }

    ledger = UsageLedger()
    generator = _build_generator(descriptor.model_id, ledger)
    label = descriptor.display_name

    # ---------------------------------------------------------------- esqueleto y plan
    print(f"[1/4] Generando esqueleto con {label}...", flush=True)
    ledger.arm = "skeleton_first"
    skeleton_phase: Dict[str, Any]
    skeleton = None
    try:
        phase, skeleton, _ = _run_skeleton_phase(generator, rag_context, request)
        skeleton_phase = {"ok": True, **{k: v for k, v in phase.items() if k != "ok"}}
        print(
            f"      ok: {phase['structure']['node_count']} nodos, {phase['structure']['edge_count']} aristas, "
            f"{phase['metrics']['total_tokens_consumed']} tokens, {phase['wall_ms']} ms",
            flush=True,
        )
    except Exception as exc:
        skeleton_phase = {"ok": False, **_exception_payload(exc)}
        print(f"      ERROR: {skeleton_phase['error']}", file=sys.stderr, flush=True)
    results["skeleton"] = skeleton_phase
    results["skeleton_first"] = {"ok": False}
    results["baseline"] = {"ok": False}

    def run_baseline() -> None:
        print(f"[3/4] Generando baseline one-shot con {label}...", flush=True)
        ledger.arm = "one_shot"
        try:
            baseline = _run_baseline_phase(generator, rag_context, request)
            results["baseline"] = baseline
            print(
                f"      ok: {baseline['bundle']['node_count']} nodos, "
                f"{baseline['metrics']['total_tokens_consumed']} tokens, {baseline['wall_ms']} ms",
                flush=True,
            )
        except Exception as exc:
            results["baseline"] = {"ok": False, **_exception_payload(exc)}
            print(f"      ERROR: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)

    if args.arms == "both" and args.arm_order == "baseline_first":
        run_baseline()

    if skeleton is not None:
        with tempfile.TemporaryDirectory(prefix="skeleton_first_eval_") as tmp:
            tmp_dir = Path(tmp)
            plan_service = PlanReviewService(repository=PlanDraftRepository(tmp_dir / "plans"))
            materials = MaterialStore(tmp_dir / "materials", max_upload_mb=1)
            review_service = ReviewService(
                DraftRepository(tmp_dir / "drafts"),
                materials,
                bundles_dir=tmp_dir / "bundles",
            )
            timed = TimedGenerator(generator)

            print("[2/4] Aprobando el plan y materializando nodos...", flush=True)
            ledger.arm = "skeleton_first"
            try:
                created = plan_service.create_plan_draft(
                    owner_id=ACTOR,
                    plan=skeleton,
                    generation_request=request,
                    generation_metrics=skeleton_phase["metrics"],
                    assigned_reviewer_ids=[ACTOR],
                )
                plan_service.review(created.plan_id, ACTOR, ReviewAction.APPROVE)
                materialization = _run_materialization_phase(
                    timed=timed,
                    retriever=retriever,
                    tmp_dir=tmp_dir,
                    plan_service=plan_service,
                    review_service=review_service,
                )
                results["skeleton_first"] = {
                    "ok": materialization["ok"],
                    "plan_status": PlanStatus.MATERIALIZED.value
                    if materialization["ok"]
                    else PlanStatus.MATERIALIZATION_FAILED.value,
                    "skeleton": skeleton_phase,
                    "materialization": materialization,
                }
                print(
                    f"      materialización: {materialization['status']}, "
                    f"{materialization['totals']['total_tokens']} tokens, "
                    f"{materialization['wall_ms']} ms",
                    flush=True,
                )
            except Exception as exc:
                results["skeleton_first"] = {
                    "ok": False,
                    "skeleton": skeleton_phase,
                    **_exception_payload(exc),
                }
                print(f"      ERROR: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)

    # ---------------------------------------------------------------- baseline one-shot
    if args.arms == "both" and args.arm_order != "baseline_first":
        run_baseline()

    # ---------------------------------------------------------------- comparación y salida
    if args.arms == "skeleton_first":
        results["baseline"] = {"ok": None, "skipped": True}
    attach_failed_arm_usage(results, ledger)
    results["comparison"] = _comparison(
        results["skeleton_first"], results["baseline"], descriptor, arms=args.arms
    )
    results["finished_at"] = _now()

    results["artifacts_files"] = persist_content(results, rag_context, output_dir)
    output_file = output_dir / "results.json"
    output_file.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    print("[4/4] Resultados guardados en", output_file, flush=True)
    summary = {
        "skeleton_first_ok": results["skeleton_first"].get("ok"),
        "baseline_ok": results["baseline"].get("ok"),
        "comparison": results["comparison"].get("ratios") if results["comparison"].get("available") else None,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)

    everything_ok = results["skeleton_first"].get("ok") and (
        args.arms == "skeleton_first" or results["baseline"].get("ok")
    )
    return 0 if everything_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

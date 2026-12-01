"""Utilidades compartidas por las pruebas de materialización (sin llamadas reales al LLM)."""

from types import SimpleNamespace
from typing import Dict, Optional

from src.cloud_generation_service.governance import (
    DraftRepository,
    MaterialStore,
    PlanDraftRepository,
    PlanReviewService,
    ReviewService,
)
from src.cloud_generation_service.materialization import (
    MaterializationJobRepository,
    MaterializationService,
)
from src.shared.models import (
    ArtifactPayload,
    ArtifactType,
    AssessmentOption,
    AssessmentRubric,
    EducationalArtifact,
    NodeArtifactsPayload,
    PathSkeleton,
    PlanStatus,
)

REQUEST = {
    "subject": "MATHEMATICS",
    "grade_level": "EGB_SUPERIOR_9NO",
    "learning_objective": (
        "Resolver problemas cotidianos mediante ecuaciones lineales aplicando "
        "propiedades de la igualdad."
    ),
    "bloom_target": "APPLY",
    "requested_artifact_types": [artifact.value for artifact in ArtifactType],
}


class FakeRetriever:
    def retrieve_context(self, query: str, top_k: int = 3, **kwargs):
        return {
            "query_objective": query,
            "retrieved_fragments": [
                {
                    "curriculum_standard_code": "M.4.1.20",
                    "official_source": "Currículo MINEDUC",
                    "content_text": "Resolver ecuaciones lineales aplicando propiedades de la igualdad.",
                    "documented_misconceptions": ["Operar solo en un lado de la igualdad."],
                }
            ][:top_k],
        }


def artifact_for(artifact_id: str, artifact_type: ArtifactType) -> EducationalArtifact:
    payload_kwargs = {
        "text_content": f"Contenido materializado para {artifact_id} con suficiente detalle pedagógico.",
    }
    if artifact_type in {ArtifactType.PRACTICE_EXERCISE, ArtifactType.FORMATIVE_ASSESSMENT}:
        payload_kwargs["hints"] = ["Aplica la propiedad de la igualdad en ambos lados."]
    if artifact_type == ArtifactType.FORMATIVE_ASSESSMENT:
        payload_kwargs["assessment_rubric"] = AssessmentRubric(
            question_prompt="¿Cuál es el valor correcto de x?",
            options=[
                AssessmentOption(
                    option_id="opt_ok",
                    text="x = 5",
                    is_correct=True,
                    pedagogical_explanation="Correcto: se aplicó la operación inversa en ambos lados.",
                ),
                AssessmentOption(
                    option_id="opt_bad",
                    text="x = 9",
                    is_correct=False,
                    pedagogical_explanation="Error al sumar en lugar de restar en ambos lados.",
                    misconception_type="SIGN_CHANGE_TRANSPOSITION_ERROR",
                ),
            ],
        )
    return EducationalArtifact(
        artifact_id=artifact_id,
        artifact_type=artifact_type,
        content_payload=ArtifactPayload(**payload_kwargs),
    )


def payload_for(plan: PathSkeleton, node_id: str) -> NodeArtifactsPayload:
    node = next(item for item in plan.nodes if item.node_id == node_id)
    return NodeArtifactsPayload(
        node_id=node_id,
        artifacts=[
            artifact_for(planned.artifact_id, planned.artifact_type)
            for planned in node.planned_artifacts
        ],
    )


class FakeGenerator:
    """Devuelve payloads válidos y permite inyectar fallos por nodo."""

    def __init__(self, failures: Optional[Dict[str, int]] = None):
        self.failures = dict(failures or {})
        self.calls = []
        self.message_batches = []

    def generate_node_artifacts(
        self,
        messages,
        *,
        plan,
        node_id,
        model_preference=None,
        max_retries=3,
        prompt_version=None,
    ):
        self.calls.append(node_id)
        self.message_batches.append(messages)
        if self.failures.get(node_id, 0) > 0:
            self.failures[node_id] -= 1
            raise RuntimeError(f"fallo simulado en {node_id}")
        return payload_for(plan, node_id), {
            "node_id": node_id,
            "prompt_version": prompt_version or "node-v5",
            "total_tokens_consumed": 10,
            "prompt_tokens": 8,
            "completion_tokens": 2,
            "reasoning_tokens": 1,
            "text_completion_tokens": 1,
            "estimated_cost_usd": 0.000123,
            "cache_hit_tokens": 6,
            "cache_miss_tokens": 2,
            "total_generation_time_ms": 5,
            "model_used": "fake-node-model",
            "tier_used": "BACK",
        }


def make_env(
    tmp_path,
    plan: PathSkeleton,
    *,
    status: PlanStatus = PlanStatus.PLAN_APPROVED,
    failures: Optional[Dict[str, int]] = None,
    request: Optional[Dict[str, object]] = None,
):
    """Crea un entorno aislado con repositorios temporales y un generador falso."""
    plans_dir = tmp_path / "plans"
    materials = MaterialStore(tmp_path / "materials", max_upload_mb=1)
    plan_service = PlanReviewService(repository=PlanDraftRepository(plans_dir))
    plan_draft = plan_service.create_plan_draft(
        owner_id="doc_1",
        plan=plan,
        generation_request={**(request or REQUEST), "model_preference": "fake-node-model"},
        generation_metrics={"model_used": "fake-skeleton-model"},
        assigned_reviewer_ids=["reviewer-1"],
    )
    plan_draft.status = status
    plan_service.repo.save(plan_draft)

    review_service = ReviewService(
        DraftRepository(tmp_path / "drafts"),
        materials,
        bundles_dir=tmp_path / "bundles",
    )
    jobs = MaterializationJobRepository(plans_dir)
    generator = FakeGenerator(failures)
    service = MaterializationService(
        plan_service=plan_service,
        review_service=review_service,
        generator=generator,
        job_repository=jobs,
        retriever=FakeRetriever(),
        materials=materials,
    )
    return SimpleNamespace(
        service=service,
        plan_service=plan_service,
        plan_draft=plan_draft,
        review_service=review_service,
        jobs=jobs,
        generator=generator,
        materials=materials,
        plans_dir=plans_dir,
    )

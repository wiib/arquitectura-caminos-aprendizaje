"""
Prueba E2E del pipeline esqueleto-primero:

plan aprobado -> materialización por nodo -> borrador en revisión -> aprobación -> bundle
empaquetado con SHA-256 verificable.

El generador y el recuperador son dobles de prueba: no se realizan llamadas reales al LLM. El
esqueleto de partida es el fixture canónico normalizado de la fase 1; la generación de esqueletos
tiene su propia cobertura en ``tests/unit/test_skeleton_generation.py``.
"""

import zipfile

from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
from src.cloud_generation_service.validation.schema_validator import SyntacticValidator
from src.cloud_generation_service.materialization import MaterializationJobStatus
from src.shared.models import ArtifactType, PlanStatus, ReviewAction, ReviewStatus

from materialization_test_helpers import REQUEST, make_env


def _plan_without_video(plan):
    """El video planificado bloquea la aprobación hasta subir el archivo final; aquí se prueba el camino sin video."""
    clone = plan.model_copy(deep=True)
    node = next(node for node in clone.nodes if node.node_id == "node_02")
    node.planned_artifacts = [
        artifact
        for artifact in node.planned_artifacts
        if artifact.artifact_type != ArtifactType.VIDEO_LESSON
    ]
    return clone


def test_skeleton_first_pipeline_reaches_an_approved_packaged_bundle(tmp_path, sample_skeleton):
    plan = _plan_without_video(sample_skeleton)
    request = {
        **REQUEST,
        "requested_artifact_types": [
            artifact
            for artifact in REQUEST["requested_artifact_types"]
            if artifact != ArtifactType.VIDEO_LESSON.value
        ],
    }
    env = make_env(
        tmp_path, plan, status=PlanStatus.PENDING_PLAN_REVIEW, request=request
    )
    plan_id = env.plan_draft.plan_id

    # 1. Revisión estructural: el docente aprueba el esqueleto antes de que exista contenido.
    approved_plan = env.plan_service.review(plan_id, "reviewer-1", ReviewAction.APPROVE)
    assert approved_plan.status == PlanStatus.PLAN_APPROVED
    assert not env.review_service.repo.list()

    # 2. Materialización nodo por nodo y entrega a revisión.
    job = env.service.start(plan_id)
    completed = env.service.run(plan_id, job.job_id)
    assert completed.status == MaterializationJobStatus.COMPLETED
    assert env.generator.calls == ["node_01", "node_02", "node_03", "node_04"]
    assert env.plan_service.get(plan_id).status == PlanStatus.MATERIALIZED

    draft = env.review_service.repo.get(completed.draft_id)
    assert draft.status == ReviewStatus.PENDING_REVIEW
    assert draft.source_plan_id == plan_id

    # 3. Congelamiento de estructura y contrato formal del bundle.
    assert [node.node_id for node in draft.bundle.nodes] == [node.node_id for node in plan.nodes]
    assert [(edge.source_node_id, edge.target_node_id) for edge in draft.bundle.edges] == [
        (edge.source_node_id, edge.target_node_id) for edge in plan.edges
    ]
    for planned_node, materialized in zip(plan.nodes, draft.bundle.nodes):
        assert materialized.title == planned_node.title
        assert materialized.concept_key == planned_node.concept_key
        assert materialized.mastery_threshold == planned_node.mastery_threshold
        assert [artifact.artifact_id for artifact in materialized.artifacts] == [
            artifact.artifact_id for artifact in planned_node.planned_artifacts
        ]
        assert [artifact.artifact_type for artifact in materialized.artifacts] == [
            artifact.artifact_type for artifact in planned_node.planned_artifacts
        ]

    is_valid, validated, errors = SyntacticValidator().validate_payload(
        draft.bundle.model_dump(mode="json")
    )
    assert is_valid, errors
    assert validated is not None

    # 4. Métricas agregadas disponibles para las puertas G4/G5.
    totals = draft.generation_metrics["totals"]
    assert totals["nodes_completed"] == 4
    assert totals["total_tokens"] == 40
    assert totals["total_generation_time_ms"] == 20

    # 5. Aprobación docente: empaqueta el bundle y publica el SHA-256.
    approved = env.review_service.review(
        draft.draft_id, "reviewer-1", ReviewAction.APPROVE
    )
    assert approved.status == ReviewStatus.APPROVED
    assert approved.published_sha256 and len(approved.published_sha256) == 64

    bundle_file = next(env.review_service.bundles_dir.glob("*.bundle"))
    is_intact, _ = BundlePackager.verify_bundle_integrity(bundle_file)
    assert is_intact is True
    with zipfile.ZipFile(bundle_file) as archive:
        names = archive.namelist()
    assert any(name.endswith(".json") for name in names)
    assert not [name for name in names if name.startswith("media/")]

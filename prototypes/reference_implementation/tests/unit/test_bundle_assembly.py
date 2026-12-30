"""
Pruebas del ensamblado de un bundle materializado y de su entrega a revisión docente.

Verifican que la estructura del esqueleto quede congelada, que no existan nodos vacíos y que
el borrador conserve la trazabilidad del plan y del trabajo de materialización.
"""

import uuid

import pytest

from src.cloud_generation_service.governance import (
    DraftRepository,
    MaterialStore,
    PlanDraft,
    ReviewService,
)
from src.cloud_generation_service.materialization.assembly import (
    BundleAssemblyError,
    assemble_bundle,
    create_materialized_draft,
    splice_node_into_skeleton,
)
from src.shared.models import (
    ArtifactPayload,
    ArtifactType,
    AssessmentOption,
    AssessmentRubric,
    EducationalArtifact,
    MaterialRole,
)


def _artifact(artifact_id, artifact_type):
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


def _contents(plan):
    return {
        node.node_id: [
            _artifact(planned.artifact_id, planned.artifact_type)
            for planned in node.planned_artifacts
        ]
        for node in plan.nodes
    }


def test_assemble_bundle_preserves_structure_and_metadata(sample_skeleton):
    bundle = assemble_bundle(sample_skeleton, _contents(sample_skeleton))

    assert bundle.version == 1
    assert uuid.UUID(bundle.bundle_id)
    assert bundle.curriculum_metadata == sample_skeleton.curriculum_metadata
    assert [node.node_id for node in bundle.nodes] == [node.node_id for node in sample_skeleton.nodes]
    assert [node.title for node in bundle.nodes] == [node.title for node in sample_skeleton.nodes]
    assert [node.node_type for node in bundle.nodes] == [node.node_type for node in sample_skeleton.nodes]
    assert [node.bloom_level for node in bundle.nodes] == [node.bloom_level for node in sample_skeleton.nodes]
    assert [node.concept_key for node in bundle.nodes] == [node.concept_key for node in sample_skeleton.nodes]
    assert [node.mastery_threshold for node in bundle.nodes] == [
        node.mastery_threshold for node in sample_skeleton.nodes
    ]
    assert bundle.edges == sample_skeleton.edges
    assert all(node.artifacts for node in bundle.nodes)


def test_assemble_bundle_rejects_empty_node(sample_skeleton):
    contents = _contents(sample_skeleton)
    contents["node_03"] = []

    with pytest.raises(BundleAssemblyError, match="no tiene artefactos materializados"):
        assemble_bundle(sample_skeleton, contents)


def test_assemble_bundle_rejects_content_for_unknown_node(sample_skeleton):
    contents = _contents(sample_skeleton)
    contents["node_99"] = [_artifact("art_99_01", ArtifactType.THEORETICAL_EXPLANATION)]

    with pytest.raises(BundleAssemblyError, match="nodos que no existen"):
        assemble_bundle(sample_skeleton, contents)


def test_assemble_bundle_rejects_missing_planned_artifact(sample_skeleton):
    contents = _contents(sample_skeleton)
    contents["node_02"] = contents["node_02"][:-1]

    with pytest.raises(BundleAssemblyError, match="Faltan artefactos planificados"):
        assemble_bundle(sample_skeleton, contents)


def test_assemble_bundle_rejects_extra_or_changed_artifacts(sample_skeleton):
    contents = _contents(sample_skeleton)
    contents["node_02"].append(_artifact("art_02_99", ArtifactType.THEORETICAL_EXPLANATION))

    with pytest.raises(BundleAssemblyError, match="no planificados"):
        assemble_bundle(sample_skeleton, contents)

    changed = _contents(sample_skeleton)
    changed["node_02"][0] = _artifact("art_02_01", ArtifactType.THEORETICAL_EXPLANATION)
    with pytest.raises(BundleAssemblyError, match="el plan exige WORKED_EXAMPLE"):
        assemble_bundle(sample_skeleton, changed)


def test_assemble_bundle_rejects_schema_failure(sample_skeleton):
    class FailingValidator:
        def validate_payload(self, payload):
            return False, None, ["fallo inyectado"]

    with pytest.raises(BundleAssemblyError, match="esquema formal"):
        assemble_bundle(sample_skeleton, _contents(sample_skeleton), validator=FailingValidator())


def test_splice_node_into_skeleton_accepts_only_planned_artifacts(sample_skeleton):
    artifacts = _contents(sample_skeleton)["node_01"]

    spliced = splice_node_into_skeleton(
        sample_skeleton,
        "node_01",
        {"node_id": "node_01", "artifacts": list(reversed(artifacts))},
    )

    assert [artifact.artifact_id for artifact in spliced] == ["art_01_01", "art_01_02"]


def test_splice_node_into_skeleton_rejects_unknown_node(sample_skeleton):
    with pytest.raises(BundleAssemblyError, match="no pertenece al esqueleto"):
        splice_node_into_skeleton(
            sample_skeleton,
            "node_99",
            {"node_id": "node_99", "artifacts": []},
        )


def test_splice_node_into_skeleton_rejects_structural_fields(sample_skeleton):
    payload = {
        "node_id": "node_01",
        "artifacts": _contents(sample_skeleton)["node_01"],
        "nodes": [],
        "edges": [],
    }

    with pytest.raises(BundleAssemblyError, match="campos estructurales"):
        splice_node_into_skeleton(sample_skeleton, "node_01", payload)


def test_splice_node_into_skeleton_rejects_wrong_artifact_type(sample_skeleton):
    artifacts = _contents(sample_skeleton)["node_02"]
    artifacts[0] = _artifact("art_02_01", ArtifactType.THEORETICAL_EXPLANATION)

    with pytest.raises(BundleAssemblyError, match="el plan exige WORKED_EXAMPLE"):
        splice_node_into_skeleton(
            sample_skeleton,
            "node_02",
            {"node_id": "node_02", "artifacts": artifacts},
        )


def test_create_materialized_draft_preserves_plan_traceability(sample_skeleton, tmp_path):
    materials = MaterialStore(tmp_path / "materials", max_upload_mb=1)
    material = materials.save(
        b"Material de referencia para el plan.",
        "referencia.txt",
        role=MaterialRole.REFERENCE,
        uploaded_by="doc_1",
    )
    service = ReviewService(
        DraftRepository(tmp_path / "drafts"),
        materials,
        bundles_dir=tmp_path / "bundles",
    )
    plan_draft = PlanDraft(
        plan_id=sample_skeleton.plan_id,
        owner_id="doc_1",
        assigned_reviewer_ids=["rev_1"],
        plan=sample_skeleton,
        generation_request={
            "subject": "MATHEMATICS",
            "learning_objective": "Resolver ecuaciones.",
            "curriculum_standard_code": "M.4.1.20",
        },
        generation_metrics={"model_used": "fake-skeleton-model"},
        reference_material_ids=[material.material_id],
    )

    draft = create_materialized_draft(
        plan_draft,
        _contents(sample_skeleton),
        review_service=service,
        job_id="job_001",
        node_metrics={"node_01": {"tokens": 120, "attempts": 1}},
    )

    assert draft.owner_id == "doc_1"
    assert draft.assigned_reviewer_ids == ["rev_1"]
    assert draft.source_plan_id == sample_skeleton.plan_id
    assert draft.generation_request["subject"] == "MATHEMATICS"
    assert draft.generation_request["curriculum_standard_code"] == "M.4.1.20"  # destreza del plan (ADR-019)
    assert draft.generation_request["source_plan_id"] == sample_skeleton.plan_id
    assert draft.generation_request["plan_version"] == sample_skeleton.version
    assert draft.generation_request["materialization_job_id"] == "job_001"
    assert draft.generation_metrics["per_node"]["node_01"]["tokens"] == 120
    assert draft.generation_metrics["materialization_job_id"] == "job_001"
    assert draft.reference_material_ids == [material.material_id]
    assert service.repo.get(draft.draft_id).source_plan_id == sample_skeleton.plan_id


def test_create_materialized_draft_requires_job_id(sample_skeleton, tmp_path):
    service = ReviewService(
        DraftRepository(tmp_path / "drafts"),
        MaterialStore(tmp_path / "materials", max_upload_mb=1),
        bundles_dir=tmp_path / "bundles",
    )
    plan_draft = PlanDraft(plan_id=sample_skeleton.plan_id, owner_id="doc_1", plan=sample_skeleton)

    with pytest.raises(ValueError, match="job_id"):
        create_materialized_draft(
            plan_draft,
            _contents(sample_skeleton),
            review_service=service,
            job_id="  ",
        )


def test_rich_content_survives_packaging_and_integrity_verification(sample_skeleton, tmp_path):
    import json
    import zipfile

    from src.cloud_generation_service.packaging import BundlePackager
    from src.shared.models import CartesianPlotSpec

    contents = _contents(sample_skeleton)
    node_id = sample_skeleton.nodes[0].node_id
    artifact = contents[node_id][0]
    artifact.content_payload.rich_content = CartesianPlotSpec.model_validate(
        {
            "kind": "CARTESIAN_PLOT",
            "spec_version": 1,
            "x_min": -10,
            "x_max": 10,
            "y_min": -10,
            "y_max": 10,
            "x_label": "x",
            "y_label": "y",
            "series": [{"label": "recta base", "slope": 2, "intercept": 1}],
            "interactive": True,
            "accessibility": {
                "alt_text": "Gráfica de la recta y = 2x + 1 en el plano cartesiano.",
                "long_description": (
                    "La recta corta el eje y en 1 y sube dos unidades por cada unidad de x."
                ),
            },
        }
    )

    bundle = assemble_bundle(sample_skeleton, contents)
    bundle_path, _, _ = BundlePackager.package_bundle(bundle, output_dir=tmp_path)

    with zipfile.ZipFile(bundle_path) as archive:
        packaged = json.loads(archive.read(f"artifacts/{artifact.artifact_id}.json"))

    assert packaged["content_payload"]["rich_content"]["kind"] == "CARTESIAN_PLOT"
    assert packaged["content_payload"]["rich_content"]["series"][0]["slope"] == 2

    is_valid, message = BundlePackager.verify_bundle_integrity(bundle_path)
    assert is_valid, message

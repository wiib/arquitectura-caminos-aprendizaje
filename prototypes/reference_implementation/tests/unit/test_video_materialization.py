"""
Pruebas de la materialización de videos planificados y del flujo D-09 sobre esqueletos.

La materialización crea el ``VIDEO_LESSON`` planificado como marcador de posición sin media ni
guía. La guía de producción (D-09) debe rellenar ese mismo artefacto por su ID, nunca duplicarlo,
y la aprobación sigue bloqueada hasta que el docente sube el video final.
"""

import pytest

from src.cloud_generation_service.governance import ApprovalBlockedError
from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
from src.shared.models import (
    ArtifactType,
    ContentOrigin,
    MaterialRole,
    ReviewAction,
    ReviewStatus,
    VideoProductionBrief,
)

from materialization_test_helpers import make_env

BRIEF_JSON = {
    "title": "La balanza y las ecuaciones",
    "learning_objective": "Resolver ecuaciones de primer grado con una incógnita",
    "total_duration_seconds": 40,
    "script_summary": "Una balanza en equilibrio muestra por qué restamos en ambos lados.",
    "scenes": [
        {
            "scene_number": 1,
            "duration_seconds": 20,
            "narration": "Imagina una balanza equilibrada.",
            "visual_description": "Balanza con cajas",
            "generation_prompt": "Balanza antigua de dos platos en equilibrio, animación 2D.",
        },
        {
            "scene_number": 2,
            "duration_seconds": 20,
            "narration": "Quitamos lo mismo de ambos lados.",
            "visual_description": "Se retiran tres manzanas",
            "generation_prompt": "Manos retirando manzanas de cada plato, animación 2D.",
        },
    ],
    "production_steps": ["Abrir la herramienta", "Generar escenas", "Montar y exportar MP4"],
}


def _materialized_draft(tmp_path, plan):
    env = make_env(tmp_path, plan)
    plan_id = env.plan_draft.plan_id
    job = env.service.start(plan_id)
    completed = env.service.run(plan_id, job.job_id)
    assert completed.draft_id
    return env, env.review_service.repo.get(completed.draft_id)


def _video_artifacts(node):
    return [artifact for artifact in node.artifacts if artifact.artifact_type == ArtifactType.VIDEO_LESSON]


def test_materialized_planned_video_is_an_empty_placeholder(tmp_path, sample_skeleton):
    _, draft = _materialized_draft(tmp_path, sample_skeleton)
    node = next(node for node in draft.bundle.nodes if node.node_id == "node_02")

    videos = _video_artifacts(node)
    assert [artifact.artifact_id for artifact in videos] == ["art_02_03"]
    video = videos[0]
    assert video.content_payload.media_material_id is None
    assert video.content_payload.video_brief is None
    assert video.origin == ContentOrigin.AI_GENERATED


def test_brief_fills_the_planned_artifact_without_duplicating(tmp_path, sample_skeleton):
    env, draft = _materialized_draft(tmp_path, sample_skeleton)
    brief = VideoProductionBrief.model_validate(BRIEF_JSON)

    updated = env.review_service.add_video_lesson(draft.draft_id, "node_02", brief)
    node = next(node for node in updated.bundle.nodes if node.node_id == "node_02")
    videos = _video_artifacts(node)

    assert [artifact.artifact_id for artifact in videos] == ["art_02_03"]
    assert videos[0].content_payload.video_brief is not None
    assert videos[0].content_payload.video_brief.recommended_tool == "Google Flow"
    assert videos[0].content_payload.text_content == brief.script_summary
    assert updated.revision == draft.revision + 1
    assert updated.status == ReviewStatus.PENDING_REVIEW


def test_approval_remains_blocked_until_the_final_video_is_uploaded(tmp_path, sample_skeleton):
    env, draft = _materialized_draft(tmp_path, sample_skeleton)
    brief = VideoProductionBrief.model_validate(BRIEF_JSON)
    env.review_service.add_video_lesson(draft.draft_id, "node_02", brief)

    with pytest.raises(ApprovalBlockedError) as err:
        env.review_service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)
    assert "art_02_03" in err.value.reasons[0]

    video = env.materials.save(
        b"\x00\x00\x00\x18ftypmp42" + b"0" * 64,
        "clase.mp4",
        MaterialRole.FINAL,
        "doc_1",
        target_artifact_id="art_02_03",
    )
    env.review_service.attach_final_material(draft.draft_id, video.material_id, "doc_1")
    approved = env.review_service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)

    assert approved.status == ReviewStatus.APPROVED
    bundle_file = next(env.review_service.bundles_dir.glob("*.bundle"))
    assert BundlePackager.verify_bundle_integrity(bundle_file)[0] is True


def test_a_second_brief_appends_only_when_no_placeholder_remains(tmp_path, sample_skeleton):
    env, draft = _materialized_draft(tmp_path, sample_skeleton)
    brief = VideoProductionBrief.model_validate(BRIEF_JSON)
    env.review_service.add_video_lesson(draft.draft_id, "node_02", brief)

    updated = env.review_service.add_video_lesson(draft.draft_id, "node_02", brief)
    node = next(node for node in updated.bundle.nodes if node.node_id == "node_02")

    assert sorted(artifact.artifact_id for artifact in _video_artifacts(node)) == [
        "art_02_03",
        "vid_node_02_1",
    ]


def test_explicit_unknown_id_keeps_the_legacy_append_behaviour(tmp_path, sample_skeleton):
    env, draft = _materialized_draft(tmp_path, sample_skeleton)
    brief = VideoProductionBrief.model_validate(BRIEF_JSON)

    updated = env.review_service.add_video_lesson(
        draft.draft_id, "node_02", brief, artifact_id="vid_manual"
    )
    node = next(node for node in updated.bundle.nodes if node.node_id == "node_02")

    assert "vid_manual" in {artifact.artifact_id for artifact in _video_artifacts(node)}
    # El marcador planificado sigue disponible para recibir su propia guía.
    assert any(
        artifact.artifact_id == "art_02_03" and artifact.content_payload.video_brief is None
        for artifact in _video_artifacts(node)
    )


def test_targeting_rejects_wrong_types_and_duplicate_briefs(tmp_path, sample_skeleton):
    env, draft = _materialized_draft(tmp_path, sample_skeleton)
    brief = VideoProductionBrief.model_validate(BRIEF_JSON)

    with pytest.raises(ValueError, match="no pertenece al nodo"):
        env.review_service.add_video_lesson(
            draft.draft_id, "node_02", brief, artifact_id="art_01_01"
        )
    with pytest.raises(ValueError, match="no es un VIDEO_LESSON"):
        env.review_service.add_video_lesson(
            draft.draft_id, "node_02", brief, artifact_id="art_02_01"
        )

    env.review_service.add_video_lesson(draft.draft_id, "node_02", brief)
    with pytest.raises(ValueError, match="ya tiene una guía"):
        env.review_service.add_video_lesson(
            draft.draft_id, "node_02", brief, artifact_id="art_02_03"
        )

    video = env.materials.save(
        b"\x00\x00\x00\x18ftypmp42" + b"0" * 64,
        "clase.mp4",
        MaterialRole.FINAL,
        "doc_1",
        target_artifact_id="art_02_03",
    )
    env.review_service.attach_final_material(draft.draft_id, video.material_id, "doc_1")
    with pytest.raises(ValueError, match="ya tiene el video final"):
        env.review_service.add_video_lesson(
            draft.draft_id, "node_02", brief, artifact_id="art_02_03"
        )

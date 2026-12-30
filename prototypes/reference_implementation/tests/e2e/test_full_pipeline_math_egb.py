"""
Prueba de integración Extremo a Extremo (E2E):
Pipeline completo de Matemáticas para EGB Superior:
Empaquetado de Bundle -> Carga Local en Motor de Adaptación -> Simulación de Estudiante (Error -> Remediación -> Retorno) -> Outbox Sync.
"""

import pytest
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient

from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
from src.cloud_generation_service.main import app
from src.cloud_generation_service.telemetry import TelemetryStore, get_telemetry_store
from src.adaptation_engine import AdaptationCoordinator, SQLiteAdaptationRepository
from src.adaptation_engine.core.graph_traversal import TransitionType


def test_full_e2e_student_adaptive_journey_math_egb(sample_math_bundle, tmp_path, monkeypatch):
    # 1. Empaquetar y verificar integridad del bundle de Matemáticas
    with tempfile.TemporaryDirectory() as temp_dir:
        bundle_path, sha256_hash, manifest = BundlePackager.package_bundle(
            bundle=sample_math_bundle,
            output_dir=Path(temp_dir)
        )
        assert bundle_path.exists()
        assert len(sha256_hash) == 64
        
        is_intact, msg = BundlePackager.verify_bundle_integrity(bundle_path)
        assert is_intact is True

    # 2. Inicializar base de datos SQLite y Coordinador Móvil
    repo = SQLiteAdaptationRepository(db_path=":memory:")
    coordinator = AdaptationCoordinator(repository=repo)
    
    student_uuid = "stu_ecuador_egb_001"
    session_id = "sess_offline_001"

    # --- PASO 1: Primer intento en Nodo 2 (Práctica de Ecuaciones) con Error de Signo ---
    res_1 = coordinator.process_attempt(
        student_uuid=student_uuid,
        session_id=session_id,
        bundle=sample_math_bundle,
        node_id="node_02_practice",
        artifact_id="art_02_quiz",
        selected_option_id="opt_sign_err",  # Error conceptual: transposición sin cambio de signo
        hints_used=0,
        time_spent_seconds=20
    )

    assert res_1.is_correct is False
    assert res_1.diagnosed_misconception == "SIGN_CHANGE_TRANSPOSITION_ERROR"
    assert res_1.transition_type == TransitionType.RETRY_WITH_HINT
    assert res_1.next_node_id == "node_02_practice"
    assert res_1.updated_mastery < 0.70

    # --- PASO 2: Segundo intento en Nodo 2 con Error Reincidente ---
    res_2 = coordinator.process_attempt(
        student_uuid=student_uuid,
        session_id=session_id,
        bundle=sample_math_bundle,
        node_id="node_02_practice",
        artifact_id="art_02_quiz",
        selected_option_id="opt_sign_err",  # Segundo fallo consecutivo
        hints_used=1,
        time_spent_seconds=15
    )

    assert res_2.is_correct is False
    # Al acumular 2 intentos fallidos con el mismo misconception, el motor ramifica a remediación
    assert res_2.transition_type == TransitionType.REMEDIATION_INJECTED
    assert res_2.next_node_id == "node_02_remediation"
    assert res_2.remediation_depth == 1
    assert "remediation" in res_2.next_node_id

    # --- PASO 3: Estudiante resuelve con éxito el sub-nodo de remediación ---
    res_3 = coordinator.process_attempt(
        student_uuid=student_uuid,
        session_id=session_id,
        bundle=sample_math_bundle,
        node_id="node_02_remediation",
        artifact_id="art_rem_exp",
        selected_option_id="opt_rem_ok",  # Respuesta correcta en refuerzo
        hints_used=0,
        time_spent_seconds=10
    )

    assert res_3.is_correct is True
    # Tras aprobar la remediación, el motor desapila la pila y reconduce al estudiante al tronco principal
    assert res_3.transition_type == TransitionType.STANDARD_ADVANCE
    assert res_3.next_node_id == "node_02_practice"
    assert res_3.remediation_depth == 0

    # --- PASO 4: Verificación de eventos en Transactional Outbox ---
    pending_events = repo.get_pending_outbox_events()
    assert len(pending_events) == 3  # 3 intentos registrados atómicamente

    # --- PASO 5: Simulación de Sincronización Upstream al detectar conectividad ---
    monkeypatch.setitem(app.dependency_overrides, get_telemetry_store, lambda: TelemetryStore(tmp_path / "telemetry.db"))
    client = TestClient(app)
    telemetry_payload = {
        "client_id": student_uuid,
        "sync_timestamp": "2026-09-27T16:30:00Z",
        "sessions": [
            {
                "session_id": session_id,
                "bundle_id": sample_math_bundle.bundle_id,
                "started_at": "2026-09-27T16:00:00Z",
                "nodes_completed": 2
            }
        ],
        "concept_masteries": [
            {
                "concept_key": "eq_linear_transposition",
                "mastery_score": res_3.updated_mastery,
                "total_attempts": 3,
                "successful_attempts": 1,
                "last_evaluated_at": "2026-09-27T16:25:00Z"
            }
        ],
        "task_attempts": [
            {
                "attempt_id": evt["payload"]["attempt_id"],
                "session_id": session_id,
                "student_uuid": student_uuid,
                "node_id": evt["payload"]["node_id"],
                "artifact_id": "art_test",
                "concept_key": evt["payload"]["concept_key"],
                "raw_score": evt["payload"]["raw_score"],
                "hints_used": evt["payload"]["hints_used"],
                "time_spent_seconds": 20,
                "selected_option_id": evt["payload"]["selected_option_id"],
                "diagnosed_misconception": evt["payload"]["diagnosed_misconception"],
                "created_at": evt["payload"]["created_at"]
            }
            for evt in pending_events
        ]
    }

    response = client.post("/api/v1/sync/upstream", json=telemetry_payload)
    assert response.status_code == 200
    sync_result = response.json()
    assert sync_result["status"] == "success"
    assert len(sync_result["processed_attempt_ids"]) == 3

    # Purgar outbox local tras confirmación de la nube
    repo.mark_outbox_synced(sync_result["processed_attempt_ids"])
    remaining_events = repo.get_pending_outbox_events()
    assert len(remaining_events) == 0  # Outbox purgado con éxito

    repo.close()

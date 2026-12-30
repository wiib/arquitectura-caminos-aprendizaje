"""
Pruebas del funcionamiento sin conexión y de la sincronización al recuperar internet:
upstream de telemetría (outbox) y downstream de bundles aprobados pendientes de recibir.
"""

import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.adaptation_engine import AdaptationCoordinator, SQLiteAdaptationRepository, SyncEngine
from src.cloud_generation_service.api.dependencies import get_review_service
from src.cloud_generation_service.governance import DraftRepository, MaterialStore, ReviewService
from src.cloud_generation_service.main import app
from src.cloud_generation_service.telemetry import TelemetryStore, get_telemetry_store
from src.shared.models import ReviewAction


class ApiTransport:
    """Transporte HTTP real contra la API (FastAPI TestClient)."""

    def __init__(self, client: TestClient, tamper_downloads: bool = False):
        self.client = client
        self.tamper_downloads = tamper_downloads

    def push_telemetry(self, payload):
        r = self.client.post("/api/v1/sync/upstream", json=payload)
        if r.status_code == 503:
            raise ConnectionError("503: telemetría no disponible")
        r.raise_for_status()
        return r.json()

    def fetch_pending_bundles(self, request):
        r = self.client.post("/api/v1/sync/downstream", json=request)
        r.raise_for_status()
        return r.json()

    def download(self, download_url):
        r = self.client.get(download_url)
        r.raise_for_status()
        return r.content + (b"x" if self.tamper_downloads else b"")


class OfflineTransport:
    def push_telemetry(self, payload):
        raise ConnectionError("sin internet")

    fetch_pending_bundles = download = push_telemetry


@pytest.fixture
def server():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        service = ReviewService(DraftRepository(root / "drafts"), MaterialStore(root / "materials"),
                                bundles_dir=root / "bundles")
        app.dependency_overrides[get_review_service] = lambda: service
        app.dependency_overrides[get_telemetry_store] = lambda: TelemetryStore(root / "telemetry.db")
        try:
            yield service, TestClient(app), root
        finally:
            app.dependency_overrides.clear()


def _publish(service, bundle):
    draft = service.create_draft("doc_1", bundle, {}, {})
    return service.review(draft.draft_id, "doc_1", ReviewAction.APPROVE)


def _study_offline(repo, bundle):
    coordinator = AdaptationCoordinator(repository=repo)
    for option in ("opt_sign_err", "opt_correct"):
        coordinator.process_attempt(
            student_uuid="stu_1", session_id="sess_1", bundle=bundle, node_id="node_02_practice",
            artifact_id="art_02_quiz", selected_option_id=option, hints_used=0, time_spent_seconds=10,
        )


# ------------------------------------------------------------------ servidor: downstream
def test_downstream_lists_only_approved_bundles_not_yet_installed(server, sample_math_bundle):
    service, client, _ = server
    pending_draft = service.create_draft("doc_1", sample_math_bundle.model_copy(update={"bundle_id": "b_pending"}), {}, {})
    approved = _publish(service, sample_math_bundle)

    r = client.post("/api/v1/sync/downstream", json={"client_id": "stu_1", "installed_bundles": []})
    assert r.status_code == 200
    pending = r.json()["pending_bundles"]
    assert [p["bundle_id"] for p in pending] == [approved.bundle.bundle_id]
    assert pending[0]["payload_sha256"] == approved.published_sha256
    assert pending_draft.bundle.bundle_id not in {p["bundle_id"] for p in pending}

    up_to_date = client.post("/api/v1/sync/downstream", json={
        "client_id": "stu_1",
        "installed_bundles": [{"bundle_id": approved.bundle.bundle_id, "version": approved.bundle.version}],
    })
    assert up_to_date.json()["pending_bundles"] == []


def test_downstream_offers_newer_version_of_installed_bundle(server, sample_math_bundle):
    service, client, _ = server
    _publish(service, sample_math_bundle)
    v2 = _publish(service, sample_math_bundle.model_copy(update={"version": 2}))

    r = client.post("/api/v1/sync/downstream", json={
        "client_id": "stu_1", "installed_bundles": [{"bundle_id": v2.bundle.bundle_id, "version": 1}],
    })
    assert [(p["bundle_id"], p["version"]) for p in r.json()["pending_bundles"]] == [(v2.bundle.bundle_id, 2)]


# ------------------------------------------------------------------ cliente: ciclo de reconexión
def test_offline_study_then_reconnect_uploads_telemetry_and_receives_pending_bundles(server, sample_math_bundle):
    service, client, root = server
    repo = SQLiteAdaptationRepository(":memory:")

    # 1. Sin internet: el estudiante estudia y recibe retroalimentación solo con lo local.
    _study_offline(repo, sample_math_bundle)
    assert len(repo.get_pending_outbox_events()) == 2

    offline = SyncEngine(repo, OfflineTransport(), root / "device", is_online=lambda: False)
    assert offline.sync_on_reconnect("stu_1").skipped_offline is True
    assert len(repo.get_pending_outbox_events()) == 2

    # 2. Mientras tanto, un docente aprueba material nuevo en el backend.
    approved = _publish(service, sample_math_bundle)

    # 3. Al recuperar internet: upstream + downstream.
    engine = SyncEngine(repo, ApiTransport(client), root / "device")
    report = engine.sync_on_reconnect("stu_1")

    assert report.error == ""
    assert len(report.uploaded_attempt_ids) == 2
    assert repo.get_pending_outbox_events() == []
    assert [b["bundle_id"] for b in report.downloaded_bundles] == [approved.bundle.bundle_id]
    assert repo.get_installed_bundles() == {approved.bundle.bundle_id: approved.bundle.version}
    assert len(list((root / "device").glob("*.bundle"))) == 1

    # 4. Una segunda sincronización no tiene nada pendiente.
    again = engine.sync_on_reconnect("stu_1")
    assert again.uploaded_attempt_ids == [] and again.downloaded_bundles == []
    repo.close()


def test_corrupted_download_is_rejected_and_not_installed(server, sample_math_bundle):
    service, client, root = server
    _publish(service, sample_math_bundle)
    repo = SQLiteAdaptationRepository(":memory:")

    report = SyncEngine(repo, ApiTransport(client, tamper_downloads=True), root / "device").sync_on_reconnect("stu_1")

    assert report.downloaded_bundles == []
    assert len(report.rejected_bundles) == 1
    assert repo.get_installed_bundles() == {}
    repo.close()


def test_connection_lost_mid_sync_keeps_outbox_for_next_attempt(sample_math_bundle):
    repo = SQLiteAdaptationRepository(":memory:")
    _study_offline(repo, sample_math_bundle)

    with tempfile.TemporaryDirectory() as tmp:
        report = SyncEngine(repo, OfflineTransport(), Path(tmp)).sync_on_reconnect("stu_1")

    assert "sin internet" in report.error
    assert len(repo.get_pending_outbox_events()) == 2
    repo.close()


def test_upstream_disabled_keeps_pending(sample_math_bundle, tmp_path):
    repo = SQLiteAdaptationRepository()
    try:
        _study_offline(repo, sample_math_bundle)
        transport = ApiTransport(TestClient(app))
        report = SyncEngine(repo, transport, tmp_path).sync_on_reconnect("stu_1")
        assert "503" in report.error and report.uploaded_attempt_ids == []
        assert len(repo.get_pending_outbox_events()) == 2
    finally:
        repo.close()


def test_upstream_replay_and_conflict_roll_back_whole_batch(server, sample_math_bundle):
    import sqlite3
    from contextlib import closing

    _, client, root = server
    repo = SQLiteAdaptationRepository()
    _study_offline(repo, sample_math_bundle)
    first, second = [e["payload"] for e in repo.get_pending_outbox_events()]
    repo.close()
    session = {"session_id": first["session_id"], "bundle_id": sample_math_bundle.bundle_id}
    body = {"client_id": "stu_1", "sessions": [session], "task_attempts": [first]}
    url = "/api/v1/sync/upstream"
    for _ in range(2):
        r = client.post(url, json=body)
        assert r.status_code == 200
        assert r.json()["processed_session_ids"] == [session["session_id"]]
        assert r.json()["processed_attempt_ids"] == [first["attempt_id"]]
    for change in [
        {"client_id": "otro"},
        {"sessions": [{**session, "nodes_completed": 1}]},
        {"task_attempts": [second, {**first, "student_uuid": "otro"}]},
        {"task_attempts": [second, {**first, "time_spent_seconds": 999}]},
    ]:
        r = client.post(url, json={**body, **change})
        assert r.status_code == 409 and "processed_attempt_ids" not in r.json()
    with closing(sqlite3.connect(root / "telemetry.db")) as db:
        assert set(db.execute("SELECT kind, event_id FROM telemetry")) == {
            ("attempt", first["attempt_id"]), ("session", session["session_id"])
        }


def test_upstream_storage_failure_and_validation(server):
    _, client, root = server
    app.dependency_overrides[get_telemetry_store] = lambda: TelemetryStore(root)
    url = "/api/v1/sync/upstream"
    assert client.post(url, json={}).status_code == 422
    r = client.post(url, json={"client_id": "local"})
    assert r.status_code == 503 and "processed_session_ids" not in r.json()

"""Ensayo local OFF-01 a OFF-10. Ejecutar desde la raíz, sin datos ni servicios reales."""
import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch
import zipfile

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
sys.path[:0] = [str(BASE), str(BASE / "tests"), str(BASE / "tests/unit")]
from conftest import sample_math_bundle
from test_courses import env, _create, _publish, TEACHER
from test_offline_sync import ApiTransport, OfflineTransport
from fastapi.testclient import TestClient
from src.adaptation_engine import AdaptationCoordinator, DegradationArbiter, SQLiteAdaptationRepository, SyncEngine
from src.cloud_generation_service.main import app
from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
from src.cloud_generation_service.telemetry import TelemetryStore, get_telemetry_store
from src.shared.models import TaskAttempt

CLIENT = "perfil_sintetico"
COMMAND = [sys.executable, str(Path(__file__).resolve())]
START = datetime(2026, 12, 1, tzinfo=timezone.utc)


def pending(db):
    return {event["entity_id"]: event["payload"] for event in db.get_pending_outbox_events()}


def snapshot(db):
    tables = ("student_profile", "concept_mastery", "task_attempt", "sync_outbox")
    return {t: [dict(r) for r in db.conn.execute(f"SELECT * FROM {t} ORDER BY rowid")] for t in tables}


def answer(db, bundle, correct=False):
    engine = AdaptationCoordinator(repository=db)
    engine.arbiter.profiler.is_slm_eligible = lambda: False
    return engine.process_attempt(CLIENT, "sesion", bundle, "node_02_practice", "art_02_quiz",
                                  "opt_correct" if correct else "opt_sign_err")


def write_then_exit(root, abrupt):
    db = SQLiteAdaptationRepository(str(root / "local.db"))
    answer(db, sample_math_bundle.__wrapped__())
    (root / "before.json").write_text(json.dumps(snapshot(db)))
    if abrupt:
        os._exit(17)  # Solo termina el subproceso de prueba, sin cerrar la conexión.
    db.close()


def received(path):
    if not path.exists():
        return []
    with closing(sqlite3.connect(path)) as db:
        return [(key, client, json.loads(data)) for key, client, data in db.execute(
            "SELECT event_id,client_id,payload FROM telemetry WHERE kind='attempt'")]


def compare(path, expected):
    rows = received(path)
    ids = {r[0] for r in rows}
    return dict(stored=len(rows), missing=len(expected.keys() - ids), unexpected=len(ids - expected.keys()),
                duplicates=len(rows) - len(ids),
                altered=sum(client != CLIENT or expected.get(key) != data for key, client, data in rows))


class Transport(ApiTransport):
    fault = ""
    restart = False

    def push_telemetry(self, payload):
        if self.fault == "before":
            raise ConnectionError("corte antes de entregar")
        if self.restart:
            response = subprocess.run(COMMAND + ["--receiver", str(self.path)], check=True,
                                      input=json.dumps(payload), text=True, capture_output=True, timeout=10)
            result = json.loads(response.stdout)
        else:
            result = super().push_telemetry(payload)
        if self.fault == "after":
            raise ConnectionError("acuse descartado tras guardar")
        return result

    def fetch_pending_bundles(self, request):
        return super().fetch_pending_bundles(dict(request, class_code=self.code))

    def download(self, url):
        if self.fault == "download":
            with self.client.stream("GET", url) as response:
                response.raise_for_status()
                assert len(next(response.iter_bytes(chunk_size=32))) == 32
                raise ConnectionError("descarga interrumpida tras 32 bytes")
        return super().download(url)


def installed(db, folder, bundle):
    assert db.get_installed_bundles() == {bundle.bundle_id: 1}
    files = list(folder.glob("*.bundle"))
    assert len(files) == 1 and BundlePackager.verify_bundle_integrity(files[0])[0]
    with zipfile.ZipFile(files[0]) as package:
        graph = json.loads(package.read("graph.json"))
        assert any("art_02_quiz" in n["artifact_ids"] for n in graph["nodes"])
        assert json.loads(package.read("artifacts/art_02_quiz.json"))["artifact_id"] == "art_02_quiz"


def transfers(case, db, bundle, transport, sync, record):
    expected = {}
    transport.restart = case == 8
    cycles = record["cycles"] = []
    for cycle in range(5 if case == 10 else 1):
        count = {7: 2, 9: 3}.get(case, 1)
        for day in range(count):
            with patch("src.adaptation_engine.coordinator.datetime", wraps=datetime) as clock:
                clock.now.return_value = START + timedelta(days=day, minutes=cycle)
                answer(db, bundle, (day + cycle) % 2 == 1)
            offline = SyncEngine(db, OfflineTransport(), sync.bundles_dir, is_online=lambda: False)
            assert offline.sync_on_reconnect(CLIENT).skipped_offline
        waiting = pending(db)
        assert len(waiting) == count
        for key, item in waiting.items():
            expected[key] = TaskAttempt.model_validate(item).model_dump(mode="json")
        entry = dict(pending_start=len(waiting))
        cycles.append(entry)
        if case == 9:
            with patch("src.adaptation_engine.coordinator.datetime", wraps=datetime) as clock:
                clock.now.return_value = START + timedelta(hours=72)
                entry["simulated_reconnect"] = clock.now(timezone.utc).isoformat()
            assert sorted(x["created_at"] for x in waiting.values()) == [
                (START + timedelta(days=i)).isoformat() for i in range(3)]
        else:
            transport.fault = "after" if case == 8 or cycle % 2 else "before"
            entry["fault"] = transport.fault
            assert sync.sync_on_reconnect(CLIENT).error
            entry["stored_after_cut"] = len(received(transport.path))
            entry["pending_after_cut"] = len(pending(db))
            assert pending(db) == waiting
            assert entry["stored_after_cut"] == len(expected) - (count if transport.fault == "before" else 0)
            transport.fault = ""
        start = time.monotonic()
        report = sync.sync_on_reconnect(CLIENT)
        entry.update(compare(transport.path, expected), pending_end=len(pending(db)))
        entry["recovery_ms"] = round(1000 * (time.monotonic() - start), 3)
        assert not report.error and set(report.uploaded_attempt_ids) == set(waiting)
        assert not any(entry[k] for k in ("missing", "unexpected", "duplicates", "altered", "pending_end"))


def run_case(case, root, record):
    if case in (5, 6):
        result = subprocess.run(COMMAND + ["--writer", str(root), "--case", str(case)], timeout=10)
        assert result.returncode == (17 if case == 5 else 0)
        start = time.monotonic()
        with closing(SQLiteAdaptationRepository(str(root / "local.db"))) as db:
            state = snapshot(db)
            assert json.loads((root / "before.json").read_text()) == state
            attempt, = state["task_attempt"]
            assert list(pending(db)) == [attempt["attempt_id"]]
            assert state["student_profile"] and state["concept_mastery"]
            record.update(pending=1, unchanged=list(state), exit_code=result.returncode)
    else:
        start = component(case, root, record)
    record["operation_ms"] = round(1000 * (time.monotonic() - start), 3)


def component(case, root, record):
    with closing(env.__wrapped__()) as context, closing(SQLiteAdaptationRepository(str(root / "local.db"))) as db:
        service, _, client = next(context)
        folder = root / "device"
        transport = Transport(client)
        transport.path = root / "server.db"
        app.dependency_overrides[get_telemetry_store] = lambda: TelemetryStore(transport.path)
        course = _create(client)
        transport.code = course["class_code"]
        bundle = _publish(service, sample_math_bundle.__wrapped__()).bundle
        url = f"/api/v1/courses/{course['course_id']}/bundles/{bundle.bundle_id}"
        client.put(url, headers=TEACHER).raise_for_status()
        sync = SyncEngine(db, transport, folder)
        assert len(sync.sync_on_reconnect(CLIENT).downloaded_bundles) == 1
        start = time.monotonic()
        if case == 1:
            with patch.object(client, "request", side_effect=AssertionError("red inesperada")):
                installed(db, folder, bundle)
            record.update(version=1, exercise=True)
        elif case == 2:
            installed(db, folder, bundle)
            offline = SyncEngine(db, OfflineTransport(), folder, is_online=lambda: False)
            assert answer(db, bundle, True).is_correct
            assert offline.sync_on_reconnect(CLIENT).skipped_offline and len(pending(db)) == 1
            record.update(correct=True, pending=1)
        elif case == 3:
            calls = []
            def disconnect(*args):
                calls.append(True)
                raise ConnectionError("corte durante la reformulación")
            arbiter = DegradationArbiter(is_online=True, cloud_feedback_fn=disconnect)
            arbiter.profiler.is_slm_eligible = lambda: False
            feedback = arbiter.resolve_feedback("Revisa {paso}.", {"paso": "el signo"})
            record.update(source=feedback.source, calls=len(calls))
            assert calls == [True] and feedback.text == "Revisa el signo." and feedback.tier is None
        elif case == 4:
            _publish(service, bundle.model_copy(update={"version": 2}))
            transport.fault = "download"
            report = sync.sync_on_reconnect(CLIENT)
            assert "32 bytes" in report.error
            start = time.monotonic()
            with closing(SQLiteAdaptationRepository(str(root / "local.db"))) as reopened:
                installed(reopened, folder, bundle)
            record.update(version=1, interrupted_bytes=32)
        else:
            transfers(case, db, bundle, transport, sync, record)
        return start


def evaluate():
    out = ROOT / "data/results" / datetime.now().strftime("continuidad_offline_%Y%m%d_%H%M%S")
    out.mkdir()
    print(out, flush=True)
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    paths = [Path(__file__), ROOT / "thesis/PROTOCOL-continuidad-offline.md"]
    paths += [BASE / "tests" / name for name in ("conftest.py", "unit/test_courses.py", "unit/test_offline_sync.py")]
    paths += [ROOT / f for f in git("ls-files", "--cached", "--others", "--exclude-standard",
                                    "--",
                                    "prototypes/reference_implementation/src").splitlines() if f.endswith(".py")]
    manifest = dict(base=git("rev-parse", "HEAD"), time=datetime.now().astimezone().isoformat(),
                    python=sys.version, sqlite=sqlite3.sqlite_version, repetitions=3, timeout=30,
                    files={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    failed = 0
    with (out / "results.jsonl").open("x") as stream:
        for case in range(1, 11):
            for rep in range(1, 4):
                row = dict(case=f"OFF-{case:02}", repetition=rep)
                try:
                    with tempfile.TemporaryDirectory() as tmp:
                        run = subprocess.run(COMMAND + ["--case", str(case), "--root", tmp],
                                             capture_output=True, text=True, timeout=30)
                        row.update(json.loads(run.stdout))
                        if run.returncode:
                            row["error"] = run.stderr.splitlines()[-5:]
                except (subprocess.TimeoutExpired, ValueError) as exc:
                    row["error"] = type(exc).__name__
                row["passed"] = "error" not in row
                failed += int(not row["passed"])
                print(json.dumps(row, ensure_ascii=False), file=stream, flush=True)
    print("Fallos:", failed)
    return int(failed > 0)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Ejecutar sin optimización para preservar las comprobaciones.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=int)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--writer", type=Path)
    parser.add_argument("--receiver", type=Path)
    args = parser.parse_args()
    if args.writer:
        write_then_exit(args.writer, args.case == 5)
    elif args.receiver:
        app.dependency_overrides[get_telemetry_store] = lambda: TelemetryStore(args.receiver)
        print(json.dumps(ApiTransport(TestClient(app)).push_telemetry(json.load(sys.stdin))))
    elif args.root:
        record = {}
        try:
            run_case(args.case, args.root, record)
        finally:
            print(json.dumps(record))
    else:
        sys.exit(evaluate())

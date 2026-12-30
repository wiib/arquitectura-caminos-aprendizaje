"""Recepción transaccional para ensayos locales con datos sintéticos (ADR-024)."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from src.shared.models import StudentTelemetryPayload


class TelemetryConflict(Exception):
    """La clave ya pertenece a otro cliente o a un contenido diferente."""


class TelemetryStore:
    def __init__(self, path: Path):
        self.path = path

    def save(self, batch: StudentTelemetryPayload) -> None:
        """Serializa la comparación e inserción. Un conflicto revierte todo el lote."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS telemetry (
                    kind TEXT NOT NULL, event_id TEXT NOT NULL,
                    client_id TEXT NOT NULL, payload TEXT NOT NULL,
                    PRIMARY KEY (kind, event_id)
                )
            """)
            for event in batch.sessions:
                data = event.model_dump(mode="json")
                if "started_at" not in event.model_fields_set:
                    data.pop("started_at")
                self._insert(db, "session", event.session_id, batch.client_id, data)
            for attempt in batch.task_attempts:
                data = attempt.model_dump(mode="json")
                if "created_at" not in attempt.model_fields_set:
                    data.pop("created_at")
                self._insert(db, "attempt", attempt.attempt_id, batch.client_id, data)

    @staticmethod
    def _insert(db: sqlite3.Connection, kind: str, key: str, client: str, data: dict) -> None:
        content = json.dumps(data, sort_keys=True, ensure_ascii=False)
        stored = db.execute(
            "SELECT client_id, payload FROM telemetry WHERE kind=? AND event_id=?", (kind, key)
        ).fetchone()
        if stored is None:
            db.execute("INSERT INTO telemetry VALUES (?, ?, ?, ?)", (kind, key, client, content))
        elif stored != (client, content):
            raise TelemetryConflict()


def get_telemetry_store() -> TelemetryStore | None:
    """Solo el ejecutor local proporciona una base temporal mediante inyección."""
    return None

"""
Repositorio de persistencia local en SQLite con patrón Transactional Outbox.
Garantiza transacciones ACID en el dispositivo móvil y tolerancia a cortes de red.
"""

from typing import List, Dict, Any, Optional
import sqlite3
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.shared.models import TaskAttempt
from .ddl import SQL_INIT_STATEMENTS


class SQLiteAdaptationRepository:
    """
    Gestiona la persistencia embebida local del perfil cognitivo y la cola outbox.
    """

    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._initialize_schema()

    def _initialize_schema(self):
        with self.conn:
            for statement in SQL_INIT_STATEMENTS:
                self.conn.execute(statement)

    def close(self):
        self.conn.close()

    def ensure_student_profile(self, student_uuid: str, grade_level: str = "EGB_SUPERIOR_9NO"):
        now = datetime.now(timezone.utc).isoformat()
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO student_profile (student_uuid, grade_level, created_at, last_active_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_uuid) DO UPDATE SET last_active_at = excluded.last_active_at;
                """,
                (student_uuid, grade_level, now, now)
            )

    def get_mastery(self, student_uuid: str, concept_key: str) -> float:
        cursor = self.conn.execute(
            "SELECT mastery_score FROM concept_mastery WHERE student_uuid = ? AND concept_key = ?;",
            (student_uuid, concept_key)
        )
        row = cursor.fetchone()
        return float(row["mastery_score"]) if row else 0.0

    def get_node_attempts_count(self, student_uuid: str, node_id: str) -> int:
        cursor = self.conn.execute(
            "SELECT COUNT(*) AS total FROM task_attempt WHERE student_uuid = ? AND node_id = ?;",
            (student_uuid, node_id)
        )
        row = cursor.fetchone()
        return int(row["total"]) if row else 0

    def get_misconception_recurrence(self, student_uuid: str, concept_key: str, misconception_type: str) -> int:
        cursor = self.conn.execute(
            """
            SELECT recurrence_count FROM misconception_log 
            WHERE student_uuid = ? AND concept_key = ? AND misconception_type = ?;
            """,
            (student_uuid, concept_key, misconception_type)
        )
        row = cursor.fetchone()
        return int(row["recurrence_count"]) if row else 0

    def record_attempt_and_update_state(
        self,
        attempt: TaskAttempt,
        new_mastery: float,
        is_remediation_triggered: bool = False
    ):
        """
        Ejecuta en una única transacción ACID:
        1. Inserción de intento en task_attempt
        2. Actualización de concept_mastery
        3. Registro/actualización de misconception_log
        4. Encolamiento en sync_outbox
        """
        now = datetime.now(timezone.utc).isoformat()
        self.ensure_student_profile(attempt.student_uuid)

        with self.conn:
            # 1. Insertar intento
            self.conn.execute(
                """
                INSERT INTO task_attempt (
                    attempt_id, session_id, student_uuid, node_id, artifact_id,
                    concept_key, raw_score, hints_used, time_spent_seconds,
                    selected_option_id, diagnosed_misconception, created_at, sync_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0);
                """,
                (
                    attempt.attempt_id, attempt.session_id, attempt.student_uuid,
                    attempt.node_id, attempt.artifact_id, attempt.concept_key,
                    attempt.raw_score, attempt.hints_used, attempt.time_spent_seconds,
                    attempt.selected_option_id, attempt.diagnosed_misconception,
                    attempt.created_at
                )
            )

            # 2. Upsert de Concept Mastery
            is_success = 1 if attempt.raw_score >= 1.0 else 0
            mastery_id = str(uuid.uuid4())
            self.conn.execute(
                """
                INSERT INTO concept_mastery (
                    mastery_id, student_uuid, concept_key, mastery_score,
                    total_attempts, successful_attempts, last_evaluated_at, is_dirty
                ) VALUES (?, ?, ?, ?, 1, ?, ?, 1)
                ON CONFLICT(student_uuid, concept_key) DO UPDATE SET
                    mastery_score = excluded.mastery_score,
                    total_attempts = concept_mastery.total_attempts + 1,
                    successful_attempts = concept_mastery.successful_attempts + excluded.successful_attempts,
                    last_evaluated_at = excluded.last_evaluated_at,
                    is_dirty = 1;
                """,
                (mastery_id, attempt.student_uuid, attempt.concept_key, new_mastery, is_success, now)
            )

            # 3. Misconception Log (si hubo error diagnosticado)
            if attempt.diagnosed_misconception:
                log_id = str(uuid.uuid4())
                rem_flag = 1 if is_remediation_triggered else 0
                self.conn.execute(
                    """
                    INSERT INTO misconception_log (
                        log_id, student_uuid, concept_key, misconception_type,
                        recurrence_count, first_observed_at, last_observed_at,
                        remediation_triggered, is_dirty
                    ) VALUES (?, ?, ?, ?, 1, ?, ?, ?, 1)
                    ON CONFLICT(student_uuid, concept_key, misconception_type) DO UPDATE SET
                        recurrence_count = misconception_log.recurrence_count + 1,
                        last_observed_at = excluded.last_observed_at,
                        remediation_triggered = CASE WHEN excluded.remediation_triggered = 1 THEN 1 ELSE misconception_log.remediation_triggered END,
                        is_dirty = 1;
                    """,
                    (log_id, attempt.student_uuid, attempt.concept_key, attempt.diagnosed_misconception, now, now, rem_flag)
                )

            # 4. Transactional Outbox (Encolar para sincronización diferida)
            outbox_id = str(uuid.uuid4())
            payload_data = {
                "attempt_id": attempt.attempt_id,
                "session_id": attempt.session_id,
                "student_uuid": attempt.student_uuid,
                "node_id": attempt.node_id,
                "artifact_id": attempt.artifact_id,
                "concept_key": attempt.concept_key,
                "raw_score": attempt.raw_score,
                "mastery_score": new_mastery,
                "hints_used": attempt.hints_used,
                "time_spent_seconds": attempt.time_spent_seconds,
                "selected_option_id": attempt.selected_option_id,
                "diagnosed_misconception": attempt.diagnosed_misconception,
                "created_at": attempt.created_at
            }
            self.conn.execute(
                """
                INSERT INTO sync_outbox (outbox_id, entity_type, entity_id, payload_json, created_at, retry_count)
                VALUES (?, 'TASK_ATTEMPT', ?, ?, ?, 0);
                """,
                (outbox_id, attempt.attempt_id, json.dumps(payload_data), now)
            )

    def get_pending_outbox_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        cursor = self.conn.execute(
            "SELECT outbox_id, entity_type, entity_id, payload_json FROM sync_outbox ORDER BY created_at ASC LIMIT ?;",
            (limit,)
        )
        return [
            {
                "outbox_id": row["outbox_id"],
                "entity_type": row["entity_type"],
                "entity_id": row["entity_id"],
                "payload": json.loads(row["payload_json"])
            }
            for row in cursor.fetchall()
        ]

    def mark_outbox_synced(self, processed_ids: List[str]):
        if not processed_ids:
            return
        placeholders = ",".join("?" for _ in processed_ids)
        with self.conn:
            self.conn.execute(
                f"DELETE FROM sync_outbox WHERE entity_id IN ({placeholders});",
                processed_ids
            )
            self.conn.execute(
                f"UPDATE task_attempt SET sync_status = 1 WHERE attempt_id IN ({placeholders});",
                processed_ids
            )

    def get_installed_bundles(self) -> Dict[str, int]:
        cursor = self.conn.execute("SELECT bundle_id, version FROM installed_bundle;")
        return {row["bundle_id"]: int(row["version"]) for row in cursor.fetchall()}

    def register_installed_bundle(self, bundle_id: str, version: int, payload_sha256: str, file_path: str):
        """Registra (o actualiza a una versión superior) un bundle ya verificado en disco."""
        now = datetime.now(timezone.utc).isoformat()
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO installed_bundle (bundle_id, version, payload_sha256, file_path, installed_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(bundle_id) DO UPDATE SET
                    version = excluded.version,
                    payload_sha256 = excluded.payload_sha256,
                    file_path = excluded.file_path,
                    installed_at = excluded.installed_at
                WHERE excluded.version > installed_bundle.version;
                """,
                (bundle_id, version, payload_sha256, file_path, now)
            )

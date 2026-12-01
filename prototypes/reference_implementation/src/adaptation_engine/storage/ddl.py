"""
Scripts DDL para la base de datos embebida SQLite local.
Conforme a la especificación de datos (VP-04) y el patrón Transactional Outbox.
"""

SQL_INIT_STATEMENTS = [
    "PRAGMA foreign_keys = ON;",

    """
    CREATE TABLE IF NOT EXISTS student_profile (
        student_uuid TEXT PRIMARY KEY NOT NULL,
        grade_level TEXT NOT NULL,
        created_at TEXT NOT NULL,
        last_active_at TEXT NOT NULL,
        total_sessions_count INTEGER NOT NULL DEFAULT 0,
        sync_version INTEGER NOT NULL DEFAULT 1
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS concept_mastery (
        mastery_id TEXT PRIMARY KEY NOT NULL,
        student_uuid TEXT NOT NULL,
        concept_key TEXT NOT NULL,
        mastery_score REAL NOT NULL DEFAULT 0.0,
        total_attempts INTEGER NOT NULL DEFAULT 0,
        successful_attempts INTEGER NOT NULL DEFAULT 0,
        last_evaluated_at TEXT NOT NULL,
        is_dirty INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (student_uuid) REFERENCES student_profile(student_uuid) ON DELETE CASCADE,
        UNIQUE (student_uuid, concept_key)
    );
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_concept_mastery_lookup 
    ON concept_mastery(student_uuid, concept_key);
    """,

    """
    CREATE TABLE IF NOT EXISTS task_attempt (
        attempt_id TEXT PRIMARY KEY NOT NULL,
        session_id TEXT NOT NULL,
        student_uuid TEXT NOT NULL,
        node_id TEXT NOT NULL,
        artifact_id TEXT NOT NULL,
        concept_key TEXT NOT NULL,
        raw_score REAL NOT NULL,
        hints_used INTEGER NOT NULL DEFAULT 0,
        time_spent_seconds INTEGER NOT NULL DEFAULT 0,
        selected_option_id TEXT,
        diagnosed_misconception TEXT,
        created_at TEXT NOT NULL,
        sync_status INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (student_uuid) REFERENCES student_profile(student_uuid) ON DELETE CASCADE
    );
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_task_attempt_lookup 
    ON task_attempt(student_uuid, node_id);
    """,

    """
    CREATE TABLE IF NOT EXISTS misconception_log (
        log_id TEXT PRIMARY KEY NOT NULL,
        student_uuid TEXT NOT NULL,
        concept_key TEXT NOT NULL,
        misconception_type TEXT NOT NULL,
        recurrence_count INTEGER NOT NULL DEFAULT 1,
        first_observed_at TEXT NOT NULL,
        last_observed_at TEXT NOT NULL,
        remediation_triggered INTEGER NOT NULL DEFAULT 0,
        is_dirty INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY (student_uuid) REFERENCES student_profile(student_uuid) ON DELETE CASCADE,
        UNIQUE (student_uuid, concept_key, misconception_type)
    );
    """,

    """
    CREATE TABLE IF NOT EXISTS sync_outbox (
        outbox_id TEXT PRIMARY KEY NOT NULL,
        entity_type TEXT NOT NULL,
        entity_id TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        retry_count INTEGER NOT NULL DEFAULT 0,
        last_error_message TEXT
    );
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_sync_outbox_order
    ON sync_outbox(created_at ASC);
    """,

    # Catálogo local de bundles recibidos: base de la sincronización downstream al reconectarse.
    """
    CREATE TABLE IF NOT EXISTS installed_bundle (
        bundle_id TEXT PRIMARY KEY NOT NULL,
        version INTEGER NOT NULL,
        payload_sha256 TEXT NOT NULL,
        file_path TEXT NOT NULL,
        installed_at TEXT NOT NULL
    );
    """
]

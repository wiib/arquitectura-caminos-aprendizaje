# Especificación del Modelo de Datos: Perfil Cognitivo del Estudiante y Rastreo de Dominio (VP-04)

Este documento define la arquitectura de datos del **Perfil Cognitivo del Estudiante**, la **Matriz de Dominio Conceptual (*Knowledge Tracing*)** y la **Bitácora de Interacciones**, conforme a los lineamientos pedagógicos de aprendizaje adaptativo formulados por **Kaplan (2021)** y las restricciones de privacidad para estudiantes de Educación General Básica Superior estipuladas en 01_PROPUESTA.md.

---

## 1. Fundamentación y Dinámica de Adaptación (Kaplan, 2021)

Según Kaplan (2021), el aprendizaje adaptativo se fundamenta en personalizar el contenido, las actividades y las secuencias a partir de las respuestas continuas del estudiante a tareas y cuestionarios. En nuestra arquitectura, esta adaptación se modela mediante dos componentes matemáticos y lógicos:

### 1.1 Modelo de Rastreo de Dominio Conceptual (Lightweight Knowledge Tracing)
Para cada concepto STEM evaluable $c$ asociado a los nodos del grafo, el sistema mantiene un nivel de dominio $M_c \in [0.0, 1.0]$. 

Dado que el cálculo debe ejecutarse localmente en dispositivos móviles con recursos de cómputo limitados (2GB a 6GB de RAM) sin generar sobrecarga ni depender de llamadas a modelos pesados, se define un modelo de actualización por suavizado exponencial adaptativo:

$$M_c^{(t)} = M_c^{(t-1)} + \alpha \cdot (S_t - M_c^{(t-1)})$$

Donde:
- $M_c^{(t-1)}$: Nivel de maestría previo en el concepto $c$ (inicializado en $M_c^{(0)} = 0.0$ o diagnóstico previo).
- $S_t \in [0.0, 1.0]$: Puntuación normalizada obtenida en la tarea o ítem en el instante $t$.
- $\alpha$: Factor de aprendizaje adaptativo ($\alpha \in (0, 1)$, por defecto $\alpha = 0.35$). Si el estudiante utilizó pistas socráticas (*hints*), $\alpha$ se penaliza en un factor multiplicativo $\gamma = 0.75$.

### 1.2 Registro y Diagnóstico de Errores Conceptuales (*Misconceptions*)
Cuando el estudiante selecciona un distractor pedagógico en una evaluación formativa, el sistema registra el identificador `misconception_type`. Si la frecuencia de un mismo tipo de error supera un umbral ($\ge 2$ ocurrencias consecutivas), el **Motor de Adaptación** activa de inmediato la ruta de bifurcación hacia un sub-nodo de remediación específico (`REMEDIATION`).

---

## 2. Diagrama Entidad-Relación (ERD)

A continuación se presenta el modelo conceptual de las entidades persistidas tanto en la base de datos local embebida del cliente móvil (**SQLite**) como en la base de datos de agregación en la nube (**PostgreSQL**).

```mermaid
erDiagram
    STUDENT_PROFILE ||--o{ CONCEPT_MASTERY : maintains
    STUDENT_PROFILE ||--o{ LEARNING_SESSION : conducts
    STUDENT_PROFILE ||--o{ MISCONCEPTION_LOG : records
    LEARNING_SESSION ||--o{ TASK_ATTEMPT : contains
    CONCEPT_MASTERY ||--o{ TASK_ATTEMPT : evaluates

    STUDENT_PROFILE {
        string student_uuid PK "Identificador seudonimizado anónimo"
        string grade_level "Nivel: 8VO, 9NO, 10MO EGB Superior"
        timestamp created_at "Fecha de registro"
        timestamp last_active_at "Última actividad local"
        integer total_sessions_count "Total de sesiones"
        integer sync_version "Versión de sincronización"
    }

    CONCEPT_MASTERY {
        string mastery_id PK "UUID"
        string student_uuid FK
        string concept_key "Identificador del concepto STEM"
        float mastery_score "Puntaje de dominio [0.0 a 1.0]"
        integer total_attempts "Total de intentos acumulados"
        integer successful_attempts "Total de aciertos"
        timestamp last_evaluated_at "Fecha de última actualización"
        integer is_dirty "Bandera para sincronización offline (0/1)"
    }

    LEARNING_SESSION {
        string session_id PK "UUID"
        string student_uuid FK
        string bundle_id "ID del curso/grafo descargado"
        timestamp started_at "Inicio de sesión"
        timestamp ended_at "Fin de sesión"
        integer nodes_completed "Nodos superados"
        integer sync_status "0: Pendiente, 1: Sincronizado"
    }

    TASK_ATTEMPT {
        string attempt_id PK "UUID"
        string session_id FK
        string student_uuid FK
        string node_id "Nodo del grafo"
        string artifact_id "Artefacto de evaluación"
        string concept_key "Concepto evaluado"
        float raw_score "Puntuación obtenida (0.0 o 1.0)"
        integer hints_used "Cantidad de pistas solicitadas"
        integer time_spent_seconds "Tiempo de resolución"
        string selected_option_id "Opción seleccionada si fue test"
        string diagnosed_misconception "Error conceptual detectado"
        timestamp created_at "Marca de tiempo del intento"
        integer sync_status "Estado de sincronización"
    }

    MISCONCEPTION_LOG {
        string log_id PK "UUID"
        string student_uuid FK
        string concept_key "Concepto STEM afectado"
        string misconception_type "Etiqueta pedagógica del error"
        integer recurrence_count "Contador de recurrencia acumulada"
        timestamp first_observed_at "Fecha de primera aparición"
        timestamp last_observed_at "Fecha de última aparición"
        integer remediation_triggered "1 si provocó remediación, 0 no"
    }
```

---

## 3. Esquema Físico SQL DDL (SQLite Local / PostgreSQL Cloud)

El siguiente script SQL estandarizado define las tablas, restricciones de integridad referencial e índices de alto rendimiento para la base de datos embebida móvil (SQLite 3.35+) y el repositorio central cloud:

```sql
-- Habilitar soporte de claves foráneas en SQLite
PRAGMA foreign_keys = ON;

-- 1. Tabla de Perfil Anónimo del Estudiante (Privacidad por Diseño)
CREATE TABLE IF NOT EXISTS student_profile (
    student_uuid TEXT PRIMARY KEY NOT NULL,
    grade_level TEXT NOT NULL CHECK(grade_level IN ('EGB_SUPERIOR_8VO', 'EGB_SUPERIOR_9NO', 'EGB_SUPERIOR_10MO')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_active_at TEXT NOT NULL DEFAULT (datetime('now')),
    total_sessions_count INTEGER NOT NULL DEFAULT 0,
    sync_version INTEGER NOT NULL DEFAULT 1
);

-- 2. Tabla de Matriz de Dominio Conceptual (Knowledge Tracing)
CREATE TABLE IF NOT EXISTS concept_mastery (
    mastery_id TEXT PRIMARY KEY NOT NULL,
    student_uuid TEXT NOT NULL,
    concept_key TEXT NOT NULL,
    mastery_score REAL NOT NULL DEFAULT 0.0 CHECK(mastery_score >= 0.0 AND mastery_score <= 1.0),
    total_attempts INTEGER NOT NULL DEFAULT 0,
    successful_attempts INTEGER NOT NULL DEFAULT 0,
    last_evaluated_at TEXT NOT NULL DEFAULT (datetime('now')),
    is_dirty INTEGER NOT NULL DEFAULT 1 CHECK(is_dirty IN (0, 1)),
    FOREIGN KEY (student_uuid) REFERENCES student_profile(student_uuid) ON DELETE CASCADE,
    UNIQUE (student_uuid, concept_key)
);

CREATE INDEX IF NOT EXISTS idx_concept_mastery_lookup 
ON concept_mastery(student_uuid, concept_key);

CREATE INDEX IF NOT EXISTS idx_concept_mastery_dirty 
ON concept_mastery(is_dirty) WHERE is_dirty = 1;

-- 3. Tabla de Sesiones de Aprendizaje Offline
CREATE TABLE IF NOT EXISTS learning_session (
    session_id TEXT PRIMARY KEY NOT NULL,
    student_uuid TEXT NOT NULL,
    bundle_id TEXT NOT NULL,
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    ended_at TEXT,
    nodes_completed INTEGER NOT NULL DEFAULT 0,
    sync_status INTEGER NOT NULL DEFAULT 0 CHECK(sync_status IN (0, 1)),
    FOREIGN KEY (student_uuid) REFERENCES student_profile(student_uuid) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_learning_session_sync 
ON learning_session(sync_status) WHERE sync_status = 0;

-- 4. Tabla de Intentos de Actividades y Telemetría
CREATE TABLE IF NOT EXISTS task_attempt (
    attempt_id TEXT PRIMARY KEY NOT NULL,
    session_id TEXT NOT NULL,
    student_uuid TEXT NOT NULL,
    node_id TEXT NOT NULL,
    artifact_id TEXT NOT NULL,
    concept_key TEXT NOT NULL,
    raw_score REAL NOT NULL CHECK(raw_score >= 0.0 AND raw_score <= 1.0),
    hints_used INTEGER NOT NULL DEFAULT 0,
    time_spent_seconds INTEGER NOT NULL DEFAULT 0,
    selected_option_id TEXT,
    diagnosed_misconception TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    sync_status INTEGER NOT NULL DEFAULT 0 CHECK(sync_status IN (0, 1)),
    FOREIGN KEY (session_id) REFERENCES learning_session(session_id) ON DELETE CASCADE,
    FOREIGN KEY (student_uuid) REFERENCES student_profile(student_uuid) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_task_attempt_concept 
ON task_attempt(student_uuid, concept_key);

CREATE INDEX IF NOT EXISTS idx_task_attempt_sync 
ON task_attempt(sync_status) WHERE sync_status = 0;

-- 5. Tabla de Registro y Diagnóstico de Errores Conceptuales
CREATE TABLE IF NOT EXISTS misconception_log (
    log_id TEXT PRIMARY KEY NOT NULL,
    student_uuid TEXT NOT NULL,
    concept_key TEXT NOT NULL,
    misconception_type TEXT NOT NULL,
    recurrence_count INTEGER NOT NULL DEFAULT 1,
    first_observed_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_observed_at TEXT NOT NULL DEFAULT (datetime('now')),
    remediation_triggered INTEGER NOT NULL DEFAULT 0 CHECK(remediation_triggered IN (0, 1)),
    is_dirty INTEGER NOT NULL DEFAULT 1 CHECK(is_dirty IN (0, 1)),
    FOREIGN KEY (student_uuid) REFERENCES student_profile(student_uuid) ON DELETE CASCADE,
    UNIQUE (student_uuid, concept_key, misconception_type)
);

CREATE INDEX IF NOT EXISTS idx_misconception_lookup 
ON misconception_log(student_uuid, concept_key, recurrence_count);
```

---

## 4. Esquema JSON de Telemetría e Intercambio

Para exportación y sincronización hacia el servicio en la nube, el perfil y su telemetría se serializan conforme al siguiente esquema JSON:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://thesis.edu/schemas/student_telemetry_payload.json",
  "title": "StudentTelemetryPayload",
  "type": "object",
  "required": ["client_id", "sync_timestamp", "sessions", "concept_masteries", "task_attempts"],
  "properties": {
    "client_id": { "type": "string", "format": "uuid" },
    "sync_timestamp": { "type": "string", "format": "date-time" },
    "sessions": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["session_id", "bundle_id", "started_at", "nodes_completed"],
        "properties": {
          "session_id": { "type": "string", "format": "uuid" },
          "bundle_id": { "type": "string" },
          "started_at": { "type": "string", "format": "date-time" },
          "ended_at": { "type": ["string", "null"], "format": "date-time" },
          "nodes_completed": { "type": "integer", "minimum": 0 }
        }
      }
    },
    "concept_masteries": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["concept_key", "mastery_score", "total_attempts", "successful_attempts"],
        "properties": {
          "concept_key": { "type": "string" },
          "mastery_score": { "type": "number", "minimum": 0.0, "maximum": 1.0 },
          "total_attempts": { "type": "integer", "minimum": 0 },
          "successful_attempts": { "type": "integer", "minimum": 0 },
          "last_evaluated_at": { "type": "string", "format": "date-time" }
        }
      }
    },
    "task_attempts": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["attempt_id", "session_id", "node_id", "concept_key", "raw_score", "created_at"],
        "properties": {
          "attempt_id": { "type": "string", "format": "uuid" },
          "session_id": { "type": "string", "format": "uuid" },
          "node_id": { "type": "string" },
          "artifact_id": { "type": "string" },
          "concept_key": { "type": "string" },
          "raw_score": { "type": "number", "minimum": 0.0, "maximum": 1.0 },
          "hints_used": { "type": "integer", "minimum": 0 },
          "time_spent_seconds": { "type": "integer", "minimum": 0 },
          "selected_option_id": { "type": ["string", "null"] },
          "diagnosed_misconception": { "type": ["string", "null"] },
          "created_at": { "type": "string", "format": "date-time" }
        }
      }
    }
  }
}
```

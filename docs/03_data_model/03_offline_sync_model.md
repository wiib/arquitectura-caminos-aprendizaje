# Especificación del Modelo de Datos: Protocolo de Sincronización Offline-First y Empaquetado de Bundles (VP-04)

El presente documento define la arquitectura, protocolo y estructuras de datos para la **sincronización asíncrona eventual** entre el cliente móvil desconectado y el servicio en la nube, así como el formato de empaquetado de contenidos (**Bundles Offline**), respondiendo a los requerimientos de autonomía offline y consistencia de datos en contextos rurales estipulados en 01_PROPUESTA.md.

---

## 1. Principios del Paradigma Offline-First

1. **Soberanía Operativa Local:** El cliente móvil opera de forma 100% autónoma sobre su base de datos embebida (SQLite). Ninguna acción del estudiante (navegación, acceso a los artefactos, resolución de ejercicios, evaluación formativa, retroalimentación o ramificación del grafo) queda bloqueada por la ausencia de internet.
2. **Persistencia Basada en Eventos Inmutables:** Los intentos de tareas, elecciones de opciones y eventos de interacción se registran como entradas append-only en la bitácora local.
3. **Idempotencia Global:** Toda entidad generada localmente posee un identificador global único (UUIDv4). Si una petición de sincronización se interrumpe y se reintenta, el servidor descarta duplicados sin alterar las métricas.
4. **Resolución Determinista de Conflictos:** Reglas formales claras según la naturaleza del dato (progreso vs. contenidos).
5. **Sincronización Bidireccional al Reconectar:** al recuperar internet, el dispositivo sube su progreso (*upstream*) y recibe los artefactos pendientes, es decir, los bundles aprobados por los docentes mientras estuvo desconectado y las versiones nuevas de los que ya tiene (*downstream*).

### 1.1 Alcance del Funcionamiento sin Conexión

«Sin conexión» significa que **el dispositivo móvil no tiene acceso a internet**. Sin internet, el móvil no alcanza ningún servidor (ni el backend propio BACK ni la nube).

| Capacidad | Sin internet | Con internet |
| :--- | :--- | :--- |
| Acceso a artefactos de aprendizaje | ✅ Los de los bundles ya instalados | ✅ Y además recibe los pendientes |
| Evaluación formativa, Knowledge Tracing y ramificación del DAG | ✅ Local y determinista | ✅ Igual (no depende de la red) |
| Retroalimentación determinista (plantillas) | ✅ | ✅ |
| Retroalimentación inteligente | ✅ Solo en EDGE (SLM local, si el hardware califica); si no, plantilla estática | ✅ EDGE → BACK → NUBE ([jerarquía](../04_llm_contracts/04_inference_tier_hierarchy.md)) |
| Registro de progreso | ✅ En SQLite + `sync_outbox` | ✅ Y se sube al backend |
| Material nuevo publicado por el docente | ⏳ Queda pendiente de recibir | ✅ Se descarga en la sincronización downstream |


> **Alcance implementado en los prototipos (2026-12-29, ver [`05_prototype_realization.md`](../06_views/05_prototype_realization.md)):** la tabla anterior describe la **arquitectura objetivo**. En los prototipos actuales: (a) la implementación de referencia en Python implementa `sync_outbox`, `installed_bundle` y `SyncEngine` verificados con dobles y con el servicio local; (b) la app Android implementa `installed_bundle` en SQLite (`edge_local.db`) y sincronización *downstream* automática en primer plano (`DownstreamSync` + `AutoSyncPolicy`, sin `WorkManager`, sin `sync_outbox` ni subida *upstream*); (c) el servicio FastAPI sirve `POST /sync/downstream` con versiones fijadas (`ADR-019`), mientras `POST /sync/upstream` solo confirma intentos y sesiones guardados en pruebas sintéticas ([ADR-024](../08_adrs/ADR-024-telemetria-sintetica.md)). Por defecto responde 503.
---

## 2. Estrategia de Resolución de Conflictos (Conflict Resolution Policy)

| Tipo de dato | Política aplicada | Justificación pedagógica |
| :--- | :--- | :--- |
| Intentos y telemetría (*Task Attempts*) | Client-Wins (aditivo / *append*) | El esfuerzo del estudiante es soberano e inmutable. |
| Matriz de dominio (*Concept Mastery*) | Monotonic Merging / Recalculate (Max Timestamp + acumulado) | Se actualiza con el último estado válido evaluado. |
| Caminos y artefactos (*Curriculum Bundles*) | Server-Wins / inmutabilidad por versión secuencial | Los cambios docentes crean una nueva versión de bundle. |

- **Telemetría e Intentos (`TASK_ATTEMPT`):** Política **Client-Wins Aditiva**. Cada intento es un registro inmutable con UUID. El servidor inserta únicamente los registros cuyo UUID no exista en la base de datos central (`INSERT ... ON CONFLICT DO NOTHING`).
- **Nivel de Dominio (`CONCEPT_MASTERY`):** Si existen discrepancias entre dispositivos (por ejemplo, si el estudiante usó dos terminales en momentos distintos), el servidor aplica una fusión basada en la marca de tiempo más reciente (`last_evaluated_at`) y consolida los contadores acumulados (`total_attempts = total_attempts_local + total_attempts_server`).
- **Contenidos y Grafos Curriculares (`BUNDLES`):** Política **Server-Wins con Versionado Inmutable**. Los docentes publican versiones secuenciales del camino de aprendizaje ($v_1, v_2, \dots$). El dispositivo móvil mantiene activa la versión $v_i$ que el estudiante esté cursando hasta que concluya el hito de evaluación (`CHECKPOINT`), momento en el cual se aplica la actualización a $v_{i+1}$.

---

## 3. Estructura de la Cola de Sincronización Local (Outbox Pattern)

Para garantizar tolerancia a fallos y atomicidad transaccional, el cliente móvil implementa el patrón **Transactional Outbox** en SQLite:

> **Privacidad (RNF-14, [ADR-022](../08_adrs/ADR-022-proteccion-de-datos-del-menor.md)):** la base local vive en el almacenamiento
> interno de la app, que Android cifra en los teléfonos lanzados con Android 10 o posterior; los registros se identifican
> solo con el `client_id` seudónimo. Cuando esta tabla se implemente con intentos y dominio del estudiante, su contenido
> se cifra además en la app con una clave de Android Keystore (punto 5 de ADR-022).

```sql
-- Tabla de Outbox para sincronización segura ante cortes de red
CREATE TABLE IF NOT EXISTS sync_outbox (
    outbox_id TEXT PRIMARY KEY NOT NULL,
    entity_type TEXT NOT NULL CHECK(entity_type IN ('SESSION', 'TASK_ATTEMPT', 'CONCEPT_MASTERY', 'MISCONCEPTION')),
    entity_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_sync_outbox_order 
ON sync_outbox(created_at ASC);
```

Cuando se ejecuta una acción de aprendizaje:
1. Dentro de una transacción SQLite local, se inserta el registro en la tabla de dominio (ej. `task_attempt`) y simultáneamente en `sync_outbox`.
2. Al completarse la transacción, el dato está seguro en el almacenamiento flash del móvil.
3. El componente **Sync Engine** en segundo plano sondea la conectividad; al recuperar internet, transmite los registros de `sync_outbox` en bloques (*batches*) hacia el backend en la nube.
4. Tras recibir la confirmación HTTP 200 OK con el listado de UUIDs procesados, el cliente móvil purga los registros transmitidos de `sync_outbox` y marca `sync_status = 1` en las tablas de dominio.

---

## 4. Diagrama de Secuencia del Protocolo de Sincronización

```mermaid
sequenceDiagram
    autonumber
    participant App as App Móvil (Cliente)
    participant Outbox as SQLite (Outbox / DB Local)
    participant Net as Monitor de Conectividad
    participant API as API Gateway (Nube)
    participant CloudDB as Base de Datos Nube

    Note over App,Outbox: Fase Offline: Estudiante interactúa
    App->>Outbox: Registrar TASK_ATTEMPT + Insertar en sync_outbox (Atomic Tx)
    Outbox-->>App: Confirmación local persistida

    Note over App,Net: Fase de Detección de Conectividad
    Net->>App: Evento: Conexión a Internet Restablecida
    App->>Outbox: Consultar registros pendientes (LIMIT 50)
    Outbox-->>App: Retornar lista de eventos serializeables

    Note over App,API: Fase de Sincronización Upstream (Deltas)
    App->>API: POST /api/v1/sync/upstream (TelemetryPayload + ClientUUID)
    API->>CloudDB: Inserción idempotente (ON CONFLICT DO NOTHING)
    CloudDB-->>API: Confirmación de persistencia
    API-->>App: HTTP 200 OK { processed_attempt_ids: [...] }

    Note over App,Outbox: Purgado de Outbox
    App->>Outbox: DELETE FROM sync_outbox WHERE entity_id IN (processed_ids)
    App->>Outbox: UPDATE task_attempt SET sync_status = 1

    Note over App,API: Fase Downstream (artefactos pendientes de recibir)
    App->>Outbox: SELECT bundle_id, version FROM installed_bundle
    App->>API: POST /api/v1/sync/downstream { client_id, installed_bundles: [...], class_code }
    API->>CloudDB: Última versión APROBADA de cada bundle asignado al curso del código
    API-->>App: HTTP 200 OK { pending_bundles: [{bundle_id, version, payload_sha256, download_url}] }
    loop Por cada bundle pendiente (nuevo o versión superior)
        App->>API: GET download_url
        API-->>App: Archivo .bundle comprimido
        App->>App: Validar SHA-256 contra payload_sha256
        alt Hash válido
            App->>Outbox: Registrar en installed_bundle e ingerir nodos y plantillas (Tx)
        else Hash inválido
            App->>App: Descartar y conservar la versión anterior
        end
    end
```

### 4.1 Contrato de Sincronización Downstream

El servidor solo ofrece bundles en estado `APPROVED` (RNF-15) y, por cada `bundle_id`, únicamente su versión aprobada más reciente. Un bundle es *pendiente* si el dispositivo no lo tiene o tiene una versión inferior.

**Código de clase (D-03, E-01).** El teléfono se vincula con el código de 6 caracteres que el docente entrega para su curso (alfabeto sin `0`, `O`, `1`, `I` ni `L`; se aceptan minúsculas, espacios y guiones al escribirlo). Con `class_code`, el servidor ofrece solo los bundles que el docente asignó a ese curso; un código inexistente responde `404` y uno mal formado `422`. Sin `class_code`, ofrece todos los publicados, como antes. El código no identifica a ningún estudiante: el servidor solo conoce el `client_id` seudónimo (RNF-14). La app lo valida antes de sincronizar con `GET /api/v1/sync/classes/{class_code}`, que responde `{ "class_code", "course_name", "assigned_bundles" }` y nada del docente. Diseño en `PLAN-consumo-material.md` (CM-D10).

**Caminos reutilizados (ADR-019).** Un curso puede tener caminos de otro docente usados tal como están; el curso guarda la versión aceptada de cada uno (`reused_versions`). Con `class_code`, un camino propio se ofrece en su última versión aprobada y uno reutilizado en la versión aceptada, aunque el autor haya aprobado otra o esté revisando una nueva. `download_url` lleva siempre la versión (`?version=n`) y cada versión aprobada conserva su `.bundle`. Sin `class_code` nada cambia. Detalle en `PLAN-reutilizar-caminos.md`, F3.

```json
// POST /api/v1/sync/downstream  (petición)
{ "client_id": "stu_ecuador_egb_001",
  "installed_bundles": [ { "bundle_id": "9b1deb4d-...", "version": 1 } ],
  "class_code": "K7MP2Q" }

// Respuesta 200
{ "client_id": "stu_ecuador_egb_001",
  "pending_bundles": [ {
      "bundle_id": "9b1deb4d-...", "version": 2,
      "payload_sha256": "e3b0c442...",
      "curriculum_unit": "Ecuaciones de Primer Grado",
      "download_url": "/api/v1/curriculum/bundles/9b1deb4d-.../download?version=2" } ],
  "checked_at": "2026-10-14T15:00:00Z" }
```

Catálogo local de bundles recibidos (SQLite):

```sql
CREATE TABLE IF NOT EXISTS installed_bundle (
    bundle_id TEXT PRIMARY KEY NOT NULL,
    version INTEGER NOT NULL,
    payload_sha256 TEXT NOT NULL,
    file_path TEXT NOT NULL,
    installed_at TEXT NOT NULL
);
```

La app Android (`SqliteInstalledBundleIndex`, base `edge_local.db`) usa estas columnas, con `file_path` relativo a `filesDir/bundles/`, y agrega `title`, `subject` y `grade_level` del `manifest.json` para listar los caminos sin abrir cada paquete.

**Tolerancia a cortes durante la sincronización:** si la conexión se pierde a mitad del ciclo, lo no confirmado permanece en `sync_outbox` y los bundles no descargados siguen pendientes; el siguiente ciclo retoma sin duplicar datos (idempotencia por UUID y por `(bundle_id, version)`).

Implementación de referencia: `SyncEngine` (`prototypes/reference_implementation/src/adaptation_engine/sync/sync_engine.py`) en el cliente y `POST /api/v1/sync/downstream` (`prototypes/reference_implementation/src/cloud_generation_service/api/curriculum_routes.py`) en el servidor; pruebas en `prototypes/reference_implementation/tests/unit/test_offline_sync.py`.

---

## 5. Especificación del Paquete de Distribución Offline (Bundle Format)

Los caminos de aprendizaje y artefactos aprobados por el docente se compilan en un archivo comprimido de extensión `.bundle` (archivo ZIP estándar optimizado), con la siguiente estructura física interna:

```
learning_path_<uuid>_v<version>.bundle
├── manifest.json              # Metadatos del bundle, sumas SHA-256 por archivo y compatibilidad
├── graph.json                 # Grafo DAG: nodos, aristas, prerrequisitos y Bloom levels
├── artifacts/
│   ├── art_001_explanation.json   # Explicación conceptual enriquecida
│   ├── art_002_analogy.json       # Analogía contextual rural/cotidiana
│   ├── art_003_assessment.json    # Evaluaciones con distractores y rúbricas
│   └── templates_catalog.json     # Catálogo de plantillas estáticas validadas
└── checksums.sha256           # Hashes de verificación criptográfica de cada archivo
```

### 5.1 Estructura del Archivo `manifest.json`

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "bundle_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "version": 1,
  "created_at": "2026-09-13T20:55:00Z",
  "subject": "PHYSICS",
  "grade_level": "EGB_SUPERIOR_9NO",
  "curriculum_unit": "Leyes de Newton y Fuerzas en la Naturaleza",
  "bloom_coverage": ["REMEMBER", "UNDERSTAND", "APPLY", "EVALUATE"],
  "rag_anchored": true,
  "bundle_size_bytes": 142560,
  "payload_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "min_app_version": "1.0.0",
  "hardware_compatibility": {
    "min_ram_mb": 2048,
    "recommended_ram_mb": 4096,
    "requires_slm_for_basic_flow": false
  }
}
```

---

## 6. Verificación de Integridad y Carga en Base de Datos Local

Al descargar un nuevo `.bundle`, el cliente móvil realiza el siguiente protocolo de admisión antes de modificar los datos del estudiante:
1. **Validación de Hash:** Se calcula el hash SHA-256 del archivo recibido y se compara contra el valor publicado por la API de la nube. El SHA-256 detecta corrupción, no suplantación: el prototipo no firma criptográficamente los paquetes. Si no coincide, el paquete se descarta de inmediato para prevenir datos corruptos.
2. **Validación de Esquema JSON:** Se valida sintácticamente `graph.json` y los artefactos contra el esquema `learning_path_bundle.json`.
3. **Ingesta Transaccional:** Se abre una transacción en SQLite y se insertan o actualizan los nodos, aristas y plantillas. Si ocurre un fallo en cualquier paso, se ejecuta `ROLLBACK`, preservando el estado funcional anterior del curso.

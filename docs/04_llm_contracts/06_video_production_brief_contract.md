# Contrato de la Guía de Producción Manual de Video (VP-04)

El docente puede producir videos **manualmente** con una herramienta de generación de video (por ejemplo **Google Flow**). El sistema **no genera ni invoca** la herramienta de video: su responsabilidad es entregar al docente el **guion (generado por un LLM), los pasos y las indicaciones** necesarios (RF-24). La decisión está en [ADR-006](../08_adrs/ADR-006-human-in-the-loop-review-and-manual-material.md).

---

## 1. Flujo

```mermaid
sequenceDiagram
    actor D as Docente
    participant P as Portal Web Docente
    participant G as TieredGenerationService
    participant L as LLM (BACK → NUBE)
    participant R as ReviewService
    participant F as Herramienta de video (Google Flow, fuera del sistema)

    D->>P: Solicita video para un nodo (+ indicaciones, duración máxima)
    P->>G: build_video_brief_messages(nodo, objetivo, contenido)
    G->>L: Guion estructurado (JSON), complejidad MEDIUM
    L-->>G: VideoProductionBrief (validado con Pydantic, hasta 3 reintentos)
    G-->>R: add_video_lesson → artefacto VIDEO_LESSON con video_brief
    R-->>P: Borrador actualizado
    D->>P: Descarga la guía (Markdown): escenas, prompts, pasos, checklist
    D->>F: Copia los prompts escena por escena, genera, edita y exporta MP4
    D->>P: Sube el video final (material FINAL → artefacto)
    D->>P: Aprueba el borrador (se incluye el video en el .bundle)
```

Mientras el artefacto `VIDEO_LESSON` no tenga el video final subido, la **aprobación del borrador está bloqueada** (ver [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md), §4). Si el docente prefiere no producir el video, edita el borrador y elimina el artefacto.

---

## 2. Esquema `VideoProductionBrief`

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `title` | string | Título del video |
| `learning_objective` | string | Objetivo de aprendizaje que respalda |
| `target_audience` | string | Por defecto: estudiantes de EGB Superior (12 a 15 años) |
| `recommended_tool` | string | Herramienta sugerida (por defecto «Google Flow»); es una recomendación, no una dependencia |
| `total_duration_seconds` | int (5–900) | Duración total |
| `script_summary` | string | Resumen del guion (se usa también como `text_content` del artefacto) |
| `scenes[]` | lista (≥ 1) | `scene_number`, `duration_seconds` (1–60), `narration`, `visual_description`, `generation_prompt` (listo para copiar), `on_screen_text?` |
| `production_steps[]` | lista (≥ 1) | Pasos ordenados: preparación, generación por escena, montaje, locución, subtítulos, exportación |
| `technical_recommendations[]` | lista | Formato y peso para dispositivos de gama baja (MP4/H.264, 720p, subtítulos incrustados) |
| `review_checklist[]` | lista | Verificación pedagógica previa a la subida |
| `upload_instructions` | string | Cómo entregar el video final al sistema |

---

## 3. Reglas del Prompt de Guion

1. Escenas de 5 a 20 s con narración en español claro apropiado a la edad.
2. Cada `generation_prompt` es autosuficiente (sujeto, acción, entorno, estilo, cámara) y se puede pegar tal cual en la herramienta.
3. Coherencia visual entre escenas (mismo estilo, personajes y paleta) reflejada en los pasos de producción.
4. No introduce conceptos fuera del objetivo ni del contenido del nodo (anclaje curricular).
5. Respuesta exclusivamente JSON; el validador Pydantic aplica el bucle de reintentos con diagnóstico de error.

Ejecuta en complejidad `MEDIUM`: nivel BACK primero y NUBE si BACK no está disponible o falla ([jerarquía](04_inference_tier_hierarchy.md)).

---

## 4. Implementación

| Elemento | Código |
| :--- | :--- |
| `VideoProductionBrief`, `VideoScene` | `prototypes/reference_implementation/src/shared/models/governance_models.py` |
| Prompt, `build_video_brief_messages`, `render_brief_markdown` | `prototypes/reference_implementation/src/cloud_generation_service/llm/video_brief_prompt.py` |
| `TieredGenerationService.generate_video_brief` | `prototypes/reference_implementation/src/cloud_generation_service/llm/tiered_generation.py` |
| `ReviewService.add_video_lesson` | `prototypes/reference_implementation/src/cloud_generation_service/governance/review_service.py` |
| Endpoints | `POST /drafts/{id}/nodes/{node_id}/video-lessons`, `GET /drafts/{id}/artifacts/{artifact_id}/video-brief.md` |

> **Fuera de alcance deliberado:** la integración automática con Google Flow u otro generador de video. Se mantiene manual por decisión del equipo; el contrato permitiría automatizarla en el futuro añadiendo un adaptador sin cambiar el modelo.

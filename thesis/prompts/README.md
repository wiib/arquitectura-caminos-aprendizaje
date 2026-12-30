# Instrucciones reproducidas en la tesis

Texto exacto de las instrucciones de sistema que reproduce el anexo A de la tesis, exportado del código fuente.
Las llaves marcan los datos que el servidor inserta en cada llamada.

| Archivo | Instrucción y versión | Origen en el código |
| :--- | :--- | :--- |
| `cloud_skeleton_skeleton-v2.txt` | `cloud.skeleton`, `skeleton-v2` | `prototypes/reference_implementation/src/cloud_generation_service/llm/skeleton_prompt.py` |
| `cloud_generation_bundle-v2.txt` | `cloud.generation`, `bundle-v2` (vigente) | `.../llm/prompt_templates.py` |
| `cloud_generation_bundle-v1.txt` | `cloud.generation`, `bundle-v1` (histórica, comparaciones 1–3) | `.../llm/prompt_templates.py` |
| `cloud_video_brief_video-brief-v1.txt` | `cloud.video_brief`, `video-brief-v1` | `.../llm/video_brief_prompt.py` |
| `cloud_image_image-v1.txt` | `cloud.image`, `image-v1` | `.../llm/image_prompt.py` |
| `edge_t2_reformulation_t2_reformulacion_v4.txt` | `edge.t2_reformulation`, `t2_reformulacion_v4` (SHA-256 `ca6fb31e9616…`) | `prototypes/edge_feedback_prototype/android/app/src/main/java/ec/edu/ucuenca/tesis/edge/data/TestBanks.kt` |

Las versiones, las huellas y las instrucciones extensas (`node-v5`, `regeneration-v3`) se consultan en
[`docs/04_llm_contracts/prompt_registry.json`](../../docs/04_llm_contracts/prompt_registry.json) y en el código.

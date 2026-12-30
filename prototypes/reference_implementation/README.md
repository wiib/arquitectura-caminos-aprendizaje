# Implementación de Referencia (Python)

Para repetir los ensayos de continuidad, consultar los hallazgos, el plan técnico y el [informe](../../docs/09_evaluation/continuidad-offline.md).

Implementación de referencia de la arquitectura de dos niveles (Cloud y Edge Móvil): el **Servicio de Generación Curricular en la Nube** (FastAPI), el **Motor de Adaptación de Caminos** para el cliente móvil y los **contratos y modelos compartidos** entre ambos. Materializa los contratos descritos en [`docs/04_llm_contracts/`](../../docs/04_llm_contracts/), el modelo de datos de [`docs/03_data_model/`](../../docs/03_data_model/) y los algoritmos de [`docs/05_adaptation_engine/`](../../docs/05_adaptation_engine/).

> Es el equivalente Python de los prototipos Android de `prototypes/`; los dos prototipos móviles (`llm_bench_collector` y `edge_feedback_prototype`) validan el nivel EDGE en hardware real.

## Contenido

| Ruta | Qué contiene |
| :--- | :--- |
| [`src/cloud_generation_service/`](src/cloud_generation_service/README.md) | Microservicio en la nube: API FastAPI, contratos OpenAPI, anclaje curricular RAG, generación por niveles (BACK → NUBE), gobernanza docente y empaquetado de bundles. |
| [`src/adaptation_engine/`](src/adaptation_engine/README.md) | Motor de adaptación Edge Móvil: grafo DAG, Knowledge Tracing, remediación, guardrails deterministas, degradación controlada y sincronización offline. |
| [`src/shared/`](src/shared/README.md) | Modelos Pydantic v2, esquemas JSON Schema y enrutador de niveles (Edge → Back → Nube) compartidos. |
| [`tests/`](tests/README.md) | Suite de pruebas unitarias y E2E (matriz de cobertura por requisito). |
| `PLAN-model-selection-judge.md` | Plan del juez LLM de la selección de modelos y de su calibración (R3–R5): instrumento, jueces, muestra regenerada y conjunto de calibración. |
| `FINDINGS-prompt-engineering.md` | Hallazgos consolidados y vigentes sobre los prompts de todo el repositorio (nube, dispositivo, recolección de datos y juez): versionado, centralización, guías de los proveedores y parámetros. Reemplaza a las dos revisiones siguientes, que se conservan como historial. |
| `PROMPT_ENGINEERING_REVIEW.md` | Auditoría del diseño de prompts: fortalezas, brechas, comparación con buenas prácticas y plan de evaluación. |
| `PROMPT_ENGINEERING_REVIEW_2026-10-23.md` | Revisión de los prompts vigentes (esqueleto, materialización por nodo, regeneración, generación y guía de video): cumplimiento de convenciones, hallazgos y correcciones mínimas. |
| `SKELETON_FIRST_GENERATION_FEASIBILITY.md` | Análisis de factibilidad de generar primero el esqueleto del camino (revisión docente) y después los artefactos por nodo/artefacto, con contexto de nodos vecinos y buenas prácticas de generación por etapas. |
| `SKELETON_FIRST_MANUAL_EVALUATION.md` | Evaluación manual con DeepSeek real: validez estructural, costo, latencia, caché y veredicto de las puertas G1–G6 del plan esqueleto-primero. |
| `FINDINGS-nodos-de-apoyo.md` | Por qué los esqueletos casi no traen nodos de refuerzo (el ejemplo few-shot fijaba la cantidad; Luna no creaba ninguno), evidencia de las corridas guardadas y fuentes, y la regla de nodos de apoyo de `skeleton-v2`. |
| `PLAN-nodos-de-apoyo.md` | Plan de `skeleton-v2`: decisiones, fases, medición con Luna y registro de desviaciones. |
| `FINDINGS-perfiles-sinteticos.md` | Hallazgos sobre cómo definir los perfiles sintéticos de estudiante (BKT como generador independiente del motor) y sobre el origen de los parámetros del motor, con fuentes. |
| `PLAN-simulacion-perfiles-sinteticos.md` | Plan de la simulación del motor de adaptación con tres perfiles sintéticos de estudiante (observación M4 de la revisión) y de la corrección previa del motor (ADR-023). |
| `PLAN-skeleton-first.md` | Plan de implementación con casillas de progreso: decisiones aprobadas, fases 0–4, contratos de datos/API, criterios de aceptación, pruebas y registro de desviaciones. |
| `FINDINGS-curriculum-rag.md` | Verificación del currículo MINEDUC 2019 para Matemática y Ciencias Naturales, corrección de códigos del seed, fuentes de los errores conceptuales y política de recuperación por área. |
| `FINDINGS-textbook-rag.md` | Evaluación de incorporar contenido de libros de texto aprobados por MINEDUC: licencias, diseño de ingesta, recuperación separada y plan de spike acotado. |
| `FINDINGS-model-portability-and-rich-content.md` | Análisis de desacoplamiento de proveedores/modelos y de contenido enriquecido: catálogo de modelos, visualizaciones interactivas con renderizador confiable, imágenes opcionales, seguridad, accesibilidad y evaluación separada. |
| `FINDINGS-block-artifacts.md` | Hallazgos (en inglés) para estructurar el cuerpo de los artefactos en bloques tipados (texto, pasos, visualización, medio, pregunta), ampliar las visualizaciones declarativas (recta numérica, geometría, funciones, simulaciones, diagramas de bloques) e incorporar imagen, audio y video a pedido del docente. |
| `PLAN-block-artifacts.md` | Plan (en inglés) del cuerpo por bloques y de las imágenes a pedido del docente (ADR-014, ADR-015, RF-29): decisiones, fases hasta la corrida `R5` previa al congelamiento de `OE1`, pistas de imágenes y de texto para voz, y registro de desviaciones. |
| `PLAN-curriculum-expansion.md` | Plan (en inglés) para ampliar el corpus curricular y el catálogo del portal de 13 a 30 destrezas imprescindibles (`D-25`): las 17 destrezas, decisiones, invariantes, regresión de la recuperación, corrida exploratoria y texto de traspaso para una sesión nueva. |
| `pyproject.toml` | Dependencias y configuración de `pytest`. |
| `.env.example` | Plantilla de variables de entorno (copiar a `.env`). |
| `scripts/expert_review.py` | Selección del material (`build`), hojas de codificación de los comentarios (`coding-sheet`) y análisis de la revisión con expertos (`analyze`), sin llamadas a modelos ([protocolo](../../thesis/EXPERT_REVIEW_PROTOCOL.md), §6, puntos 8 y 9). Después de las sesiones: `expert_review_forms.py convert` → `coding-sheet` → los dos autores codifican por separado → hoja conciliada → `analyze` con las tres hojas (`--codificacion-a`, `--codificacion-b`, `--codificacion-conciliada`, y `--perfil` si se usó en `coding-sheet`), que añade `codificacion` y `triangulacion` a `analisis.json` y escribe `triangulacion.csv`. Sin las hojas, `analyze` se comporta como antes. |
| `scripts/architecture_review_form.py` | Formulario de Google de la revisión externa de la arquitectura (B-07, [protocolo](../../thesis/ARCHITECTURE_REVIEW_PROTOCOL.md) v0.2), sin llamadas a modelos. `generate --commit <sha> --site-url <sitio> --fecha-limite <texto> --output-dir <nuevo>` escribe `formulario.gs` (Apps Script para script.google.com, con enlaces al sitio de la revisión) y `manifest.json` desde [`ARCHITECTURE_REVIEW_FORM.json`](../../thesis/ARCHITECTURE_REVIEW_FORM.json); `--prueba` marca el formulario como prueba en el título y la descripción. `instrument` regenera la versión legible [`ARCHITECTURE_REVIEW_INSTRUMENT.md`](../../thesis/ARCHITECTURE_REVIEW_INSTRUMENT.md). |
| `scripts/review_site_export.py` | Sitio de documentación de la revisión externa (B-07, `RA-D3`). `export --commit <sha> --site-dir <clon de wiib/revision-arquitectura>` copia `docs/` de ese commit y le aplica la edición del sitio (`thesis/REVIEW_SITE_EDITION.json`: exclusiones, cambios exactos por documento, recuadros «En breve» y frases prohibidas); quita las referencias a lo no publicado y falla si queda alguna; escribe la configuración de MkDocs, `build.sh`, `.do/app.yaml` (DigitalOcean App Platform) y `FUENTE.json`. `check --commit <sha> --edicion <json>` lista lo pendiente sin escribir nada. MkDocs se instala solo en el repositorio del sitio. |
| `scripts/architecture_review_responses.py` | Respuestas de la revisión externa de la arquitectura (B-07, [protocolo](../../thesis/ARCHITECTURE_REVIEW_PROTOCOL.md) v0.8), sin llamadas a modelos. `seudonimizar --csv <descarga> (--invitados <lista> \| --confirmado-por-autor <n>) --tabla-codigos <archivo fuera del repo> --output-dir <nuevo>` aplica las reglas de la §3 (corte, correos fuera de la lista, último envío, consentimiento, elegibilidad; `--corregir-elegibilidad <marca>` registra un dato de perfil corregido por el autor), asigna EA1, EA2… por la marca de tiempo del envío que cuenta, quita el correo y escribe `respuestas.csv`, `aparte.csv` y `registro.json`; la tabla correo–código queda fuera del repositorio. `analizar --respuestas <csv> --output <nuevo>.md` resume la Parte 1 y compara la Parte 2 con la autoevaluación del *commit* congelado (`e9ca607`). |
| `scripts/expert_review_serve.sh` | Arranque de una sesión de la revisión con expertos: almacenamiento vacío, portal compilado y Quick Tunnel de Cloudflare (`--public`) o solo local (`--local`) (plan). |
| `scripts/expert_review_seed.sh` | Carga el camino de demostración en una sesión en marcha, al terminar el recorrido por el portal; no sobrescribe nada (plan, `CD-12`). |

## Ejecutar

Desde esta carpeta (`prototypes/reference_implementation/`):

```bash
# Dependencias (usa el entorno virtual de la raíz del repositorio)
../../.venv/bin/pip install -e .

# Extras opcionales: `eval` (juez de la selección de modelos) y `analysis` (modelos estadísticos de la evidencia)
../../.venv/bin/pip install -e '.[eval,analysis]'

# Pruebas
../../.venv/bin/pytest -v

# Servicio en la nube
../../.venv/bin/uvicorn src.cloud_generation_service.main:app --reload --port 8000
```

También puedes lanzar las pruebas desde la raíz del repositorio con `pytest prototypes/reference_implementation`.

Estado de referencia (2026-11-30, al integrar `main` con `fix/validador-bloques` en `fix/remediacion-auditoria`): **1 678 pruebas** recolectadas (1 677 aprobadas y 1 omitida porque falta `statsmodels`), 4 más porque la materialización por nodo exige el cuerpo por bloques (ADR-014). Estado de referencia (2026-11-28, al integrar `docs/revision-pdf-capitulos-1-5` en `fix/remediacion-auditoria`): **1 674 pruebas** recolectadas (1 673 aprobadas y 1 omitida porque falta `statsmodels`), incluidas las 42 de la reformulación en el servidor. Estado de referencia (2026-11-26, rama `feature/reformulacion-nube`): **1 623 pruebas** recolectadas, 42 más por la reformulación en el servidor (detalle en [`tests/README.md`](tests/README.md)). Estado de referencia (2026-11-23, noche): **1 582 pruebas** aprobadas, una más que al integrar `main` (`test_ab_evaluation.py`: un reintento con otra versión del esqueleto se rechaza, adenda B). Al integrar `main` en `fix/remediacion-auditoria` (2026-11-23): **1 581 pruebas** recolectadas, las 1 570 de la rama más 11 de `test_cloud_tts.py` (detalle en [`tests/README.md`](tests/README.md)). Estado de referencia (2026-11-22, rama `fix/remediacion-auditoria`, tras integrar `feature/expert-review-showcase`, `docs/adenda-b-confirmatoria` y Fase 3): **1 570 pruebas recolectadas y aprobadas en Linux** (ver desglose en [`tests/README.md`](tests/README.md)). Históricamente: 2026-11-20 (1419), 2026-11-12 (1227), 2026-11-09 (1217), 2026-11-08 (1169), 2026-11-07 (1087) y 1085 al integrar en `main` la
síntesis de voz (1025 de `main` más 31) y, después, el modelo por defecto de ADR-016 y los intervalos sin cota (`B-D16`,
`node-v4`, `regeneration-v3`; 29 más). En un worktree sin `.env` hacen falta las variables del catálogo (ver
[`tests/README.md`](tests/README.md)). En Windows, sin `.env` y sin el extra `analysis`, la suite de la síntesis de voz
aprobó 1046, omitió 1 y falló 9 por la plataforma o por la configuración local (detalle en
[`tests/README.md`](tests/README.md)). La suite no realiza
llamadas reales a ningún proveedor: los clientes LLM se sustituyen por dobles y el adaptador de Gemini usa
`httpx.MockTransport`.

## Proveedores de modelos y contenido enriquecido

La generación depende del protocolo `TextGenerationClient` y de un catálogo explícito
([ADR-010](../../docs/08_adrs/ADR-010-model-catalog-and-provider-adapters.md)): `ModelCatalog` resuelve IDs
`proveedor:modelo` y `build_text_client` elige `OpenAICompatibleClient` (DeepSeek, OpenAI, nivel BACK) o
`GeminiClient` (endpoint nativo). Un ID fuera del catálogo se rechaza con HTTP 422.

| Variable | Propósito | Defecto |
| :--- | :--- | :--- |
| `CLOUD_LLM_MODEL` | Modelo cloud por defecto (`proveedor:modelo`); vacío = valor por defecto | `openai:gpt-6-luna` si el grupo de OpenAI lo registra; si no, `deepseek:<DEEPSEEK_MODEL>` (ADR-016) |
| `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, `DEEPSEEK_MODEL` | Entrada DeepSeek (línea base, siempre registrada) | `deepseek-chat` |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `OPENAI_INPUT_COST_PER_MILLION_USD`, `OPENAI_OUTPUT_COST_PER_MILLION_USD` | Entrada OpenAI; solo se registra con el grupo completo | Ausente |
| `GEMINI_API_KEY`, `GEMINI_BASE_URL`, `GEMINI_MODEL`, `GEMINI_INPUT_COST_PER_MILLION_USD`, `GEMINI_OUTPUT_COST_PER_MILLION_USD` | Entrada Gemini; solo se registra con el grupo completo | Ausente |
| `OPENAI_CACHED_INPUT_COST_PER_MILLION_USD`, `GEMINI_CACHED_INPUT_COST_PER_MILLION_USD` | Opcionales: tarifa de la entrada servida desde caché (`R7` del protocolo de selección); no forman parte del grupo obligatorio | Ausente: la caché se cobra como entrada normal |
| `BACK_LLM_BASE_URL`, `BACK_LLM_MODEL`, `BACK_LLM_API_KEY` | Nivel BACK compatible OpenAI | Nivel no configurado |
| `RICH_CONTENT_ENABLED` | El prompt por nodo solicita una visualización cuando el concepto es lineal (bloque `VISUAL` en `node-v3` y `node-v4`, `rich_content` en `node-v2`) | `true` |
| `NODE_PROMPT_VERSION` | Versión del prompt por nodo: `node-v4` (bloques con intervalos sin cota, B-D16), `node-v3` (bloques, ADR-014; banco de la selección de modelos) o `node-v2` (texto libre) | `node-v4` |

El contenido enriquecido (`rich_content`, `CARTESIAN_PLOT`) se valida con Pydantic y JSON Schema y se revisa con
el flujo docente normal; portal y app lo dibujan con un componente confiable, sin ejecutar HTML/JS generado
([ADR-011](../../docs/08_adrs/ADR-011-rich-content-contract.md)).

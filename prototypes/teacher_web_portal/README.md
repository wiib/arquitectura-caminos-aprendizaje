# Portal Web Docente (prototipo)

Prototipo funcional del **Portal Web Docente** de la arquitectura: el contenedor `web_app` descrito en
[`docs/10_user_interfaces/02_teacher_web_portal_ui.md`](../../docs/10_user_interfaces/02_teacher_web_portal_ui.md).
Permite **crear caminos de aprendizaje**, **cargar material de referencia** y **modificar caminos**
(regenerarlos con instrucciones o editar sus artefactos a mano), siempre bajo revisión humana.

- **Stack**: React 18 + TypeScript + Vite, React Router, React Flow (`@xyflow/react`) para el grafo del camino,
  CSS propio con variables de diseño (sin librerías de UI).
- **Backend**: el servicio existente `prototypes/reference_implementation/src/cloud_generation_service`
  (FastAPI), extendido con dos capacidades nuevas; ver [Cambios en el backend](#cambios-en-el-backend).
- **Idioma**: la interfaz está en español y evita jerga técnica (RF-05): nunca se habla de "prompt", "modelo" ni
  "tokens".

El plan de trabajo y su estado casilla por casilla están en `PLAN.md`.

## 1. Cómo ejecutar

Requisitos: Node ≥ 20 y el entorno virtual `.venv` del repositorio (Python 3.14).

```bash
# Terminal 1 — backend (puerto 8000)
cd prototypes/reference_implementation
../../.venv/bin/uvicorn src.cloud_generation_service.main:app --reload --port 8000

# Terminal 2 — portal docente (puerto 5173, proxy /api → :8000)
cd prototypes/teacher_web_portal
npm install
npm run dev
```

Abra <http://localhost:5173> e identifíquese con un seudónimo (por ejemplo `docente.demo`). No hay autenticación
real: el seudónimo se guarda en `localStorage` y se envía como cabecera `X-User-Id`, que en producción inyecta
el API Gateway.

La generación usa la jerarquía de niveles del backend. Sin clave de nube configurada, el servicio responde
`503` y el asistente muestra un mensaje claro con opción de reintentar.

### Comandos útiles

| Comando | Descripción |
| :--- | :--- |
| `npm run dev` | Servidor de desarrollo con proxy a la API. |
| `npm run typecheck` | Verificación de tipos (`tsc --noEmit`). |
| `npm test` | Pruebas unitarias y de interfaz (Vitest + Testing Library). |
| `npm run build` | Verificación de tipos + compilación a `dist/`. |
| `npx vite preview` | Sirve `dist/` en `127.0.0.1:4173` con el mismo proxy a la API; admite nombres `*.trycloudflare.com` para la revisión con expertos (plan). |

## 2. Pantallas y requisitos cubiertos

| Pantalla | Archivo | Requisito / decisión |
| :--- | :--- | :--- |
| D-01 Inicio de sesión (simulado) | `src/screens/LoginScreen.tsx` | RNF de acceso; seudónimo → `X-User-Id` |
| D-02 Panel de inicio | `src/screens/DashboardScreen.tsx` | RF-05: indicadores en lenguaje docente |
| D-03 Cursos (parcial) | `src/screens/CoursesScreen.tsx` | RF-14: código de clase y asignación de caminos aprobados; caminos de otros docentes usados tal como están, con su versión (ADR-019) |
| Reutilización de caminos (ADR-019) | `src/components/ExistingPaths.tsx` (paso 1 del asistente), `src/components/PathUpdates.tsx` (Panel), «Crear nueva versión» en `ReviewerScreen.tsx` | Caminos de otros docentes para la destreza: ver, usar tal como está o crear mi versión; avisos de versión nueva; versión nueva de un camino aprobado |
| D-04 Asistente de generación (4 pasos) | `src/screens/WizardScreen.tsx` + `src/components/StepWizard.tsx` | RF-01, RF-02, RF-03 |
| D-05 Progreso de generación | `src/components/GenerationProgress.tsx` | UX de espera (30–90 s) |
| D-04b Revisión de estructura | `src/screens/PlanReviewScreen.tsx` + `src/components/PlanEditor.tsx` | RF-01, RF-22, RNF-15 |
| D-05b Materialización por nodo | `src/components/MaterializationPanel.tsx` | RF-01, RF-25 |
| D-06b Estructuras del camino | `src/screens/PlansScreen.tsx` | RF-01, RF-22 |
| D-06 Bandeja de borradores | `src/screens/InboxScreen.tsx` | RF-22: todo pasa por revisión |
| D-07 Revisor de camino | `src/screens/ReviewerScreen.tsx` | RF-22, RF-23 |
| D-08 Editor de artefacto | `src/screens/ArtifactEditorScreen.tsx` | RF-23: edición acotada con revalidación |
| D-09 Guía de video | `src/components/VideoGuide.tsx` | RF-24 |
| D-10 Biblioteca de material | `src/screens/MaterialsScreen.tsx` | RF-23: material `REFERENCE` y `FINAL` |
| D-11 Publicación y descarga | `src/screens/PublicationScreen.tsx` | RF-06, RF-14 |

D-03 está en parte: la pantalla Cursos (`/cursos`) crea cursos, muestra su código de clase de 6 caracteres, lo
cambia tras confirmar y asigna a cada curso la última versión aprobada de los caminos del docente; el teléfono
vinculado con ese código recibe solo esos caminos al sincronizar
(PLAN-consumo-material.md). Falta la tabla de estudiantes
con su apodo, última sincronización y avance.

Fuera de alcance en este prototipo: la tabla de estudiantes de D-03, D-12 (analíticas), D-13 (administración),
autenticación real y comparación entre versiones.

### 2.1 Flujo esqueleto-primero (opcional)

Con `VITE_SKELETON_FIRST=true` (ver `.env.example`), el asistente crea una **estructura** (`POST /plans`) que el
docente revisa y edita antes de generar contenido. Las pantallas nuevas son `PlansScreen` (`/planes`) y
`PlanReviewScreen` (`/planes/:id`); la materialización se sigue desde el mismo panel y termina en el revisor de
siempre. Sin la bandera, el asistente conserva la generación one-shot como camino por defecto.

## 3. Las tres capacidades mínimas

### 3.1 Crear un camino de aprendizaje (D-04/D-05)

1. **¿Qué va a enseñar?** Área, grado y buscador de destreza curricular (consulta con retardo a
   `GET /api/v1/curriculum/skills`). Se muestran el texto oficial de la destreza y los errores frecuentes
   documentados. La selección es **opcional con aviso**: el índice del prototipo contiene destrezas verificadas
   de Matemática (7) y Ciencias Naturales (6) para 8vo–10mo; bloquear el asistente para las demás áreas no
   aportaba valor.
2. **Objetivo de aprendizaje** (mínimo 10 caracteres, precargable desde la destreza) y **nivel de Bloom**
   explicado con verbos y ejemplos.
3. **Material propio opcional** (`REFERENCE`): subida por arrastrar y soltar; se avisa que el currículo oficial
   prevalece sobre el material aportado.
4. **Revisión**: resumen, número estimado de nodos, tipos de recurso que se quieren generar, revisores
   adicionales y estimación de tiempo. Los tipos elegidos se envían como `requested_artifact_types` y llegan al
   prompt de generación.

Durante la espera se muestran las etapas ("Buscando la destreza…", "Redactando…", "Verificando…") y, si algo
falla, el formulario se conserva en `sessionStorage` para reintentar sin perder el trabajo.

### 3.2 Cargar material (D-04/D-10)

La biblioteca `src/screens/MaterialsScreen.tsx` tiene dos pestañas según el rol del material:

- **Material de referencia** (`REFERENCE`): contexto que orienta la generación. No requiere elegir un camino.
- **Material definitivo** (`FINAL`): sustituye el contenido de un artefacto concreto; exige elegir camino y
  recurso destino. Al adjuntarlo, el artefacto pasa a origen `TEACHER_MANUAL` y **ninguna regeneración lo
  sobrescribe**.

Se muestran tipo, tamaño, descripción, huella SHA-256 y el camino al que está vinculado. El límite de 100 MB por
archivo es visible y se comprueba antes de subir.

### 3.3 Modificar un camino (D-07/D-08)

- **Regenerar con instrucciones**: es un flujo de dos pasos (`POST /review` con `REQUEST_REGENERATION` y luego
  `POST /regenerate`). El comentario con las instrucciones es obligatorio; el material propio se conserva y las
  ediciones de texto se reemplazan por la nueva versión (el diálogo lo advierte).
- **Rehacer esta parte**: en un recurso con cuerpo por bloques (ADR-014), cada parte de la vista del estudiante
  ofrece esta acción. Abre el mismo diálogo con «Solo esta parte» marcada y envía `target_block_ids`; el servidor
  cambia solo esa parte y conserva el resto del recurso, incluidas las ediciones del docente. Un espacio con una
  imagen del docente no se puede rehacer hasta quitarla; uno con imagen generada sí, y queda vacío.
- **Imágenes del recurso** (ADR-015, RF-29): bajo las tarjetas del nodo, cada espacio de imagen del recurso elegido
  ofrece Generar imagen, Subir imagen, Aceptar, Generar otra y Quitar según su estado
  (`src/components/MediaSlots.tsx`). Las imágenes se descargan como blob porque la ruta del archivo exige
  `X-User-Id` (`src/hooks/useDraftMedia.ts`). Una imagen que quedó sin espacio aparece en un aviso para colocarla o
  descartarla, y la aprobación sigue bloqueada (HTTP 409) mientras haya una imagen por revisar.
- **Editar a mano**: formulario estructurado (nunca JSON crudo) con contenido, pistas ordenables, rúbrica de 2 a
  5 opciones (correcta, explicación y error conceptual tomado de las *misconceptions* de la destreza) y
  plantillas de retroalimentación por categoría con marcadores insertables.
- Las plantillas se validan **en vivo** con las mismas reglas del dispositivo móvil: marcadores permitidos
  (`{student_error}`, `{rule}`, `{guiding_question}`, `{concept}`), entre 15 y 60 palabras y sin términos
  prohibidos. Así la plantilla siempre es un respaldo válido sin conexión.
- **Recursos por partes** (ADR-014): el contenido se edita parte por parte (texto y su función, pasos, resultado final,
  pendiente e intersección de las rectas), con botones para mover, quitar y agregar textos. El portal avisa antes de
  guardar si el orden de las partes no corresponde al tipo de recurso (`src/domain/blockLayout.ts`, copia de las
  reglas del servidor); la pregunta se edita en «Evaluación».
- Al guardar, el servidor revalida el esquema y marca el artefacto como `TEACHER_EDITED`.

## 4. Cambios en el backend

Se extendió el servicio de generación en sitio (`prototypes/reference_implementation/src/cloud_generation_service`):

| Cambio | Archivo |
| :--- | :--- |
| `GET /api/v1/curriculum/skills` y `GET /api/v1/curriculum/skills/{code}` (catálogo de destrezas con errores frecuentes) | `api/catalog_routes.py` (nuevo), `rag/retriever.py` (`list_skills`, `get_skill`), `main.py` |
| `GET /api/v1/drafts` enriquecido (asignatura, grado, Bloom, conteos, revisores, última decisión) | `api/review_routes.py` |
| `requested_artifact_types` en la petición de generación y en el prompt | `api/curriculum_routes.py`, `llm/prompt_templates.py` |
| Documentación de la API | `docs/03_data_model/04_review_and_material_model.md`, `src/cloud_generation_service/README.md` |

Pruebas del backend: `.venv/bin/python -m pytest prototypes/reference_implementation` → **1 570 en verde** (2026-11-22).

## 5. Pruebas y verificación

| Comprobación | Resultado |
| :--- | :--- |
| `pytest` (backend) | **1 581** recolectadas (2026-11-23, con `main` integrado; 1 570 passed en Linux el 2026-11-22) |
| `npm run typecheck` | sin errores |
| `npm test` (Vitest + Testing Library) | **237 passed en 34 archivos** (2026-11-22, tras integrar `feature/expert-review-showcase` y `ADR-021`). Antes: 231 en 34 archivos (2026-11-20, `feature/portal-ayudas`) y 224 en 33 archivos (`feature/portal-flujo-docente`) |
| `npm run build` | `dist/` generado correctamente |

Las pruebas del frontend cubren el cliente HTTP (cabecera `X-User-Id`, mapeo de 401/403/404/409/422/503,
multipart), las reglas de la máquina de estados, la validación de plantillas, el cálculo de capas y los anclajes del grafo (React Flow) y las
pantallas principales (asistente, bandeja, revisor, editor, materiales, publicación, cursos, planes estructurales y materialización),
el aviso de nodos sin refuerzo en la revisión de estructura, la elección de nodos con el teclado y «Anterior/Siguiente», el avance estimado de la generación, los «Siguientes pasos» tras aprobar, el guion de video, el cuerpo por bloques en la vista del estudiante, «Rehacer esta parte» (regeneración por bloques), el editor por partes con
las reglas de orden por tipo de recurso y la redacción de los cambios por parte (ADR-014).

### Validación manual con generación real

Ejecutada contra la API real (DeepSeek) con el backend en `localhost:8000`:

1. `GET /curriculum/skills?q=ecuaciones` devuelve 2 destrezas; el detalle por código entrega la fuente oficial y
   los errores frecuentes; sin identidad responde `401` y un código inexistente `404`.
2. `POST /curriculum/generate-learning-path` con `requested_artifact_types` de 4 tipos creó un camino de 5 nodos
   y 10 artefactos en ~61 s (nivel `CLOUD` tras descartar `BACK`), respetando los tipos solicitados.
3. `PUT /drafts/{id}/bundle` con el texto editado guardó los cambios y marcó solo ese artefacto como
   `TEACHER_EDITED`, conservando el resto como `AI_GENERATED`.
4. `POST /review` (`REQUEST_REGENERATION`) + `POST /regenerate` produjo la versión 2 (6 nodos) y conservó el
   material manual.
5. `POST /review` (`APPROVE`) marcó el camino como aprobado con su SHA-256; una segunda aprobación responde
   `409`. La descarga del paquete devolvió un ZIP con `graph.json`, los artefactos, `manifest.json` y
   `checksums.sha256`, con la misma huella publicada.
6. El proxy de desarrollo de Vite (`/api` → `:8000`) funcionó con y sin identidad (respuesta `401`).

### Validación manual del flujo esqueleto-primero (2026-10-21)

Con `VITE_SKELETON_FIRST=true` y `deepseek-flash`, el recorrido completo se ejecutó en el navegador:

1. El asistente creó una estructura de 6 nodos, 11 recursos y 5 conexiones en 13,5 s (destreza M.4.1.21,
   10mo de básica, Bloom Aplicar; cinco tipos solicitados, sin video) y la dejó en `PENDING_PLAN_REVIEW`.
2. La edición cambió un título y el umbral de dominio (0,7 → 0,75); el servidor creó la revisión 2 conservando
   todos los `node_id`, `artifact_id` y aristas.
3. La aprobación habilitó la materialización: 6/6 nodos en orden topológico (incluida la rama de refuerzo),
   51.591 tokens, $0,010421 y 102,6 s de generación. Un nodo necesitó una reparación interna, registrada en
   las métricas del trabajo.
4. El borrador nació en `PENDING_REVIEW` con la estructura congelada (6 nodos, 11 artefactos y las mismas
   aristas), 2.420 palabras y dos evaluaciones de 4 opciones. Se revisó un nodo y se aprobó; el paquete ZIP
   descargado contiene `graph.json`, 11 artefactos, `manifest.json` y `checksums.sha256`, sin discrepancias.
5. Las instantáneas de la estructura (revisiones 1–5) siguen disponibles en `GET /plans/{id}/versions`.

Es evidencia de implementación (L1) de una sola corrida y un solo objetivo; no forma parte de la muestra
confirmatoria de Fase 4. Detalle en
`PLAN-skeleton-first.md`.

## 6. Limitaciones conocidas

- **Sin autenticación real**: el seudónimo y el rol se guardan en el navegador. En producción los inyecta el API
  Gateway.
- **Ediciones de texto y regeneración**: una regeneración de camino completo reemplaza el texto editado a mano;
  solo el material propio (`FINAL`) queda protegido. La interfaz lo advierte antes de regenerar y, si el modelo
  pierde material propio, este se reinserta o la regeneración se cancela con un error explícito.
- **Alcance de la regeneración**: resuelto. El diálogo de regeneración propone el **nodo seleccionado** como
  ámbito (con la opción «Todo el camino»); en modo acotado solo ese subgrafo entra al prompt y el servidor
  empalma la respuesta sobre la versión vigente, de modo que el resto del camino no puede cambiar. La vista
  «Cambios de esta versión» describe qué cambió. Antecedentes en
  `FINDINGS-regeneration.md` y detalle en
  `PLAN-regeneration-scope.md`.
- **Historial de versiones**: se conservan las **últimas cinco** instantáneas por borrador; no hay historial
  completo ni un selector de versiones para revertir.
- **Título y umbral de dominio del nodo**: todavía no se editan desde D-08.
- **Catálogo curricular acotado**: el índice del prototipo contiene **30 destrezas imprescindibles** distribuidas en los ocho bloques de Matemática y Ciencias Naturales (ampliado desde las 13 iniciales el 2026-11-12, `D-25`), verificadas contra el currículo MINEDUC 2019; la evidencia de generación cubre 12 de ellas. Física, Química y Tecnología aún no están indexadas.
- **Publicación parcial**: el paquete aprobado se descarga o se asigna a un curso (D-03), pero la pantalla de
  publicación (D-11) todavía no muestra a qué cursos está asignado.
- **Video**: el sistema genera el guion y los prompts (con indicaciones opcionales del docente), no el video; la
  producción y la subida del archivo final son manuales (D-09). El video subido se reproduce en la vista del estudiante
  (ADR-021, `useMaterialFile`).

## 7. Estructura

```
teacher_web_portal/
├── FINDINGS-regeneration.md # investigación: alcance de la regeneración y localidad de las ediciones
├── PLAN.md                 # plan aprobado y su progreso (con desviaciones documentadas)
├── PLAN-ui-refinement.md   # retoque de la interfaz antes de la revisión con expertos
├── PLAN-flujo-revision-docente.md # grafo seleccionable, guion de video, avance sin subir y progreso estimado
├── PLAN-ayudas-contextuales.md # tooltips accesibles en lenguaje docente
├── README.md               # este archivo
└── src/
    ├── api/                # types.ts (espejo TS de los modelos) y client.ts (fetch, X-User-Id, ApiError)
    ├── components/         # Chip, PathGraph, PhonePreview, DecisionBar, StepWizard, HistoryPanel,
    │                       # MaterialAttachModal, VideoGuide, UploadDropzone, Modal, Toast, Feedback, GenerationProgress,
    │                       # BlockEditor, VisualFigures, MediaSlots, NodeStepper, MaterializationPanel, Tooltip
    ├── domain/             # catálogo de etiquetas/opciones, límites compartidos con el backend y orden de las partes (blockLayout)
    ├── hooks/              # useDraft, useDraftList, useDraftMedia, useSkills
    ├── screens/            # Login, Dashboard, Wizard, Inbox, Reviewer, ArtifactEditor, Materials, Publication
    ├── state/              # sesión simulada (seudónimo + rol)
    ├── styles/             # tokens, base, layout, components, screens
    ├── test/               # setup de Vitest, fábricas de datos y utilidades de render
    └── utils/              # draftActions, graph, templateValidation, feedbackPreview, format
```

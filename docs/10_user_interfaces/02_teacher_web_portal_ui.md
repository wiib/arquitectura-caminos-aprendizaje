# Especificación de Interfaz: Portal Web Docente (VP-01 / Cloud Tier)

Este documento define las pantallas, flujos y reglas de interacción del **Portal Web Docente** (contenedor `web_app`, TypeScript + React) usado por docentes STEM de EGB Superior **sin formación técnica** (STK-01), por evaluadores pedagógicos (STK-03) y por el administrador/FinOps (STK-05). Concreta en la presentación los requisitos RF-01 a RF-07 y RF-22 a RF-24, y los atributos RNF-09 y RNF-15.

> **Principio rector de la interfaz:** *el docente decide, la IA propone.* El portal oculta por completo prompts, temperaturas, tokens y modelos (RF-05, CRN-02); en su lugar habla de destrezas, objetivos, niveles de Bloom y estudiantes. Ningún contenido llega al estudiante sin un clic explícito de **Aprobar** (RNF-15).

---

## 1. Perfiles y Permisos

| Rol | Acceso |
| :--- | :--- |
| **Docente** (STK-01) | Sus cursos, generación, borradores propios o asignados (`reviewer_ids`), materiales, publicación, analíticas de sus cursos |
| **Evaluador pedagógico** (STK-03) | Solo lectura de borradores asignados + formulario de rúbrica 1–5 (alineación, claridad, gradación) |
| **Administrador / FinOps** (STK-05) | Configuración institucional, métricas de generación y costo, distribución por nivel de la jerarquía |

La identidad la establece el API Gateway; el portal solo envía el token de sesión (el servicio recibe `X-User-Id`).

---

## 2. Mapa de Navegación

```mermaid
flowchart LR
    D01["D-01 Inicio de sesión"] --> D02["D-02 Panel"]
    D02 --> D03["D-03 Cursos y estudiantes"]
    D02 --> D04["D-04 Asistente de generación"]
    D04 --> D05["D-05 Progreso de generación"]
    D04 -.bandera esqueleto-primero.-> D04b["D-04b Revisión de estructura"]
    D04b --> D05b["D-05b Materialización por nodo"]
    D05b --> D07["D-07 Revisor de borrador"]
    D05 --> D07
    D02 --> D06["D-06 Bandeja de borradores"]
    D02 --> D06b["D-06b Estructuras del camino"]
    D06b --> D04b
    D06 --> D07
    D07 --> D08["D-08 Editor de artefacto"]
    D07 --> D09["D-09 Guía de producción de video"]
    D07 --> D11["D-11 Publicación"]
    D02 --> D10["D-10 Biblioteca de materiales"]
    D02 --> D12["D-12 Analíticas de progreso"]
    D02 --> D13["D-13 Administración y costos"]
```

**Layout general:** barra lateral izquierda colapsable (Panel, Generar, Estructuras, Borradores, Materiales, Cursos, Analíticas, Administración*), barra superior con buscador y avatar, contenido principal. Diseño responsivo: escritorio ≥ 1280 px como objetivo, utilizable en tablet (≥ 768 px); en móvil solo lectura y aprobación.

---

## 3. Catálogo de Pantallas

### D-01 Inicio de sesión
Correo institucional + contraseña (o SSO institucional). Recuperación de contraseña. Sin registro abierto: las cuentas las crea la institución.

### D-02 Panel
| Widget | Contenido |
| :--- | :--- |
| **Pendientes de revisión** | Contador y lista de borradores `PENDING_REVIEW` y `CHANGES_REQUESTED` con antigüedad |
| **Acción principal** | Botón grande "Crear camino de aprendizaje" → D-04 |
| **Actualizaciones de caminos que usa** ([ADR-019](../08_adrs/ADR-019-reutilizacion-de-caminos-entre-docentes.md)) | Solo si hay: por cada camino de otro docente que usa tal como está y cuyo autor publicó una versión nueva, la versión que usan sus cursos, la nueva, los cursos afectados y los cambios en palabras («1 paso modificado: …», «El contenido no cambió»). **Aceptar actualización** pasa sus cursos a la versión nueva; **Mantener mi versión** (con confirmación) crea una copia a su nombre en borrador y abre D-07; sus cursos siguen en la versión que tenían. No identifica al autor (`PathUpdates.tsx`) |
| **Alertas de estudiantes** | "5 estudiantes agotaron el refuerzo en *Despeje de ecuaciones*" (D_max = 2 alcanzado) → D-12 |
| **Últimas sincronizaciones** | Dispositivos sincronizados en las últimas 24 h por curso |
| **Tiempo ahorrado** | Estimación de minutos de generación vs. elaboración manual (CRN-01, indicador de la tesis) |

### D-03 Cursos y estudiantes
- Lista de cursos/paralelos (p. ej. "9no A – Matemática") con **código de clase** de 6 caracteres para vincular la app (E-01) y opción de regenerarlo.
- Tabla de estudiantes por **apodo** (seudónimo), último sync, caminos instalados, progreso. Sin nombres reales ni datos sensibles (RNF-14).
- Asignación de caminos publicados al curso.
- **Estado en el prototipo:** la pantalla Cursos (`/cursos`, `CoursesScreen.tsx`) crea cursos, muestra el código de clase (alfabeto sin 0, O, 1, I ni L), lo regenera tras confirmar y asigna o quita la última versión aprobada de cada camino del docente. El teléfono vinculado con el código recibe solo los caminos asignados a su curso (`POST /api/v1/sync/downstream` con `class_code`). Las rutas están en [01_cloud_generation_contracts.md](../04_llm_contracts/01_cloud_generation_contracts.md) y el plan en PLAN-consumo-material.md. Los caminos de otros docentes usados tal como están (ADR-019) aparecen aparte, en «Caminos de otros docentes, tal como están», con la versión que aceptó el docente; desmarcarlos los quita del curso. Falta la tabla de estudiantes.

### D-04 Asistente de generación (wizard de 4 pasos)
**Objetivo:** que un docente sin conocimientos técnicos genere un camino en < 5 minutos (RNF-09: ≥ 95 % de éxito sin ayuda).

| Paso | Campos | Ayudas |
| :--- | :--- | :--- |
| **1. ¿Qué va a enseñar?** | Asignatura, grado (8vo/9no/10mo), **destreza curricular** con buscador sobre el currículo MINEDUC indexado en RAG (p. ej. "M.4.1.20") | Muestra el texto oficial de la destreza y los errores frecuentes documentados |
| **2. ¿Qué deben lograr?** | Objetivo de aprendizaje (texto libre, ≥ 10 caracteres) y **nivel cognitivo meta** | Selector de Bloom con verbos y ejemplos en lenguaje docente ("Aplicar: resolver un problema nuevo con lo aprendido") |
| **3. ¿Tiene material propio?** (opcional) | Subir material de **referencia** (PDF/TXT/MD) | Aviso: "Tu material orienta la generación; el currículo oficial prevalece si hay contradicción" |
| **4. Revisar y generar** | Resumen, número aproximado de nodos, tipos de artefacto deseados (explicación, analogía, ejemplo, ejercicio, evaluación, video), revisores adicionales | Tiempo estimado (≤ 60 s, RNF-02) |

**Caminos de otros docentes (paso 1, [ADR-019](../08_adrs/ADR-019-reutilizacion-de-caminos-entre-docentes.md)).** Al elegir una destreza, el asistente muestra «Ya existen N caminos para esta destreza» (o «Todavía no hay…») con los caminos de otros docentes, aprobados y en revisión, filtrables por **Estado** y **Grado** (por defecto, el grado elegido). Cada tarjeta muestra título, objetivo, «Aprobado» o «En revisión», «Relacionado» si es un camino anterior que solo trata un tema afín, grado, Bloom, pasos y recursos, y tres acciones: **Ver camino** (vista de solo lectura: pasos y un fragmento de cada recurso), **Usar tal como está** (solo si está aprobado: el docente elige sus cursos; sigue siendo el mismo camino, en la versión aprobada de hoy) y **Crear mi versión** (otro camino a su nombre, en borrador, que abre D-07). **Continuar** genera uno nuevo como siempre. No se identifica al autor (`ExistingPaths.tsx`).

Nada en el asistente menciona "prompt", "modelo", "tokens" ni "temperatura".

### D-05 Progreso de generación
Línea de tiempo en vivo con etapas en lenguaje docente:
1. *Buscando la destreza en el currículo oficial* (RAG)
2. *Redactando el camino y los recursos* (LLM, nivel BACK → NUBE)
3. *Verificando que todo esté completo* (validación sintáctica)
4. *Corrigiendo detalles* (bucle de regeneración, visible solo si ocurre: "intento 2 de 3")
5. *Listo para tu revisión* → abre D-07

Si falla tras 3 reintentos (RNF-11) o ningún nivel está disponible (HTTP 503): mensaje claro y botón "Intentar de nuevo"; el formulario conserva los datos.

**Avance estimado** (2026-11-20, PLAN-flujo-revision-docente.md, FR-D5): bajo las etapas, una barra con «Aprox. N % · quedan unos N s (estimado según generaciones anteriores)». La generación es una sola llamada y el servidor no informa un avance parcial: el porcentaje se estima con el tiempo transcurrido frente a la duración media de las últimas cinco generaciones en ese navegador (45 s por defecto para la estructura y 90 s para el camino completo), llega a 90 % en esa duración, no pasa de 95 % y, si se demora, dice «está tardando más de lo habitual». Las etapas avanzan con el mismo porcentaje.

### D-04b Revisión de estructura (flujo esqueleto-primero)
Con `VITE_SKELETON_FIRST=true`, el asistente D-04 crea un **plan estructural** (`POST /plans`) en lugar de un
borrador completo. El docente revisa la secuencia antes de que exista contenido:

| Zona | Contenido |
| :--- | :--- |
| **Grafo** | Nodos con título, tipo (estándar, refuerzo, avance, control), nivel de Bloom y chips de recursos planificados. Las conexiones de rama muestran su condición. El encabezado dice «Haga clic en un nodo para ver su detalle»; cada nodo es un botón (realce al pasar el ratón, Tab y Enter o Espacio con el teclado) y el elegido queda marcado (FR-D1). |
| **Detalle del nodo** | «Nodo i de n» con **Anterior** y **Siguiente** (orden del recorrido, por capas del grafo), título, tipo, Bloom, umbral de dominio, justificación y recursos planificados con su propósito. En pantallas angostas, donde el detalle queda debajo del grafo, elegir un nodo baja hasta él. |
| **Anclaje curricular** | Objetivo de aprendizaje y códigos de destreza recuperados por RAG. |
| **Nodos sin refuerzo** | Aviso sobre el grafo cuando un nodo estándar de nivel Aplicar o superior no tiene refuerzo (ni conexión de refuerzo que salga de él ni nodo de refuerzo con su misma clave conceptual): lista los nodos, explica que el estudiante que no alcance el dominio solo recibirá pistas para volver a intentarlo y, si la estructura es editable, indica cómo agregar el refuerzo. No bloquea la aprobación. Misma regla que el validador del servicio (RF-16, hallazgos). |
| **Etapas del camino** | Indicador sobre el grafo: definir el objetivo, revisar la estructura, generar el contenido, revisar el contenido y publicar. También aparece en D-07 con este flujo. |
| **Decisiones** | Barra fija abajo mientras la decisión está pendiente: **Rechazar**, **Pedir ajustes**, **Editar estructura** y **Aprobar estructura**. Rechazar y pedir ajustes exigen comentario. |
| **Edición** | Editor de nodos y conexiones: añadir, quitar, reordenar, cambiar tipo/Bloom/umbral/clave conceptual/justificación y recursos (tipo y propósito). Los identificadores existentes se conservan; los nuevos se generan en el cliente y el servidor los revalida. Los errores y advertencias se muestran en línea y bloquean el guardado si son errores; entre las advertencias está cada nodo sin refuerzo, que se recalcula mientras se edita. |

La aprobación solo valida la estructura (no hay multimedia todavía). Después se habilita **Generar contenido**, en un panel **debajo** del grafo y del detalle; al aprobar, la página baja a ese panel para que el docente no tenga que subir (FR-D4, 2026-11-20; antes el panel estaba sobre el grafo).

### D-05b Materialización por nodo
Tras aprobar la estructura, el botón **Generar contenido** inicia un trabajo en segundo plano
(`POST /plans/{id}/generate-artifacts`). La pantalla consulta el avance y muestra:

- barra de progreso y estado por nodo (en espera, redactando, listo, con error), con «N de M nodos completados · aprox. N % · quedan unos N min» y el porcentaje estimado de cada nodo en curso («Redactando… aprox. 45 %»). El avance de un nodo en curso es el tiempo desde su `started_at` frente a la duración media de los nodos ya terminados (30 s si aún no hay ninguno), con tope de 95 % (FR-D6);
- intentos por nodo cuando el trabajo se reanudó tras una interrupción (el contador es de ejecuciones del
  nodo, no de reparaciones internas del modelo, que no se muestran);
- botón **Reintentar los nodos pendientes** si el trabajo se interrumpe;
- enlace **Revisar el contenido** al borrador creado, que continúa en D-07.

No se muestran tokens, modelos ni trazas técnicas. El docente puede salir de la pantalla: el trabajo continúa y
se reanuda sin repetir nodos exitosos.

### D-06 Bandeja de borradores
Tabla filtrable por estado (`PENDING_REVIEW`, `CHANGES_REQUESTED`, `REGENERATION_REQUESTED`, `APPROVED`, `REJECTED`), asignatura, curso y fecha. La pantalla hermana **D-06b Estructuras del camino** aplica el mismo patrón a `PlanStatus` cuando el flujo esqueleto-primero está activo. Columnas: título, destreza, versión, estado (chip de color), última decisión, revisores. Acción rápida "Revisar".

### D-07 Revisor de borrador (pantalla central del portal)
**Layout de tres paneles:**

| Panel | Contenido |
| :--- | :--- |
| **Izquierdo – Grafo del camino** | Visualización del DAG (nodos por tipo y nivel de Bloom, aristas de prerrequisito, refuerzo y atajo con su condición: "si dominio < 70%"). El encabezado aclara que el grafo muestra el **esqueleto** del camino y que el contenido de un nodo se ve al seleccionarlo, en «Vista del estudiante». Clic (o Tab y Enter) selecciona el nodo; el panel del nodo muestra «Nodo i de n» con **Anterior** y **Siguiente** y, en pantallas angostas, la página baja a él (FR-D1). Indicadores por nodo: ✓ revisado, ⚠ requiere video, ✎ editado |
| **Central – Contenido** | Artefactos del nodo seleccionado como tarjetas, con chip de **origen** (`IA` / `Editado por docente` / `Material propio`), botón "Editar" (→ D-08), "Reemplazar con mi material" (→ D-10) y «Generar guion de video» (→ D-09); un video planificado sin guion muestra «Guion pendiente…» y su propio botón **Generar guion**. Si el recurso elegido tiene espacios de imagen ([ADR-015](../08_adrs/ADR-015-teacher-triggered-media.md), RF-29), debajo aparece **«Imágenes del recurso»**: una tarjeta por espacio con lo que debe mostrar, para qué sirve, la imagen actual y su estado («Por revisar», «Aceptada» o «Suya»). Espacio vacío: **Generar imagen** y **Subir imagen**. Imagen generada por revisar: **Aceptar**, **Generar otra**, **Subir imagen** y **Quitar**. Imagen generada aceptada: **Generar otra**, **Subir imagen** y **Quitar**. Imagen del docente: **Subir otra imagen** y **Quitar** (no se genera encima). Solo con el borrador editable; si el servidor no tiene generación de imágenes, el aviso invita a subir una propia. No se muestran el modelo ni el prompt |
| **Derecho – Vista previa** | Marco de teléfono que muestra el artefacto **como lo verá el estudiante** (E-04/E-05), incluida una simulación de la retroalimentación al elegir cada opción. Un artefacto con cuerpo por bloques ([ADR-014](../08_adrs/ADR-014-block-artifact-body.md)) se dibuja parte por parte: texto (el enunciado en negrita, el error frecuente destacado), pasos con su resultado, gráfica, espacio de imagen (pendiente o lista) y pregunta; una parte que esta versión no conoce muestra un aviso y se sigue con la siguiente. Mientras el borrador admite regeneración y el recurso no es material propio, cada parte ofrece **«Rehacer esta parte»** (acción del docente, el estudiante no la ve), desactivada en un espacio con imagen del docente («Quite primero la imagen…»); en un espacio con imagen generada se permite y avisa que la imagen se retira y el espacio queda vacío (ADR-015 §7). Una imagen aceptada se dibuja como la verá el estudiante; una por revisar no, y el espacio dice «Imagen por revisar» |

**Imágenes sin espacio** (aviso ámbar sobre los paneles, ADR-015 §7): si una regeneración o una edición quitó el espacio de una imagen, el aviso la muestra con una lista de los espacios de imagen vacíos del camino, **Colocar** y **Descartar**; el archivo se conserva en el historial. La pestaña «Historial» lista además las acciones sobre imágenes (generada, subida, aceptada, quitada, colocada) con quién y cuándo.

**Barra de decisión** (fija abajo), conforme a la máquina de estados de [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md):

| Botón | Habilitado en | Comentario | Confirmación |
| :--- | :--- | :---: | :--- |
| **Aprobar y publicar** (primario) | `PENDING_REVIEW` | Opcional | Lista de verificación: todo nodo revisado, videos subidos, tamaño ≤ 400 MB. Si hay bloqueos (HTTP 409), se muestran los motivos con enlace al nodo |
| **Solicitar cambios** | `PENDING_REVIEW` | Obligatorio | Indica que el docente editará o adjuntará material |
| **Regenerar con instrucciones** | `PENDING_REVIEW`, `CHANGES_REQUESTED` | Obligatorio ("Usa ejemplos del campo, como la cosecha") | El diálogo pide el **alcance**: «Solo el paso seleccionado» (por defecto, el nodo activo del grafo) o «Todo el camino», y ofrece «Solo este recurso» cuando hay un artefacto seleccionado. Abierto desde «Rehacer esta parte», propone «Solo esta parte: <parte> (<recurso>)» y envía `target_block_ids` (`B-D12`); solo cambia esa parte. Advierte que el material propio (`TEACHER_MANUAL`) se conserva y, si el alcance (nodo o camino) incluye recursos que el docente editó, que esas ediciones pueden reemplazarse y que «Rehacer esta parte» las conserva (`B-D13`). Si la nueva versión quedó igual (`generation_metrics.unchanged`), lo avisa en lugar de «Nueva versión lista»; versión + 1 |
| **Rechazar** (destructivo, texto rojo) | No terminal | Obligatorio | Diálogo de confirmación; estado terminal |
| **Crear nueva versión** (cabecera, junto a «Descargar paquete offline», y en «Siguientes pasos») | `APPROVED`, solo el autor | — | Crea un borrador del mismo camino con versión + 1 y lo abre; la versión aprobada se sigue distribuyendo hasta aprobar la nueva y quienes usan el camino tal como está reciben un aviso en D-02 (ADR-019, RU-D11) |

**Siguientes pasos** (FR-D4, 2026-11-20): con el camino aprobado, sobre la barra de decisión aparece «Camino publicado: siguientes pasos» con **Asignar a un curso** (→ D-03), **Descargar paquete offline** y, para el autor, **Crear nueva versión**; al aprobar, la página baja a ese panel. La cabecera conserva sus botones para quien abre el camino más tarde.

Pestaña **Historial**: bitácora inmutable (`review_history`) con revisor, acción, comentario, nodo/artefacto y fecha.

**Cambios de esta versión** (bajo el grafo, en la pestaña Revisión): lista en lenguaje docente qué cambió respecto de la revisión anterior («Se añadió el paso …», «En «Evaluación» del paso … cambió el texto»; en un recurso por partes, «… cambió «Enunciado del problema»; se añadió «Error frecuente»; se quitó una parte»), a partir de `GET /drafts/{id}/diff`. Las instantáneas de versión (últimas cinco) son la base del historial; todavía no hay un selector para revertir a una versión anterior.

### D-08 Editor de artefacto
Formulario estructurado (nunca JSON crudo) con revalidación de esquema al guardar (`PUT /drafts/{id}/bundle`):
- **Texto** con editor enriquecido y fórmulas (vista previa).
- **Partes del recurso** (si el artefacto tiene cuerpo por bloques, [ADR-014](../08_adrs/ADR-014-block-artifact-body.md)): reemplazan el campo de texto único. Cada parte se muestra como tarjeta numerada con su nombre docente (enunciado, pasos, gráfica, imagen, pregunta…) y botones para subirla, bajarla o quitarla. Se edita el texto y su función, los pasos (título, explicación, resultado opcional) y el resultado final, y la pendiente e intersección de cada recta con vista previa (B-D7: editar la especificación es una edición docente). «Agregar texto» inserta un texto antes de la pregunta (en un ejemplo resuelto, como error frecuente) con un identificador provisional que el servidor reemplaza. La pregunta se edita en la pestaña «Evaluación» y se guarda dentro de su parte; un recurso por partes sin pregunta muestra «Este recurso no lleva pregunta». Una parte con imagen no se puede quitar y su archivo no se cambia aquí: la imagen se genera, se sube o se quita desde D-07 (ADR-015). El portal comprueba antes de guardar el orden admitido por tipo de recurso con las mismas reglas del servidor y lo explica en lenguaje docente («El orden de las partes no es válido. Este recurso lleva…»); el servidor vuelve a validarlo (HTTP 422).
  Una parte de tipo recta numérica, simulación o diagrama de bloques se muestra tal como la verá el estudiante (la simulación con sus controles) y no se edita a mano: si no sirve, el docente usa «Rehacer esta parte» en la revisión.
- **Visualización interactiva** (solo si el artefacto la trae): la gráfica se muestra **de solo lectura** bajo el encabezado «Visualización interactiva», con la nota «La visualización se revisa aquí; para cambiarla, edita el texto o solicita una regeneración.» Los controles de pendiente e intersección son de vista previa y no se guardan: al guardar se conserva la especificación original del artefacto. La vista previa del estudiante (panel derecho de D-07) también renderiza la gráfica para los artefactos que no son video.
- **Pistas**: lista ordenable.
- **Rúbrica**: enunciado + 2 a 5 opciones; por opción: texto, ¿correcta?, explicación pedagógica y **tipo de error conceptual** (selector con los *misconceptions* documentados de la destreza + "Otro").
- **Plantillas de retroalimentación** por categoría (`CORRECT_REINFORCEMENT`, `MISCONCEPTION_REMEDIATION`, `SOCRATIC_HINT`, `GENERAL_ENCOURAGEMENT`): editor con **variables como chips insertables** (`{student_error}`, `{rule}`, `{guiding_question}`, `{concept}`) y vista previa interpolada con datos de ejemplo. Validación en vivo: marcadores desconocidos, longitud 15–60 palabras para la plantilla base del docente (`TEMPLATE_RULES`, `templateValidation.ts`; la reformulación local en el móvil acota `R-GD01` a 15–40 palabras desde el 2026-11-07 según [`02_ondevice_slm_contracts.md`](../04_llm_contracts/02_ondevice_slm_contracts.md)), y términos prohibidos (`R-GD03`).
- Al guardar, el artefacto pasa a `origin = TEACHER_EDITED`.

### D-09 Guion y prompts del video
Para artefactos `VIDEO_LESSON` (RF-24). **El sistema no genera el video**: genera el guion por escenas (tabla escena / duración / narración / visual), los prompts de generación copiables (p. ej. para Google Flow), pasos de producción, recomendaciones técnicas (720p, MP4, ≤ 50 MB) y checklist, y el docente produce el video y lo sube.

**Generar guion de video** (o **Generar guion** en un video planificado) abre el diálogo «Generar guion y prompts del video»: un aviso «No se genera el video…», **Indicaciones adicionales para el guion (opcional)** (público, ejemplos, tono, personajes o lo que no debe aparecer; hasta 1 500 caracteres; llegan al prompt `video-brief-v1` como indicaciones del docente) y la duración máxima (desde 30 s). El guion tarda unos 20 a 30 s («Generando el guion…»).

Acciones con el guion creado: **Ver guion y prompts**, **Descargar guion (.md)**, **Rehacer guía** (misma ventana, con duración desde 30 s; reemplaza la guía de la lección mientras no tenga video final, [ADR-021](../08_adrs/ADR-021-reproduccion-del-video-final-en-el-portal.md)) y **Subir video final** (asocia `media_material_id`; desbloquea la aprobación). Con el video subido, la vista del estudiante lo reproduce con controles en lugar de la tarjeta ([ADR-021](../08_adrs/ADR-021-reproduccion-del-video-final-en-el-portal.md)); si el archivo no se puede descargar, conserva la tarjeta.

### D-10 Biblioteca de materiales
Lista de materiales subidos con rol (`REFERENCE` / `FINAL`), tipo, tamaño, hash, borrador y artefacto asociados. Carga por arrastrar y soltar con límite visible (100 MB; HTTP 413 → mensaje claro). Para `FINAL` exige elegir el artefacto destino.

### D-11 Publicación y distribución
Bundles aprobados con versión, fecha, aprobado por, tamaño y cursos asignados. Acciones: asignar a cursos, publicar nueva versión (los dispositivos la reciben en su próxima sincronización, RF-14) y descargar `.bundle` para distribución manual (USB/Bluetooth en escuelas sin internet).

### D-12 Analíticas de progreso
Datos agregados de la telemetría sincronizada (RF-07):
- **Por curso y camino:** % de estudiantes por nodo, dominio promedio por concepto (mapa de calor concepto × estudiante-apodo).
- **Errores frecuentes:** ranking de `misconception_type` con su opción de respuesta, para orientar la clase presencial.
- **Alertas:** estudiantes que agotaron la remediación o sin sincronizar > 7 días.
- **Calidad de la retroalimentación** (vista del investigador): distribución de `feedback_source` (plantilla / SLM local / BACK / NUBE / fallback) y tasa de rechazo de guardrails.
- Exportar CSV.

### D-13 Administración y costos (STK-05)
- **Generación:** tasa de éxito, reintentos promedio, tiempo por módulo, tokens por módulo y costo estimado, comparativo entre al menos dos modelos (RNF-05).
- **Jerarquía:** % de tareas resueltas por nivel EDGE/BACK/NUBE (RNF-16).
- **Política institucional:** activar/desactivar retroalimentación inteligente, umbral de decisión (`intelligent_threshold`, defecto 0.60) y pesos del modelo de decisión, distribuidos en el siguiente bundle.
- **Formulario de evaluación pedagógica** (STK-03): rúbrica 1–5 por artefacto muestreado.

---

## 4. Estados Transversales y Reglas

| Situación | Comportamiento |
| :--- | :--- |
| Guardado | Autoguardado de ediciones cada 10 s con indicador "Guardado"; conflicto de versión → aviso y comparación |
| Transición inválida (HTTP 409) | Toast explicativo con el estado actual; se refresca el borrador |
| Rechazo sin comentario (HTTP 422) | El botón permanece deshabilitado hasta escribir el comentario |
| Sin permisos (HTTP 403) | Página "Este borrador no está asignado a tu cuenta" |
| Accesibilidad | WCAG 2.1 AA, navegación completa por teclado en el revisor (↑/↓ entre nodos, A aprobar con confirmación) |
| Ayudas contextuales (2026-11-20, PLAN-ayudas-contextuales.md) | Tooltips en lenguaje docente, sin términos técnicos: aparecen al pasar el ratón (tras 0,3 s) o al enfocar con el teclado (de inmediato), se cierran al salir, al perder el foco, al desplazarse o con Esc, y quedan asociados al elemento (`aria-describedby`) para los lectores de pantalla. También sobre botones deshabilitados. Junto a las etiquetas del asistente con jerga hay un ícono «ⓘ» que se abre también al tocarlo. Cubren: menú lateral; etiquetas de estado, procedencia, tipo de nodo y Bloom; etapas del camino; acciones de decisión de D-04b y D-07 con su efecto; generar, reintentar y revisar el contenido (D-05b); acciones de cada recurso (editar, reemplazar con mi material, guion de video, video final), paquete offline, nueva versión y asignar a un curso; leyenda del grafo; destreza, objetivo, Bloom, tipos de recurso, material propio y revisores en D-04. Los textos están en `src/domain/help.ts`. |

---

## 5. Componentes de Diseño (Design System web)

| Componente | Uso |
| :--- | :--- |
| `StatusChip` | Estados del borrador (colores: pendiente ámbar, cambios azul, regeneración violeta, aprobado verde, rechazado gris) |
| `OriginBadge` | IA / Editado / Material propio |
| `BloomPill` | Nivel de Bloom con verbo |
| `PathGraph` | Grafo DAG interactivo (React Flow o similar) |
| `PhonePreview` | Vista previa del estudiante; dibuja el cuerpo por bloques, las imágenes aceptadas y, en D-07, la acción «Rehacer esta parte» |
| `MediaSlots` / `UnplacedMediaNotice` | Espacios de imagen de un recurso con sus acciones e imágenes sin espacio (ADR-015) |
| `TemplateEditor` | Editor de plantilla con chips de variables y validación R-GD |
| `DecisionBar` | Barra de 4 acciones de revisión |
| `StepWizard` | Asistente de generación y etapas del camino (con ayuda por etapa) |
| `Tooltip` / `InfoTip` | Ayuda contextual accesible sobre un botón, enlace o etiqueta, y el ícono «ⓘ» junto a una etiqueta de formulario; se dibuja en el `body` con posición fija y se ajusta a la pantalla |

---

## 6. Trazabilidad Pantalla ↔ Requisito

| Pantalla | Requisitos |
| :--- | :--- |
| D-02 | RF-07, RF-22, RF-30, CRN-01 |
| D-03 | RF-06, RF-14, RF-30, RNF-14 |
| D-04, D-05 | RF-01, RF-02, RF-03, RF-04, RF-05, RF-23 (referencia), RF-25, RF-30, RNF-02, RNF-09, RNF-11 |
| D-06, D-07 | RF-05, RF-22, RF-29, RF-30, RNF-15 |
| D-08 | RF-05, RF-10 (validación de plantillas), RF-26 |
| D-09 | RF-24 |
| D-10 | RF-23 |
| D-11 | RF-06, RF-14 |
| D-12 | RF-07, RF-16, RF-27 |
| D-13 | RF-25, RF-27, RNF-05, RNF-16, RNF-10 |

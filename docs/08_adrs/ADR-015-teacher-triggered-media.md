# ADR-015: Medios Generados a Pedido del Docente y Revisados antes de Empaquetar

* **Estado:** Aceptado
* **Fecha:** 2026-10-29
* **Interesados:** Docente STEM, Estudiante EGB Superior, Evaluador Pedagógico, Arquitecto de Software, Administrador/FinOps
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md), [ADR-010](ADR-010-model-catalog-and-provider-adapters.md), [ADR-012](ADR-012-prompt-registry-and-effective-parameters.md), [ADR-014](ADR-014-block-artifact-body.md)
* **Revisa:** la alternativa «imagen generada por IA» descartada en [ADR-011](ADR-011-rich-content-contract.md)
* **Requisito:** RF-29
* **Detalle:** FINDINGS-block-artifacts.md §2.7, §3.5, §4.5 y §4.6; PLAN-block-artifacts.md

---

## Contexto

ADR-011 descartó la imagen generada por IA porque introducía un proveedor de medios, costo y latencia fuera del
alcance de ese momento. La imagen, el audio y el video eran parte de la idea original del trabajo, pero se
dejaron fuera de la propuesta para tener margen si algo fallaba. `D-13` (2026-10-24) cerró el video —se
mantiene como guía de producción manual (RF-24)— y dejó la imagen y el audio sujetos a un RF nuevo, un ADR que
revise ADR-011, un plan y la confirmación del compañero y del tutor. Ambos confirmaron la imagen generada
(registrado el 2026-10-29).

El estudio de imágenes de `E-17` (septiembre de 2026; un evaluador, aprobación binaria, 25 prompts por modelo)
aprobó entre 17/25 y 22/25 imágenes por modelo, con una mediana de 0,014–0,135 USD y de 4–18 s por imagen. Es
un cribado de nivel L2: muestra que el costo y la espera caben en un botón que el docente pulsa, no que las
imágenes sean pedagógicamente correctas. ScImage reporta que los modelos fallan sobre todo en figuras
científicas complejas y con rótulos (FINDINGS §3.5).

ADR-014 define el bloque `MEDIA`: un espacio que el modelo describe y que queda vacío al materializar. Este ADR
decide cómo se llena, cómo se revisa y cómo viaja al estudiante.

## Decisión

1. **Nada se genera durante la materialización.** El modelo de texto solo escribe el espacio: `media_kind`,
   `request` (qué debe mostrar la imagen y para qué) y `accessibility` (`alt_text`, `long_description`). El
   validador rechaza un `asset` en la salida del modelo. La generación del camino no llama a ningún proveedor
   de imágenes, y el banco de `OE1` evalúa solo el texto del espacio.

2. **El docente decide.** En cada espacio `IMAGE` el portal ofrece **Generar imagen**, **Subir imagen** y
   **Quitar**, mientras el borrador es editable (`PENDING_REVIEW` o `CHANGES_REQUESTED`). Un espacio que el
   docente no llena no bloquea nada.

3. **El servidor arma el prompt de la imagen.** El prompt se construye de forma determinista a partir de
   `request`, el título y el nivel del nodo y unas reglas fijas de estilo: ilustración escolar, sin texto
   dentro de la imagen y sin personas identificables. Es una plantilla del registro de prompts con versión y
   huella (ADR-012). No lleva datos del estudiante (RNF-14). La llamada pasa por un adaptador de imágenes
   neutral al proveedor en el catálogo de modelos (ADR-010). El plan fija el modelo por defecto a partir de
   `E-17`, sin presentar esa elección como resultado de una evaluación.

4. **Registro `MediaAsset` propio.** Cada archivo tiene `asset_id` asignado por el servidor, `media_kind`, tipo
   MIME, SHA-256, tamaño, dimensiones o duración, `origin` (`AI_GENERATED` o `TEACHER_MANUAL`), procedencia
   (proveedor, modelo, versión y huella del prompt, fecha, costo estimado) y estado de revisión. No se
   reutiliza `media_material_id`: ese campo significa material `FINAL` que sustituye el contenido de todo un
   artefacto, y un espacio es solo una parte del artefacto.

5. **Revisión por archivo, dentro de la revisión del borrador.** Una imagen generada nace `PENDING_REVIEW`. El
   docente la **acepta**, **genera otra** (la anterior queda `REJECTED` y se conserva para la auditoría), la
   **reemplaza** con una propia o la **quita**. Una imagen subida es material del docente (`TEACHER_MANUAL`) y
   queda aceptada al subirla. Cada acción se registra en el historial del borrador con quién y cuándo
   (RNF-15). La máquina de estados del borrador no cambia.

6. **Puerta de aprobación y empaquetado.** `APPROVE` del borrador responde HTTP 409 mientras algún espacio
   tenga una imagen `PENDING_REVIEW`, con la lista de espacios pendientes, igual que hoy con un `VIDEO_LESSON`
   sin video. Al empaquetar, un espacio sin archivo aceptado se omite del bundle, y los archivos aceptados
   viajan bajo `media/` con su suma SHA-256 en `manifest.json`, para que la app los muestre sin conexión
   (RNF-06). Las imágenes cuentan para el límite de 400 MB por bundle (RNF-04). El plan fija el formato, la
   resolución máxima y un presupuesto por bundle.

7. **Regeneración e invariante 4.** Las imágenes generadas pertenecen a su espacio: si el artefacto se
   regenera, el espacio nuevo empieza vacío, y la versión anterior conserva la imagen en sus instantáneas. Las
   imágenes subidas por el docente nunca se borran ni se sobrescriben. Si la versión regenerada ya no tiene el
   espacio, la imagen queda en el borrador sin ubicar y el portal le pide al docente que la coloque o la
   descarte.

8. **Qué va en una imagen.** Las imágenes ilustran: una célula, el sistema inmune, el clima. Lo que depende de
   rótulos, cantidades o geometría exactas va en un `VISUAL` declarativo (ADR-014), que el servidor puede
   comprobar. El prompt del modelo de texto lo indica, y las reglas de orden de ADR-014 no admiten `MEDIA`
   en `WORKED_EXAMPLE`, `PRACTICE_EXERCISE` ni `FORMATIVE_ASSESSMENT`, donde una figura incorrecta cambiaría la
   respuesta.

9. **Video: sin cambios.** No se genera video por IA (`D-13`). El espacio `MEDIA{VIDEO}` de un `VIDEO_LESSON`
   se llena con el video que el docente sube por la ruta existente de RF-24, y la aprobación sigue bloqueada
   sin él. [ADR-021](ADR-021-reproduccion-del-video-final-en-el-portal.md) añade su reproducción en el portal.

10. **Audio: solo si el protocolo lo elige.** La lectura en voz alta usa el texto para voz que deriva ADR-014.
    Un archivo de audio en la nube se agrega solo si [`AUDIO_SYNTHESIS_PROTOCOL.md`](../../thesis/AUDIO_SYNTHESIS_PROTOCOL.md)
    selecciona la condición `N`. En ese caso sigue este mismo flujo («Generar audio», revisión, empaquetado), y
    `media_kind = AUDIO` se añade entonces; hasta ese momento no existe.

## Consecuencias

### Positivas

- **Gasto solo donde el docente lo pide:** ninguna imagen se genera para un espacio que nadie quiso llenar.
- **El banco de `OE1` no cambia de familia de modelos:** los finalistas se comparan con texto solamente.
- **Gobernanza intacta:** ninguna imagen llega al estudiante sin que un humano la acepte (RF-22, RNF-15), y el
  material del docente sigue protegido.
- **Procedencia completa:** cada imagen registra qué modelo y qué prompt la produjeron, y cuánto costó.
- **Offline:** las imágenes viajan dentro del bundle y se verifican con su suma.

### Negativas / Mitigaciones

- **Un proveedor y un costo nuevos.** *Mitigación:* adaptador neutral, costo por imagen en las métricas del
  borrador, y llamadas falsas en todas las pruebas automáticas (invariante 10).
- **Riesgos de la imagen** (rótulos erróneos, sesgo, licencia, moderación). La revisión no los elimina.
  *Mitigación:* sin texto dentro de la imagen, el contenido exacto va en `VISUAL`, revisión obligatoria y
  opción de subir una imagen propia. Las imágenes de Gemini llevan una marca SynthID.
- **Más trabajo para el docente:** revisar cada imagen. *Mitigación:* la generación es opcional y por espacio.
- **Tamaño del bundle.** *Mitigación:* formato comprimido, resolución máxima y presupuesto por bundle.
- **Nuevo almacenamiento** de archivos de medios. *Mitigación:* mismo patrón que `MaterialStore` (archivo JSON
  más directorio por recurso), registrado en `config.py`, `.env.example` y `.gitignore`.

## Alternativas Descartadas

- **Generar las imágenes al materializar:** introduce una segunda familia de modelos en el banco de `OE1`, cobra
  cada camino y llena espacios que nadie pidió.
- **Solo imágenes subidas por el docente:** posible, pero desaprovecha un flujo que el compañero y el tutor
  aprobaron; queda como la opción **Subir imagen** dentro de esta decisión.
- **Reutilizar `media_material_id` y el material `FINAL`:** ese material sustituye el artefacto completo y
  cambia `origin` del artefacto, no de un espacio.
- **Aprobar el borrador y descartar en silencio las imágenes pendientes:** el docente pidió esa imagen; perderla
  sin aviso no es auditable.
- **Generar imágenes con rótulos o figuras matemáticas:** los modelos fallan en ese caso y el servidor no puede
  comprobar el resultado; para eso existe `VISUAL`.
- **Video generado por IA:** descartado en `D-13`.

## Referencias

- FINDINGS-block-artifacts.md
- PLAN-block-artifacts.md
- [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md)
- [01_functional_requirements.md](../01_requirements/01_functional_requirements.md) (RF-29)
- [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md), [ADR-011](ADR-011-rich-content-contract.md), [ADR-014](ADR-014-block-artifact-body.md)
- `MANUSCRIPT_EVIDENCE_PLAN.md` (`D-13`, `E-17`)

# ADR-021: Reproducción del Video Final del Docente en el Portal y Guía Rehecha

* **Estado:** Aceptado por el autor (2026-11-11); conformidad del tutor pendiente junto con `ER-D8` (renumerado desde `ADR-019` el 2026-11-22 al integrar `feature/expert-review-showcase` con `ADR-019` de reutilización de caminos).
* **Fecha:** 2026-11-11
* **Interesados:** Docente STEM, Evaluador Pedagógico, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md), [ADR-015](ADR-015-teacher-triggered-media.md)
* **Requisito:** RF-24
* **Detalle:** PLAN-expert-review-showcase.md (`CD-13` a `CD-18`)

---

## Contexto

RF-24 y `D-13` dejan el video como producción manual: el sistema genera una guía de producción y el docente produce el
video con otra herramienta y lo sube con «Subir video final». El servicio guarda el archivo como material `FINAL`,
marca el artefacto `VIDEO_LESSON` como `TEACHER_MANUAL` y guarda su `media_material_id` (ADR-006). Hasta ahora el
portal solo muestra una tarjeta («Video del docente listo para ver») y no hay ninguna ruta para leer el archivo, así que
el docente no puede ver en el portal el video que adjuntó.

La revisión con expertos (protocolo v0.9) muestra un video de muestra producido a partir de la guía y pide valorarlo
como lo vería el estudiante. Para eso el portal tiene que reproducirlo. Además, la guía generada con la duración por
defecto (240 s como máximo) propuso 7 escenas y unos 90 s, demasiado para un video de nodo, y el portal no permitía
pedir una guía más corta para la misma lección.

## Decisión

1. **Ruta de lectura:** `GET /api/v1/drafts/{draft_id}/materials/{material_id}/file` devuelve el archivo con su tipo
   MIME. Exige acceso al borrador (dueño o revisor asignado, como el resto de las rutas del borrador) y solo sirve
   material asociado a ese borrador; cualquier otro material responde 404, sin revelar si existe.
2. **Reproducción:** en la vista del estudiante, un `VIDEO_LESSON` con `media_material_id` muestra un reproductor con
   controles en lugar de la tarjeta. El portal descarga el archivo con la cabecera de usuario y lo reproduce desde
   memoria, como ya hace con las imágenes. Si la descarga falla, se mantiene la tarjeta.
3. **Rehacer la guía:** `POST /drafts/{id}/nodes/{node_id}/video-lessons` admite un `artifact_id` opcional. Con él, la
   guía nueva reemplaza a la de ese `VIDEO_LESSON` en lugar de añadir otra lección, siempre que el docente no haya
   subido el video final; la comprobación se hace antes de llamar al modelo, y la guía anterior no entra como contexto
   de la nueva. El portal ofrece «Rehacer guía» en la lección y acepta duraciones desde 30 s (antes, 60 s). Sin esta
   opción, la única forma de cambiar la duración de una guía era añadir un segundo video al nodo.
4. **Sin cambios de contrato en el paquete:** `LearningPathBundle`, `media_material_id` y el empaquetado no cambian.
   Cómo llega el video a la aplicación del estudiante queda como estaba.

## Consecuencias

- El docente puede comprobar en el portal el video que subió antes de aprobar, lo que completa RF-24 en el portal.
- La ruta abre una lectura nueva de archivos subidos. El riesgo se limita con el acceso por borrador y la comprobación
  de pertenencia; las pruebas cubren ambos casos.
- Un video de hasta `MAX_UPLOAD_MB` (100 MB por defecto) se descarga entero antes de reproducirse. Basta para videos
  cortos de nodo; para videos largos haría falta transmisión por rangos.
- El docente puede ajustar la duración de una guía sin duplicar lecciones. La guía rehecha queda en el historial de
  versiones del borrador, como cualquier otro cambio.
- El portal cambia antes de las sesiones con expertos; se congela desde la primera sesión, como fija el plan del
  despliegue.

## Alternativas Descartadas

- **Reproducir el video fuera del portal** (el observador abre el archivo): los expertos no verían el video como
  aparece en la plataforma, que es lo que pide la revisión.
- **Insertar el video en el formulario** (Google Forms solo admite YouTube): exige publicarlo en un servicio externo y
  lo separa de la plataforma.
- **Servir el material por una ruta general `/materials/{id}/file`:** obligaría a decidir el acceso al material sin
  borrador; la ruta por borrador reutiliza la regla de acceso existente.

## Referencias

- [RF-24](../01_requirements/01_functional_requirements.md) y `D-13` del plan de evidencia.
- [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md): material `FINAL` y `TEACHER_MANUAL`.
- [ADR-015](ADR-015-teacher-triggered-media.md) §9: el video sigue la ruta de RF-24.
- [Protocolo de revisión con expertos](../../thesis/EXPERT_REVIEW_PROTOCOL.md) §4.3.

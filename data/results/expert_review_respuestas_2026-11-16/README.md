# Respuestas de la revisión con expertos

Datos de las sesiones del [protocolo de revisión breve con expertos](../../../thesis/EXPERT_REVIEW_PROTOCOL.md) v1.0,
con el material de [`expert_review_2026-11-15`](../expert_review_2026-11-15/README.md).

| Archivo | Contenido |
| :--- | :--- |
| `E1.csv` | Descarga sin editar del formulario de Google de `E1` (sesión del 2026-11-16, `e1-2026-11-16-c`). |
| `E3.csv` | Descarga sin editar de la copia del formulario de `E1` que respondió `E3` (sesión del 2026-12-01, `e3-2026-12-01`), con la parte 3 respondida en el formulario y la pregunta opcional de tiempo de preparación (`CB-D7`). |
| `portal.csv` | Pasos del recorrido por el portal (§5 de la [guía del observador](../../../thesis/EXPERT_REVIEW_OBSERVER_GUIDE.md)). Filas de `E1` y `E3` llenas. Las de `E2` quedan vacías: `E2` respondió a distancia, sin recorrido por el portal, y el análisis las omite. |
| `notas_demostracion.csv` | Notas del observador sobre el camino de demostración, una por comentario. `E3` no vio el camino en el portal; su única fila (`OTRO`) es un comentario sobre el portal. |

- Los dos CSV del observador se llenaron en LibreOffice. Antes de registrarlos se quitó la marca de orden de bytes
  (BOM), que `expert_review.py analyze` no acepta, y se restituyeron las columnas vacías de la fila `E2,aprobar`. No se
  cambió ningún valor.
- El paso `aprobar` de `E1` no tiene `segundos` (no se cronometró). La aprobación quedó bloqueada porque el camino
  tenía un video sin el video final subido, una regla del portal y no una falla (§11 del protocolo).
- Las filas de `E3` se añadieron el 2026-12-01 sin tocar las de `E1`. Los tiempos y las notas de `E3` se tomaron de la
  grabación de pantalla de la sesión, hecha con el consentimiento del experto; la grabación no está en el repositorio
  (dato personal). Al guardar en LibreOffice se volvió a quitar la marca de orden de bytes de los dos CSV del observador,
  sin cambiar ningún valor. Como con `E1`, el paso `aprobar` de `E3` no tiene `segundos` y la aprobación quedó
  bloqueada por el video sin subir.
- El directorio queda abierto hasta añadir `E2.csv`; después no se edita. La conversión
  (`expert_review_forms.py convert --e1 --e2 --e3`), la hoja de codificación y el análisis se ejecutan cuando están las
  tres respuestas (§11 del protocolo).

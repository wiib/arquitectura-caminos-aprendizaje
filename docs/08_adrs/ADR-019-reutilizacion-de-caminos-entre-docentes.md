# ADR-019: Reutilización de Caminos entre Docentes por Destreza

* **Estado:** Aceptado por el autor (2026-11-17); implementado en la rama `feature/reutilizar-caminos` (fases F1 a F6 de
  su plan); pendiente de ratificación del tutor
* **Fecha:** 2026-11-17
* **Interesados:** Docente STEM, Estudiante EGB Superior, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-002](ADR-002-offline-first-sync.md) (sincronización con versiones inmutables),
  [ADR-015](ADR-015-teacher-triggered-media.md) (imágenes del docente)
* **Modifica:** la visibilidad de los caminos entre docentes, la asignación de caminos a cursos y la versión que
  recibe cada curso; no modifica `LearningPathBundle` ni la máquina de estados de revisión
* **Requisito:** RF-30, RF-14, RNF-15
* **Detalle:** PLAN-reutilizar-caminos.md

---

## Contexto

Cada docente genera sus caminos desde cero, aunque otro docente ya haya preparado y aprobado uno para la misma
destreza del currículo. El servicio no lo permite evitar: el asistente usa la destreza elegida para redactar el
objetivo pero no envía su código, cada docente solo ve sus propios borradores y un curso solo admite caminos propios.
Generar de nuevo cuesta una llamada a un modelo de pago y una revisión completa.

El autor pide que, antes de generar, el portal indique si ya existe un camino para la destreza elegida, de modo que
otro docente pueda reutilizarlo tal como está o con sus propios cambios (en ese caso, como otro camino).

## Decisión

1. **La destreza se registra en el borrador** con un campo opcional `curriculum_standard_code` en las peticiones de
   generación; queda en `generation_request`. Los caminos anteriores se emparejan por `rag_source_references` y se
   presentan como relacionados (RU-D5).
2. **Catálogo compartido de solo lectura:** cualquier docente ve los caminos de los demás para una destreza, aprobados y
   en revisión, con filtros, sin identificar al autor (RU-D1, RU-D4).
3. **Tal como está = el mismo camino.** El curso del docente que reutiliza enlaza el camino original, ya aprobado, con
   una versión aceptada. Una versión nueva del autor genera una notificación; al aceptarla, sus cursos pasan a ella. Al
   rechazarla, se genera una copia en borrador y sus cursos siguen en la versión aceptada hasta que asigne la copia
   aprobada (RU-D2, RU-D10). Solo caminos con una versión aprobada (RU-D6).
4. **Con cambios = otro camino.** Toda copia, por cambios propios o por rechazar una actualización, es un borrador
   nuevo del docente, con identidad asignada por el servidor, pendiente de revisión y con su procedencia
   (`derived_from`). Copia las imágenes y el material final del autor, protegidos, y puede usar su material de
   referencia (RU-D3, RU-D8, RU-D9).
5. **Versiones publicadas** por camino, para servir a cada curso la versión que aceptó y comparar versiones (RU-D7).
   Cada versión aprobada es un borrador `APPROVED` propio, con su `.bundle`; no hace falta otro registro.
6. **Versión nueva = borrador sucesor (RU-D11).** `APPROVED` sigue siendo terminal: el autor publica una versión nueva
   creando un borrador del mismo camino con versión +1, pendiente de revisión, y la aprobada se sigue distribuyendo
   hasta que se apruebe la nueva.

## Consecuencias

* **Positivas:** menos generaciones repetidas para la misma destreza; el contenido aprobado por un docente se
  aprovecha en otros cursos; la procedencia de cada copia queda registrada.
* **Negativas:** los borradores en revisión y el material de referencia del autor dejan de ser privados (solo
  lectura y uso en copias), aunque sin identificar al autor. Cuando un docente pasa sus cursos del original a su copia,
  los teléfonos que ya tenían el original lo conservan y descargan la copia como otro camino.
* **Neutras:** `LearningPathBundle`, su esquema, el formato del `.bundle` y la máquina de estados de revisión no
  cambian; el flujo de una sola llamada y el de esqueleto primero siguen funcionando sin el campo nuevo.

## Alternativas Descartadas

* **Copia congelada al reutilizar tal como está:** el autor la descartó; prefiere un solo camino que se actualiza si
  el docente acepta.
* **Mostrar solo caminos aprobados:** el autor prefirió ver también los que están en revisión, con filtros.
* **Identificar al autor:** el autor prefirió no hacerlo.
* **Copia aprobada al rechazar una actualización:** habría agregado una forma de llegar a `APPROVED` sin revisión
  y duplicado el camino en los teléfonos de inmediato; el autor prefirió que toda copia nazca como borrador.
* **Excluir el material de referencia del autor de las copias:** el autor prefirió permitir su uso.
* **Reabrir el borrador aprobado para una versión nueva:** habría hecho de `APPROVED` un estado no terminal y exigido
  guardar aparte la versión aprobada para seguir distribuyéndola; el autor prefirió el borrador sucesor (RU-D11).

## Referencias

* PLAN-reutilizar-caminos.md, con las referencias
  al código de `e1d9cc7`.
* [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md) (máquina de estados de
  revisión) y [03_offline_sync_model.md](../03_data_model/03_offline_sync_model.md) (sincronización descendente).

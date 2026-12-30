# Lista de Verificación de Conformidad con ISO/IEC/IEEE 42010

Este documento evalúa la descripción arquitectónica (DA) del sistema educativo adaptativo STEM de dos niveles frente a
**ISO/IEC/IEEE 42010:2011** (*Systems and software engineering — Architecture description*), requisito por requisito.
Forma parte del **Objetivo Específico 2** (02_OBJETIVOS.md).

- **Fecha de la auditoría:** 2026-11-22, sobre la **versión 1.1** de la DA
  ([identificación](../00_architecture_description.md)). Actualiza la auditoría del 2026-10-26 (DA v1.0) tras la
  incorporación de `RF-29`, `RF-30`, `ADR-014`–`ADR-021` y la conciliación de Fase 3 (`PLAN-remediacion-auditoria.md`).
  **Actualización del 2026-11-23 (DA v2.0):** solo el estado de `ADR-008` (no adoptado por su criterio de aceptación en
  la muestra formal del teléfono) y los conteos de ADR que dependen de él; el resto de la auditoría no cambia.
  **Actualización del 2026-11-23 (DA v2.1):** `ADR-022` (aceptado por el autor) da decisión a RNF-14, así que CR-03 se cumple; se
  actualizan 5.7.3-b, 5.8.1-b, 5.8.1 y el inventario. Ningún veredicto de la tabla cambia.
  **Actualización del 2026-12-01 (DA v2.2):** revisión externa; la RTM declara cómo se identifica cada correspondencia
  (5.7.2-a, §4). Ningún veredicto cambia.
- **Evaluadores:** los autores (autoevaluación). Tres evaluadores externos revisaron la DA v2.1 con la misma lista,
  sin ver esta auditoría ([resultados y respuesta del equipo](04_external_architecture_review.md)).
- **Trabajo previo:** conciliación documental de `PLAN-docs-reconciliation.md` y Fase 3 de `PLAN-remediacion-auditoria.md`.

---

## 1. Método

1. **Edición.** El proyecto adopta ISO/IEC/IEEE 42010:2011, la única edición cuyo texto completo se consultó. Según su
   cláusula 2, una DA que declara conformidad debe cumplir los requisitos de la **cláusula 5**, que exige además (5.4)
   especificar cada punto de vista según la **cláusula 7**. La edición 2022 reemplaza a la de 2011, pero su texto no
   estuvo disponible; la tesis no declara nada sobre ella (`FINDINGS-iso42010-conformance.md`).
2. **Unidad de evaluación:** cada requisito con «shall» de las cláusulas 5 y 7, parafraseado. Las recomendaciones
   («should») se evalúan aparte (§3) y no cuentan para el dictamen.
3. **Evidencia:** cada estado cita el documento que lo sostiene. Las reglas de correspondencia se verifican con la
   prueba [`test_architecture_correspondences.py`](../../prototypes/reference_implementation/tests/unit/test_architecture_correspondences.py).
4. **Criterios:**
   - **C (cumple):** la DA satisface el requisito.
   - **CP (cumple parcialmente):** la DA lo satisface en parte o solo de forma implícita.
   - **NC (no cumple):** la DA no lo satisface.

---

## 2. Requisitos de la Cláusula 5 (Descripciones de arquitectura)

| ID | Requisito (paráfrasis) | Evidencia en el repositorio | Estado | Observación |
| :--- | :--- | :--- | :---: | :--- |
| **5.2-a** | Identificar el sistema de interés e incluir la información de identificación y complementaria que fije el proyecto. | [Identificación de la DA](../00_architecture_description.md) §1–§3: nombre, sistema de interés, versión, fecha, estado, autores, revisión, norma y política de versiones. | **C** | — |
| **5.2-b** | Incluir los resultados de las evaluaciones de la arquitectura o de la DA. | Esta auditoría y el [informe de validez](02_architectural_validity_report.md), enlazados desde la identificación de la DA (§4). | **C** | — |
| **5.3-a** | Identificar a los interesados con preocupaciones fundamentales para la arquitectura. | STK-01 a STK-05 en [01_stakeholders_and_concerns.md](../02_iso42010_framework/01_stakeholders_and_concerns.md) §1. | **C** | — |
| **5.3-b** | Considerar usuarios, operadores, adquirentes, propietarios, proveedores, desarrolladores, constructores y mantenedores, e identificarlos cuando apliquen. | Mismo documento, §4.1: cada clase con su resultado y su justificación. | **C** | Adquirentes, propietarios y proveedores se consideran y no se identifican, con motivo. |
| **5.3-c** | Identificar las preocupaciones fundamentales para la arquitectura. | CRN-01 a CRN-19 (mismo documento, §2). | **C** | — |
| **5.3-d** | Considerar propósitos, idoneidad, factibilidad, riesgos e impactos, y mantenibilidad y evolucionabilidad, e identificarlos cuando apliquen. | Mismo documento, §4.2; CRN-18 (privacidad del menor) y CRN-19 (mantenibilidad y evolucionabilidad). | **C** | — |
| **5.3-e** | Asociar cada preocupación con los interesados que la tienen. | Columna de interesados (§2) y matriz §3 del mismo documento; regla CR-08. | **C** | — |
| **5.4-a** | Incluir cada punto de vista usado. | VP-01 a VP-06 en [02_viewpoints_definition.md](../02_iso42010_framework/02_viewpoints_definition.md). | **C** | — |
| **5.4-b** | Especificar cada punto de vista según la cláusula 7. | Ver §2.1. | **C** | — |
| **5.4-c** | Encuadrar cada preocupación en al menos un punto de vista. | Matriz de cobertura (puntos de vista §2); regla CR-01. | **C** | — |
| **5.5-a** | Incluir exactamente una vista por punto de vista. | Línea «Vista» de cada punto de vista: una vista, con los documentos que la componen. | **C** | — |
| **5.5-b** | Cada vista sigue las convenciones de su punto de vista. | Convenciones por tipo de modelo (puntos de vista §3); reglas CR-02 y CR-09 verificadas por prueba. | **CP** | Las convenciones están declaradas, pero no se verificó modelo por modelo que las sigan. |
| **5.5-c** | Cada vista incluye su identificación, su punto de vista rector, modelos que cubren todas sus preocupaciones y el registro de sus problemas conocidos. | Versión heredada de la DA y punto de vista en cada vista; preocupaciones en el encabezado (CR-02); problemas conocidos en la [identificación de la DA](../00_architecture_description.md) §5. | **C** | — |
| **5.6-a** | Cada vista se compone de uno o más modelos. | Diagramas C4-PlantUML y Mermaid, JSON Schema, DDL, tablas y código de referencia. | **C** | — |
| **5.6-b** | Cada modelo incluye identificación de versión según fije el proyecto. | Política de la [identificación de la DA](../00_architecture_description.md) §3: versión de la DA más el último commit del archivo; `$id` en los JSON Schema. | **C** | — |
| **5.6-c** | Cada modelo identifica su tipo de modelo y sigue sus convenciones. | Tabla de tipos de modelo (puntos de vista §3): el tipo se reconoce por la notación. | **CP** | Los dos tipos tabulares (MK-05 y MK-13) no se distinguen por notación, y ningún modelo nombra su tipo de forma explícita. |
| **5.7.1** | Registrar las inconsistencias conocidas entre modelos y vistas. | [Identificación de la DA](../00_architecture_description.md) §6. | **C** | — |
| **5.7.2-a** | Identificar cada correspondencia y sus elementos participantes. | [RTM](../07_traceability/01_requirement_traceability_matrix.md) §1–§4 (con la regla de identificación de su encabezado, desde el 2026-12-01), matriz preocupación × punto de vista, matriz interesado × preocupación × requisito, [vista de realización](../06_views/05_prototype_realization.md). | **C** | — |
| **5.7.2-b** | Cada correspondencia identifica las reglas que la rigen. | La RTM (§1–§4), la matriz de cobertura y la matriz de interesados citan su regla; la correspondencia entre cada vista y su punto de vista está regida por CR-02 (RTM §5). | **C** | La vista de realización no está regida por ninguna regla, así que no tiene regla que identificar. |
| **5.7.3-a** | Incluir cada regla de correspondencia aplicable. | RTM §5: CR-01 a CR-09. | **C** | — |
| **5.7.3-b** | Registrar si cada regla se cumple o sus violaciones. | RTM §5: las nueve reglas se cumplen desde el 2026-11-23 (CR-03 registraba una violación, RNF-14 sin ADR, que `ADR-022` corrige); CR-05 excluye explícitamente los ADR no adoptados o de trabajo futuro (`ADR-008`, `ADR-013`, `ADR-020`, listados en RTM §4.1). La prueba falla si el registro deja de coincidir con los documentos. | **C** | — |
| **5.8.1-a** | Incluir la justificación de cada punto de vista en términos de interesados, preocupaciones, tipos de modelo, notaciones y métodos. | Línea «Justificación» de cada punto de vista. | **C** | — |
| **5.8.1-b** | Incluir la justificación de cada decisión arquitectónica clave. | 22 ADR registrados en [docs/08_adrs/](../08_adrs/) (19 aceptados, 2 no adoptados [`ADR-008`, por su criterio de aceptación en la muestra formal del teléfono, y `ADR-013`] y 1 propuesto/extensión experimental [`ADR-020`]), todos con contexto, decisión, consecuencias y alternativas. | **C** | Cuatro ADR aceptados por el autor (`ADR-018`, `ADR-019`, `ADR-021` y `RNF-01` en `ADR-017` salvo ratificación) documentan su estado de revisión con el tutor; `ADR-020` se reclasificó fuera de la arquitectura entregada (`RA-02`). |

### 2.1 Especificación de los puntos de vista (Cláusula 7, exigida por 5.4-b)

Evaluado sobre VP-01 a VP-06 en [02_viewpoints_definition.md](../02_iso42010_framework/02_viewpoints_definition.md).

| ID | Cada punto de vista especifica… | Estado | Evidencia |
| :--- | :--- | :---: | :--- |
| **7-a** | las preocupaciones que encuadra | **C** | «Preocupaciones Abordadas». |
| **7-b** | los interesados típicos de esas preocupaciones | **C** | «Stakeholders Asociados». |
| **7-c** | uno o más tipos de modelo | **C** | «Tipos de Modelo», con identificadores definidos en §3 (regla CR-09). |
| **7-d** | para cada tipo de modelo, lenguajes, notaciones, convenciones, técnicas y métodos de análisis | **C** | Tabla de tipos de modelo (§3). |
| **7-e** | referencias a sus fuentes | **C** | «Fuentes», con las referencias de §4 (regla CR-09). |

---

## 3. Recomendaciones de la Norma («should»)

No cuentan para el dictamen, pero indican la calidad de la DA.

| Cláusula | Recomendación (paráfrasis) | Estado |
| :--- | :--- | :--- |
| 5.7.1 | Incluir un análisis de consistencia de modelos y vistas. | Parcial: la prueba de correspondencias analiza las correspondencias de forma repetible; la consistencia del contenido de los modelos se revisó a mano en la conciliación. |
| 5.8.1 | Mostrar las alternativas consideradas y la justificación de lo elegido. | Cumplida: los 22 ADR registran alternativas; en ADR-001 a ADR-004 y ADR-008, como registro retrospectivo declarado. |
| 5.8.2 | Registrar las decisiones clave con identificador, enunciado, preocupaciones relacionadas, responsable, elementos afectados, justificación, supuestos, alternativas, consecuencias, fechas y fuentes. | Parcial: cada ADR tiene identificador, estado, fecha, interesados, contexto, decisión, consecuencias y alternativas; la relación con las preocupaciones es indirecta, a través de los requisitos (RTM §4). |
| 7 | Incluir en cada punto de vista métodos de consistencia y evaluación, y reglas de correspondencia. | Cumplida: método en la «Justificación» de cada punto de vista y reglas en la RTM §5. |

---

## 4. Cambios respecto de la auditoría anterior

La versión anterior declaraba «15 cláusulas evaluadas, 15 C (100 %)» y «CONFORME Y VÁLIDO». Esa conclusión no se
sostenía:

- la tabla tenía 18 filas, numeradas con un esquema propio (4.1–5.5.1) que no corresponde a ninguna edición de la
  norma;
- citaba 13 preocupaciones, 21 RF, 14 RNF y 4 ADR, cuando el 2026-10-22 había 17, 28, 17 y 11;
- citaba un plan de trabajo externo al repositorio (`plan_objetivo_2.md`);
- daba por cumplida la consistencia entre vistas sin método ni evidencia.

Una primera auditoría honesta del 2026-10-26 encontró 10 C, 12 CP y 1 NC en la cláusula 5. La conciliación agregó
la identificación de la DA, las clases de interesados y preocupaciones consideradas, CRN-18 y CRN-19, los tipos de
modelo con sus fuentes, la composición de cada vista, las reglas de correspondencia con su prueba, los diagramas C4
regenerados y las alternativas que faltaban en los ADR (plan).

**Revisión externa (2026-12-01).** Tres evaluadores externos calificaron los 28 requisitos sin ver esta auditoría: 25
coinciden en los tres, 3 en algunos y ninguno recibió NC ([resultados](04_external_architecture_review.md)). En 5.5-b
y 5.6-c dos evaluadores dieron C donde esta auditoría da CP; la auditoría no se relaja por eso. En 5.7.2-a un
evaluador dio CP porque las correspondencias no tenían un identificador propio: la RTM ahora declara cómo se
identifica cada una (fila por requisito, preocupación o ADR; celda por par de elementos) y 5.7.2-a sigue en C.

---

## 5. Inventario de la DA (recalculado el 2026-11-22, DA v1.1; ADR actualizados el 2026-11-23, DA v2.1)

| Elemento | Cantidad | Fuente |
| :--- | ---: | :--- |
| Interesados | 5 | [01_stakeholders_and_concerns.md](../02_iso42010_framework/01_stakeholders_and_concerns.md) |
| Preocupaciones | 19 | ídem |
| Puntos de vista | 6 | [02_viewpoints_definition.md](../02_iso42010_framework/02_viewpoints_definition.md) |
| Tipos de modelo | 14 | ídem |
| Requisitos funcionales | 30 | [01_functional_requirements.md](../01_requirements/01_functional_requirements.md) |
| Requisitos no funcionales | 17 | [02_non_functional_requirements.md](../01_requirements/02_non_functional_requirements.md) |
| Filas de la RTM | 47 (30 RF + 17 RNF) | [RTM](../07_traceability/01_requirement_traceability_matrix.md) |
| Reglas de correspondencia | 9 | RTM §5 (`test_architecture_correspondences.py`, 12 pruebas en verde) |
| ADR | 22 registrados (19 aceptados, 2 no adoptados [`ADR-008`, `ADR-013`], 1 extensión experimental [`ADR-020`]) | [docs/08_adrs/](../08_adrs/) |

---

## 6. Dictamen

```
┌────────────────────────────────────────────────────────────────────────┐
│             RESULTADO DE LA AUDITORÍA ISO/IEC/IEEE 42010:2011          │
├────────────────────────────────────────────────────────────────────────┤
│ Cláusula 5 (23 requisitos):   21 C   ·   2 CP  ·  0 NC                 │
│ Cláusula 7 (5 requisitos):     5 C   ·   0 CP  ·  0 NC                 │
├────────────────────────────────────────────────────────────────────────┤
│ DICTAMEN: CONFORMIDAD SUSTANCIAL, NO PLENA. Dos requisitos se cumplen  │
│ en parte (5.5-b y 5.6-c); no se declara conformidad plena.             │
└────────────────────────────────────────────────────────────────────────┘
```

Para la conformidad plena faltan:

1. verificar, modelo por modelo, que cada vista sigue las convenciones de sus tipos de modelo (5.5-b);
2. que cada modelo nombre su tipo de modelo, al menos en los modelos tabulares (5.6-c).

La auditoría es una autoevaluación. Una revisión externa con tres evaluadores coincide con ella en 25 de los 28
requisitos y no encontró ningún NC ([resultados](04_external_architecture_review.md)); no cambia el dictamen.

---

## 7. Fuentes

- ISO/IEC/IEEE 42010:2011, *Systems and software engineering — Architecture description*, primera edición,
  2011-12-01. Cláusulas 2, 5 y 7 (consultadas en el texto completo; el documento no se versiona en el repositorio
  por derechos de autor).
- Método de búsqueda y limitaciones: `FINDINGS-iso42010-conformance.md`.

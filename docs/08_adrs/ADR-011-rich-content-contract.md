# ADR-011: Contrato de Contenido Enriquecido Declarativo

* **Estado:** Aceptado; ampliado por [ADR-014](ADR-014-block-artifact-body.md) (bloques; modifica la decisión 5) y [ADR-015](ADR-015-teacher-triggered-media.md) (revisa la alternativa de imagen generada)
* **Fecha:** 2026-10-24
* **Interesados:** Estudiante EGB Superior, Docente STEM, Evaluador Pedagógico, Arquitecto de Software, Seguridad
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-004](ADR-004-structured-llm-contracts-and-rag.md), [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md), [ADR-009](ADR-009-skeleton-first-generation.md)
* **Detalle:** FINDINGS-model-portability-and-rich-content.md

---

## Contexto

Todos los artefactos generados son texto (`ArtifactPayload.text_content`) con pistas, rúbrica, plantillas
estáticas y, para video, una guía de producción manual. Un concepto lineal —pendiente, intersección,
familia de rectas— se explica peor en prosa que con una gráfica que el estudiante pueda manipular.

La opción obvia (pedir al modelo HTML/JS o una imagen) rompe dos invariantes del proyecto: la validación
sintáctica dejaría de ser determinista y el cliente ejecutaría código producido por un modelo. La
generación de imágenes, además, introduce un proveedor de medios que este trabajo no incluye.

## Decisión

1. **Campo aditivo y opcional.** `ArtifactPayload.rich_content` es un objeto opcional y versionado
   (`spec_version`). No sustituye a `text_content`, que sigue siendo obligatorio y autosuficiente. No se
   añade ningún `ArtifactType` nuevo: el tipo pedagógico y la modalidad de presentación son ortogonales.

2. **Una sola clase en esta versión.** El primer `kind` es `CARTESIAN_PLOT`: rango de ejes, etiquetas,
   entre una y tres series lineales (`label`, `slope`, `intercept`), una bandera `interactive` y textos de
   accesibilidad. No hay expresiones, funciones arbitrarias, ni código.

3. **El modelo declara, el renderizador dibuja.** El servidor valida la especificación con Pydantic y con
   JSON Schema; los clientes —portal docente y app Android— interpretan el contrato con un componente
   confiable. Nunca se ejecuta HTML/JS generado por el modelo y no se carga ningún recurso remoto: el
   renderizado funciona offline.

4. **Accesibilidad obligatoria.** Toda visualización lleva `alt_text` y `long_description`, y cada cliente
   ofrece además una representación textual (tabla de valores en el portal, descripción larga en Android).
   El texto del artefacto sigue siendo el respaldo cuando la visualización no se renderiza.

5. **Revisión docente sin cambios de gobernanza.** `rich_content` sigue el camino normal de un artefacto
   generado por IA: nace `PENDING_REVIEW`, se aprueba, se solicita cambio o se rechaza. No es material
   manual, no cambia `origin` ni `TEACHER_MANUAL`, y sus valores interactivos son solo de vista previa: el
   docente no los persiste.

6. **Sin degradar el contrato del bundle.** `LearningPathBundle` conserva todos sus campos requeridos y el
   mínimo de un artefacto por nodo; `rich_content` es una propiedad opcional nueva. Los bundles sin
   `rich_content` siguen siendo válidos.

7. **Prohibición explícita por tipo.** Un `VIDEO_LESSON` no admite `rich_content`: su contenido audiovisual
   es material manual del docente (ADR-006). El validador lo rechaza con un mensaje explícito.

## Contrato `CARTESIAN_PLOT`

| Campo | Tipo | Regla |
| :--- | :--- | :--- |
| `kind` | literal | `"CARTESIAN_PLOT"` |
| `spec_version` | `int` | ≥ 1 |
| `x_min`, `x_max` | `float` | finitos; `x_min < x_max` (validado por Pydantic) |
| `y_min`, `y_max` | `float` | finitos; `y_min < y_max` (validado por Pydantic) |
| `x_label`, `y_label` | `str` | 1–40 caracteres |
| `series` | `List[LinearSeries]` | 1–3 elementos |
| `series[].label` | `str` | 1–80 caracteres |
| `series[].slope`, `series[].intercept` | `float` | finitos |
| `interactive` | `bool` | por defecto `True` |
| `accessibility.alt_text` | `str` | 10–300 caracteres |
| `accessibility.long_description` | `str` | 20–1200 caracteres |

Los objetos rechazan propiedades adicionales (`extra="forbid"`, `additionalProperties: false`). Las
restricciones cruzadas (`x_min < x_max`, `y_min < y_max`) viven en Pydantic; JSON Schema no las expresa y
por eso el servidor valida con ambos.

### Ejemplo

```json
{
  "text_content": "Toda recta de la forma y = mx + b se desplaza al cambiar b y gira al cambiar m.",
  "rich_content": {
    "kind": "CARTESIAN_PLOT",
    "spec_version": 1,
    "x_min": -10,
    "x_max": 10,
    "y_min": -10,
    "y_max": 10,
    "x_label": "x",
    "y_label": "y",
    "series": [{ "label": "recta base", "slope": 2, "intercept": 1 }],
    "interactive": true,
    "accessibility": {
      "alt_text": "Gráfica de la recta y = 2x + 1 en el plano cartesiano.",
      "long_description": "La recta corta el eje y en 1 y sube dos unidades por cada unidad que avanza en x."
    }
  }
}
```

## Consecuencias

### Positivas

- **Comprensión de conceptos lineales:** pendiente e intersección se exploran manipulando controles, no
  leyendo una descripción (**RF-28**).
- **Seguridad por diseño:** no se ejecuta código generado; el cliente solo pinta números validados
  (**RNF-17**).
- **Accesibilidad y respaldo:** texto alternativo, descripción larga, tabla de valores y `text_content`
  garantizan el acceso cuando la gráfica no está disponible.
- **Offline:** la visualización se dibuja localmente, sin red, coherente con RNF-06.
- **Costo acotado:** el modelo añade un objeto pequeño a una respuesta que ya produce.

### Negativas / Mitigaciones

- **Una sola clase de contenido enriquecido.** *Mitigación:* el campo es versionado; nuevas clases
  (`GEOMETRY`, `NUMBER_LINE`, …) se añaden como unión explícita y con validadores propios.
- **Riesgo de visualización engañosa.** Un rango mal elegido puede sugerir una conclusión falsa.
  *Mitigación:* rangos acotados y obligatorios en el contrato, ejemplos few-shot correctos y revisión
  docente del resultado renderizado.
- **Duplicación de renderizadores.** Portal y Android implementan el mismo mapeo. *Mitigación:* contrato
  único, pruebas en ambos clientes y fórmulas idénticas de mapeo de coordenadas.
- **Rechazo por consumidores antiguos.** *Mitigación:* el campo es opcional y el esquema del bundle se
  actualiza junto con los modelos; la app deserializa ausente → `null`.

## Alternativas Descartadas

- **HTML/SVG generado por el modelo:** obliga a ejecutar o sanear código no confiable en el cliente y
  rompe la validación determinista de RNF-11/RNF-17.
- **Imagen generada por IA:** introduce un proveedor de medios, costo y latencia fuera de alcance, y no
  permite interacción ni accesibilidad verificable.
- **Nuevo `ArtifactType = INTERACTIVE_PLOT`:** mezcla la modalidad con el tipo pedagógico y rompe la
  cobertura de tipos planificados en el esqueleto (ADR-009).
- **Campo obligatorio para conceptos lineales:** obligaría a relajar el contrato del bundle y a inventar
  una visualización cuando el concepto no la necesita.
- **Persistir los valores de los deslizadores como edición docente:** convierte una vista previa en una
  mutación silenciosa del contenido aprobado y complica la auditoría de cambios.

## Referencias

- FINDINGS-model-portability-and-rich-content.md
- [01_learning_path_graph_spec.md](../03_data_model/01_learning_path_graph_spec.md)
- [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md)
- [01_cloud_generation_contracts.md](../04_llm_contracts/01_cloud_generation_contracts.md)
- [ADR-004](ADR-004-structured-llm-contracts-and-rag.md)
- [ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md)

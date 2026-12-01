# ADR-006: Revisión Humana Obligatoria, Material Manual del Docente y Guía de Producción de Video

* **Estado:** Aceptado
* **Fecha:** 2026-10-13
* **Interesados:** Docente STEM, Evaluador Pedagógico, Estudiante EGB Superior, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-004](ADR-004-structured-llm-contracts-and-rag.md)

---

## Contexto
La validación sintáctica (ADR-004) garantiza que el material tenga **forma** correcta, pero no que sea **pedagógicamente adecuado**. Los destinatarios son menores de 12 a 15 años en contextos con poca supervisión, por lo que un humano responsable debe controlar qué llega al estudiante. Además, el docente necesita aportar sus propios recursos (referencias o material definitivo) y, en el caso del video, es probable que lo produzca manualmente con herramientas como Google Flow.

## Decisión
1. **Revisión obligatoria (human-in-the-loop).** La generación produce un **borrador** `PENDING_REVIEW`. Un docente o responsable debe **aprobar, solicitar cambios, solicitar regeneración o rechazar**. Solo el borrador `APPROVED` se empaqueta en un `.bundle` con verificación de integridad SHA-256 (sin firma asimétrica), y el manifiesto registra quién y cuándo aprobó.
2. **Historial inmutable** de decisiones con comentario obligatorio para cambios, regeneración y rechazo. Los estados `APPROVED` y `REJECTED` son terminales.
3. **Dos tipos de material subido por el docente:** `REFERENCE` (contexto de apoyo para la generación, subordinado al RAG curricular oficial) y `FINAL` (sustituye el contenido de un artefacto; se incluye en el bundle).
4. **Procedencia del contenido** (`AI_GENERATED`, `TEACHER_EDITED`, `TEACHER_MANUAL`) registrada por artefacto; la regeneración **no sobrescribe** el material manual.
5. **Video manual:** el sistema genera —con un LLM— el **guion, los pasos, los prompts por escena y las recomendaciones técnicas** (`VideoProductionBrief`), pero **no genera el video**. El artefacto `VIDEO_LESSON` bloquea la aprobación hasta que el docente suba el video final.
6. **Identidad:** el API Gateway autentica y propaga la identidad seudonimizada (`X-User-Id`); el servicio de generación aplica la autorización por borrador.

## Consecuencias
### Positivas
- **Seguridad pedagógica** y responsabilidad humana explícita sobre el contenido (**RNF-10**, **RNF-12**, **RNF-15**).
- **Trazabilidad** de decisiones para la validación por expertos (STK-03) y la auditoría (ISO 42010, CRN-13).
- **Flexibilidad de autoría:** el docente puede combinar IA con material propio sin perder control (**CRN-15**).
- El video no depende de una API de terceros inestable o de pago: el sistema aporta valor (guion y guía) sin acoplarse a Google Flow.

### Negativas / Mitigaciones
- **Fricción:** un paso humano adicional retrasa la publicación (RNF-02 mide la generación, no la revisión). *Mitigación:* edición en el mismo portal, instrucciones de regeneración en lenguaje natural y revisión por nodo/artefacto.
- **Cuello de botella si el docente no revisa.** *Mitigación:* listado por estado (`GET /drafts?status=PENDING_REVIEW`); posibilidad de designar otros responsables (`reviewer_ids`) que revisen en su lugar.
- **Bundles pesados por el video.** *Mitigación:* límite de carga configurable y recomendaciones técnicas (MP4 720p) en la guía; la aprobación se bloquea si el multimedia supera los 400 MB por bundle (RNF-04).

## Alternativas Descartadas
- *Publicación automática con revisión posterior:* expone a menores a contenido no revisado.
- *Integración directa con la API de generación de video:* se deja fuera de alcance por costo, disponibilidad y control de calidad; el contrato permite añadirla luego como adaptador.

Detalle: [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md) y [06_video_production_brief_contract.md](../04_llm_contracts/06_video_production_brief_contract.md).

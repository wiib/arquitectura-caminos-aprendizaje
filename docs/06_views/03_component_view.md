# Vista Arquitectónica de Componentes (VP-03: Component View)

La **Vista de Componentes** desglosa la arquitectura interna de los dos contenedores centrales del sistema: los **Servicios de Generación Curricular y de Revisión y Material Docente (Nube)** y el **Módulo de Ejecución y Adaptación Local (Cliente Móvil)**, atendiendo a las preocupaciones de umbrales de hardware (**CRN-05**), degradación (**CRN-06**), anclaje curricular (**CRN-07**), validación estricta (**CRN-08**), guardrails deterministas (**CRN-09**), adaptación de caminos (**CRN-10**), trazabilidad (**CRN-13**), control humano (**CRN-14**), autoría docente (**CRN-15**), jerarquía de niveles (**CRN-16**), retroalimentación personalizada (**CRN-17**) y mantenibilidad (**CRN-19**), conforme a **ISO/IEC 42010** y el modelo **C4**.

---

## 1. Componentes de los Servicios de Generación y Revisión en la Nube

![Componentes Internos de los Servicios de Generación y Revisión en la Nube (C4 - Nivel 3)](../images/c4/03_c4_component_cloud_service.svg)

> **Código Fuente C4-PlantUML** ([ver archivo .puml](../diagrams/c4/03_c4_component_cloud_service.puml)).

---

## 2. Componentes del Módulo Móvil de Ejecución y Adaptación (Mobile Client Tier)

![Componentes Internos del Cliente Móvil (C4 - Nivel 3)](../images/c4/03_c4_component_mobile_client.svg)

> **Código Fuente C4-PlantUML** ([ver archivo .puml](../diagrams/c4/03_c4_component_mobile_client.puml)).

---

## 3. Matriz de Responsabilidad de Componentes

> Esta sección describe la arquitectura objetivo. Qué parte implementa cada prototipo se indica en la [vista de realización](05_prototype_realization.md).

| Nivel | Componente | Responsabilidad Primaria | Atributo de Calidad Satisfecho |
| :--- | :--- | :--- | :--- |
| **Nube** | `CurriculumRAGRetriever` | Anclar la generación a fuentes curriculares oficiales STEM. | Rigor pedagógico y mitigación de alucinaciones (**RNF-12**). |
| **Nube** | `FewShotPromptComposer` | Formatear prompts según los 6 niveles cognitivos de Bloom. | Pertinencia didáctica para EGB Superior (**RNF-10**). |
| **Nube** | `SyntacticSchemaValidator` | Validar el 100% de los paquetes contra esquemas JSON estrictos. | Mantenibilidad e integridad esquemática (**RNF-11**). |
| **Nube** | `RegenerationLoopController` | Reintentar la generación ante errores sintácticos (máx. 3). | Tasa de éxito docente $\ge 95\%$ (**RNF-09**). |
| **Nube** | `ReviewService` | Garantizar que solo el material aprobado por un humano se empaquete; registrar las decisiones. | Control humano y auditabilidad (**RNF-15**). |
| **Nube** | `MaterialStore` | Custodiar material de referencia y definitivo manual del docente. | Flexibilidad de autoría (**CRN-15**), seguridad de carga. |
| **Nube** | `PlanReviewService` | Someter el esqueleto (`PlanDraft`) a revisión estructural antes de generar contenido ([ADR-009](../08_adrs/ADR-009-skeleton-first-generation.md)). | Control humano temprano (**RF-22**, **CRN-14**). |
| **Nube** | `MaterializationService` | Materializar el plan aprobado nodo por nodo en un trabajo reanudable y ensamblar el bundle con los identificadores del plan ([ADR-009](../08_adrs/ADR-009-skeleton-first-generation.md)). | Consistencia del camino y recuperación ante fallos (**RF-01**, **RNF-09**). |
| **Nube** | `MediaService` e `ImageGenerator` | Generar o recibir la imagen de un espacio `MEDIA` a pedido del docente, con revisión por archivo ([ADR-015](../08_adrs/ADR-015-teacher-triggered-media.md)). | Autoría docente y auditabilidad (**RF-29**, **RNF-15**). |
| **Nube** | `VideoBriefComposer` | Producir guion, pasos y prompts para el video manual. | Reducción de tiempo docente (**RNF-02**, **CRN-01**). |
| **Nube** | `TierRouter / TieredGenerationService` | Imponer BACK -> NUBE con traza. | Eficiencia de costo (**RNF-05**, **RNF-16**). |
| **Nube** | `ModelCatalog` y adaptadores de proveedor | Resolver el modelo y el proveedor por catálogo, detrás de una interfaz neutral ([ADR-010](../08_adrs/ADR-010-model-catalog-and-provider-adapters.md)). | Sustitución de proveedores sin tocar el núcleo (**RNF-13**, **CRN-19**). |
| **Nube** | `PromptRegistry` (`prompt_registry`) | Versionar cada prompt con identificador y huella SHA-256 ([ADR-012](../08_adrs/ADR-012-prompt-registry-and-effective-parameters.md)). | Evolución trazable de los prompts (**RNF-05**, **CRN-19**). |
| **Nube** | `BundlePackager` | Serializar DAGs y calcular sumas SHA-256 por archivo y del paquete (sin firma criptográfica). | Integridad en la distribución offline (**RNF-08**). |
| **Móvil** | `AdaptationCoordinator` | Orquestar el flujo formativo y el registro de telemetría. | Modularidad y desacoplamiento de interfaces (**RNF-13**). |
| **Móvil** | `KnowledgeTracingService` | Actualizar dominio conceptual sin sobrecarga computacional. | Autonomía offline y baja latencia $< 10$ ms (**RNF-01**). |
| **Móvil** | `HardwareProfiler` | Medir especificaciones del dispositivo móvil (RAM 2GB a 6GB). | Prevención de caídas por Out-Of-Memory (**RNF-03**). |
| **Móvil** | `FeedbackDecisionModel` | Decidir categoría y modalidad (determinista o inteligente) de forma explicable. | Uso racional del cómputo (**RNF-01**, **RNF-16**), **CRN-17**. |
| **Móvil** | `FeedbackService` | Entregar plantilla interpolada o reformulación inteligente. | Seguridad pedagógica (**RNF-12**). |
| **Móvil** | `DegradationArbiter` | Aplicar EDGE -> BACK -> NUBE -> plantilla estática determinista (sin internet: EDGE -> plantilla). | Tolerancia a fallos y resiliencia (**RNF-07**). |
| **Móvil** | `LlamaCppAdapter` | Ejecutar inferencia cuantizada acotada a plantillas estáticas. | Fluidez cognitiva: plantilla inmediata y reformulación validada en $\le 8$ s (**RNF-01**, ADR-017). |
| **Móvil** | `DeterministicGuardrails` | Filtrar respuestas locales mediante reglas de invariación léxica. | Seguridad y precisión conceptual (**RNF-12**). |
| **Móvil** | `SyncEngineWorker` (`SyncEngine`) | Al recuperar internet: vaciar el Outbox (upstream) y descargar, verificar e instalar los bundles aprobados pendientes (downstream). En el prototipo Android solo hay downstream, sin WorkManager: sincroniza sola mientras la app está a la vista (`AutoSyncPolicy`; desviación CM-D11 de `PLAN-consumo-material.md`). | Cero pérdida de registros educativos (**RNF-08**). |

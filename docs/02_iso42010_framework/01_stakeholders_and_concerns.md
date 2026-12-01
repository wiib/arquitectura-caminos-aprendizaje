# Identificación de Stakeholders y Concerns (ISO/IEC 42010)

La norma internacional **ISO/IEC/IEEE 42010** establece que una Descripción de Arquitectura de Software debe identificar formalmente a los interesados del sistema (*stakeholders*), sus respectivas preocupaciones (*concerns*), y demostrar cómo el diseño arquitectónico da respuesta a cada una de ellas. En el contexto de esta investigación, enmarcada en el paradigma **Design Science Research (DSR)** y diseñada bajo el método **Attribute-Driven Design (ADD)** (Bass et al., 2013), se presentan los stakeholders y sus preocupaciones clave derivadas de 01_PROPUESTA.md y 02_OBJETIVOS.md.

---

## 1. Identificación y Perfil de Stakeholders

| Identificador | Stakeholder (Interesado) | Rol y Contexto en el Sistema |
| :--- | :--- | :--- |
| **STK-01** | **Docente de Áreas STEM (EGB Superior)** | Usuario principal del nivel nube. Diseña la planificación para estudiantes de Educación General Básica Superior (12 a 15 años). No cuenta con formación técnica en programación ni en prompt engineering, requiriendo automatización en la preparación de material. |
| **STK-02** | **Estudiante de EGB Superior (Zonas Rurales / Recursos Limitados)** | Usuario final del nivel móvil edge. Utiliza dispositivos móviles de gama baja a media (2GB a 6GB de RAM), en zonas con conectividad escasa o nula. Requiere interactividad inmediata para evitar la interrupción de su fluidez cognitiva. |
| **STK-03** | **Evaluador Pedagógico / Experto en Educación STEM** | Especialistas (al menos dos) encargados de auditar los artefactos educativos producidos mediante rúbricas formales de 1 a 5, evaluando alineación con el objetivo de aprendizaje, claridad del lenguaje y gradación de dificultad según la Taxonomía de Bloom. |
| **STK-04** | **Investigador / Arquitecto de Software** | Responsable del diseño, trazabilidad, modularidad y evaluación del artefacto tecnológico (la arquitectura) bajo DSR, aplicando ADD y evaluando la validez arquitectónica conforme a la norma ISO/IEC 42010. |
| **STK-05** | **Administrador / Responsable FinOps** | Responsable de la sostenibilidad económica de la infraestructura cloud: analiza la tasa de éxito de generación y el consumo de tokens por módulo en al menos dos modelos de LLM (ej. GPT-4 vs. DeepSeek) para optimizar el balance costo/calidad. |

---

## 2. Catálogo de Preocupaciones Arquitectónicas (Architectural Concerns)

| Identificador | Preocupación (Concern) | Descripción | Stakeholders Asociados |
| :--- | :--- | :--- | :--- |
| **CRN-01** | **Reducción de Tiempo de Producción Docente** | Generación asistida de módulos STEM completos en minutos (en lugar de horas de preparación manual). | STK-01, STK-05 |
| **CRN-02** | **Operabilidad Intuitiva Sin Barrera Técnica** | Abstracción completa de parámetros de LLMs y prompts mediante formularios didácticos simples. | STK-01 |
| **CRN-03** | **Autonomía Operativa Offline-First** | Funcionamiento pleno del sistema móvil (navegación, acceso a artefactos, resolución, retroalimentación y adaptación) en ausencia total de internet, sin red local ni servidores intermedios. | STK-02 |
| **CRN-04** | **Fluidez Cognitiva y Baja Latencia** | Reducción del retardo de respuesta a $< 1.5$ s (frente a 8-12 s en la nube), evitando la frustración del estudiante. | STK-02 |
| **CRN-05** | **Viabilidad en Hardware Móvil (2GB a 6GB RAM)** | Operación segura sin provocar fallos OOM en terminales de gama baja y media, definiendo umbrales mínimos de hardware para la activación de inferencia local. | STK-02, STK-04 |
| **CRN-06** | **Degradación Controlada y Resiliencia** | Fallback determinista: si el hardware no califica o el modelo local falla, recurrir a plantillas estáticas validadas (offline) o a la nube (online). | STK-02, STK-04 |
| **CRN-07** | **Anclaje Curricular y Mitigación de Alucinaciones** | Uso de RAG con contenido curricular verificado y Few-Shot alineado a la Taxonomía de Bloom para asegurar rigor didáctico. | STK-01, STK-03 |
| **CRN-08** | **Validación Sintáctica Estricta y Autocorrección** | Filtrado de artefactos generados mediante esquemas JSON y bucle de regeneración antes de ingresar al motor de adaptación. | STK-04 |
| **CRN-09** | **Acotamiento y Guardrails en Inferencia Local** | Uso de llama.cpp restringido a la reformulación de plantillas estáticas con reglas deterministas, garantizando predictibilidad pedagógica. | STK-02, STK-03, STK-04 |
| **CRN-10** | **Adaptabilidad al Perfil del Estudiante (Kaplan, 2021)** | Ramificación dinámica del camino (avance, remediación o aceleración) basada en respuestas a tareas y cuestionarios. | STK-01, STK-02, STK-03 |
| **CRN-11** | **Consistencia en Sincronización Asíncrona** | Consolidación confiable de telemetría de rendimiento y recepción de los artefactos pendientes cuando se recupera la conexión a internet. | STK-01, STK-04 |
| **CRN-12** | **Optimización de Costos y Tokens por Módulo** | Selección fundamentada del balance costo/calidad en la nube a través de mediciones en al menos dos modelos. | STK-05 |
| **CRN-13** | **Trazabilidad y Validez Normativa (DSR / ISO 42010)** | Correspondencia bidireccional requisito-componente y verificación formal con checklist ISO/IEC 42010. | STK-04, STK-03 |
| **CRN-14** | **Control Humano y Calidad del Material** | Un docente o responsable aprueba, pide cambios o regeneración, o rechaza el material antes de que llegue al estudiante; las decisiones son auditables. | STK-01, STK-02, STK-03 |
| **CRN-15** | **Flexibilidad de Autoría (Material Propio y Video Manual)** | El docente puede aportar material de referencia o definitivo y producir videos manualmente (p. ej. Google Flow) con guion, pasos e indicaciones provistos por el sistema. | STK-01 |
| **CRN-16** | **Soberanía de Cómputo y Costo (Jerarquía Edge → Back → Nube)** | Priorizar el cómputo local y el backend propio del sistema antes del gasto en proveedores comerciales de LLM, con trazabilidad del nivel que resolvió cada tarea. | STK-05, STK-04, STK-02 |
| **CRN-17** | **Personalización Pedagógica de la Retroalimentación** | Entregar retroalimentación determinista cuando basta y retroalimentación inteligente cuando el estado del estudiante lo justifica, de forma explicable. | STK-02, STK-03 |
| **CRN-18** | **Privacidad y Protección de Datos del Menor** | Los datos de aprendizaje del estudiante, menor de edad, se seudonimizan, se minimizan y se protegen en tránsito y en reposo, sin datos personales identificables. | STK-02, STK-05 |
| **CRN-19** | **Mantenibilidad y Evolucionabilidad** | Cambiar de proveedor o de modelo de LLM, de modelo local, o de versión de prompts y contratos sin modificar el núcleo, con contratos versionados y pruebas automatizadas. | STK-04, STK-05 |

---

## 3. Matriz de Correspondencia Stakeholders vs. Concerns vs. Requisitos

Correspondencias regidas por las reglas CR-07 y CR-08 de la [RTM](../07_traceability/01_requirement_traceability_matrix.md) §5.

| Stakeholder | Preocupaciones Clave (Concerns) | Requisitos Funcionales Relacionados | Requisitos No Funcionales Relacionados |
| :--- | :--- | :--- | :--- |
| **STK-01: Docente** | CRN-01, CRN-02, CRN-07, CRN-10, CRN-11, CRN-14, CRN-15 | RF-01, RF-02, RF-03, RF-05, RF-06, RF-07, RF-22, RF-23, RF-24, RF-28, RF-29, RF-30 | RNF-02, RNF-09, RNF-10, RNF-15 |
| **STK-02: Estudiante** | CRN-03, CRN-04, CRN-05, CRN-06, CRN-09, CRN-10, CRN-14, CRN-16, CRN-17, CRN-18 | RF-08, RF-09, RF-10, RF-11, RF-12, RF-13, RF-16, RF-20, RF-25, RF-26, RF-27, RF-28 | RNF-01, RNF-03, RNF-04, RNF-06, RNF-07, RNF-14, RNF-17 |
| **STK-03: Evaluador Pedagógico** | CRN-07, CRN-09, CRN-10, CRN-13, CRN-14, CRN-17 | RF-01, RF-02, RF-03, RF-10, RF-11, RF-15, RF-16, RF-22, RF-26, RF-27 | RNF-10, RNF-12, RNF-15 |
| **STK-04: Investigador / Dev** | CRN-05, CRN-06, CRN-08, CRN-09, CRN-11, CRN-13, CRN-16, CRN-19 | RF-04, RF-13, RF-14, RF-17, RF-18, RF-19, RF-20, RF-21, RF-25 | RNF-03, RNF-07, RNF-08, RNF-11, RNF-12, RNF-13, RNF-16, RNF-17 |
| **STK-05: FinOps / Admin** | CRN-01, CRN-12, CRN-16, CRN-18, CRN-19 | RF-01, RF-02, RF-04, RF-06, RF-07, RF-25 | RNF-02, RNF-05, RNF-13, RNF-14, RNF-16 |

---

## 4. Clases de Interesados y de Preocupaciones Consideradas (ISO/IEC/IEEE 42010:2011, 5.3)

La norma pide considerar ciertas clases de interesados y de preocupaciones e identificarlas cuando apliquen. Esta
sección registra esa consideración.

### 4.1 Clases de interesados

| Clase | Resultado | Justificación |
| :--- | :--- | :--- |
| Usuarios | Identificados: STK-01 (docente) y STK-02 (estudiante) | Usan el portal y la app móvil. |
| Operadores | Identificado: STK-05 | Opera la infraestructura en la nube y su costo. |
| Adquirentes | Considerados, no identificados | El sistema es un prototipo de investigación sin proceso de adquisición. Si una institución o autoridad educativa lo adoptara, sus preocupaciones de costo y de privacidad están cubiertas por CRN-12, CRN-16 y CRN-18 (STK-05). |
| Propietarios | Considerados, no identificados | Mismo motivo que los adquirentes; la propiedad del prototipo es de los autores (STK-04). |
| Proveedores | Considerados, no identificados | Los proveedores de LLM y de modelos abiertos aparecen como sistemas externos en la [vista de contexto](../06_views/01_context_view.md). Su influencia sobre la arquitectura se recoge como costo (CRN-12) y como sustituibilidad (CRN-19). |
| Desarrolladores | Identificado: STK-04 | — |
| Constructores | Identificado: STK-04 | Los autores construyen e integran los prototipos. |
| Mantenedores | Identificados: STK-04 y STK-05 | Mantenimiento del código (STK-04) y de la operación (STK-05). |

STK-03 (evaluador pedagógico) no corresponde a ninguna clase de la lista y se identifica por su papel en la
evaluación de `OE4`.

### 4.2 Clases de preocupaciones

| Clase | Preocupaciones que la cubren |
| :--- | :--- |
| Propósitos del sistema | CRN-01, CRN-02, CRN-10, CRN-15, CRN-17 |
| Idoneidad de la arquitectura para esos propósitos | CRN-13, CRN-14 |
| Factibilidad de construir y desplegar el sistema | CRN-05, CRN-12, CRN-16 |
| Riesgos e impactos para los interesados a lo largo del ciclo de vida | CRN-06, CRN-07, CRN-09, CRN-18 |
| Mantenibilidad y evolucionabilidad | CRN-08, CRN-19 |

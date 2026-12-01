# Definición de Puntos de Vista Arquitectónicos (Viewpoints - ISO/IEC 42010)

La norma **ISO/IEC/IEEE 42010** establece que los *Puntos de Vista Arquitectónicos* (*Architecture Viewpoints*) estructuran y rigen la elaboración de las *Vistas Arquitectónicas* (*Views*). En el marco de **Design Science Research (DSR)** y el método **Attribute-Driven Design (ADD)** (Bass et al., 2013), los puntos de vista definidos traducen los atributos de calidad (restricciones de hardware móvil de 2GB a 6GB de RAM, optimización de tokens y funcionamiento offline-first) en representaciones de ingeniería rigurosas.

Para la arquitectura de software de dos niveles descrita en 01_PROPUESTA.md, se adoptan formalmente seis (6) puntos de vista arquitectónicos basados en el modelo C4 ampliado. Cada uno se especifica según la cláusula 7 de ISO/IEC/IEEE 42010:2011: preocupaciones que encuadra, interesados típicos, tipos de modelo (definidos en la §3), justificación y fuentes. Cada punto de vista rige exactamente una vista; cuando la vista ocupa varios documentos, la línea «Vista» los enumera. Un modelo puede formar parte de más de una vista (5.6 de la norma).

---

## 1. Catálogo de Puntos de Vista (Viewpoints)

| Punto de vista | Enfoque | Notación |
| :--- | :--- | :--- |
| VP-01: Contexto | Fronteras del sistema y actores | C4 Context / Diagrama UML |
| VP-02: Contenedores | Distribución Cloud vs. Edge | C4 Containers |
| VP-03: Componentes | RAG, Validación, llama.cpp, etc. | C4 Components |
| VP-04: Información/Datos | Grafo STEM, Bloom, Perfil, Sync | ERD / JSON Schema / DDL |
| VP-05: Dinámico/Adapt. | Regeneración, Fallback y Rutas | Sequence / State Diagrams |
| VP-06: Despliegue | Nube y móviles (2GB a 6GB RAM) | C4 Deployment / Physical |

---

### VP-01: Punto de Vista de Contexto del Sistema (System Context Viewpoint)
* **Propósito:** Delimitar las fronteras del sistema integral de dos niveles, sus usuarios (docentes y estudiantes de EGB Superior) y los sistemas externos (proveedores de LLMs en la nube y repositorios de contenido curricular verificado STEM).
* **Preocupaciones Abordadas:** CRN-01 (Carga docente), CRN-02 (Operabilidad no técnica), CRN-03 (Autonomía offline), CRN-07 (Anclaje curricular), CRN-12 (Costo de tokens), CRN-14 (Control humano: el docente aprueba antes de distribuir), CRN-15 (Herramienta externa de video y material propio), CRN-16 (Backend propio antes que la nube comercial).
* **Stakeholders Asociados:** STK-01 (Docente), STK-02 (Estudiante), STK-04 (Investigador/Arquitecto), STK-05 (FinOps).
* **Lenguajes y Notación:** Diagrama de Contexto C4, detallando límites de confianza y protocolos.
* **Tipos de Modelo:** MK-01 (diagrama C4 de contexto), MK-05 (catálogo de elementos).
* **Justificación:** Los interesados principales (docente, estudiante, FinOps) necesitan ver qué está dentro y fuera del sistema sin conocer su estructura interna; un diagrama de contexto C4 muestra actores, sistemas externos y relaciones con un vocabulario mínimo, y el catálogo de elementos explica cada uno. Método: revisión de que cada actor y sistema externo de la propuesta aparezca con su relación.
* **Fuentes:** [F1], [F2] (§4).
* **Vista:** una vista, en `docs/06_views/01_context_view.md`.

---

### VP-02: Punto de Vista de Contenedores y Distribución (Container & Distribution Viewpoint)
* **Propósito:** Describir la topología de contenedores de software ejecutables en ambos niveles:
  1. *Nivel Nube:* Web App Docente, API Gateway, Servicio Generador con RAG y Validación Sintáctica, Base de Datos Curricular y Repositorio de Bundles.
  2. *Nivel Edge Móvil:* App Móvil Nativa (Android), Base de Datos Embebida (SQLite), Motor de Adaptación Local, Runtime **llama.cpp** embebido y Catálogo de Plantillas Estáticas Validadas.
* **Preocupaciones Abordadas:** CRN-03 (Offline-first), CRN-04 (Latencia), CRN-05 (Hardware 2GB-6GB RAM), CRN-06 (Degradación controlada), CRN-08 (Validación sintáctica), CRN-09 (llama.cpp restringido), CRN-11 (Sincronización), CRN-14 (Servicio de revisión y material docente), CRN-16 (Distribución de los niveles EDGE, BACK y NUBE).
* **Stakeholders Asociados:** STK-02 (Estudiante), STK-04 (Arquitecto/Dev), STK-05 (FinOps).
* **Lenguajes y Notación:** Diagrama de Contenedores C4.
* **Tipos de Modelo:** MK-02 (diagrama C4 de contenedores), MK-05 (catálogo de elementos).
* **Justificación:** Las preocupaciones de offline, latencia, hardware, degradación y jerarquía de niveles dependen de dónde se ejecuta cada parte; el diagrama de contenedores C4 asigna responsabilidades a unidades desplegables de cada nivel, y el catálogo fija tecnologías y prioridades. Método: comprobar que cada contenedor tenga un único nivel y que las relaciones entre niveles pasen por la sincronización o por HTTPS.
* **Fuentes:** [F1], [F2] (§4).
* **Vista:** una vista, en `docs/06_views/02_container_view.md`.

---

### VP-03: Punto de Vista de Componentes (Component Viewpoint)
* **Propósito:** Detallar la organización interna de los contenedores clave:
  1. *Servicio Generador Cloud:* RAG Retriever (anclaje curricular), Inyector Few-Shot (Taxonomía de Bloom), Orquestador de Inferencia LLM, Validador Sintáctico (JSON Schema) y Controlador del Bucle de Regeneración.
  2. *Motor Local Móvil:* Perfilador de Hardware (RAM/CPU/Storage), Árbitro de Degradación Controlada, Adaptador llama.cpp (reformulación de plantillas), Módulo de Guardrails Deterministas, Motor de Ramificación de Grafo y Agente de Sincronización.
* **Preocupaciones Abordadas:** CRN-05 (Umbrales de hardware), CRN-06 (Fallback), CRN-07 (RAG curricular), CRN-08 (Autocorrección sintáctica), CRN-09 (Guardrails deterministas), CRN-10 (Adaptación de caminos), CRN-13 (Correspondencia componente-requisito de la matriz de responsabilidades), CRN-14 (`ReviewService`), CRN-15 (`MaterialStore`, `VideoBriefComposer`), CRN-16 (`TierRouter`), CRN-17 (`FeedbackDecisionModel`), CRN-19 (`ModelCatalog`, adaptadores de proveedor y registro de prompts).
* **Stakeholders Asociados:** STK-04 (Arquitecto/Dev), STK-03 (Evaluador Pedagógico).
* **Lenguajes y Notación:** Diagrama de Componentes C4 / Diagramas de Paquetes UML.
* **Tipos de Modelo:** MK-03 (diagrama C4 de componentes), MK-05 (matriz de responsabilidades), MK-09 (diagrama de secuencia), MK-12 (código de referencia de interfaces), MK-14 (contrato de interfaz).
* **Justificación:** El arquitecto y el evaluador necesitan ver qué componente atiende cada preocupación y con qué contrato; el diagrama C4 de componentes muestra la estructura, la matriz de responsabilidades enlaza cada componente con su atributo de calidad, y los contratos y las interfaces de referencia fijan las fronteras verificables por pruebas. Método: comprobar que cada componente de la RTM aparezca en esta vista o en la [vista de realización](../06_views/05_prototype_realization.md).
* **Fuentes:** [F1], [F2], [F6], [F8] (§4).
* **Vista:** una vista compuesta por `docs/06_views/03_component_view.md`, `docs/05_adaptation_engine/02_engine_component_design.md`, `docs/04_llm_contracts/01_cloud_generation_contracts.md`, `docs/04_llm_contracts/02_ondevice_slm_contracts.md` y `docs/04_llm_contracts/07_prompt_registry.md`.

---

### VP-04: Punto de Vista de Información y Modelo de Datos (Information & Data Viewpoint)
* **Propósito:** Modelar las estructuras formales de información:
  1. Grafo de Caminos de Aprendizaje STEM (DAG: nodos temáticos, dependencias de prerrequisitos, rutas de remediación y niveles cognitivos de Bloom).
  2. Artefactos Educativos (explicaciones, ejercicios guiados, rúbricas y plantillas de retroalimentación estáticas validadas).
  3. Perfil Cognitivo del Estudiante (registro de respuestas a tareas y cuestionarios, matriz de dominio conceptual / knowledge tracing).
  4. Esquema de Sincronización (bitácora de eventos, deltas versionados e identificadores idempotentes).
* **Preocupaciones Abordadas:** CRN-07 (Alineación didáctica), CRN-08 (Validación esquemática), CRN-10 (Adaptabilidad según Kaplan, 2021), CRN-11 (Sincronización determinista), CRN-14 (Borradores, decisiones de revisión e historial), CRN-15 (Modelo de material de referencia y definitivo), CRN-18 (Seudonimización y minimización de los datos del estudiante), CRN-19 (Contratos versionados en JSON Schema).
* **Stakeholders Asociados:** STK-01 (Docente), STK-03 (Evaluador Pedagógico), STK-04 (Arquitecto/Dev).
* **Lenguajes y Notación:** Diagramas Entidad-Relación (ERD Mermaid), JSON Schema formales y scripts DDL SQL.
* **Tipos de Modelo:** MK-06 (JSON Schema), MK-07 (diagrama entidad-relación), MK-08 (DDL SQL), MK-09 (diagrama de secuencia), MK-10 (diagrama de estados), MK-11 (diagrama de flujo).
* **Justificación:** El docente y el evaluador necesitan que el contenido y el perfil del estudiante tengan una estructura verificable, y el arquitecto necesita contratos que el código valide; JSON Schema es ejecutable por los validadores del servicio, el diagrama entidad-relación y el DDL fijan el almacenamiento local, y las secuencias y estados describen la sincronización y la revisión sobre esos datos. Método: las pruebas de contrato comparan JSON Schema y modelos Pydantic.
* **Fuentes:** [F3], [F4], [F5], [F6] (§4).
* **Vista:** una vista compuesta por `docs/03_data_model/01_learning_path_graph_spec.md`, `docs/03_data_model/02_student_profile_spec.md`, `docs/03_data_model/03_offline_sync_model.md`, `docs/03_data_model/04_review_and_material_model.md`, `docs/04_llm_contracts/06_video_production_brief_contract.md` y los esquemas de `prototypes/reference_implementation/src/shared/schemas/`.

---

### VP-05: Punto de Vista de Comportamiento Dinámico y Adaptación (Dynamic & Adaptation Viewpoint)
* **Propósito:** Representar los flujos de interacción y los algoritmos de control:
  1. Pipeline de generación asistida en la nube (RAG retrieval $\to$ Few-shot prompt $\to$ Inferencia $\to$ Validación sintáctica $\to$ [¿Válido? Sí: Almacenar / No: Bucle de regeneración]).
  2. Mecanismo de degradación controlada en el cliente móvil (Evaluación de hardware $\to$ Umbral cumplido: llama.cpp para reformulación de plantilla con guardrails deterministas $\to$ Umbral no cumplido / fallo: Presentación directa de plantilla estática o fallback cloud).
  3. Motor de adaptación pedagógica (Evaluación formativa $\to$ Actualización de perfil $\to$ Selección de siguiente nodo: avance, remediación o salto).
* **Preocupaciones Abordadas:** CRN-04 (Latencia), CRN-06 (Degradación controlada), CRN-08 (Regeneración), CRN-09 (Plantillas y guardrails), CRN-10 (Adaptación de caminos), CRN-14 (Máquina de estados de revisión), CRN-16 (Enrutamiento EDGE → BACK → NUBE), CRN-17 (Modelo de decisión de retroalimentación).
* **Stakeholders Asociados:** STK-02 (Estudiante), STK-04 (Arquitecto/Dev).
* **Lenguajes y Notación:** Diagramas de Secuencia UML (Mermaid), Diagramas de Estados (Mermaid) y pseudocódigo algorítmico.
* **Tipos de Modelo:** MK-09 (diagrama de secuencia), MK-10 (diagrama de estados), MK-11 (diagrama de flujo), MK-12 (pseudocódigo y código de referencia).
* **Justificación:** El estudiante y el arquitecto se preocupan por cómo se comporta el sistema en el tiempo: regeneración, degradación, jerarquía de niveles, revisión y adaptación; los diagramas de estados y de secuencia describen esos comportamientos sin ambigüedad, y el pseudocódigo fija los algoritmos deterministas que las pruebas verifican. Método: comprobar que cada estado y transición tenga una prueba unitaria en la implementación de referencia.
* **Fuentes:** [F6], [F7] (§4).
* **Vista:** una vista compuesta por `docs/05_adaptation_engine/01_adaptation_algorithms.md`, `docs/04_llm_contracts/03_graceful_degradation_spec.md`, `docs/04_llm_contracts/04_inference_tier_hierarchy.md`, `docs/04_llm_contracts/05_feedback_decision_model.md` y la máquina de estados de revisión de `docs/03_data_model/04_review_and_material_model.md` (modelo compartido con VP-04).

---

### VP-06: Punto de Vista de Despliegue Físico y Recursos (Deployment & Hardware Viewpoint)
* **Propósito:** Mapear los contenedores a la infraestructura física de ejecución:
  1. *Entorno Cloud:* Servidores de aplicaciones contenerizados, base de datos vectorial para RAG, conexión HTTPS con APIs de LLMs comerciales.
  2. *Entorno Edge Móvil:* Dispositivos Android (rango de 2GB a 6GB de RAM, arquitecturas ARM64 arm64-v8a), partición de almacenamiento local y runtime llama.cpp compilado como librería nativa embebida (C++/JNI).
* **Preocupaciones Abordadas:** CRN-04 (Latencia de inferencia), CRN-05 (Restricciones de 2GB-6GB RAM), CRN-06 (Umbrales de activación), CRN-11 (Conectividad intermitente y sincronización al reconectar), CRN-18 (Cifrado en tránsito y en reposo).
* **Stakeholders Asociados:** STK-02 (Estudiante), STK-04 (Arquitecto/Dev), STK-05 (FinOps).
* **Lenguajes y Notación:** Diagrama de Despliegue C4 / UML Deployment.
* **Tipos de Modelo:** MK-04 (diagrama C4 de despliegue), MK-05 (especificación de infraestructura), MK-13 (presupuesto de recursos).
* **Justificación:** El estudiante y el arquitecto se preocupan por si el sistema cabe en el hardware disponible y cómo se protege y sincroniza; el diagrama de despliegue C4 asigna contenedores a nodos físicos, y el presupuesto de recursos hace explícitas las cifras de memoria que RNF-03 limita. Método: sumar el presupuesto y compararlo con la RAM del escenario y con la cota de RNF-03.
* **Fuentes:** [F1], [F2] (§4).
* **Vista:** una vista, en `docs/06_views/04_deployment_view.md`.

---

## 2. Cobertura de Preocupaciones por Punto de Vista

Cada preocupación del [catálogo](01_stakeholders_and_concerns.md) está encuadrada por al menos un punto de vista (regla CR-01 de la [RTM](../07_traceability/01_requirement_traceability_matrix.md) §5). La
vista derivada de cada punto de vista declara en su encabezado las mismas preocupaciones.

| Preocupación | VP-01 | VP-02 | VP-03 | VP-04 | VP-05 | VP-06 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| CRN-01 Tiempo de producción docente | ✓ | | | | | |
| CRN-02 Operabilidad sin barrera técnica | ✓ | | | | | |
| CRN-03 Autonomía offline-first | ✓ | ✓ | | | | |
| CRN-04 Fluidez cognitiva y latencia | | ✓ | | | ✓ | ✓ |
| CRN-05 Viabilidad en hardware móvil | | ✓ | ✓ | | | ✓ |
| CRN-06 Degradación controlada | | ✓ | ✓ | | ✓ | ✓ |
| CRN-07 Anclaje curricular | ✓ | | ✓ | ✓ | | |
| CRN-08 Validación sintáctica | | ✓ | ✓ | ✓ | ✓ | |
| CRN-09 Guardrails en inferencia local | | ✓ | ✓ | | ✓ | |
| CRN-10 Adaptabilidad al perfil | | | ✓ | ✓ | ✓ | |
| CRN-11 Sincronización asíncrona | | ✓ | | ✓ | | ✓ |
| CRN-12 Costos y tokens por módulo | ✓ | | | | | |
| CRN-13 Trazabilidad y validez normativa | | | ✓ | | | |
| CRN-14 Control humano | ✓ | ✓ | ✓ | ✓ | ✓ | |
| CRN-15 Flexibilidad de autoría | ✓ | | ✓ | ✓ | | |
| CRN-16 Jerarquía Edge → Back → Nube | ✓ | ✓ | ✓ | | ✓ | |
| CRN-17 Personalización de la retroalimentación | | | ✓ | | ✓ | |
| CRN-18 Privacidad de datos del menor | | | | ✓ | | ✓ |
| CRN-19 Mantenibilidad y evolucionabilidad | | | ✓ | ✓ | | |

CRN-13 también se atiende fuera de las vistas, con la [matriz de trazabilidad](../07_traceability/01_requirement_traceability_matrix.md)
y la [auditoría ISO 42010](../09_evaluation/01_iso42010_compliance_checklist.md), que registran las correspondencias
entre requisitos, preocupaciones, componentes y decisiones.

---

## 3. Tipos de Modelo (Model Kinds)

Cada modelo de la DA sigue uno de estos tipos. El tipo de un modelo se reconoce por su notación (el `include` C4, la
palabra clave de Mermaid, `$schema` o el lenguaje del bloque de código) y queda fijado por esta tabla.

| ID | Tipo de modelo | Lenguaje y notación | Convenciones | Métodos de análisis | Fuentes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MK-01** | Diagrama C4 de contexto | C4-PlantUML, `C4_Context` | Un solo sistema de interés; personas y sistemas externos con descripción y relaciones con protocolo; leyenda (`LAYOUT_WITH_LEGEND`). | Revisión de completitud de actores y sistemas externos. | [F1], [F2] |
| **MK-02** | Diagrama C4 de contenedores | C4-PlantUML, `C4_Container` | Contenedores agrupados por nivel (nube, edge); tecnología en cada contenedor; relaciones con protocolo. | Cada contenedor pertenece a un nivel. | [F1], [F2] |
| **MK-03** | Diagrama C4 de componentes | C4-PlantUML, `C4_Component` | Componentes dentro de un contenedor; nombres de clase cuando existen en el código. | Correspondencia con la RTM. | [F1], [F2] |
| **MK-04** | Diagrama C4 de despliegue | C4-PlantUML, `C4_Deployment` | Nodos físicos anidados con los contenedores que alojan. | Correspondencia con VP-02. | [F1], [F2] |
| **MK-05** | Catálogo de elementos | Tabla Markdown | Una fila por elemento, con responsabilidad y requisito o atributo de calidad. | Revisión de cobertura. | — |
| **MK-06** | Esquema de datos | JSON Schema Draft 2020-12 | `$schema` y `$id` en cada esquema; identificadores y enumerados en inglés. | Pruebas de contrato contra los modelos Pydantic. | [F3] |
| **MK-07** | Diagrama entidad-relación | Mermaid `erDiagram` | Entidades con clave primaria; cardinalidades explícitas. | Coherencia con el DDL (MK-08). | [F4], [F6] |
| **MK-08** | Esquema relacional | DDL SQL (dialecto SQLite) | Una sentencia `CREATE TABLE` por entidad; claves e índices declarados. | Coherencia con `src/adaptation_engine/storage/ddl.py`, que ejecutan las pruebas del repositorio SQLite. | [F5] |
| **MK-09** | Diagrama de secuencia | Mermaid `sequenceDiagram` | Participantes nombrados como componentes o contenedores de VP-02/VP-03. | Correspondencia de participantes con VP-02/VP-03. | [F6], [F7] |
| **MK-10** | Diagrama de estados | Mermaid `stateDiagram-v2` | Estados con los nombres de los enumerados del código; transiciones con su evento. | Comprobar que cada transición tenga una prueba. | [F6], [F7] |
| **MK-11** | Diagrama de flujo | Mermaid `flowchart` | Decisiones con condición explícita. | Revisión de caminos y condiciones. | [F6] |
| **MK-12** | Pseudocódigo y código de referencia | Python o Kotlin en bloques de código | Nombres iguales a los de la implementación de referencia. | Pruebas unitarias de la implementación. | — |
| **MK-13** | Presupuesto de recursos | Tabla de texto con totales | Cada fila con su consumo; total y margen sobre la capacidad del escenario. | Suma y comparación con la cota del RNF. | — |
| **MK-14** | Contrato de interfaz | OpenAPI 3.1 (YAML) y ejemplos JSON | Rutas, cuerpos y códigos de error; mensajes en español. | Pruebas de rutas en la implementación de referencia. | [F8] |

---

## 4. Fuentes de las Notaciones

- **[F1]** Brown, S. *The C4 model for visualising software architecture*. https://c4model.com/ (consultado el 2026-10-26).
- **[F2]** C4-PlantUML. Biblioteca de PlantUML para diagramas C4 (`C4_Context`, `C4_Container`, `C4_Component`,
  `C4_Deployment`). https://github.com/plantuml-stdlib/C4-PlantUML
- **[F3]** JSON Schema Draft 2020-12 (núcleo y validación). https://json-schema.org/draft/2020-12
- **[F4]** Chen, P. P. (1976). The entity-relationship model—toward a unified view of data. *ACM Transactions on
  Database Systems*, 1(1), 9–36. https://doi.org/10.1145/320434.320440
- **[F5]** SQLite. *SQL As Understood By SQLite*. https://www.sqlite.org/lang.html
- **[F6]** Mermaid. Documentación de sintaxis (diagramas de flujo, secuencia, estados y entidad-relación).
  https://mermaid.js.org/intro/
- **[F7]** Object Management Group (2017). *Unified Modeling Language*, versión 2.5.1. https://www.omg.org/spec/UML/2.5.1
- **[F8]** OpenAPI Initiative (2021). *OpenAPI Specification v3.1.0*. https://spec.openapis.org/oas/v3.1.0

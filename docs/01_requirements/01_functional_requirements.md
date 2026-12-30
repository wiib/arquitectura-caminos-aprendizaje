# Requisitos Funcionales (RF) del Sistema

El presente catálogo de requisitos funcionales define las capacidades operativas y de comportamiento de la arquitectura de software de dos niveles (Cloud y Edge Móvil Offline-First) para la generación de artefactos educativos STEM y caminos de aprendizaje adaptativos, bajo el marco metodológico de **Design Science Research (DSR)** y el método **Attribute-Driven Design (ADD)**, en concordancia con las versiones vigentes de 01_PROPUESTA.md y 02_OBJETIVOS.md.

---

## 1. Módulo de Generación y Gestión Curricular en la Nube (Cloud Tier)

| Identificador | Nombre del Requisito | Descripción | Prioridad |
| :--- | :--- | :--- | :--- |
| **RF-01** | **Generación de Caminos de Aprendizaje STEM** | El sistema debe generar secuencias pedagógicas estructuradas como Grafos Acíclicos Dirigidos (DAG), a partir de un objetivo de aprendizaje curricular STEM, nivel de **Educación General Básica Superior** (EGB Superior) y taxonomía pedagógica. | **Alta** |
| **RF-02** | **Anclaje Curricular con RAG (Retrieval-Augmented Generation)** | El servicio de generación debe incorporar un módulo RAG que recupere fragmentos curriculares y estándares oficiales STEM verificados, inyectándolos en el contexto del modelo para prevenir alucinaciones y asegurar rigor pedagógico. | **Alta** |
| **RF-03** | **Generación de Artefactos mediante Few-Shot Prompting (Bloom)** | El sistema debe emplear técnicas de Few-Shot Prompting con ejemplos representativos alineados a los niveles cognitivos de la **Taxonomía de Bloom** (Recordar, Comprender, Aplicar, Analizar, Evaluar, Crear) para producir explicaciones, analogías, ejercicios y rúbricas. | **Alta** |
| **RF-04** | **Capa de Validación Sintáctica y Bucle de Regeneración** | Todo artefacto producido por el LLM debe pasar por una capa de validación sintáctica estricta (JSON Schema). Si el artefacto no cumple con la estructura requerida, el sistema debe activar automáticamente un bucle de regeneración correctivo hasta obtener una salida válida o alcanzar el límite de reintentos. | **Alta** |
| **RF-05** | **Interfaz Asistida para Docentes No Técnicos** | El sistema debe proveer una interfaz gráfica docente que abstraiga la formulación de prompts y parámetros de inferencia, permitiendo parametrizar, previsualizar, editar manualmente y aprobar caminos y artefactos. | **Alta** |
| **RF-06** | **Empaquetado y Distribución para Modo Offline** | El sistema debe serializar y empaquetar los caminos de aprendizaje aprobados junto con sus artefactos educativos y plantillas de retroalimentación en bundles comprimidos listos para su distribución a clientes móviles. | **Media** |
| **RF-07** | **Consolidación de Telemetría y Analíticas de Progreso** | El servicio en la nube debe recibir los deltas de rendimiento sincronizados desde los dispositivos móviles, agregando métricas de progreso para consulta del docente. | **Media** |

---

## 2. Módulo Móvil del Estudiante (Edge Mobile Tier / Offline-First)

| Identificador | Nombre del Requisito | Descripción | Prioridad |
| :--- | :--- | :--- | :--- |
| **RF-08** | **Navegación y Ejecución de Rutas Offline** | La aplicación móvil debe permitir al estudiante de EGB Superior navegar el grafo de aprendizaje, acceder a los artefactos de los bundles instalados, responder actividades formativas y recibir retroalimentación sin requerir conexión a internet.  | **Alta** |
| **RF-09** | **Ejecución Local con SLM (Reformulación de Plantillas)** | En caso de que el hardware cumpla los umbrales mínimos, el cliente móvil debe utilizar el runtime local (`llama.cpp` como estándar de arquitectura en ADR-003; `LiteRT-LM` evaluado como alternativa y no adoptado en ADR-008) para ejecutar un modelo ligero cuantizado, restringido estrictamente a la **reformulación de plantillas estáticas previamente validadas** para retroalimentación adaptativa. | **Alta** |
| **RF-10** | **Guardrails Deterministas Locales** | El módulo local debe aplicar reglas y filtros deterministas sobre la estructura y contenido de la retroalimentación generada por el SLM, garantizando tono pedagógico, precisión y ausencia de desviaciones. | **Alta** |
| **RF-11** | **Evaluación Formativa Inmediata Sin Conexión** | El cliente móvil debe corregir y evaluar las respuestas del estudiante en tiempo real cotejándolas contra las rúbricas y criterios contenidos en el artefacto educativo local. | **Alta** |
| **RF-12** | **Perfilamiento Cognitivo Local (Kaplan, 2021)** | El cliente móvil debe registrar y actualizar localmente el perfil del estudiante (respuestas a cuestionarios y tareas, tasas de error y conceptos dominados). | **Alta** |
| **RF-13** | **Persistencia Local Embebida** | El dispositivo debe persistir en una base de datos local embebida (ej. SQLite) la estructura del grafo, los artefactos, el perfil cognitivo y la bitácora de interacción. | **Alta** |
| **RF-14** | **Sincronización Asíncrona Eventual (Sync Engine)** | Al recuperar la conexión a internet, la aplicación debe sincronizar de manera asíncrona y bidireccional: (a) *upstream*, enviar los registros acumulados en el outbox; (b) *downstream*, obtener los artefactos pendientes de recibir, es decir, los bundles aprobados publicados mientras estuvo desconectada y las versiones nuevas de los instalados, verificando su SHA-256 antes de instalarlos. | **Media** |

---

## 3. Motor de Adaptación de Caminos de Aprendizaje (Adaptation Engine)

| Identificador | Nombre del Requisito | Descripción | Prioridad |
| :--- | :--- | :--- | :--- |
| **RF-15** | **Cálculo de Dominio Conceptual** | El motor de adaptación debe computar el nivel de maestría alcanzado por el estudiante en los conceptos STEM evaluados, empleando su historial local de desempeño. | **Alta** |
| **RF-16** | **Ramificación Dinámica (Avance vs. Remediación)** | El motor debe reorganizar o ramificar dinámicamente la secuencia del grafo: (a) *Avance estándar* si acierta o supera el umbral ([ADR-023](../08_adrs/ADR-023-regla-de-avance-del-motor-de-adaptacion.md), 2026-12-15); (b) *Ruta de remediación* (inyección de sub-nodos con explicaciones alternativas y refuerzos) ante fallos; (c) *Aceleración* ante dominio previo comprobado. | **Alta** |
| **RF-17** | **Ejecución Desacoplada y Determinista del Motor** | La toma de decisiones del motor de adaptación debe ejecutarse en el dispositivo móvil sin depender de llamadas continuas al modelo de lenguaje, basándose en la lógica del grafo y el perfil cognitivo. | **Alta** |

---

## 4. Detección de Hardware y Mecanismo de Degradación Controlada

| Identificador | Nombre del Requisito | Descripción | Prioridad |
| :--- | :--- | :--- | :--- |
| **RF-18** | **Perfilado y Evaluación de Umbrales de Hardware** | El sistema debe medir al inicializarse las capacidades del dispositivo móvil (RAM disponible en rango de 2GB a 6GB, arquitectura de CPU y almacenamiento disponible), contrastándolas con los umbrales mínimos establecidos. | **Alta** |
| **RF-19** | **Decisión de Implementación / Activación del Módulo Local** | El módulo de inferencia local con llama.cpp solo se activará si el dispositivo cumple con los umbrales mínimos de hardware definidos; de lo contrario, el módulo local quedará desactivado preventivamente. | **Alta** |
| **RF-20** | **Degradación Controlada Transparente** | Si el módulo local está desactivado o experimenta fallos: (a) Si hay conexión a internet, recurre a la generación de retroalimentación en la nube; (b) Si está desconectado (offline), presenta directamente las plantillas estáticas deterministas validadas sin procesamiento del SLM, manteniendo la continuidad de la experiencia. | **Alta** |
| **RF-21** | **Gestión Preventiva de Excepciones de Memoria (OOM)** | El sistema debe encapsular la ejecución de llama.cpp para interceptar advertencias de presión de memoria y fallos de ejecución, activando la degradación sin causar el cierre inesperado de la aplicación móvil. | **Alta** |

---

## 5. Gobernanza Docente, Material Manual y Jerarquía de Ejecución

| Identificador | Nombre del Requisito | Descripción | Prioridad |
| :--- | :--- | :--- | :--- |
| **RF-22** | **Revisión y Aprobación Docente del Material Generado** | Todo material generado por IA debe quedar en estado *pendiente de revisión*. Un docente o responsable debe poder **aprobar**, **solicitar cambios**, **solicitar regeneración** (con instrucciones que se aplican a la nueva generación) o **rechazar** el material. Solo el material aprobado puede empaquetarse y distribuirse. Cada decisión se registra en un historial auditable. Ver [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md). | **Alta** |
| **RF-23** | **Material de Referencia y Material Definitivo Manual** | El sistema debe permitir al docente subir (a) **material de referencia** que sirva de contexto a la generación y (b) **material definitivo manual** (texto, PDF, imagen o video) que sustituya al contenido generado de un artefacto. El material manual no debe ser sobrescrito por regeneraciones posteriores. | **Alta** |
| **RF-24** | **Guía de Producción Manual de Video** | Para videos que el docente produzca manualmente (p. ej. con Google Flow), el sistema debe generar con un LLM el **guion por escenas, los prompts de generación, los pasos de producción, las recomendaciones técnicas y una lista de verificación**, y permitir descargarla y asociar luego el video final. El sistema no genera el video. Ver [06_video_production_brief_contract.md](../04_llm_contracts/06_video_production_brief_contract.md). | **Media** |
| **RF-25** | **Jerarquía de Ejecución Edge → Back → Nube** | El uso de modelos y la realización de procesos deben seguir el orden de prioridad **1. Edge, 2. Back (backend propio del sistema, accesible por internet), 3. Nube**, escalando al siguiente nivel solo si el anterior no es elegible, no está disponible o su resultado no supera la validación; con traza por nivel. Ver [04_inference_tier_hierarchy.md](../04_llm_contracts/04_inference_tier_hierarchy.md). | **Alta** |
| **RF-26** | **Retroalimentación Determinista con Plantillas** | El sistema debe poder entregar retroalimentación seleccionando una plantilla validada según la categoría pedagógica e interpolando variables, sin usar modelos generativos, con una biblioteca de plantillas por defecto como respaldo. | **Alta** |
| **RF-27** | **Retroalimentación Inteligente con Modelo de Decisión** | Un modelo de decisión explicable y ligero debe determinar por intento la categoría pedagógica y si la retroalimentación será determinista o inteligente (reformulación de la plantilla por la jerarquía Edge → Back → Nube con guardrails). Ver [05_feedback_decision_model.md](../04_llm_contracts/05_feedback_decision_model.md). *Trabajo futuro fuera de la arquitectura entregada ([ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md), reclasificado por `RA-02`):* corrección de la resolución por el modelo del servidor a pedido del estudiante. | **Alta** |
| **RF-28** | **Contenido Enriquecido con Visualizaciones Interactivas** | El sistema debe permitir que un artefacto generado incluya una visualización interactiva declarativa (p. ej. gráfica cartesiana de funciones lineales con controles de pendiente e intersección), validada por el servidor y renderizada por un componente confiable en el portal y el cliente móvil, conservando el texto como respaldo. | **Alta** |
| **RF-29** | **Medios a Pedido del Docente** | Cuando un artefacto incluye un espacio para una imagen, el docente debe poder generarla con IA o subir una propia desde el portal; el sistema no genera imágenes durante la generación del camino. Cada imagen registra su procedencia (modelo, prompt, costo); toda imagen generada queda pendiente de revisión hasta que el docente la acepte, y solo las aceptadas se empaquetan y llegan al estudiante. Las imágenes subidas por el docente no se sobrescriben al regenerar. Ver [ADR-015](../08_adrs/ADR-015-teacher-triggered-media.md). | **Media** |
| **RF-30** | **Reutilización de Caminos entre Docentes** | Antes de generar un camino, el portal debe mostrar al docente los caminos de otros docentes para la destreza curricular elegida (aprobados y en revisión, con filtros y sin identificar al autor). El docente debe poder usar uno **tal como está** (el mismo camino, fijado en su versión aprobada; recibe un aviso con los cambios cuando el autor aprueba una versión nueva y decide si la acepta) o **crear su propia versión** (otro camino, con identidad nueva y su procedencia, que nace pendiente de revisión). Rechazar una actualización crea también una copia en borrador; los cursos siguen en la versión aceptada. Ver [ADR-019](../08_adrs/ADR-019-reutilizacion-de-caminos-entre-docentes.md). | **Media** |

# Vista Arquitectónica de Contenedores y Distribución de Dos Niveles (VP-02: Container View)

La **Vista de Contenedores** describe la topología de software ejecutable y la distribución física de responsabilidades entre el **Nivel Nube (Cloud Tier)** y el **Nivel Edge Móvil (Mobile Edge Tier)**, atendiendo a las preocupaciones de autonomía offline-first (**CRN-03**), baja latencia (**CRN-04**), restricciones de hardware en dispositivos de 2GB a 6GB de RAM (**CRN-05**), resiliencia (**CRN-06**), validación sintáctica (**CRN-08**), inferencia local acotada (**CRN-09**), sincronización (**CRN-11**), control humano (**CRN-14**) y jerarquía de niveles (**CRN-16**), conforme a **ISO/IEC 42010** y el modelo **C4**.

---

## 1. Diagrama de Contenedores del Sistema (C4 - Nivel 2)

![Diagrama de Contenedores (C4 - Nivel 2)](../images/c4/02_c4_container_architecture.svg)

> **Código Fuente C4-PlantUML** ([ver archivo .puml](../diagrams/c4/02_c4_container_architecture.puml)).

---

## 2. Descripción de Contenedores y Tecnologías

> Esta sección describe la arquitectura objetivo. Qué parte implementa cada prototipo se indica en la [vista de realización](05_prototype_realization.md).

### 2.1 Contenedores del Nivel Nube
1. **Portal Web Docente:** Aplicación Web reactiva que permite al profesor introducir objetivos de clase, definir la taxonomía de Bloom, previsualizar y **editar** el grafo resultante, **subir material de referencia o definitivo**, **aprobar, solicitar cambios o regeneración, o rechazar** el borrador y descargar la guía de producción de video.
2. **Servicio de Generación Curricular:** Microservicio que genera primero un esqueleto revisable del camino y después materializa cada nodo como una secuencia de bloques tipados ([ADR-009](../08_adrs/ADR-009-skeleton-first-generation.md), [ADR-014](../08_adrs/ADR-014-block-artifact-body.md)); conserva la generación de un solo paso como línea base. Encapsula la búsqueda semántica RAG, los prompts Few-Shot versionados ([ADR-012](../08_adrs/ADR-012-prompt-registry-and-effective-parameters.md)), la selección de modelo por catálogo ([ADR-010](../08_adrs/ADR-010-model-catalog-and-provider-adapters.md)) y el bucle de validación y reparación.
3. **Servicio de Revisión y Material Docente:** Gestiona la revisión del plan y el ciclo de vida del borrador (máquina de estados de [04_review_and_material_model.md](../03_data_model/04_review_and_material_model.md)), el almacén de material subido, las imágenes que el docente genera o sube para cada espacio `MEDIA` ([ADR-015](../08_adrs/ADR-015-teacher-triggered-media.md)) y el empaquetado final **solo tras la aprobación**.
4. **Servicio de Telemetría y Sincronización:** Recibe los lotes de registros emitidos por los agentes móviles, asegurando idempotencia mediante los UUIDs generados en el cliente.
5. **Base de Datos Central (PostgreSQL + pgvector):** Persiste el modelo de datos relacional y los vectores de los estándares educativos de EGB Superior.

### 2.2 Contenedores del Nivel Móvil (Edge)
1. **App Móvil Educativa:** Interfaz desarrollada en Kotlin nativo para Android 10+, optimizada para bajo consumo de batería y uso de memoria acotado.
2. **Motor de Adaptación Local:** Subsistema determinista de cómputo ultrarrápido ($< 10$ ms) que resuelve el avance, remediación o salto en el grafo del curso sin requerir conectividad.
3. **Árbitro de Degradación & Hardware Profiler:** Aplica la jerarquía EDGE → BACK → NUBE → plantilla (sin internet, solo EDGE → plantilla); intercepta la solicitud de retroalimentación y evalúa los recursos del dispositivo (RAM $\ge$ 3GB, arquitectura ARM64) para activar `llama.cpp` o degradar a plantillas estáticas.
4. **Runtime llama.cpp Embebido:** Biblioteca C++ compilada con optimizaciones NEON para procesadores ARM64, que carga un modelo SLM cuantizado en 4 bits (formato GGUF, $\le 1.2$ GB).
5. **Base de Datos Embebida (SQLite):** Almacén local que custodia el DAG del bundle, el catálogo de bundles instalados (`installed_bundle`) y la bitácora de eventos con soporte de transacciones ACID y patrón Outbox.
6. **Agente de Sincronización:** Detecta el retorno de la conexión a internet y ejecuta el ciclo de sincronización: sube la telemetría acumulada en `sync_outbox` (upstream) y descarga, verifica (SHA-256) e instala los bundles aprobados pendientes de recibir (downstream). Ver [03_offline_sync_model.md](../03_data_model/03_offline_sync_model.md).

> **Funcionamiento sin conexión:** sin internet el dispositivo no alcanza ningún servidor. El estudiante accede a los artefactos de los bundles ya instalados y recibe retroalimentación con los recursos del dispositivo (plantillas estáticas y, si el hardware califica, el SLM local). Lo publicado mientras tanto se recibe en la siguiente sincronización.

### 2.3 Jerarquía de Niveles de Ejecución (Edge → Back → Nube)

Los contenedores anteriores se agrupan, para el **uso de modelos y la ejecución de procesos**, en una jerarquía de prioridad (ver [04_inference_tier_hierarchy.md](../04_llm_contracts/04_inference_tier_hierarchy.md) y [ADR-005](../08_adrs/ADR-005-edge-back-cloud-execution-hierarchy.md)):

| Prioridad | Nivel | Contenedores | Se usa para |
| :---: | :--- | :--- | :--- |
| 1 | **EDGE** | App móvil, Runtime llama.cpp, Catálogo de plantillas | Retroalimentación inteligente ligera; todo el motor determinista |
| 2 | **BACK** | Servidor de Modelos del Backend Propio (por internet) | Retroalimentación (solo con internet), generación de bundles y guías de video |
| 3 | **NUBE** | API Proveedor LLM Cloud | Último recurso de calidad cuando los niveles anteriores no resuelven |

# Requisitos No Funcionales (RNF) del Sistema (ISO/IEC 25010 / ADD)

Los Requisitos No Funcionales actúan como **Arquitectural Drivers** bajo el método **Attribute-Driven Design (ADD)** (Bass et al., 2013), categorizados formalmente bajo el estándar **ISO/IEC 25010**. Estos atributos guían las decisiones de diseño para resolver las restricciones de hardware en dispositivos de 2GB a 6GB de RAM, la optimización del costo operativo y el funcionamiento offline-first descritos en 01_PROPUESTA.md.

---

## 1. Eficiencia de Desempeño (Performance Efficiency)

| Identificador | Atributo / Métrica | Requisito No Funcional | Meta de Medición |
| :--- | :--- | :--- | :--- |
| **RNF-01** | **Latencia On-Device (llama.cpp)** | La retroalimentación local no debe hacer esperar al estudiante: la plantilla aprobada por el docente se muestra de inmediato y la reformulación con llama.cpp la reemplaza solo si termina, validada por los guardrails, dentro del presupuesto de tiempo. | Plantilla visible en **≤ 200 ms**; reformulación completa y validada en **≤ 8 s** (presupuesto `timeout_ms` = 8 000) en **≥ 90 %** de los casos, en dispositivos que cumplan el umbral de hardware. El TTFT y los tokens/s se reportan como descriptores ([ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)). |
| **RNF-02** | **Latencia de Generación en la Nube** | El pipeline en la nube (recuperación RAG + Few-Shot Prompting + validación sintáctica) debe generar el módulo STEM completo reduciendo el tiempo docente frente a procesos manuales. | Tiempo total de generación $\le$ **60 segundos** por módulo curricular temático completo. |
| **RNF-03** | **Consumo de Memoria RAM en Dispositivos Móviles (2GB a 6GB)** | El footprint de memoria del runtime llama.cpp y los pesos cuantizados no deben provocar eventos de *Out-Of-Memory* (OOM) en el rango de hardware meta. | Consumo pico de RAM del módulo local $\le$ **1.2 GB**, habilitando operación segura en terminales desde 2GB/3GB (según umbrales) hasta 6GB. |
| **RNF-04** | **Consumo de Almacenamiento Local** | El tamaño del modelo SLM cuantizado en 4-bit (GGUF / Q4_K_M) y la base de datos de contenidos deben ajustarse a la capacidad de almacenamiento disponible en terminales rurales. | Tamaño del archivo de pesos del modelo $\le$ **1.2 GB**; almacenamiento asignado a base de datos y bundles de cursos $\le$ **400 MB**. |
| **RNF-05** | **Optimización de Costo Operativo (Tokens Cloud)** | La arquitectura de prompts (Few-Shot estructurado y contexto RAG) debe optimizar la cantidad de tokens de entrada/salida para mantener un costo operativo sostenible evaluado en al menos dos modelos LLM. | Consumo promedio/mediano de tokens y costo medidos comparativamente entre modelos (DeepSeek, OpenAI GPT6 Luna y Google Gemini 3.8 Flash; cribado inicial con siete modelos) para determinar el balance costo/calidad. |

> **Cambio de RNF-01 (2026-11-07, [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md); ratificado por el tutor el 2026-11-10).** Hasta la versión anterior, la meta era *TTFT ≤ 1.5 s y ≥ 8-12 tokens/s*, con un presupuesto de 2 500 ms para toda la reformulación. Las mediciones del prototipo en teléfonos de 7,6 y 11,3 GB (`E-08`) muestran que ningún modelo candidato se acerca a esa meta, ni en gama alta. La intención del requisito, que el estudiante no espere, se conserva mostrando la plantilla primero.

---

## 2. Confiabilidad y Disponibilidad (Reliability)

| Identificador | Atributo / Métrica | Requisito No Funcional | Meta de Medición |
| :--- | :--- | :--- | :--- |
| **RNF-06** | **Autonomía Operativa Offline-First** | La experiencia de aprendizaje del estudiante debe ser 100% funcional sin conexión a internet una vez descargado el módulo, sin depender de una red local ni de ningún servidor. | **100% de operatividad** de navegación, acceso a artefactos, resolución de tareas, evaluación formativa, retroalimentación (plantillas o SLM local) y motor de adaptación en modo desconectado; 0 invocaciones a BACK o NUBE sin internet. |
| **RNF-07** | **Degradación Controlada Determinista** | Ante insuficiencia de hardware, fallos de inferencia o sobreconsumo de recursos, el sistema debe alternar transparentemente a plantillas estáticas validadas (offline) o generación en nube (online). | **0 cierres forzados (crashes / ANRs)**; tiempo de conmutación al modo degradado $\le$ **200 ms**. |
| **RNF-08** | **Integridad y Resiliencia en Sincronización** | La sincronización asíncrona de métricas y rendimiento debe garantizar consistencia de datos sin pérdida de información ante cortes abruptos de red. | Cero pérdida de registros de aprendizaje acumulados; resolución determinista de deltas de sincronización. |

---

## 3. Usabilidad y Pertinencia Pedagógica (Usability)

| Identificador | Atributo / Métrica | Requisito No Funcional | Meta de Medición |
| :--- | :--- | :--- | :--- |
| **RNF-09** | **Operabilidad para Docentes No Técnicos** | El entorno de autoría y generación en la nube debe ser intuitivo y eliminar la complejidad de la ingeniería de prompts y la gestión de modelos. | Tasa de éxito en la parametrización y generación docente $\ge$ **95%** sin asistencia técnica. |
| **RNF-10** | **Pertinencia Pedagógica para EGB Superior** | El contenido y la retroalimentación generada deben adecuarse al nivel cognitivo de estudiantes de Educación General Básica Superior (12 a 15 años) según la Taxonomía de Bloom. | Calificación promedio $\ge$ **4.0 / 5.0** en rúbrica evaluada por al menos dos expertos en educación STEM (alineación, claridad y gradación). |

---

## 4. Mantenibilidad, Seguridad y Validación Sintáctica (Maintainability & Security)

| Identificador | Atributo / Métrica | Requisito No Funcional | Meta de Medición |
| :--- | :--- | :--- | :--- |
| **RNF-11** | **Validación Sintáctica Estricta y Regeneración** | La capa de validación sintáctica debe asegurar que los artefactos educativos generados cumplan estrictamente con los esquemas antes de ser integrados al motor de adaptación. | **100% de los artefactos integrados** conformes a JSON Schema; bucle de regeneración automático limitado a un máximo de 3 reintentos. |
| **RNF-12** | **Guardrails Semánticos y Mitigación de Alucinaciones** | La arquitectura debe impedir la generación de contenido engañoso o desalineado mediante el anclaje RAG en la nube y reglas deterministas de retroalimentación en el cliente local. | Anclaje curricular verificado en el 100% de los artefactos generados en la nube. |
| **RNF-13** | **Desacoplamiento Tecnológico e Intercambiabilidad** | Los contratos de servicio y adaptadores deben permitir sustituir o actualizar proveedores cloud (DeepSeek, OpenAI, Google Gemini, servidor propio BACK; o proveedores futuros compatibles) o motores locales sin modificar la lógica del motor de adaptación. | Cambios de proveedor o modelo confinados exclusivamente a la capa de adaptadores/contratos (`ModelCatalog`, `TextGenerationClient`, `LocalSlmEngine`). |
| **RNF-14** | **Privacidad y Protección de Datos del Menor** | Al dirigirse a estudiantes de EGB Superior, el almacenamiento local y la sincronización de analíticas deben cumplir con principios de minimización y protección de datos. | Cifrado en tránsito vía TLS 1.3 y cifrado de datos locales en reposo. |

---

## 5. Gobernanza y Eficiencia de la Jerarquía de Ejecución

| Identificador | Atributo / Métrica | Requisito No Funcional | Meta de Medición |
| :--- | :--- | :--- | :--- |
| **RNF-15** | **Trazabilidad y Control Humano (Seguridad Pedagógica / Auditabilidad)** | Ningún material generado por IA debe llegar al estudiante sin aprobación humana explícita, y cada decisión de revisión debe quedar registrada con revisor, acción, comentario y fecha. | **100 %** de los bundles distribuidos provienen de borradores `APPROVED`; **100 %** de las decisiones registradas en el historial. |
| **RNF-16** | **Eficiencia de Costo y Cercanía de Cómputo (Jerarquía)** | Un nivel superior de la jerarquía (Back, Nube) no debe invocarse si un nivel inferior elegible produjo un resultado válido; la traza debe permitir medir el porcentaje de tareas resueltas por nivel. | **0** invocaciones a un nivel superior cuando el inferior resolvió (verificado por pruebas); porcentaje por nivel reportado en la validación experimental. |
| **RNF-17** | **Seguridad y Accesibilidad del Contenido Enriquecido** | Las visualizaciones interactivas generadas deben validarse contra un contrato declarativo y renderizarse sin ejecutar HTML/JS producido por el modelo, con texto alternativo, descripción larga y respaldo textual. | **100 %** de las visualizaciones validadas; **0 %** de ejecución de código generado; **100 %** con texto alternativo y respaldo textual; renderizado offline sin peticiones de red. |

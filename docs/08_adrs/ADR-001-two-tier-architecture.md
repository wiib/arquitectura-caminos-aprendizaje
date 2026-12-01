# ADR-001: Adopción de una Arquitectura Distribuida de Dos Niveles (Cloud y Mobile Edge)

* **Estado:** Aceptado
* **Fecha:** 2026-09-16
* **Interesados:** Docente STEM, Estudiante EGB Superior, Arquitecto de Software, FinOps
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)

---

## Contexto
Los sistemas educativos digitales actuales basados en Inteligencia Artificial Generativa operan predominantemente bajo esquemas centralizados en la nube. Esta aproximación presenta dos limitaciones críticas en el contexto de estudiantes de Educación General Básica Superior en zonas rurales:
1. **Dependencia continua de internet:** En regiones con conectividad nula o altamente intermitente, la plataforma queda inutilizable.
2. **Latencias elevadas acumuladas:** Las solicitudes remotas a LLMs comerciales introducen retardos de entre 8 y 12 segundos por consulta, rompiendo la fluidez cognitiva del estudiante durante la resolución de ejercicios.
Por otro lado, ejecutar todo el proceso de generación de cursos y caminos de aprendizaje completos directamente en el dispositivo móvil del docente es inviable debido al tamaño masivo de los modelos necesarios para sintetizar un plan curricular.

## Decisión
Se decide diseñar e implementar una **Arquitectura de Software de Dos Niveles**:
1. **Nivel Nube (Cloud Tier):** Orientado a la gestión docente y generación macro. Ejecuta el pipeline de generación asistida de caminos de aprendizaje (DAGs) y artefactos educativos STEM mediante LLMs comerciales (ej. DeepSeek, OpenAI), incorporando anclaje curricular RAG, Few-Shot prompting clasificado por la Taxonomía de Bloom y empaquetado en lotes comprimidos (`.bundle`).
2. **Nivel Edge Móvil (Mobile Edge Tier):** Orientado al estudiante. Funciona bajo el paradigma **offline-first**, ejecutando la navegación del grafo, la evaluación formativa y el motor de adaptación pedagógica de forma 100% local en una base de datos embebida (SQLite), e incorporando inferencia local acotada para retroalimentación.

## Consecuencias
### Positivas
- **Autonomía Operativa:** El estudiante puede cursar unidades completas sin conexión a internet (**RNF-06**).
- **Fluidez Cognitiva:** La navegación y evaluación formativa responden de manera instantánea ($< 10$ ms) en el hardware local (**RNF-01**).
- **Escalabilidad de Costos:** Se reduce drásticamente el consumo de tokens en la nube al no enviar cada interacción del estudiante a servidores remotos (**RNF-05**).

### Negativas / Mitigaciones
- **Complejidad de Sincronización:** Se requiere implementar un protocolo de sincronización diferida para reconciliar el progreso del estudiante cuando se detecte red (resuelto en **ADR-002**).
- **Heterogeneidad de Hardware:** Requiere gestionar dispositivos móviles con diferentes capacidades de memoria RAM (resuelto en **ADR-003**).

## Alternativas Descartadas

Registro retrospectivo (2026-10-26): estas alternativas se documentan después de la decisión, a partir del contexto y las consecuencias de este ADR, para cumplir la recomendación 5.8.1 de ISO/IEC/IEEE 42010:2011. No cambian la decisión.

- **Arquitectura centralizada en la nube** (cada interacción del estudiante resuelta por un LLM remoto): descartada por la dependencia continua de internet y por latencias de 8–12 s por consulta (Contexto, puntos 1 y 2).
- **Todo en el dispositivo** (generar los caminos completos en el móvil): descartada porque los modelos necesarios para sintetizar un plan curricular no caben en el hardware objetivo (Contexto, último párrafo).

## Evolución
* **2026-10-13:** la ejecución de modelos y procesos se organiza en la jerarquía **Edge → Back → Nube** ([ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md)): el *Back* es el backend propio del sistema (accesible por internet) entre el móvil y los proveedores comerciales; no se asume una red local en la institución. Los dos niveles lógicos de este ADR (Cloud y Mobile Edge) se mantienen.
* El material generado pasa por revisión humana obligatoria antes de distribuirse ([ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md)).


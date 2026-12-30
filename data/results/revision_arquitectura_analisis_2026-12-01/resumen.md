# Revisión externa de la arquitectura: resumen descriptivo

Generado por `scripts/architecture_review_responses.py analizar` desde `respuestas.csv` (*n* = 2). Autoevaluación leída del *commit* `e9ca607`. Descriptivo, sin coeficientes de acuerdo (protocolo §2). La agrupación de riesgos y la respuesta del equipo (§6.1, puntos 2 a 4) no son parte de este archivo.

## Perfil

| Código | Rol actual | Años de experiencia en diseño o arquitectura de software | ¿Ha usado ISO/IEC/IEEE 42010 o un marco parecido? | ¿En el diseño o la arquitectura de cuáles de estos ha trabajado? (Seleccione todas las que apliquen) | ¿Participó antes en esta arquitectura o en su documentación? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| EA1 | Desarrollador | Menos de 3 | He leído sobre él | Aplicaciones móviles;Sistemas offline-first o con sincronización;Integración de modelos de lenguaje (LLM) | No |
| EA2 | Desarrollador junior | Menos de 3 | He leído sobre él | Integración de modelos de lenguaje (LLM) | No |

## Parte 1: escenarios

| Escenario | EA1 | EA2 |
| :--- | :--- | :--- |
| ES-1 | Sí · Ninguno · confianza media | Sí · Menor · confianza alta |
| ES-2 | Sí · Mayor · confianza media | Sí · Menor · confianza alta |
| ES-3 | En parte · Mayor · confianza media | Sí · Menor · confianza alta |
| ES-4 | En parte · Mayor · confianza media | Sí · Menor · confianza alta |

«No puedo determinarlo» (cuenta como problema de la DA, §6.1): ninguno.

### ES-1. Varios días sin conexión y sincronización interrumpida

- **EA1:** App móvil Android, base de datos SQLite, y el Sync Engine. El escenario está cubierto por decisiones y mecanismos arquitectónicos concretos, no solamente por una declaración general de funcionamiento offline.
- **EA2:** La aplicación móvil, el almacenamiento local SQLite, el motor de adaptación y el mecanismo de sincronización definido en el ADR-002 permiten trabajar sin conexión y recuperar la sincronización cuando vuelve internet. La arquitectura responde adecuadamente al RNF-06. Sin embargo, sería conveniente aclarar cómo se evita la duplicación de registros ante interrupciones repetidas de la sincronización, para garantizar el cumplimiento del RNF-08.

### ES-2. Teléfono de gama baja

- **EA1:** App Android, el HardwareProfiler, el DegradationArbiter y el módulo llama.cpp. Si el dispositivo no cumple los umbrales de RAM disponible (1.5 GB), se desactiva el modelo local y se utiliza la plantilla estática. La garantía de que la aplicación no se cierre necesita validación adicional.
- **EA2:** El perfilador de hardware (ADR-003), el controlador de degradación y la estrategia de plantilla inmediata (ADR-017) permiten ofrecer retroalimentación sin depender del modelo local. La arquitectura responde adecuadamente a los RNF-01 y RNF-07. Sin embargo, sería conveniente aclarar cómo se protege la aplicación ante una disminución repentina de la memoria disponible durante la ejecución del modelo, para reforzar el cumplimiento del RNF-03.

### ES-3. Cambio de proveedor del modelo en la nube

- **EA1:** Servicio de Generación Curricular, el contrato TextGenerationClient, ModelCatalog y los adaptadores de proveedor. La separación permite sustituir el proveedor sin modificar el motor de adaptación. Sin embargo, no se garantiza que un nuevo proveedor conserve la calidad pedagógica ni que sus precios mantengan el costo por camino sostenible.
- **EA2:** El Servicio de Generación Curricular, el catálogo de modelos y los adaptadores de proveedores (ADR-010), junto con el registro de prompts (ADR-012), permiten cambiar de proveedor sin modificar el motor de adaptación, respondiendo adecuadamente al RNF-13. Aunque el ADR-016 contempla la comparación de costos, sería conveniente definir un costo máximo aceptable por camino para asegurar su sostenibilidad ante futuros aumentos de precios (RNF-05).

### ES-4. Contenido generado inválido o desalineado

- **EA1:** Servicio de Generación Curricular, el SyntacticValidator y el bucle de regeneración. No se detectan necesariamente errores conceptuales en respuestas estructuralmente válidas. Persiste el riesgo de que un docente apruebe contenido incorrecto.
- **EA2:** El servicio de generación y validación (ADR-004) contempla un máximo de tres reintentos y el anclaje curricular (RNF-11 y RNF-12). Posteriormente, la revisión obligatoria del docente (ADR-006) permite detectar errores conceptuales y registrar las decisiones (RNF-15). También se contempla la protección del material propio del docente. Sin embargo, sería conveniente aclarar cómo se conserva dicho material cuando una regeneración completa modifica la estructura del camino.

## Parte 2: lista ISO 42010

Requisitos que coinciden con la autoevaluación en todos los evaluadores: 25; en algunos: 1; en ninguno: 2 (de 28).

| Requisito | Autoevaluación | EA1 | EA2 |
| :--- | :---: | :---: | :---: |
| 5.2-a | C | C | C |
| 5.2-b | C | C | C |
| 5.3-a | C | C | C |
| 5.3-b | C | C | C |
| 5.3-c | C | C | C |
| 5.3-d | C | C | C |
| 5.3-e | C | C | C |
| 5.4-a | C | C | C |
| 5.4-b | C | C | C |
| 5.4-c | C | C | C |
| 5.5-a | C | C | C |
| 5.5-b | CP | **C** | **C** |
| 5.5-c | C | C | C |
| 5.6-a | C | C | C |
| 5.6-b | C | C | C |
| 5.6-c | CP | **C** | **C** |
| 5.7.1 | C | C | C |
| 5.7.2-a | C | **CP** | C |
| 5.7.2-b | C | C | C |
| 5.7.3-a | C | C | C |
| 5.7.3-b | C | C | C |
| 5.8.1-a | C | C | C |
| 5.8.1-b | C | C | C |
| 7-a | C | C | C |
| 7-b | C | C | C |
| 7-c | C | C | C |
| 7-d | C | C | C |
| 7-e | C | C | C |

En negrita, el estado que no coincide con la autoevaluación.

### Evidencia citada

- **EA1**, Para cada requisito que calificó CP o NC: su ID y qué falta: 5.7.2-a: Las correspondencias aparecen en la RTM y las matrices de cobertura, pero no todas tienen un identificador individual explícito que permita referenciarlas y auditarlas independientemente.
- **EA1**, Elija tres requisitos que calificó C y diga dónde está la evidencia: La DA identifica el sistema, su versión 2.1, fecha, estado, autores y norma aplicada.<br><br>Identifica dos evaluaciones concretas y remite a sus resultados en el repositorio del proyecto.<br><br>Identifica cinco interesados y 19 preocupaciones, con sus asociaciones.<br><br>Considera expresamente las clases de interesados y preocupaciones exigidas por la norma, incluso cuando algunas no aplican o no se identifican individualmente.
- **EA2**, Para cada requisito que calificó CP o NC: su ID y qué falta: Ninguno
- **EA2**, Elija tres requisitos que calificó C y diga dónde está la evidencia: 5.2-a: Identificación de la DA, sección 1 — Identificación.<br>5.5-a: Identificación de la DA, sección 5 — Vistas.<br>5.7.1: Identificación de la DA, sección 6 — Inconsistencias conocidas.

## Parte 3: preguntas abiertas

- **EA1**, ¿Cuáles son, en su opinión, los tres riesgos principales de esta arquitectura?: 1. Errores conceptuales en contenido generado por IA.<br>2. Fallos de memoria y degradación en dispositivos de gama baja.<br>3. Dependencia económica y operativa de proveedores externos.
- **EA1**, ¿Qué compromisos ve entre preocupaciones que compiten, y le parecen bien resueltos?: 1. Disponibilidad offline frente a la retroalimentación.<br>2. Privacidad frente a seguimiento del aprendizaje.
- **EA1**, Tiempo total aproximado que dedicó a la revisión (minutos): 40
- **EA1**, Otros comentarios (opcional): —
- **EA2**, ¿Cuáles son, en su opinión, los tres riesgos principales de esta arquitectura?: 1. Posibles inconsistencias o duplicación de registros ante interrupciones repetidas de la sincronización (RNF-08).<br>2. Posibles fallos del modelo local ante cambios repentinos en la memoria disponible del dispositivo (RNF-03).<br>3. Dependencia de los precios de los proveedores de IA, que podría afectar la sostenibilidad económica de la generación de caminos (RNF-05).
- **EA2**, ¿Qué compromisos ve entre preocupaciones que compiten, y le parecen bien resueltos?: Rendimiento frente a personalización: el uso de plantillas aprobadas cuando el modelo local no está disponible permite mantener una respuesta rápida, aunque con menor personalización.<br>Calidad frente a automatización: la revisión obligatoria del docente aumenta el tiempo de publicación, pero reduce el riesgo de entregar contenido incorrecto al estudiante.
- **EA2**, Tiempo total aproximado que dedicó a la revisión (minutos): 60
- **EA2**, Otros comentarios (opcional): —

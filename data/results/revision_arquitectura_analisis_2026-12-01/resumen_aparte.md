# Revisión externa de la arquitectura: resumen descriptivo

Generado por `scripts/architecture_review_responses.py analizar` desde `aparte.csv` (*n* = 1). Autoevaluación leída del *commit* `e9ca607`. Descriptivo, sin coeficientes de acuerdo (protocolo §2). La agrupación de riesgos y la respuesta del equipo (§6.1, puntos 2 a 4) no son parte de este archivo.

## Perfil

| Código | Rol actual | Años de experiencia en diseño o arquitectura de software | ¿Ha usado ISO/IEC/IEEE 42010 o un marco parecido? | ¿En el diseño o la arquitectura de cuáles de estos ha trabajado? (Seleccione todas las que apliquen) | ¿Participó antes en esta arquitectura o en su documentación? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| AP1 | Ingeniero en IA | 6 a 10 | No | Sistemas offline-first o con sincronización;Integración de modelos de lenguaje (LLM) | Sí, participé en su diseño |

## Parte 1: escenarios

| Escenario | AP1 |
| :--- | :--- |
| ES-1 | En parte · Bloqueante · confianza alta |
| ES-2 | Sí · Mayor · confianza alta |
| ES-3 | En parte · Mayor · confianza alta |
| ES-4 | Sí · Menor · confianza alta |

«No puedo determinarlo» (cuenta como problema de la DA, §6.1): ninguno.

### ES-1. Varios días sin conexión y sincronización interrumpida

- **AP1:** Cliente móvil (EDGE), SQLite, sync_outbox, Sync Engine, POST /api/v1/sync/upstream, API Gateway, base de datos en la nube. <br>El prototipo Android no implementa sync_outbox ni sincronización upstream, y el servicio FastAPI confirma los UUID sin persistirlos. El riesgo principal es la pérdida del progreso académico durante la sincronización real.

### ES-2. Teléfono de gama baja

- **AP1:** Cliente móvil (EDGE), HardwareProfiler, DegradationArbiter, plantilla estática validada, reformulación opcional mediante LlamaCppAdapter. El riesgo principal es el cierre inesperado de la aplicación bajo presión crítica de memoria.

### ES-3. Cambio de proveedor del modelo en la nube

- **AP1:** Portal Web Docente, Servicio de Generación Curricular, ModelCatalog, build_text_client(), TextGenerationClient, adaptador del proveedor.La arquitectura permite sustituir al proveedor sin modificar el motor de adaptación, respaldándose en los mecanismos de evaluación de los ADR-012 y ADR-016. Sin embargo, no garantiza costos sostenibles ni una calidad pedagógica equivalente, y no se encontró una política de sustitución automática ante incrementos de precios. El riesgo principal es el aumento del costo por camino generado.

### ES-4. Contenido generado inválido o desalineado

- **AP1:** Portal Web Docente, Servicio de Generación Curricular, RAG curricular, materialización por nodo, SyntacticValidator, ReviewService, aprobación docente, publicación del bundle. La arquitectura contempla reintentos limitados y validación sintáctica, anclaje curricular mediante RAG, aprobación docente obligatoria con historial de decisiones y preservación del material identificado como TEACHER_MANUAL durante la regeneración. El riesgo principal es que un error conceptual pase inadvertido durante la revisión docente.

## Parte 2: lista ISO 42010

Requisitos que coinciden con la autoevaluación en todos los evaluadores: 28; en algunos: 0; en ninguno: 0 (de 28).

| Requisito | Autoevaluación | AP1 |
| :--- | :---: | :---: |
| 5.2-a | C | C |
| 5.2-b | C | C |
| 5.3-a | C | C |
| 5.3-b | C | C |
| 5.3-c | C | C |
| 5.3-d | C | C |
| 5.3-e | C | C |
| 5.4-a | C | C |
| 5.4-b | C | C |
| 5.4-c | C | C |
| 5.5-a | C | C |
| 5.5-b | CP | CP |
| 5.5-c | C | C |
| 5.6-a | C | C |
| 5.6-b | C | C |
| 5.6-c | CP | CP |
| 5.7.1 | C | C |
| 5.7.2-a | C | C |
| 5.7.2-b | C | C |
| 5.7.3-a | C | C |
| 5.7.3-b | C | C |
| 5.8.1-a | C | C |
| 5.8.1-b | C | C |
| 7-a | C | C |
| 7-b | C | C |
| 7-c | C | C |
| 7-d | C | C |
| 7-e | C | C |

En negrita, el estado que no coincide con la autoevaluación.

### Evidencia citada

- **AP1**, Para cada requisito que calificó CP o NC: su ID y qué falta: 5.5-b: Las convenciones están definidas, pero no se pudo verificar su cumplimiento integral en todos los modelos de cada vista. Se revisaron la definición de puntos de vista (seccion 3) y las vistas arquitectónicas VP-01 a VP-06.<br><br>5.6-c: La identificación del tipo de modelo depende principalmente de la notación utilizada y no siempre de una identificación explícita e individual. Se revisaron la política de identificación de la DA (seccion 3) y el catálogo de tipos de modelo (seccion 3 de Puntos de vista).
- **AP1**, Elija tres requisitos que calificó C y diga dónde está la evidencia: 5.3-e: Documento Interesados y preocupaciones, apartado 3, "Matriz de Correspondencia Stakeholders vs. Concerns vs. Requisitos".<br><br>5.4-c: Documento Puntos de vista,  "Cobertura de Preocupaciones por Punto de Vista".<br><br>5.7.3-b: Documento Matriz de trazabilidad (RTM), apartado 5, tabla de reglas de correspondencia CR-01 a CR-09 y su estado de cumplimiento.

## Parte 3: preguntas abiertas

- **AP1**, ¿Cuáles son, en su opinión, los tres riesgos principales de esta arquitectura?: Pérdida del progreso académico: aunque el diseño contempla persistencia transaccional y sincronización idempotente, el prototipo Android todavía no implementa completamente la sincronización upstream y el backend no persiste los eventos recibidos.<br><br>Limitaciones de hardware: no se garantiza completamente la continuidad de la aplicación ante un agotamiento crítico de memoria durante la inferencia local.<br><br>Sostenibilidad económica: la dependencia de proveedores externos y la ausencia de un costo máximo aceptable por camino dificultan garantizar la viabilidad económica ante cambios de precios o modelos.
- **AP1**, ¿Qué compromisos ve entre preocupaciones que compiten, y le parecen bien resueltos?: Calidad vs. rendimiento: se prioriza la retroalimentación inmediata mediante plantillas, dejando la IA como mejora opcional.
- **AP1**, Tiempo total aproximado que dedicó a la revisión (minutos): 91
- **AP1**, Otros comentarios (opcional): —

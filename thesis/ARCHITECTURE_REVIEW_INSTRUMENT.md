# Instrumento de Revisión Externa de la Arquitectura

- **Versión:** 0.8, para el [protocolo](ARCHITECTURE_REVIEW_PROTOCOL.md) v0.8. Su estado (borrador o congelado) y el *commit* del paquete son los del protocolo.
- **Formato:** un formulario de Google. Este archivo es su versión legible y **no se edita a mano**: se genera desde [`ARCHITECTURE_REVIEW_FORM.json`](ARCHITECTURE_REVIEW_FORM.json) con `prototypes/reference_implementation/scripts/architecture_review_form.py instrument`. El mismo script genera el Apps Script del formulario (`generate`), con los enlaces en el *commit* congelado.
- **Tipos de pregunta:** *opción* (una respuesta), *casillas* (varias), *párrafo* y *corto* (texto), *cuadrícula* (una opción por fila). Todas son obligatorias salvo las marcadas como opcionales.
- **Correo:** lo recoge Google con la opción «Recopilar direcciones de correo electrónico» del formulario (el evaluador lo escribe; no necesita iniciar sesión). No es una pregunta del instrumento.

---

## Presentación

Gracias por revisar nuestra arquitectura. Es parte del trabajo de titulación de Sebastián Cáez y Kevin Orellana, dirigido por Ana Gabriela Núñez, Universidad de Cuenca: un sistema de dos niveles en el que el docente genera caminos de aprendizaje STEM con un modelo de lenguaje en la nube, los revisa y los aprueba, y el estudiante los recorre sin conexión en un teléfono Android con retroalimentación local.

• Qué evaluar: la arquitectura tal como está descrita en los documentos, no el código. Los enlaces del formulario llevan a un sitio con la documentación arquitectónica en la versión `________`. No incluye el código, los datos ni los informes de evaluación de la DA; esos informes se los enviaremos después de que envíe el formulario.
• Tiempo: entre 60 y 80 minutos. Si sale sin enviar, Google guarda su avance solo si inició sesión con una cuenta de Google.
• Trabaje solo y no comente la revisión con otros evaluadores hasta la fecha límite.
• Preguntas: solo sobre hechos («¿dónde está X?»), por escrito, por correo a sebastian.caezs@ucuenca.edu.ec o por WhatsApp. Responderemos sin opinar sobre el diseño, y cada pregunta quedará registrada como señal de que la documentación no bastó.
• No hay respuestas correctas. Nos sirve más un riesgo bien explicado que una aprobación.
• Fecha límite: `________`.

**¿Acepta participar?** (*opción*: Sí, acepto / No acepto; «No acepto» envía el formulario sin más preguntas)

Participo de forma voluntaria. Mis respuestas se usarán en el trabajo de titulación; el formulario pide mi correo, que el equipo guarda fuera del trabajo; en el trabajo y en los datos publicados me identificarán con un código (EA1, EA2…), sin mi nombre ni mi correo. Puedo retirarme antes de la fecha límite sin dar motivo.

## Su perfil

Estas preguntas ayudan a interpretar los resultados.

1. **Rol actual** (*corto*). Por ejemplo: arquitecto/a de software, desarrollador/a sénior, docente universitario/a.
2. **Años de experiencia en diseño o arquitectura de software** (*opción: Menos de 3 / 3 a 5 / 6 a 10 / Más de 10*).
3. **¿Ha usado ISO/IEC/IEEE 42010 o un marco parecido?** (*opción: No / He leído sobre él / Lo he aplicado*).
4. **¿En el diseño o la arquitectura de cuáles de estos ha trabajado? (Seleccione todas las que apliquen)** (*casillas: Aplicaciones móviles / Sistemas offline-first o con sincronización / Integración de modelos de lenguaje (LLM) / Ninguno de los anteriores*).
5. **¿Participó antes en esta arquitectura o en su documentación?** (*opción: No / Sí, la revisé o comenté (por ejemplo, en una asesoría) / Sí, participé en su diseño*).

## La arquitectura en una página

El sistema tiene dos niveles.

Nube. El docente usa un portal web para pedir un camino de aprendizaje: indica la destreza del currículo, el objetivo y el nivel de Bloom. El servicio de generación curricular busca la destreza en el currículo, pide al modelo de lenguaje primero un esqueleto revisable del camino y después cada nodo, y valida cada respuesta contra un esquema. El servicio de revisión guarda el borrador: el docente lo edita, sube material propio y lo aprueba, pide cambios o lo rechaza. Solo un borrador aprobado se empaqueta en un bundle con sumas SHA-256.

Móvil. La app Android (Kotlin, Android 10+) descarga e instala los bundles aprobados y funciona sin conexión: un motor de adaptación determinista decide el avance, la remediación o el salto en el grafo, y la retroalimentación sale de plantillas aprobadas o, si el teléfono califica, de un modelo pequeño local (llama.cpp). Un árbitro de degradación decide qué nivel responde. Al volver la conexión, un agente de sincronización sube los registros de aprendizaje y baja los bundles nuevos.

Los documentos de abajo son el punto de partida; cada escenario indica además los suyos. Lea primero la identificación de la DA y las vistas que necesite.

- [Identificación de la descripción arquitectónica (DA), con los problemas conocidos de cada vista](../docs/00_architecture_description.md)
- [Vista de contexto](../docs/06_views/01_context_view.md)
- [Vista de contenedores](../docs/06_views/02_container_view.md)
- [Vista de componentes](../docs/06_views/03_component_view.md)
- [Vista de despliegue](../docs/06_views/04_deployment_view.md)
- [Requisitos no funcionales (RNF-01 a RNF-17)](../docs/01_requirements/02_non_functional_requirements.md)
- [Interesados y preocupaciones](../docs/02_iso42010_framework/01_stakeholders_and_concerns.md)
- [Puntos de vista](../docs/02_iso42010_framework/02_viewpoints_definition.md)
- [Decisiones arquitectónicas (ADR)](../docs/08_adrs)

## Parte 1. Cuatro escenarios

Cada escenario describe una situación y la respuesta que los requisitos esperan. Use la documentación para contestar: los documentos sugeridos son un punto de partida, y puede usar cualquier otro.

Si nota una brecha entre lo descrito y lo implementado, anótela en los comentarios del final; aquí juzgue la arquitectura descrita.

Para cada escenario:

1. **¿La arquitectura descrita responde a este escenario?** (*opción*: Sí / En parte / No / No puedo determinarlo con la documentación)
2. **¿Qué elementos de la arquitectura responden, y qué parte de la respuesta esperada no queda asegurada?** (*párrafo*). Nombre en orden los contenedores, componentes, contratos o decisiones (ADR) que intervienen. Luego diga qué no garantiza la arquitectura descrita y cuál es el riesgo principal, con el RNF o ADR afectado. Si buscó algo y no lo encontró, dígalo. Bastan de 3 a 6 líneas.
3. **Severidad del riesgo principal** (*opción*: Ninguno / Menor: conviene corregirlo / Mayor: hay que corregirlo en una versión futura / Bloqueante: hay que resolverlo antes de usar el sistema)
4. **¿Qué tan seguro/a está de su juicio?** (*opción*: Alta / Media / Baja)

### ES-1. Varios días sin conexión y sincronización interrumpida

- Situación: Un estudiante descarga un camino y lo trabaja diez días sin internet, en varias sesiones; el teléfono se reinicia en medio. Al volver la conexión, la red se corta a mitad de la sincronización.
- Respuesta esperada: El camino funciona por completo sin conexión, sin llamar al servidor (RNF-06); no se pierde ningún registro de aprendizaje y la sincronización resuelve los cambios de forma determinista (RNF-08).
- Documentos sugeridos: [ADR-002](../docs/08_adrs/ADR-002-offline-first-sync.md), [Modelo de sincronización](../docs/03_data_model/03_offline_sync_model.md), [Vista de despliegue](../docs/06_views/04_deployment_view.md)

### ES-2. Teléfono de gama baja

- Situación: Un estudiante usa un teléfono de 3 GB de RAM en el que el modelo de lenguaje local no puede cargarse o se queda sin memoria al responder.
- Respuesta esperada: La app no se cierra; la retroalimentación pasa a plantillas aprobadas en 200 ms o menos (RNF-03, RNF-07), y el estudiante no espera al modelo local para recibir retroalimentación (RNF-01).
- Documentos sugeridos: [ADR-003](../docs/08_adrs/ADR-003-ondevice-inference-runtime.md), [ADR-005](../docs/08_adrs/ADR-005-edge-back-cloud-execution-hierarchy.md), [ADR-017](../docs/08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md), [Especificación de degradación](../docs/04_llm_contracts/03_graceful_degradation_spec.md)

### ES-3. Cambio de proveedor del modelo en la nube

- Situación: El proveedor del modelo que genera los caminos lo retira o triplica su precio, y hay que pasar a otro proveedor.
- Respuesta esperada: El cambio queda limitado a la capa de adaptadores y al catálogo de modelos, sin tocar el motor de adaptación (RNF-13), y el costo por camino sigue siendo sostenible (RNF-05).
- Documentos sugeridos: [ADR-010](../docs/08_adrs/ADR-010-model-catalog-and-provider-adapters.md), [ADR-012](../docs/08_adrs/ADR-012-prompt-registry-and-effective-parameters.md), [ADR-016](../docs/08_adrs/ADR-016-cloud-text-model-selection.md), [Contratos de generación](../docs/04_llm_contracts/01_cloud_generation_contracts.md), [Vista de contenedores](../docs/06_views/02_container_view.md)

### ES-4. Contenido generado inválido o desalineado

- Situación: Un docente genera un camino de aprendizaje.
  1. En un nodo, el modelo devuelve dos veces un resultado que no cumple el esquema.
  2. El tercer intento sí cumple el esquema, pero contiene un error conceptual.
  3. En otro nodo del mismo camino, el docente ya había subido material propio, y ahora pide regenerar el camino.
- Respuesta esperada: Para cada suceso:
  1. Se reintenta como máximo tres veces y solo se integran artefactos que cumplen el esquema (RNF-11).
  2. El contenido se genera anclado al currículo (RNF-12). Aun así, nada llega al estudiante sin la aprobación explícita del docente, que puede rechazarlo o pedir cambios, y esa decisión queda registrada (RNF-15).
  3. La regeneración no sobrescribe ni borra el material propio del docente.
- Documentos sugeridos: [ADR-004](../docs/08_adrs/ADR-004-structured-llm-contracts-and-rag.md), [ADR-006](../docs/08_adrs/ADR-006-human-in-the-loop-review-and-manual-material.md), [ADR-009](../docs/08_adrs/ADR-009-skeleton-first-generation.md), [Modelo de revisión y materiales](../docs/03_data_model/04_review_and_material_model.md)

## Parte 2. Lista de verificación ISO/IEC/IEEE 42010:2011

Las tablas listan, parafraseados, los 28 requisitos obligatorios («shall») de la cláusula 5 de la norma, que se aplican a toda la DA, y de la cláusula 7, que se aplican a cada punto de vista (VP-01 a VP-06).

Califique cada uno: C (cumple), CP (cumple en parte o solo de forma implícita) o NC (no cumple). Si no encuentra evidencia, califique NC.

El punto de entrada es la tabla «Contenido de la DA» (§4) de la identificación de la DA: ../docs/00_architecture_description.md

Los informes de evaluación que cita la DA no están en el sitio: se los enviaremos después de que envíe el formulario. Para 5.2-b, juzgue si la DA identifica esas evaluaciones y remite a sus resultados.

### Identificación, interesados y preocupaciones (5.2 y 5.3)

*Cuadrícula*, columnas C / CP / NC.

| ID | Requisito (paráfrasis) |
| :--- | :--- |
| **5.2-a** | Identificar el sistema de interés e incluir la información de identificación y complementaria que fije el proyecto. |
| **5.2-b** | Incluir los resultados de las evaluaciones de la arquitectura o de la DA. |
| **5.3-a** | Identificar a los interesados con preocupaciones fundamentales para la arquitectura. |
| **5.3-b** | Considerar usuarios, operadores, adquirentes, propietarios, proveedores, desarrolladores, constructores y mantenedores, e identificarlos cuando apliquen. |
| **5.3-c** | Identificar las preocupaciones fundamentales para la arquitectura. |
| **5.3-d** | Considerar propósitos, idoneidad, factibilidad, riesgos e impactos, y mantenibilidad y evolucionabilidad, e identificarlos cuando apliquen. |
| **5.3-e** | Asociar cada preocupación con los interesados que la tienen. |

### Puntos de vista, vistas y modelos (5.4 a 5.6)

*Cuadrícula*, columnas C / CP / NC.

| ID | Requisito (paráfrasis) |
| :--- | :--- |
| **5.4-a** | Incluir cada punto de vista usado. |
| **5.4-b** | Especificar cada punto de vista según la cláusula 7. |
| **5.4-c** | Encuadrar cada preocupación en al menos un punto de vista. |
| **5.5-a** | Incluir exactamente una vista por punto de vista. |
| **5.5-b** | Cada vista sigue las convenciones de su punto de vista. |
| **5.5-c** | Cada vista incluye su identificación, su punto de vista rector, modelos que cubren todas sus preocupaciones y el registro de sus problemas conocidos. |
| **5.6-a** | Cada vista se compone de uno o más modelos. |
| **5.6-b** | Cada modelo incluye identificación de versión según fije el proyecto. |
| **5.6-c** | Cada modelo identifica su tipo de modelo y sigue sus convenciones. |

### Correspondencias y justificación (5.7 y 5.8)

*Cuadrícula*, columnas C / CP / NC.

| ID | Requisito (paráfrasis) |
| :--- | :--- |
| **5.7.1** | Registrar las inconsistencias conocidas entre modelos y vistas. |
| **5.7.2-a** | Identificar cada correspondencia y sus elementos participantes. |
| **5.7.2-b** | Cada correspondencia identifica las reglas que la rigen. |
| **5.7.3-a** | Incluir cada regla de correspondencia aplicable. |
| **5.7.3-b** | Registrar si cada regla se cumple o sus violaciones. |
| **5.8.1-a** | Incluir la justificación de cada punto de vista en términos de interesados, preocupaciones, tipos de modelo, notaciones y métodos. |
| **5.8.1-b** | Incluir la justificación de cada decisión arquitectónica clave. |

### Cada punto de vista (VP-01 a VP-06) especifica… (cláusula 7)

*Cuadrícula*, columnas C / CP / NC.

| ID | Requisito (paráfrasis) |
| :--- | :--- |
| **7-a** | las preocupaciones que encuadra |
| **7-b** | los interesados típicos de esas preocupaciones |
| **7-c** | uno o más tipos de modelo |
| **7-d** | para cada tipo de modelo, lenguajes, notaciones, convenciones, técnicas y métodos de análisis |
| **7-e** | referencias a sus fuentes |

### Evidencia

1. **Para cada requisito que calificó CP o NC: su ID y qué falta** (*párrafo*). Una línea por requisito, con la forma «ID: qué falta y dónde lo buscó». Si no calificó ninguno CP o NC, escriba «Ninguno».
2. **Elija tres requisitos que calificó C y diga dónde está la evidencia** (*párrafo*). Una línea por requisito, con la forma «ID: documento y sección».

## Parte 3. Para terminar

1. **¿Cuáles son, en su opinión, los tres riesgos principales de esta arquitectura?** (*párrafo*). Pueden repetir los de los escenarios.
2. **¿Qué compromisos ve entre preocupaciones que compiten, y le parecen bien resueltos?** (*párrafo*). Por ejemplo, entre costo y calidad, o entre privacidad y seguimiento del aprendizaje. Uno o dos bastan.
3. **Tiempo total aproximado que dedicó a la revisión (minutos)** (*corto, un número*).
4. **Otros comentarios (opcional)** (*párrafo; opcional*). Por ejemplo, brechas entre lo descrito y lo implementado, contradicciones entre documentos o vistas que faltan.

Mensaje al enviar: «Gracias por su revisión. Sus respuestas quedaron registradas.»

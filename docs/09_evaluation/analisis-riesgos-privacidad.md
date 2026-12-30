# Privacidad del estudiante en un teléfono de uso escolar

28 de diciembre de 2026 · R5 · RNF-14 · CRN-18 · [ADR-022](../08_adrs/ADR-022-proteccion-de-datos-del-menor.md) · Plan de revisión

Un estudiante puede dejar el teléfono a un compañero después de resolver un ejercicio. La aplicación elimina el apodo al cerrar la sesión, pero conserva el identificador de la instalación. Si los intentos se asociaran solo a ese identificador, un error del primer estudiante podría cambiar el recorrido del segundo. Hoy el prototipo Android todavía no sincroniza ese historial. Esta distinción entre lo observable y lo previsto guía los ocho escenarios.

## Método y límites

Se revisaron el [perfil previsto](../03_data_model/02_student_profile_spec.md), el [modelo de sincronización](../03_data_model/03_offline_sync_model.md), los flujos del código en `e11476c` y las fuentes oficiales recogidas en los hallazgos, §8. Se consideraron la finalidad y la conservación de los datos, los actores que intervienen y las consecuencias para el menor según la [ley ecuatoriana, arts. 10, 25, 37 y 40](https://www.spdp.gob.ec/docs/normativa/lopdp/lopdp/).

El análisis es descriptivo. Se reservan para una evaluación posterior la probabilidad, el impacto, la priorización y el riesgo residual. Faltan las condiciones de un centro concreto, sus prácticas de custodia, el volumen y plazo reales del tratamiento y valoraciones especializadas. La [guía de la SPDP](https://spdp.gob.ec/wp-content/uploads/2025/05/Guia-de-gestion-de-riesgos.pdf) orienta el análisis. Este documento no constituye una evaluación formal de impacto ni acredita cumplimiento legal.

## Datos y destinos

Las filas indican quién recibe o procesa los datos en el flujo revisado. La presencia de un campo en un contrato no prueba que Android lo transmita. Se desconoce la política de conservación de un eventual proveedor.

| Dato y finalidad | Teléfono | Servidor y acceso | Proveedor de modelo | Conservación y eliminación |
|---|---|---|---|---|
| Apodo para la interfaz | Preferencias de la aplicación | Sin campo en las solicitudes examinadas | Sin campo propio | Se elimina al cerrar la sesión. No se verificó el borrado en copias. |
| Seudónimo para sincronizar | UUID en preferencias | Consulta de caminos y mensajes del registrador. También previsto en la subida. | Sin campo propio en las dos rutas de ayuda | Se reutiliza tras cerrar la sesión. Retención y lectores de los registros sin verificar. |
| Clase y curso para ofrecer caminos | Código y nombre en preferencias | El código identifica el curso. El servicio devuelve el nombre y filtra paquetes cuando recibe el código. | El código no forma parte de los mensajes inspeccionados. | El cierre conserva el vínculo. Cambiar el código quita el nombre previo. No consta un plazo escolar. |
| Mensaje docente, tono y número de intento para reformular | La app prepara la solicitud con el código de clase | Se valida el curso y se construye el mensaje | Puede recibir el mensaje, el tono y el número de intento | Sin verificación de retención remota. |
| Respuesta, resolución escrita y error probable para pedir ayuda | Entrada voluntaria en la extensión experimental | La ruta de corrección valida el curso y procesa el contenido | El mensaje puede incluir los tres datos y el ejercicio | La prueba solo inspeccionó el mensaje saliente. Falta acordar tratamiento y borrado antes del uso escolar. |
| Intentos, opción y aciertos para el progreso | En Android hay CSV de diagnóstico condicionados a depuración. La persistencia del historial está prevista. | La ruta de telemetría acepta intentos y confirma sus identificadores sin guardarlos en un historial. | La ruta de sincronización no llama al modelo. | Pendientes los plazos y la eliminación de intentos en la futura bandeja. |
| Dominio por concepto y errores para adaptar el recorrido | El diseño contempla el perfil local y la bitácora de errores | El contrato admite dominio y errores en intentos. La ruta actual no construye un perfil remoto. | No se identificó envío del historial completo. El error puntual de corrección sigue la ruta anterior. | No se verificó un ciclo de vida del perfil en Android. |

## Ocho escenarios y acciones propuestas

Las responsabilidades son propuestas técnicas para una futura implantación. No designan responsables jurídicos del tratamiento. Los números remiten al orden de la tabla del anexo de arquitectura.

| Situación y consecuencia posible | Control y evidencia disponible | Comprobación o decisión pendiente | Equipo propuesto |
|---|---|---|---|
| 1. Al compartir o perder el teléfono, otra persona ve a qué curso pertenece el estudiante. | Preferencias privadas y cierre que borra el apodo. El código y el nombre del curso permanecen. El cifrado depende del equipo [R11]. | Comprobar pantallas tras cierre y reinicio y protección con el teléfono bloqueado. Verificar versión de lanzamiento y cifrado de cada equipo. | Android y centro educativo |
| 2. Una copia o un registro permite reconstruir actividad. | El manifiesto desactiva el respaldo, con límites según el dispositivo [R12]. La escritura de CSV interactivos depende del modo de depuración. El servidor incluye el seudónimo al registrar la sincronización. | Revisar transferencias entre equipos, almacenamiento de los mensajes, lectores y borrado. Evitar distribuir compilaciones de depuración. | Android y operaciones |
| 3. Se expone información durante la sincronización. | El XML principal prohíbe el tráfico en claro. Depuración lo permite de forma general [R10]. | Probar el rechazo de HTTP en la aplicación de entrega y registrar la versión TLS negociada con el servidor desplegado. | Android y operaciones |
| 4. Una persona consulta o altera el historial ajeno. | El código filtra el catálogo publicado cuando se aporta. El seudónimo identifica al cliente. Ninguno acredita por sí mismo permiso individual sobre un historial. | Al implementar la persistencia, autenticar al usuario y comprobar permisos de lectura y escritura con dos perfiles, incluso si comparten curso. | Servicio y centro educativo |
| 5. Al cruzar el horario con registros, alguien reconoce al estudiante. | El apodo no es un campo de sincronización. El seudónimo se reutiliza. No se intentó identificar a nadie. | Justificar si hace falta registrar el identificador, limitar acceso y revisar si se puede omitir o sustituir por un valor de operación. | Operaciones y centro educativo |
| 6. El texto libre de una resolución revela un nombre al proveedor. | Las dos rutas rechazan campos adicionales. Una marca sintética en un campo permitido llegó al doble del proveedor. | Reducir el contenido necesario, comprobar qué se comunica al estudiante y revisar destinatarios, uso y plazos del proveedor antes de habilitar la extensión en aula. | Servicio y equipo pedagógico |
| 7. Al finalizar el curso quedan datos disponibles. | El cierre elimina el apodo. No se encontró en los flujos revisados una política completa de caducidad. | Acordar plazos por finalidad, probar desvinculación y eliminación en dispositivos, registros y copias, y documentar las excepciones. | Centro educativo y operaciones |
| 8. Un intento pendiente queda a nombre de otro estudiante y altera sus refuerzos. | El diseño contempla un UUID por intento para evitar duplicados. La titularidad es otra comprobación. Falta la bandeja en Android. | Fijar el perfil al registrar el intento, verificar la relación entre perfil y terminal y probar cambio de usuario sin red y reconexión. | Android y servicio |

## Qué se comprobó

Las [cinco comprobaciones reproducibles](../../data/results/privacidad_2026-12-28_221129/README.md) usaron datos inventados, archivos temporales y modelos simulados. El inventario de rutas y líneas y las referencias R10–R12 se encuentran en los hallazgos.

1. Se leyeron los XML fuente de respaldo y red. No se instaló un APK ni se inspeccionó un teléfono.
2. Dos clientes sintéticos consultaron dos cursos con un paquete publicado por curso. Cada cliente recibió la lista del curso solicitado y, al omitir el código, ambos paquetes publicados. El ensayo describe la selección de contenido. No implicó leer datos de otro estudiante.
3. Las seis consultas y la recepción de un intento incluyeron el seudónimo en la llamada al registrador. No se guardaron identificadores ni registros completos como evidencia. La confirmación del intento no demuestra almacenamiento duradero.
4. En la reformulación, la marca en el mensaje docente apareció en la llamada simulada. El código de clase quedó fuera. El servidor rechazó por separado los campos adicionales de apodo y seudónimo.
5. En la corrección experimental ocurrió lo mismo con la marca incluida en la resolución. Se examinó la entrada al cliente de prueba, sin envío a terceros. La validación estructural no garantiza que alguien omita su nombre al escribir.

**Resultado.** RNF-14 mantiene el cumplimiento parcial. Quedan pendientes las verificaciones en equipos físicos, la negociación TLS, la gestión efectiva de los registros, el tratamiento por proveedores reales y el aislamiento del progreso cuando exista persistencia. Las incidencias descritas son escenarios posibles. No se observaron incidentes con estudiantes.

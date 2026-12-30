# Protocolo de Revisión Externa de la Arquitectura (OE2)

- **Versión:** 0.8, **congelada el 2026-11-27**: el compañero y el tutor aprobaron el protocolo y el instrumento ese
  día. Paquete: *commit* `e9ca607` (§11).
- **Cambios de la v0.2 (2026-11-26, autor):** la revisión se responde en un formulario de Google y se acorta (opción F de
  los hallazgos, §4.2): cuatro escenarios en lugar de
  seis, una respuesta escrita por escenario en lugar de cinco tareas, la lista de 28 requisitos en cuadrículas con
  evidencia solo para CP/NC y para tres C, y dos preguntas abiertas en lugar de siete. Cierra `RA-D4` y `RA-D6`. El
  mismo día el autor decide no dar acceso al repositorio: los evaluadores leen un sitio estático con `docs/` sin la
  autoevaluación (`RA-D3`).
- **Cambios de la v0.3 (2026-11-26, autor y compañero, tras revisar juntos el formulario de prueba):** la pregunta de
  experiencia se limita al diseño o la arquitectura; la de relación previa pasa a preguntar si la persona participó en
  esta arquitectura o en su documentación; ES-4 separa sus tres sucesos y pone cada uno junto a su respuesta esperada; y
  ES-3 (cambio de proveedor del modelo) reemplaza a ES-5 (datos del menor), porque ADR-022 ya deja claro que el sistema
  no guarda datos personales del estudiante. Cierra `RA-D7`.
- **Cambios de la v0.4 (2026-11-26, autor):** el sitio pasa a ser una *edición para la revisión*, definida en
  `REVIEW_SITE_EDITION.json` (§4): sin autores, tutor, fechas de decisión ni estados de
  aprobación; sin referencias a documentos que no publica; sin los documentos de trabajo, las especificaciones de
  interfaz ni las tres decisiones que no forman parte de la arquitectura entregada; con los códigos de interesados
  cambiados por sus nombres, un recuadro «En breve» por documento y una guía de lectura en la portada. La DA conserva
  solo las inconsistencias abiertas o aceptadas (5.7.1) y pierde su historial. 5.2-b se juzga solo por la
  identificación de las evaluaciones (revertido en la v0.6).
- **Cambios de la v0.5 (2026-11-26, autor):** el formulario y el sitio no muestran tiempos por parte (queda solo la
  duración total en la presentación del formulario) y el menú del sitio usa títulos cortos por carpeta y documento.
- **Cambios de la v0.6 (2026-11-26, autor), para reducir la amenaza de la edición (§7):** se quitan los recuadros «En
  breve»; la guía de lectura indica qué secciones leer por escenario. La identificación de la DA recupera fecha,
  estado («Borrador»), autores («Equipo del proyecto») y revisión, sin nombres (5.2-a); la tabla «Contenido de la DA»
  identifica las dos evaluaciones y dice que sus resultados están en el repositorio, y 5.2-b vuelve a juzgarse por la
  identificación y la remisión; las inconsistencias conocidas vuelven a ser las seis, con una situación breve (5.7.1).
  La §6.2 fija de antemano cómo se informan las discrepancias que dependan de la edición.
- **Cambios de la v0.7 (2026-11-26, autor):** se fijan las fechas (envío el 2026-11-27, corte el 2026-12-01, 23:59)
  y no se ofrece la llamada de aclaración; las preguntas sobre hechos pueden llegar por correo o por WhatsApp, siempre
  por escrito. Cierra `RA-D2` y `RA-D5`.
- **Cambios de la v0.8 (2026-11-27, autor):** puede haber más evaluadores y su número no está fijado, así que el
  formulario recoge el correo con su opción de Google «Recopilar direcciones de correo electrónico» en lugar de pedir un código enviado con el enlace. La muestra queda abierta a los invitados que
  cumplan los criterios (§3); los códigos EA se asignan después del corte, por orden de envío, y el correo no entra en
  el repositorio (§5, §8). Cierra `RA-D8`. El mismo día el autor adelanta el corte al lunes 2026-11-30, 23:59
  (`RA-D2`); la descarga y el análisis pasan al 2026-12-01.
- **Ámbito:** revisión asíncrona e independiente de la arquitectura y de su descripción arquitectónica (DA) por los
  evaluadores externos invitados que entreguen a tiempo (§3). Cada evaluador trabaja solo, sin reunión conjunta,
  en el formulario descrito en el [instrumento](ARCHITECTURE_REVIEW_INSTRUMENT.md).
- **Fuera de alcance:** la calidad pedagógica de los caminos y el portal docente (ya cubiertos por la
  [revisión con expertos](EXPERT_REVIEW_PROTOCOL.md)), el código de los prototipos, la edición 2022 de ISO/IEC/IEEE
  42010 y cualquier certificación de conformidad por terceros.
- **Estado:** borrador. Requiere la aprobación del compañero y del tutor antes de enviarse (§10). Hasta entonces no se
  contacta a los evaluadores con el material ni se cambia el plan de evidencia.
- **Documentos relacionados:**
  hallazgos del método (fuentes y alternativas),
  [instrumento](ARCHITECTURE_REVIEW_INSTRUMENT.md),
  [autoevaluación ISO 42010](../docs/09_evaluation/01_iso42010_compliance_checklist.md),
  [informe de validez](../docs/09_evaluation/02_architectural_validity_report.md),
  plan de evidencia (`C-01`),
  plan de cierre de brechas (B-07).

---

## 1. Motivo

La única evaluación de la arquitectura es la de los autores: la auditoría ISO 42010 dice «autoevaluación, sin revisor
externo» y `C-01` está en L1. La auditoría misma recomienda una revisión externa (§6). El autor decidió el 2026-11-26
que la revisión sea asíncrona; hay dos evaluadores confirmados y el número final no está fijado (v0.8).

## 2. Preguntas y nivel de evidencia

| ID | Pregunta | Parte del instrumento |
| :--- | :--- | :--- |
| RA-P1 | ¿Responde la arquitectura descrita a cuatro escenarios de riesgo derivados de los RNF críticos, y qué riesgos ven evaluadores externos en esas respuestas? | Parte 1 |
| RA-P2 | ¿Coinciden evaluadores externos con la autoevaluación de los 28 requisitos de las cláusulas 5 y 7 de ISO/IEC/IEEE 42010:2011? | Parte 2 |
| RA-P3 | ¿Qué riesgos, vistas faltantes o inconsistencias señalan fuera de los escenarios? | Parte 3 |

Todo el análisis es descriptivo y exploratorio. Con tan pocos evaluadores no se calcula ningún coeficiente de acuerdo
ni se generaliza. Nivel objetivo para `C-01`: **L2**, si el compañero y el tutor lo aprueban (§12).

## 3. Participantes

- **Elegibles:** personas con experiencia en diseño o arquitectura de software (profesional o docente), que no
  participaron en el proyecto. Quedan fuera los autores, el tutor y los dos expertos de la revisión pedagógica.
- **Muestra:** abierta (v0.8). Hay dos evaluadores confirmados y el equipo puede invitar a otros que cumplan los
  criterios hasta la fecha de corte. El autor lleva una lista de invitados (nombre, correo, fecha de invitación) fuera
  del repositorio; el repositorio registra solo cuántas personas se invitaron y cuántas respondieron. Entra en el
  análisis cada respuesta enviada antes del corte cuyo correo esté en la lista de invitados y que cumpla los criterios.
  Si un correo no coincide con la lista, el equipo pregunta a la persona antes de abrir las respuestas; una respuesta
  que no corresponda a ningún invitado se informa aparte y no entra en el análisis. Si un mismo invitado envía más de
  una vez, cuenta su último envío antes del corte. Estas reglas se fijan antes de leer cualquier respuesta: no se
  agrega ni se descarta a nadie según lo que conteste. El análisis informa el *n* real.
- **Perfil registrado:** rol, años de experiencia en arquitectura o diseño de software, familiaridad con ISO 42010,
  áreas en cuyo diseño ha trabajado (móvil, *offline*, modelos de lenguaje) y participación previa en esta arquitectura
  (no / la revisó o comentó / participó en su diseño). Quien marque que participó en su diseño no cumple el criterio de
  elegibilidad: su respuesta se informa aparte y no entra en el análisis.

## 4. Material

Cada evaluador recibe el enlace a un único formulario de Google, el mismo para todos; el formulario recoge su correo. La documentación se lee en un
sitio estático, no en el repositorio (`RA-D3`):

- `prototypes/reference_implementation/scripts/review_site_export.py export --commit <commit>` copia `docs/` tal como
  está en el *commit* congelado al repositorio privado `wiib/revision-arquitectura` y le aplica la edición del sitio
  (`REVIEW_SITE_EDITION.json`, leída del mismo *commit*). Quedan fuera
  `docs/09_evaluation/` (la autoevaluación), los scripts, los documentos de trabajo (`PLAN-*`, `FINDINGS-*`), las
  especificaciones de interfaz (`docs/10_user_interfaces/`), el manifiesto JSON de prompts y ADR-008, ADR-013 y ADR-020,
  que no forman parte de la arquitectura entregada. La edición quita además los autores, el tutor, las fechas y los
  estados de aprobación, y toda referencia a lo que no se publica; la exportación falla si queda una. Cambia los
  códigos de interesados por sus nombres cortos y agrega una guía de lectura en la portada, con las secciones de
  cada documento sugerido por escenario. La identificación de la DA conserva sus campos con texto neutro («Equipo del
  proyecto», sin nombres) y la tabla de evaluaciones las identifica sin enlazarlas. Ningún documento del repositorio cambia: la edición es reproducible desde el *commit* y `FUENTE.json`
  registra su huella. El sitio se construye con MkDocs, se versiona el HTML y lo sirve DigitalOcean App Platform. Lleva
  `noindex` y `robots.txt`, pero la URL es pública: no se difunde fuera de los evaluadores y el equipo.
- `architecture_review_form.py generate --commit <commit> --site-url <sitio>` genera el formulario desde
  [`ARCHITECTURE_REVIEW_FORM.json`](ARCHITECTURE_REVIEW_FORM.json), con todos los enlaces al sitio.

El formulario incluye:

1. Un resumen de la arquitectura en una página, con enlaces a la identificación de la DA, las cuatro vistas C4, los RNF,
   los interesados y preocupaciones, los puntos de vista y los ADR.
2. Por escenario, los documentos sugeridos.

No ven los estados de la autoevaluación (C/CP/NC) ni el informe de validez: no están en el sitio y se comparten
después de que entregan, como dice la presentación del formulario. Para el requisito 5.2-b, el formulario pide juzgar
si la DA identifica esas evaluaciones y remite a sus resultados (la DA dice que están en el repositorio del proyecto). El correo lo recoge la opción de Google «Recopilar direcciones de correo electrónico» en modo «Respuesta del encuestado» (`setCollectEmail(true)`, sin `VERIFIED`): el evaluador lo escribe y no necesita iniciar sesión. No es una pregunta del instrumento. El formulario no muestra el resumen de respuestas.

## 5. Procedimiento

| Paso | Quién | Fecha (`RA-D2`) |
| :--- | :--- | :--- |
| 1. Aprobar y congelar el protocolo y el instrumento; registrar el *commit* del paquete. | Autor, compañero, tutor | 2026-11-27 |
| 2. Enviar el paquete y el consentimiento a cada evaluador por separado y anotarlo en la lista de invitados (§3). | Autor | Desde 2026-11-27 |
| 3. Trabajo individual en el formulario (≈ 60–80 min). | Evaluadores | 2026-11-27 a 2026-11-30 |
| 4. Preguntas de aclaración solo por escrito (correo o WhatsApp) y solo sobre hechos; el equipo responde sin opinar sobre el diseño y registra cada pregunta (§6.3). | Evaluadores, autor | Durante el paso 3 |
| 5. Fecha de corte de entrega. | — | 2026-11-30, 23:59 |
| 6. Descargar las respuestas del formulario en CSV; aplicar las reglas de la §3 y asignar los códigos EA1, EA2… por orden de envío; quitar la columna de correo y registrar el CSV seudonimizado en `data/results/revision_arquitectura_<fecha>/` antes de analizarlas. La tabla correo–código y el CSV original quedan fuera del repositorio. | Autor | 2026-12-01 |
| 7. Análisis (§6) y respuesta del equipo a cada riesgo. | Autor, compañero | 2026-12-01 |

Los evaluadores no se comunican entre sí sobre la revisión y no ven las respuestas de los demás.

## 6. Análisis

### 6.1 Parte 1: escenarios

1. Por escenario y evaluador se registran el juicio (Sí / En parte / No / No puedo determinarlo con la documentación),
   la severidad del riesgo principal y la confianza (alta / media / baja). Un «No puedo determinarlo» cuenta además
   como problema de la DA.
2. Los riesgos que aparecen en las respuestas escritas se unen en una lista y se agrupan cuando describen el mismo
   problema; cada grupo conserva quién lo señaló y la severidad más alta asignada (bloqueante / mayor / menor).
3. Cada riesgo se asocia con los RNF y ADR afectados.
4. El equipo responde cada riesgo: **aceptado** (se corrige la DA o se declara como limitación, con enlace) o **no
   aceptado** (con motivo). La respuesta va en un documento nuevo; las respuestas registradas no se editan.

### 6.2 Parte 2: lista ISO 42010

1. Por requisito: estado de cada evaluador frente al de la autoevaluación (DA v2.1, 2026-11-23). Los evaluadores
   citan evidencia para cada CP o NC y para tres requisitos C que eligen ellos; los demás C no llevan evidencia.
2. Se informa cuántos requisitos coinciden con la autoevaluación en todos los evaluadores, cuántos en algunos y cuántos
   en ninguno, y la lista de discrepancias con la evidencia que citó cada evaluador.
3. Si un evaluador califica NC o CP un requisito que la autoevaluación da por C, el equipo revisa la evidencia citada;
   si tiene razón, se corrige la auditoría con una entrada de historial. El dictamen de la auditoría solo cambia por
   esa vía, nunca por mayoría.
4. **Discrepancias por la edición del sitio** (fijado en la v0.6, antes de recibir respuestas). La autoevaluación
   calificó la DA del repositorio y los evaluadores califican la edición del sitio (§4). Para cada discrepancia se
   comprueba si la evidencia que cita el evaluador, o la que le faltó, está en algo que la edición quitó o cambió
   (`REVIEW_SITE_EDITION.json` en el *commit* congelado). Si es así, se informa aparte como efecto de la edición y no
   cuenta como hallazgo sobre la DA ni corrige la auditoría. Los requisitos más expuestos son 5.2-a (campos con texto
   neutro), 5.2-b (evaluaciones sin enlace) y 5.7.1 (inconsistencias sin versión ni fecha); los demás se comparan
   igual.

### 6.3 Preguntas de aclaración y Parte 3

Cada pregunta de aclaración, llegue por correo o por WhatsApp, se registra como un problema de la DA (indica que la documentación no bastó). Las
respuestas abiertas de la Parte 3 se listan por evaluador y se agrupan igual que los riesgos.

### 6.4 Tablas para el manuscrito

- **Riesgos:** ID, descripción, escenario o pregunta de origen, evaluadores, severidad, RNF/ADR, respuesta del equipo.
- **Acuerdo ISO 42010:** cláusula, requisitos, coincidencias, discrepancias.

## 7. Amenazas a la validez

- **Complacencia:** los evaluadores pueden responder lo que el equipo espera. Mitigación: tareas activas (escribir la
  traza y citar evidencia), trabajo individual, sin ver la autoevaluación.
- **Sin reunión:** una revisión asíncrona probablemente encuentra menos problemas que una reunión; la evidencia es
  mixta (ver hallazgos §2.3).
- **Escenarios elegidos por el equipo:** se mitiga con escenarios tomados de los RNF críticos, incluidos los puntos
  débiles conocidos. La v0.2 quita el escenario propio de cada evaluador (ES-7); solo lo reemplaza en parte la pregunta
  abierta por los tres riesgos principales.
- **Cercanía con el equipo:** los evaluadores pueden conocer al tutor o a los autores; se registra si participaron antes
  en esta arquitectura o en su documentación (§3).
- **Privacidad fuera de los escenarios:** desde la v0.3 ningún escenario cubre RNF-14 (ADR-022). El riesgo se acepta
  porque el sistema no guarda datos personales del estudiante; un evaluador aún puede señalarlo en la Parte 3.
- **Muestra:** dos o tres personas; ningún resultado se generaliza.
- **Arquitectura frente a prototipo:** se pide juzgar la arquitectura descrita; las brechas de realización se anotan
  aparte.
- **Formulario corto:** las preguntas de opción y la lista sin evidencia para la mayoría de los C invitan a responder lo
  que el equipo espera (ver hallazgos §2.3). Mitigación: una respuesta escrita obligatoria por escenario, evidencia
  obligatoria para CP/NC y para tres C, y «No puedo determinarlo» como respuesta válida.
- **Autoevaluación oculta y 5.2-b:** el sitio no incluye la autoevaluación, así que los evaluadores no pueden comprobar
  el contenido de las evaluaciones que cita la DA; 5.2-b se juzga solo por su identificación.
- **Edición del sitio frente a la DA del repositorio:** los evaluadores juzgan la edición para la revisión (§4), no los
  archivos del repositorio. La edición no cambia decisiones ni datos ni agrega resúmenes, pero quita texto: el
  historial de la DA, los nombres y fechas de decisión, las referencias a documentos no publicados, las
  especificaciones de interfaz y las tres decisiones fuera de la arquitectura entregada. Amenaza moderada para la
  Parte 2 y baja para la Parte 1. Mitigación: los campos de identificación, la remisión a las evaluaciones y las seis
  inconsistencias siguen en la DA con texto neutro; la edición está versionada y es reproducible desde el *commit*;
  la exportación falla ante cualquier cambio que ya no coincida; y la §6.2 (punto 4) separa de antemano las
  discrepancias que dependan de la edición.
- **URL pública:** DigitalOcean no protege con contraseña un sitio estático; cualquiera con el enlace puede leer la
  documentación (no la autoevaluación ni el código). Mitigación: `noindex`, `robots.txt` y difusión solo a los
  evaluadores.

## 8. Ética y datos

- Consentimiento escrito al inicio del instrumento: participación voluntaria, uso de las respuestas en el trabajo de
  titulación, posibilidad de retirarse antes de la fecha de corte.
- En el repositorio, cada evaluador se identifica por su código (EA1, EA2…) y su perfil (§3). Los nombres y los
  correos no se versionan: la lista de invitados, la tabla correo–código y el CSV original quedan en la cuenta de
  Google del autor, y solo se usan para enviar los informes de evaluación y aclarar respuestas (v0.8).
- El consentimiento dice que el formulario pide el correo y que el trabajo identifica a cada evaluador por su código.
- `data/` es de solo lectura: las respuestas se registran una vez y el análisis va en una carpeta o documento nuevo.

## 9. Decisiones

| ID | Pregunta | Propuesta | Estado |
| :--- | :--- | :--- | :--- |
| RA-D1 | Modalidad. | Asíncrona, individual. | **Cerrada (2026-11-26, autor).** |
| RA-D2 | Fechas: envío y corte. | Envío 2026-11-27; corte 2026-11-30, 23:59 (v0.8; antes 2026-12-01). | **Cerrada (2026-11-26, autor); corte adelantado el 2026-11-27 (autor).** |
| RA-D3 | Cómo reciben el material los evaluadores. | Sitio estático con `docs/` del *commit* congelado, sin la autoevaluación (§4), en DigitalOcean App Platform desde el repositorio privado `wiib/revision-arquitectura`. | **Cerrada (2026-11-26, autor).** |
| RA-D4 | Formato de respuesta. | Un formulario de Google, generado desde la fuente del instrumento. | **Cerrada (2026-11-26, autor).** |
| RA-D5 | Llamada opcional de aclaración después de entregar. | No se ofrece. Las preguntas sobre hechos llegan por escrito (correo o WhatsApp) durante el paso 3 (§6.3). | **Cerrada (2026-11-26, autor).** |
| RA-D6 | Duración. | Cuatro escenarios y la lista completa en cuadrículas, ≈ 60–80 min. | **Cerrada (2026-11-26, autor).** |
| RA-D7 | Escenarios (instrumento, Parte 1). | ES-1, ES-2, ES-3 y ES-4 (v0.3; ES-3 reemplaza a ES-5). | **Cerrada (2026-11-26, autor y compañero).** |
| RA-D8 | Identificación de los evaluadores con un número abierto. | El formulario recoge el correo con la opción de Google, sin pregunta propia; muestra abierta a invitados elegibles; códigos EA por orden de envío después del corte; correos fuera del repositorio (§3, §5, §8). | **Cerrada (2026-11-27, autor).** |

## 10. Prerrequisitos para congelar

- [x] `RA-D1` a `RA-D7` cerradas (2026-11-26); `RA-D8` cerrada (2026-11-27).
- [x] Compañero y tutor aprueban el protocolo y el instrumento (2026-11-27, v0.8).
- [x] *Commit* del paquete registrado en la §11; sitio exportado desde ese *commit* (`FUENTE.json`) y desplegado;
  formulario generado con ese *commit* y el sitio, y su `manifest.json` guardado (2026-11-27).
- [x] Prueba del formulario: un integrante del equipo lo responde como lo hará el evaluador, comprueba que los enlaces
  abren el sitio sin sesión iniciada, que el formulario pide el correo sin exigir inicio de sesión (modo «Respuesta del
  encuestado» en la configuración) y borra su respuesta de prueba. Hecha en parte el 2026-11-27: no se envió (§11). Completada antes del corte: el autor envió y borró una respuesta en el formulario definitivo (confirmado el 2026-11-30, §11).

## 11. Registro de desviaciones

**Paquete congelado (2026-11-27):** *commit* `e9ca607` del repositorio del proyecto (protocolo, instrumento,
[`ARCHITECTURE_REVIEW_FORM.json`](ARCHITECTURE_REVIEW_FORM.json) y `docs/`). Sitio exportado desde ese *commit*
(`FUENTE.json`; repositorio del sitio en `7d7b993`), igual al exportado desde `ccc4d13` salvo la etiqueta del
*commit*. Formulario generado con `--commit e9ca607` y el sitio
`https://revision-arquitectura.wiib.me`; su `manifest.json` registra la huella de la fuente
(`002f9b88…`, la misma que en `e9ca607`). El *commit* que congela el protocolo solo cambia este registro, la
línea de estado del instrumento y el plan.

| Fecha | Planeado | Real | Motivo |
| :--- | :--- | :--- | :--- |
| 2026-11-27 | Prueba del formulario (§10): responderlo como un evaluador, enviarlo y borrar la respuesta. | El autor recorrió el formulario de prueba v0.8: pide el correo sin exigir inicio de sesión y los enlaces abren el sitio. No lo envió, así que no se comprobó el envío ni que la hoja de respuestas recoja el correo. | Prueba hecha el día del envío. Seguimiento: antes de invitar, el autor envía una respuesta al formulario definitivo, comprueba que la hoja recoge el correo y la borra. |
| 2026-11-30 | Seguimiento de la fila anterior. | El autor confirma que envió una respuesta al formulario definitivo y la borró. | Cierra la prueba de la §10. |
| 2026-11-30 | §7, «Muestra: dos o tres personas». | Se invitó a cuatro personas el 2026-11-27 (el plan de cierre registró tres por error). A las 16:30 del día del corte el formulario muestra tres respuestas (solo se vio el recuento); no hubo preguntas de aclaración (§6.3). | Muestra abierta (`RA-D8`). El análisis informa el *n* real; una respuesta posterior al corte no entra (§3). |
| 2026-12-01 | §3: cruzar cada correo con la lista de invitados. | El autor confirmó que los tres envíos son de personas invitadas, sin pasar la lista; `architecture_review_responses.py seudonimizar --confirmado-por-autor 4` lo registra en `registro.json`. | Decisión del autor al aplicar el paso 6. Las demás reglas de la §3 se aplicaron sin cambios. |
| 2026-12-01 | Paso 6. | Tres envíos antes del corte, uno por persona y con consentimiento. Uno marca «Sí, participé en su diseño»: no es elegible (§3) y se informa aparte (`AP1`). Entran dos (*n* = 2, EA1 y EA2), por debajo de los «dos o tres» de la §7. Registro en [`revision_arquitectura_2026-12-01/`](../data/results/revision_arquitectura_2026-12-01/); resumen descriptivo en [`revision_arquitectura_analisis_2026-12-01/`](../data/results/revision_arquitectura_analisis_2026-12-01/). | Regla de la §3 fijada antes de leer las respuestas. |
| 2026-12-01 | §3: quien marca «Sí, participé en su diseño» queda aparte. | El autor corrige ese dato para `AP1`: la persona nunca participó en el proyecto; el equipo la contactó por primera vez el día de la invitación (2026-11-27), así que cumple el criterio de elegibilidad y su respuesta al perfil es un error de lectura de la pregunta. Entra como EA3 (su envío es el último; EA1 y EA2 no cambian). Registro nuevo en [`revision_arquitectura_2026-12-01_corregido/`](../data/results/revision_arquitectura_2026-12-01_corregido/) (`--corregir-elegibilidad`), resumen en [`revision_arquitectura_analisis_2026-12-01_corregido/`](../data/results/revision_arquitectura_analisis_2026-12-01_corregido/); el registro anterior se conserva. **El equipo ya conocía su lista ISO 42010 al decidir** (coincide con la autoevaluación en los 28 requisitos), por lo que se informan las dos versiones: con *n* = 2, 25 requisitos coinciden en todos, 1 en algunos y 2 en ninguno; con *n* = 3, 25, 3 y 0. | Hecho conocido por el autor e independiente de las respuestas: la fecha del primer contacto. |
| 2026-12-01 | Seguimiento de la fila anterior. | El autor y el compañero confirman por escrito que esa persona no participó en el diseño ni en la documentación de la arquitectura antes del 2026-11-27, y aprueban incluirla como EA3 informando las cifras con y sin ella. | Cierra la corrección de elegibilidad. |
| 2026-11-30 | §3 y §5 (paso 6): códigos EA «por orden de envío». | Si un invitado envía más de una vez, el orden lo da la marca de tiempo del envío que cuenta (el último antes del corte). | La regla no decía qué envío ordena. Fijado por el autor antes de descargar o leer las respuestas. |

**Paso 7 (2026-12-01):** el autor y el compañero aprobaron la respuesta del equipo a los siete riesgos, sin cambios
([resultados y respuesta](../docs/09_evaluation/04_external_architecture_review.md)). La DA pasa a la v2.2.

## 12. Cambios derivados al aprobarse

- Plan de evidencia: nueva fuente `E-xx` (revisión externa), `C-01` con nivel objetivo L2 y redacción permitida
  descriptiva, y la especificación de las dos tablas de la §6.4.
- Auditoría ISO 42010 e informe de validez: campo «Evaluadores» y sección de resultados externos, después del análisis.

**Aplicados el 2026-12-01:** plan de evidencia v1.71 (`E-29`, `C-01` en L2, `T-23` y `T-24`), con el acuerdo del autor
y del compañero; el autor informa el del tutor. Auditoría e informe de validez actualizados con la DA v2.2.
- B-07 en el plan de cierre de brechas: pasa de opcional a programada.

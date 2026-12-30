# Protocolo de Revisión Breve con Expertos (OE4)

- **Versión:** 1.0, congelada el 2026-11-15 — aprobado por el tutor hasta la v0.6; el tutor aceptó después el cambio de las imágenes de la v0.7
  y el video valorado de la v0.9 (`ER-D8`, cerrada el 2026-11-15). La v0.10 integra el cuestionario v0.6 del compañero (motivo de la
  decisión por imagen y preguntas de tiempo). La v0.11 fija la codificación de comentarios y la tabla de triangulación
  (§6), y la v0.12 fija qué comentarios se codifican y qué entra en la tabla. La v0.13 fija cómo se informan las
  preguntas del cierre sobre el portal y pone al día textos que no nombraban el video. La v1.0 es la v0.13 congelada,
  sin otros cambios.
- **Ámbito:** revisión pedagógica exploratoria de los caminos de aprendizaje de Matemática del modelo seleccionado, con
  dos expertos y una sesión de unos 52 minutos. La sesión incluye también un recorrido por el portal docente y un
  bloque de imágenes y un video vistos en el portal, sobre un camino de demostración. Reemplaza la rúbrica de la §6.1 de [`EVALUATION_PROTOCOL.md`](EVALUATION_PROTOCOL.md) y la
  métrica `P5`, y la §6.2 del mismo protocolo pasa a este documento.
- **Fuera de alcance:** la comparación entre `ONE_SHOT` y `SKELETON_FIRST` (`RQ4.4`, `H3`), la corrección disciplinar
  del contenido, Ciencias Naturales, la usabilidad con docentes no técnicos (`RNF-09`) y cualquier generalización a
  todos los caminos que produce el sistema.
- **Estado:** congelado el 2026-11-15, antes de la primera sesión, con las decisiones de la §9 cerradas y los
  prerrequisitos de la §10 cumplidos. Desde entonces, todo cambio se registra como desviación (§11).
- **Documentos relacionados:**
  [cuestionario](EXPERT_REVIEW_QUESTIONNAIRE.md),
  [protocolo de evaluación](EVALUATION_PROTOCOL.md) (v2.0 en borrador),
  [protocolo de selección de modelos](MODEL_SELECTION_PROTOCOL.md) (banco y anclas del anexo A),
  plan de evidencia (`C-07`, `C-10`, `E-14`, `G-02`, `G-03`, `T-15`, `T-16`, `D-05`,
  `D-14`, `D-18`),
  hallazgos del instrumento de calidad,
  [RNF-09 y RNF-10](../docs/01_requirements/02_non_functional_requirements.md),
  [ADR-015](../docs/08_adrs/ADR-015-teacher-triggered-media.md).

---

## 1. Motivo del cambio

La v1.0 del protocolo de evaluación pedía dos expertos, 24 caminos y seis dimensiones. El diseño no cabe en el tiempo
disponible ni sostiene la comparación para la que se escribió:

| Hallazgo | Evidencia local |
| :--- | :--- |
| Leer la muestra completa toma al menos 5 a 6 horas por experto (≈ 65 000 palabras, 200 palabras por minuto como supuesto). El tutor indicó una revisión de 30 a 40 minutos. | [`regenerated_sample_2026-10-26`](../data/results/regenerated_sample_2026-10-26/REPORT.md), conteo de texto visible del 2026-11-05 |
| La muestra usa DeepSeek, `node-v2` y texto libre; el banco de selección usa bloques (`node-v3`) y el modelo que salió de `OE1`. | [ADR-014](../docs/08_adrs/ADR-014-block-artifact-body.md), `REPORT.md` de la muestra |
| El arnés aprueba cada esqueleto sin revisión humana, así que la muestra no contiene el tratamiento que afirma `C-07`. | `prototypes/reference_implementation/scripts/manual_skeleton_first_eval.py:889` |
| Mediana de ≈ 1 120 palabras visibles en `ONE_SHOT` frente a ≈ 4 250 en `SKELETON_FIRST`: la longitud delata el brazo y se confunde con la calidad. | Conteo de texto visible del 2026-11-05 |

La propuesta y el objetivo específico 4 solo exigen, en la dimensión pedagógica, que al menos dos
expertos en educación STEM evalúen muestras de artefactos con una rúbrica de alineación, claridad y gradación en una
escala de 1 a 5. Esa es la parte obligatoria de esta sesión. No es posible reunir un grupo de docentes no técnicos, así
que la usabilidad se trata como complemento acordado con el tutor y se hace con los mismos dos expertos, en la misma
sesión.

Ningún experto ha puntuado caminos. El cambio se hace por factibilidad y antes de cualquier dato de expertos.

---

## 2. Preguntas y nivel de evidencia

- **`RE1`:** en una revisión breve de dos expertos, ¿cómo valoran los caminos de Matemática del modelo seleccionado en
  alineación, claridad y gradación, los criterios de RNF-10?
- **`RE2` (descriptiva):** ¿cómo valoran la evaluación formativa, el tratamiento de errores conceptuales y la carga de
  corrección en extractos del camino?
- **`RE3` (descriptiva):** ¿aceptarían las imágenes generadas al primer intento a partir de la descripción escrita por un
  modelo, y un video de muestra producido con la guía que prepara el sistema?
- **`RE4` (descriptiva):** ¿qué problemas encuentran en el flujo del portal y en qué pasos creen que un docente sin
  formación técnica necesitaría ayuda?

El estudio es **exploratorio**: alcanza como máximo el nivel **L2** del plan de evidencia, aunque esté pre-registrado,
porque `n` es pequeño y no hay inferencia. Redacción admitida: «en la revisión exploratoria», «los dos expertos
valoraron». No se admite «se demostró», «cumple» ni «la calidad pedagógica del sistema es». El resultado se limita a
Matemática.

---

## 3. Participantes

- Dos ingenieros en computación especializados en educación, propuestos y contactados por el tutor.
- Ambos evalúan **todas** las unidades, de forma independiente y sin conversar entre sí hasta entregar.
- El perfil se registra con el cuestionario. Se declara como limitación que ninguno aporta una revisión disciplinar
  independiente de Matemática. La opción «No puedo valorar» cubre los casos fuera de su experticia.
- No son docentes sin formación técnica. El recorrido del portal detecta problemas del flujo, pero no muestra si esos
  docentes completarían las tareas.
- Participación voluntaria, con consentimiento informado (§8).

---

## 4. Muestra y unidades

- **Fuente:** el banco [`model_selection_2026-11-03`](../data/results/model_selection_2026-11-03/README.md), caminos
  del modelo seleccionado, en la repetición ya juzgada (semilla 20261025, `judge_2026-11-04/items.jsonl`). No se genera
  contenido nuevo de texto y no se corrige ningún error. La excepción es el camino de demostración de la §4.3, que solo
  se usa para las imágenes y el video.
- **Mapas (6):** un mapa por objetivo de Matemática: objetivo, grado, texto de la destreza y nodos en el orden del
  camino, con el nivel de Bloom declarado. Bajo cada nodo va, tal como está escrito, el enunciado de su primer
  `FORMATIVE_ASSESSMENT` o, si no tiene, de su primer `PRACTICE_EXERCISE`. Si no tiene ninguno, se indica «Sin ejercicio
  en este nodo». Sin esa línea, varios nodos seguidos con el mismo nivel de Bloom no permiten juzgar la gradación.
- **Fichas (2):** extractos de contenido seleccionados con la regla de la §4.1.
- **Imágenes (2) y video (1):** los del camino de demostración de la §4.3.

### 4.1 Regla de selección de fichas

La aplica un programa versionado, con la semilla **20261105**, sin que nadie lea antes los candidatos:

1. Se barajan los seis objetivos de Matemática.
2. Las fichas F1 y F2 se toman de los dos primeros. El tercero es el objetivo de la tarea del portal (§5.2).
3. En cada camino se elige al azar un artefacto `FORMATIVE_ASSESSMENT` entre los que tengan una explicación o un ejemplo
   resuelto en su nodo o en uno anterior.
4. Se le añade un artefacto `THEORETICAL_EXPLANATION` o `WORKED_EXAMPLE` del mismo nodo. Si el nodo no tiene ninguno,
   se usa el nodo anterior más cercano que lo tenga. Un empate se resuelve al azar.

La regla inicial exigía explicación y evaluación en el mismo nodo. Al probarla sobre los caminos juzgados, la mediana
de nodos elegibles por camino fue 0,5 con GPT6 Luna. Con la regla anterior, todos los objetivos son elegibles.

Una ficha de GPT6 Luna tiene una mediana de 568 palabras (2 000 simulaciones sobre los caminos juzgados de las dos
materias), unos 3 minutos de lectura. Las fichas de la muestra no tienen espacios `MEDIA` ni figuras `VISUAL`: los seis
caminos juzgados de Matemática no contienen ninguno.

### 4.2 Presentación

- Texto y figuras como los vería el estudiante, nunca JSON. El formulario los muestra como texto plano, sin el formato
  visual de la aplicación.
- La evaluación incluye la respuesta correcta y la retroalimentación.
- El material no menciona el modelo, el proveedor, los prompts ni los tokens.
- Cada experto recibe un orden aleatorio de mapas y de fichas; el segundo experto recibe el orden inverso. Las imágenes
  se ven en el portal en el orden de los nodos, el mismo para los dos.

### 4.3 Camino de demostración e imágenes

Las imágenes se ven dentro del portal, en un camino preparado por el equipo con el modelo vigente sobre el objetivo
**M.4.1.18** (8.º): «Calcular potencias de números racionales con exponentes enteros». El objetivo está en los datos
curriculares, pero fuera de los seis de la muestra, del ejemplo puntuado y de la tarea del portal.

El camino se prepara solo con acciones que un docente puede hacer en el portal, según un guion escrito antes de generar
(plan). El guion pide un recurso de video, ilustraciones y una figura, porque GPT6 Luna
casi no los incluye por su cuenta: en los 12 caminos de Matemática de sus repeticiones 1 y 2 hay un espacio de imagen,
una figura y ningún video. La meta es 3 espacios de imagen, una guía de video y una figura, con un máximo de 3
regeneraciones por nodo. Si no se alcanza, se usa lo obtenido y se declara.

**Resultado (2026-11-11):** `expert_review_showcase_2026-11-11`
tiene 3 nodos, **2 espacios de imagen** (explicación y analogía del nodo 1), una guía de video y una figura, con una
regeneración del nodo 2 para la figura. La meta de 3 imágenes no se alcanzó: la regla del guion pide la imagen en un
nodo con explicación o analogía sin espacio de imagen, y ninguno cumplía. Costo conocido: USD 0,019.

Cada espacio recibe **un solo intento** con el adaptador de imágenes del portal (`gpt-image-2.5-sunburst`, prompt
`image-v1`, `quality=low`). El equipo acepta todas las imágenes con la acción del portal, sin juzgarlas, para que la
vista del estudiante las muestre. Se muestran todas, también las defectuosas. Solo se repite una llamada por un fallo
técnico, y se registra.

El borrador se exporta a `data/results/expert_review_showcase_<fecha>/` y se copia sin cambios en el almacenamiento de
cada sesión al terminar el recorrido por el portal, de modo que los dos expertos ven el mismo contenido. La figura es
una de las figuras interactivas del portal; se muestra y el observador anota los comentarios, sin puntuarla.

**Video de muestra (v0.9).** La guía generada con la duración por defecto (7 escenas, unos 90 s) era demasiado larga
para un video de nodo. El equipo la rehízo con «Rehacer guía» y 30 s como máximo (ADR-021); probó después dos guías más
(narración y texto generados por Flow, y luego un límite de palabras), y el autor eligió al final la primera guía de
30 s: 6 escenas de 5 s (`CD-19` a `CD-22` del plan). El autor y el compañero producen el video en Google Flow siguiendo
los pasos de esa guía (`CD-23`): pegan sin cambios el prompt de cada escena, usan el primer resultado de cada escena, sin
repeticiones aunque una escena salga mal, y dentro de Flow ajustan cada escena a su duración y añaden el texto en
pantalla y la narración que indica la guía, sin otros añadidos. Un fallo técnico se repite y se anota. El video se sube
con «Subir video final» en una sesión cargada con ese estado, y el resultado se exporta a un directorio nuevo, que pasa a ser la semilla de las
sesiones. El portal lo reproduce en la vista del estudiante
([ADR-021](../docs/08_adrs/ADR-021-reproduccion-del-video-final-en-el-portal.md)), y los expertos lo valoran con 3.3 y
3.4 (`CD-13` a `CD-17` del plan). El video resultante dura 24 s, en 4 tramos de unos
6 s: el texto en pantalla se añadió con el editor de Flow, la voz de las escenas 1 a 3 salió en inglés y se cambió al
español en Flow, y la escena 6 (la recta numérica) se omitió. La semilla con el video es
`expert_review_showcase_2026-11-11_video`.

Las cuatro imágenes de [`expert_review_images_2026-11-08`](../data/results/expert_review_images_2026-11-08/README.md)
(I1–I4), que usaba la v0.6, quedan como prueba anterior y no se valoran.

---

## 5. Instrumento y sesión

El instrumento es el [cuestionario](EXPERT_REVIEW_QUESTIONNAIRE.md), en escala 1–5 con anclas adaptadas del anexo A de
`MODEL_SELECTION_PROTOCOL.md`. La dimensión 7 (corrección) no se puntúa; se sustituye por una casilla de errores
observados. Se responde en una sola sesión individual, con la parte obligatoria primero.

| Parte | Unidad | Criterios | Ítems | Tiempo |
| :--- | :--- | :--- | ---: | ---: |
| Inicio | Consentimiento, perfil, anclas y un ejemplo puntuado | — | — | 5 min |
| 1 (obligatoria) | 6 mapas | Alineación, progresión y correspondencia de los niveles declarados | 3 por mapa (18) | 9 min |
| 2 (obligatoria) | 2 fichas | Claridad, evaluación, errores conceptuales, disposición para el uso en el aula y alineación | 5 por ficha (10) | 12 min |
| 4 (complemento) | Recorrido por el portal | Problemas por paso | Guía de la §5.2 | 15 min |
| 3 (complemento) | Camino de demostración en el portal: 2 imágenes, un video de muestra y una figura | Decisión del docente y apoyo al propósito, por imagen y por video; notas del observador sobre la figura | 2 por imagen y 2 por video (6) | 7 min |
| Cierre | SUS en español y comentarios | — | — | 4 min |

Las partes siguen el orden de la tabla. El recorrido (parte 4) va antes de las imágenes (parte 3) para que mida el
primer contacto con el portal; la numeración se conserva para no cambiar los ítems. Total: unos **52 minutos**. Son
estimaciones; la prueba cronometrada de la §10 las comprueba. Si la sesión debe caber en 40 minutos, se recorta solo el
complemento: se quita el SUS, en el recorrido se revisa el contenido de un solo nodo y en la parte 3 solo se valoran las
imágenes y el video. Las partes 1 y 2 no se recortan.

El ejemplo puntuado usa un camino de una repetición ajena a la muestra. Las anclas y su justificación las redacta el
equipo y las revisa el tutor. No hay ronda de práctica con comprobación de acuerdo: no cabe en la sesión.

### 5.1 Criterios de la propuesta

| Criterio de la propuesta | Ítem | Unidad |
| :--- | :--- | :--- |
| Alineación con el objetivo de aprendizaje | 1.1 (indicador) y 2.5 (descriptivo) | Mapa y ficha |
| Claridad del lenguaje | 2.1 (indicador) | Ficha |
| Gradación de dificultad | 1.2a (indicador) y 1.2b (descriptivo) | Mapa con enunciados |

La gradación se juzga en el mapa porque un extracto no muestra la secuencia del camino. La alineación se valora también
en la ficha para cubrir los artefactos que nombra la propuesta.

### 5.2 Recorrido por el portal

Cada experto completa el flujo de la §6.2 de `EVALUATION_PROTOCOL.md` sobre el objetivo que fija la §4.1: crear el plan,
revisar la estructura, aprobarla, materializar, revisar el contenido y aprobar. Usa el portal con el flujo
esqueleto-primero y el modelo vigente. Un experto participa en persona y el otro, probablemente, por videollamada; los
dos usan su propio equipo, con el servicio alojado por el equipo del estudio (`ER-D10`). Un observador registra, por paso:

- resultado: completado sin ayuda, completado con ayuda o no completado;
- tiempo y problemas observados, con su descripción;
- respuesta del experto a «¿Un docente sin formación técnica podría completar este paso sin ayuda?» (Sí, Con dificultad,
  No).

El observador solo ayuda si el experto queda bloqueado, y esa ayuda se registra.

---

## 6. Análisis

El análisis se fija antes de la sesión y lo ejecuta un programa versionado:

1. Por ítem y por experto: distribución, mediana y rango.
2. Por ítem: acuerdo exacto y acuerdo a un punto o menos, con el número de unidades.
3. Media descriptiva de cada dimensión, sobre ambos expertos.
4. **Indicador de RNF-10:** media simple de tres medias: alineación (ítem 1.1), gradación (1.2a) y claridad (2.1). Se
   compara con 4,0 sin intervalo de confianza. Los demás ítems no entran en el indicador.
5. Errores observados: se listan todos y el equipo clasifica cada uno como confirmado o no confirmado, sin cambiar las
   puntuaciones.
6. **Imágenes y video:** decisión, motivo (si lo escribió, solo para las imágenes) y puntuación por imagen, por video y
   por experto, y las notas del observador sobre la figura, sin puntuación. No se generaliza a la frecuencia con que el sistema añade imágenes ni a otros objetivos.
7. **Portal:** lista de problemas por paso, resultado por paso y SUS de cada experto por separado. `RNF-09` se informa
   como **no evaluado con su población objetivo**: no se calcula su tasa de éxito ni se emite un veredicto. Las
   respuestas del cierre sobre el portal (minutos totales, si el tiempo de generación le parece prudente, si el portal
   reduciría el tiempo de preparación y «¿Qué cambiaría primero en el portal?») se informan por experto, tal como se
   respondieron, sin agregarlas ni codificarlas. La del tiempo de preparación es una percepción del experto, no una
   medida.
8. **Comentarios (`RD-22`):** se codifican todos los comentarios libres no vacíos que los expertos escriben en los
   formularios: la descripción del error del ítem 2.6 de las fichas, el motivo bajo la decisión de cada imagen (3.1) y
   las dos preguntas abiertas del cierre sobre el material («¿Hubo algo que le impidiera valorar bien el material?»,
   pregunta 4 de «Para terminar», y «¿Qué cambiaría primero en estos caminos antes de usarlos en clase?», pregunta 5).
   Se codifica también cada nota del observador de la demostración, sea cual sea su elemento (video, figura u otro). No
   se codifican el SUS, la pregunta de cierre sobre el portal ni los problemas por paso del recorrido, que tratan del
   portal y se informan en el punto 7. Cada comentario recibe una categoría (alineación, gradación, claridad, error de
   contenido u otro) y una gravedad (leve: no impide usar el material; moderada: hay que corregirlo antes de usarlo en
   el aula; grave: error de contenido o desalineación que impide usarlo). Los dos autores codifican por separado y
   luego concilian; los desacuerdos se informan como conteos, sin kappa. Un comentario que toca dos categorías se
   codifica en ambas.
9. **Triangulación (`RD-21`):** una tabla por criterio de RNF-10, con filas alineación, gradación y claridad, más una
   fila de errores de contenido que no entra en el indicador. Columnas, sobre los mismos seis caminos: puntuaciones de
   los expertos (ítems de la §5.1), comentarios codificados en el punto 8 (conteo por gravedad), revisión de errores
   confirmados del equipo en la selección de modelos y comprobaciones automáticas (validez y comprobaciones
   deterministas de la clave). Una celda sin fuente aplicable dice «no aplica». La tabla describe si las fuentes
   coinciden o no en cada fila; no combina las fuentes en una puntuación ni cambia el indicador del punto 4. Además:
   a. Entran en la tabla, por su categoría, los comentarios de las fichas y las dos preguntas abiertas del cierre. Los
      comentarios sobre las imágenes y el video y las notas del observador se refieren al camino de demostración y no a
      los seis caminos muestreados: se codifican y se informan en el punto 8, y quedan fuera de la tabla.
   b. No hay un ítem de 1 a 5 para los errores de contenido. En la fila de errores, la columna de expertos informa las
      respuestas Sí o No al ítem 2.6 de las dos fichas, por experto; no es una puntuación y no entra en el indicador. La
      misma observación puede aparecer en esa columna y, por su descripción, en la de comentarios codificados.
   c. Las comprobaciones automáticas llenan solo la fila de errores, con las comprobaciones deterministas de la clave.
      La validez de un camino no es evidencia de alineación, gradación ni claridad, así que no llena ninguna de esas
      filas: se informa una sola vez como nota a la tabla. Un camino de la muestra que una fuente no cubrió se informa
      como «no cubierto», nunca como cero.

**No se calcula ICC ni kappa:** con dos evaluadores, 6 mapas y 2 fichas, los intervalos no serían informativos, y esta
escala ya mostró efecto techo con los autores (`E-18`). No se compara con el juez de `OE1`, que puntuó otras unidades
(nodos y caminos completos). No hay comparación entre modelos, materias ni brazos.

«No puedo valorar» se excluye del ítem y se cuenta. Si un experto no termina, se informa lo recibido y no se imputa
nada. No se excluyen unidades ni expertos después de ver los resultados. Las puntuaciones altas o bajas se informan con
la misma prominencia.

---

## 7. Amenazas a la validez

- **Muestra pequeña:** 2 fichas no representan los 6 caminos. Solo los mapas cubren los 6 objetivos.
- **Una sola materia:** los 6 objetivos de Ciencias Naturales no tienen revisión externa. El resultado no se extiende a
  STEM en general.
- **Versión del prompt:** la muestra usa `node-v3`; el modelo vigente usa una versión posterior del prompt de nodo.
- **Extractos:** claridad, evaluación y disposición para el uso en el aula se valoran sin ver el camino completo. La
  disposición para el uso es un juicio del experto y no mide el tiempo real de revisión de un docente.
- **Perfil:** los expertos no sustituyen a un revisor de la materia, y la adecuación al grado depende de su experiencia
  con estudiantes de 12 a 15 años.
- **Corrección:** el resultado no respalda la corrección del contenido; esta queda en la revisión de errores del equipo
  (`SM-G2`), hecha por los autores.
- **Efecto techo:** puede repetirse. Las anclas y la opción «No puedo valorar» lo reducen, pero no lo eliminan.
- **Sin entrenamiento:** un solo ejemplo no construye un marco común como el de una ronda de práctica.
- **Camino de demostración:** el equipo pidió el video, las ilustraciones y la figura. El camino muestra cómo se ve ese
  contenido cuando un docente lo pide, no cuán a menudo el modelo lo añade por su cuenta ni la calidad de los caminos de
  la muestra. Son dos imágenes del mismo nodo de un solo objetivo, con un intento cada una. El prompt prohíbe texto y números, así
  que se evalúan ilustraciones y no figuras matemáticas rotuladas. El ajuste `quality=low` no es el del cribado `E-17`.
  La aceptación del equipo es una regla, no una revisión.
- **Video de muestra:** lo produjo el compañero a partir de la guía, con una herramienta externa. Muestra lo que un
  docente obtendría siguiendo la guía, no algo que genere el sistema; la herramienta, su versión y la persona que lo
  produce influyen en el resultado. Es un solo video, con el primer resultado de cada escena, y le falta la escena de la
  recta numérica, como se avisa a los expertos.
- **Usabilidad:** los expertos no son la población de `RNF-09`, y su conocimiento técnico puede ocultar problemas que
  tendría un docente sin esa formación. La versión en español del SUS se validó con 88 usuarios de Ciudad de México
  (Sevilla-Gonzalez et al., 2020), no en Ecuador.
- **Orden fijo:** el complemento va siempre después de la parte obligatoria, y las imágenes después del recorrido, de
  modo que la fatiga recae sobre ellas. Al verlas, los expertos ya conocen el portal.
- **Medio distinto entre expertos:** uno revisa en persona y el otro, probablemente, por videollamada (`ER-D10`). El
  observador registra lo mismo, pero por videollamada ve menos de lo que hace el experto y una conexión lenta puede
  alargar los tiempos del recorrido y la reproducción del video.
- **Sin cegado frente al equipo:** los autores conocen el modelo y pueden haber leído partes de los caminos en la
  revisión de errores; por eso la selección de fichas es automática.

---

## 8. Ética y datos

- Consentimiento en la primera pantalla del cuestionario, cuyo texto pasa al anexo F.
- El tutor indicó (2026-11-10) que la actividad no requiere aprobación ética y que el consentimiento no es
  estrictamente necesario. La pantalla de consentimiento se mantiene como buena práctica.
- Los expertos se identifican como `E1` y `E2`. La correspondencia con sus nombres no entra al repositorio, y el
  manuscrito los describe solo por su perfil, como sugirió el tutor.
- No participan estudiantes ni se usan datos de estudiantes.
- Las respuestas se recogen en un formulario de Google por experto, sin nombre ni correo, y se descargan para el análisis.
- Respuestas, fichas, orden de presentación y resúmenes SHA-256 de los caminos fuente van en un directorio nuevo,
  `data/results/expert_review_<fecha>/`, que no se edita después. El camino de demostración, con el registro de su
  preparación, va en `data/results/expert_review_showcase_<fecha>/`.

---

## 9. Decisiones

| ID | Decisión | Propuesta | Responsable |
| :--- | :--- | :--- | :--- |
| `ER-D1` | ¿Los dos ingenieros cuentan como «expertos en educación STEM» (RNF-10, `D-14`)? | **Cerrada (2026-11-10):** sí, los aceptó el tutor, que los propuso y contactó. El manuscrito los anonimiza y declara su perfil y la limitación de la §7. | Tutor |
| `ER-D2` | Redacción del resultado de RNF-10. | **Cerrada (tutor de acuerdo, informado por el autor el 2026-11-15):** se informa la media frente a 4,0 como resultado exploratorio, sin veredicto «cumple». Decisión del autor del 2026-11-09. | Autor + compañero + tutor |
| `ER-D3` | Destino de `C-07`. | **Cerrada (tutor de acuerdo, informado por el autor el 2026-11-15):** se retira; `RQ4.4` y `H3` se informan como no evaluadas. Decisión del autor del 2026-11-05. | Autor + compañero + tutor |
| `ER-D4` | Nivel de evidencia de `T-15` y de la parte de expertos de `E-14`. | **Cerrada (tutor de acuerdo, informado por el autor el 2026-11-15):** decisión del autor del 2026-11-09: el objetivo baja de L3 a L2, y el estadístico de `T-15` pasa de «media, kappa/ICC» a la distribución y el acuerdo por ítem. | Autor + compañero + tutor |
| `ER-D5` | Modelo seleccionado. | **Cerrada (2026-11-06):** la regla de decisión de `OE1` elige GPT6 Luna ([`ADR-016`](../docs/08_adrs/ADR-016-cloud-text-model-selection.md), aceptado por el autor; ratificación del tutor pendiente). | Equipo |
| `ER-D6` | Alcance por materia. | **Cerrada (2026-11-10, tutor):** solo Matemática; se aparta de `D-18` para este estudio. | Autor + compañero + tutor |
| `ER-D7` | Usabilidad. | **Cerrada (2026-11-10, tutor).** Recorrido con los dos expertos (autor, 2026-11-08). El tutor indicó que no es estrictamente necesario, pero sirve también como evidencia de `OE3` (implementación del prototipo). Acordado por el tutor sobre la propuesta del autor (2026-11-09): `RNF-09` se informa como no evaluado con su población objetivo; `C-10` se reformula a L2 (en un recorrido exploratorio, dos expertos recorrieron el flujo del portal e identificaron problemas por paso; no se mide la tasa de éxito de docentes sin formación técnica); `T-16` pasa a 2 expertos, y `D-05` deja de exigir 5 a 8 docentes. | Autor + compañero + tutor |
| `ER-D8` | Imágenes. | **Cerrada (el tutor la aceptó, informado por el autor el 2026-11-15).** Decisión del autor del 2026-11-11: las imágenes se ven en el portal, en un camino de demostración preparado por el equipo (§4.3; `CD-1` a `CD-11` del plan), y reemplazan a I1–I4. **Ampliado por el autor (2026-11-11):** se añade un video de muestra producido por el autor a partir de la guía, que el portal reproduce (ADR-021) y los expertos valoran con 3.3 y 3.4 (`CD-13` a `CD-17`). Se mantiene `quality=low` y la diferencia con `E-17` se declara en la §7. Antes (2026-11-08): bloque en el formulario con las cuatro imágenes de primer intento I1–I4. | Autor + tutor |
| `ER-D9` | Duración de la sesión. | **Cerrada (2026-11-10, tutor):** unos 48 minutos; la versión de 40 de la §5 se usa si la prueba de `ER-R6` supera el tiempo aprobado. **Actualizada:** el tutor aceptó los unos 52 minutos de la §5, con el video (informado por el autor el 2026-11-15). La prueba de `ER-R6` no superó ningún tiempo y se usa la sesión completa. | Tutor |
| `ER-D10` | Medio de la sesión y equipo. | **Decidida por el autor (2026-11-15):** un experto se reúne en persona con el equipo el lunes 2026-11-16 y usa su propio portátil, con el enlace público de `PLAN-expert-review-deployment.md`; el otro participará probablemente por videollamada (Zoom), en fecha por fijar, también con su propio equipo y el enlace público. El protocolo no cambia con la elección: el observador registra lo mismo en ambos medios; la diferencia de medio va en la §7. | Tutor + equipo |

---

## 10. Prerrequisitos para congelar

| ID | Prerrequisito | Estado |
| :--- | :--- | :--- |
| `ER-R1` | Revisión de errores completa y `ER-D5` cerrada. | Cumplido (2026-11-06): 25 de 25 casos decididos en `hoja_revision.csv` (commit `34f760f`), 13 errores confirmados ([puntuación](../data/results/error_review_2026-11-04_analysis/README.md)); `ER-D5` cerrada. |
| `ER-R2` | Aprobación escrita del tutor y del compañero para la v2.0 de `EVALUATION_PROTOCOL.md` y este protocolo. | Cumplido (2026-11-10): el tutor aprobó el protocolo con los ajustes del compañero, que este incorporó en la v0.5. `ER-D2`, `ER-D3`, `ER-D4` y `ER-D8`, que quedaron pendientes ese día, se cerraron con el acuerdo del tutor (informado por el autor el 2026-11-15). |
| `ER-R3` | Programa de selección y de análisis, con pruebas. | Cumplido (2026-11-08): `scripts/expert_review.py` (`build` y `analyze`, con pruebas) y `scripts/build_expert_review_images.py`. Desde el 2026-11-14 el programa tiene `build`, `coding-sheet` y `analyze`, con pruebas, e implementa los puntos 8 y 9 de la §6. Se comprobó sobre el banco real viendo solo conteos; el material no se construye en `data/` hasta congelar. |
| `ER-R4` | Texto de consentimiento y respuesta sobre aprobación ética. | Cumplido (2026-11-10): no se requiere aprobación ética; se mantiene el consentimiento del cuestionario (§8). |
| `ER-R5` | Formularios de Google probados con el material de `build --trial`, ajeno a la muestra; guía del observador, ejemplo puntuado y texto del SUS adaptado con su fuente. El material real se construye una sola vez después de congelar y los formularios se regeneran sin cambiar el programa. | Cumplido (2026-11-15). Desde el 2026-11-09: `scripts/expert_review_forms.py` genera los formularios y convierte las respuestas; formularios de prueba creados en Google; [guía del observador](EXPERT_REVIEW_OBSERVER_GUIDE.md) y [ejemplo puntuado](EXPERT_REVIEW_FORM_TEXTS.json); texto del SUS tomado sin cambios de [Sevilla-Gonzalez et al., 2020](https://doi.org/10.2196/21161) (apéndice multimedia 2), con afirmaciones, anclas e instrucción cotejadas con el apéndice el 2026-11-10. Los formularios se comprobaron en los ensayos de `ER-R6` (2026-11-15), que llevaron a corregir la tarea del recorrido y el formato de los mapas. El tutor revisó el ejemplo puntuado (informado por el autor el 2026-11-15). |
| `ER-R6` | Prueba cronometrada de la sesión completa con el compañero sobre material de otra repetición, ajena a la muestra. Comprueba en especial los 9 minutos de la parte 1, estimados para 12 ítems antes de pasar a 18 en la v0.5, y los 7 de la parte 3 en el portal (imágenes y video, v0.9). Si supera el tiempo aprobado en `ER-D9`, se recorta el complemento según la §5 antes de congelar. | Cumplido (2026-11-15), con una diferencia: la hizo el autor solo, sin el compañero ni un observador. Tres ensayos con material de prueba. Los dos primeros (sesión `ensayo-2026-11-15`) no tuvieron tiempos por parte: unos 25 minutos hasta las imágenes, con imágenes equivocadas en el formulario, y 35 minutos el segundo, que no creó un camino en el portal. El tercero (sesión `ensayo-2026-11-15-c`, formularios corregidos, camino creado desde cero) se cronometró por parte: inicio 2 min (previsto 5), parte 1 4 min (9), parte 2 3 min 30 s (12), parte 4 4 min 7 s (15; 1 min hasta la estructura, 47 s de revisión y aprobación, 1 min 4 s de materialización y 1 min 16 s de revisión y publicación), parte 3 3 min 30 s (7) y cierre 1 min 30 s (4): 18 min 37 s en total. Ninguna parte supera su tiempo, tampoco las partes 1 y 3, así que no se recorta el complemento. Los tiempos son de quien conoce el material y el portal, en su tercer ensayo y sin las preguntas del observador: son un mínimo, no una estimación de lo que tardará un experto, y la estimación de la §5 no cambia. |
| `ER-R7` | Camino de demostración preparado y exportado (§4.3), con el video de muestra subido, y `ER-D8` cerrada. | Cumplido (2026-11-15): camino exportado con el video de muestra el 2026-11-11 (`expert_review_showcase_2026-11-11_video`), cargado en dos sesiones y visto en la vista del estudiante (fase 4 del plan); `ER-D8` cerrada (informado por el autor el 2026-11-15). I1–I4 (2026-11-08) quedan como prueba anterior. |

---

## 11. Registro de desviaciones

| Fecha | Versión | Cambio | Motivo | ¿Antes de recolectar? |
| :--- | :--- | :--- | :--- | :--- |
| 2026-11-05 | 0.1 | Borrador inicial. | Tiempo disponible de los expertos, indicado por el tutor. | Sí |
| 2026-11-07 | 0.2 | §9 y §10: `ER-D5` cerrada y `ER-R1` cumplido. | La revisión de errores se cerró el 2026-11-06 y la regla de `OE1` eligió GPT6 Luna (`ADR-016`). Ninguna regla cambia. | Sí |
| 2026-11-08 | 0.3 | Solo Matemática (6 mapas y 2 fichas, sin el tope de 2 800 palabras); enunciados en los mapas; ítem de alineación en las fichas; bloque de imágenes; recorrido por el portal y SUS con los mismos expertos; `ER-D6` a `ER-D9` y `ER-R7`. | La propuesta solo exige la rúbrica de expertos y no es posible reunir docentes no técnicos. El autor prefiere una sola sesión y centrarla en una materia. Los mapas no permitían juzgar la gradación entre nodos del mismo nivel de Bloom. | Sí |
| 2026-11-08 | 0.3 | §4.1, paso 3: la evaluación se elige entre las que tienen explicación o ejemplo resuelto en su nodo o en uno anterior. | Aclara un caso que la regla no resolvía: una evaluación sin ese material no puede formar una ficha. Detectado al programar la regla, sin leer los candidatos. | Sí |
| 2026-11-09 | 0.4 | §9: `ER-D2`, `ER-D4`, `ER-D7` y `ER-D9` con la posición del autor. El análisis de la §6 no cambia. | Decisiones del autor, pendientes del compañero y del tutor. | Sí |
| 2026-11-09 | 0.4 | §10: `ER-R5` se prueba con material ajeno a la muestra y el material real se carga después de congelar. | `ER-R5` pedía el material real antes de congelar y `ER-R3` impide construirlo hasta entonces. | Sí |
| 2026-11-09 | 0.4 | §4.2, §8 y §10, y consentimiento del cuestionario: las respuestas se recogen en Google Forms y el material se muestra como texto plano. | Decisión del autor sobre el medio del cuestionario. El consentimiento ya no puede decir que las respuestas se conservan localmente. | Sí |
| 2026-11-09 | 0.4 | §5 y §7: el cierre usa la versión en español del SUS de Sevilla-Gonzalez et al. (2020), sin cambios en sus afirmaciones. | `ER-R5` pedía el texto con su fuente. Dice «herramienta», así que no hace falta adaptarlo; la instrucción indica que se refiere al portal. | Sí |
| 2026-11-10 | 0.5 | Cuestionario v0.4: cada valor de 1 a 5 de cada escala tiene su descripción (antes solo 1, 3 y 5); se reescriben las anclas de 1.1, 2.1 a 2.4 y 3.2; 2.4 pasa a «Disposición para el uso en el aula»; 1.2 se divide en 1.2a (progresión cognitiva) y 1.2b (correspondencia de los niveles declarados). §5, §5.1 y §6: 3 ítems por mapa y el indicador de RNF-10 usa 1.2a; 1.2b es descriptivo. | Revisión del autor del instrumento: las anclas intermedias sin descripción y un ítem que juntaba dos juicios (progresión y niveles) dificultaban puntuar. Las anclas 2 y 4 de 2.5 las redactó el equipo con el mismo criterio que 1.1 y quedan para revisión del tutor, como el ejemplo puntuado. | Sí |
| 2026-11-10 | 0.5 | Cuestionario v0.4: 3.1 tiene cuatro opciones (`ACEPTAR`, `ACEPTAR_CON_AJUSTES`, `REEMPLAZAR`, `QUITAR`); el perfil separa formación académica y pedagógica, y enseñar de diseñar materiales, y pregunta por el currículo con cinco niveles; la descripción del error solo se abre al responder «Sí»; el consentimiento ya no menciona compensación; la indicación de no comprobar datos se limita a lo que está fuera de la experticia; la instrucción del SUS es la del apéndice de la fuente. | Revisión del autor del instrumento. La §6.6 informa la decisión por imagen sin agregarla, así que la opción nueva no cambia el análisis. | Sí |
| 2026-11-11 | 0.6 | Cuestionario v0.5: las anclas de 1.2b cuentan los niveles que no corresponden (5 ninguno, 4 uno, 3 dos, 2 tres o más con alguno correcto, 1 todos). §7: «carga de corrección» pasa a «disposición para el uso en el aula». §10: `ER-R6` comprueba en especial los 9 minutos de la parte 1. | Las anclas de la v0.4 se solapaban: en un mapa de 4 nodos, dos niveles erróneos cabían en 3 y en 4. Los seis mapas tienen 4 o 5 nodos. La §7 conservaba el nombre anterior de 2.4. La parte 1 pasó de 12 a 18 ítems sin cambiar su tiempo; el autor prefirió comprobarlo en la prueba cronometrada antes que reestimarlo. | Sí |
| 2026-11-11 | 0.6 | §8, §9 y §10: se registran las decisiones del tutor del 2026-11-10 (`ER-D1`, `ER-D6`, `ER-D7` con `OE3`, `ER-D9`, `ER-R2`, `ER-R4`); se abre `ER-D10` (medio de la sesión y equipo); §5.2 deja de fijar el equipo. | Reunión con el tutor, informada por el autor. `ER-D2` a `ER-D4` y `ER-D8` no se trataron y siguen pendientes. | Sí |
| 2026-11-11 | 0.7 | §1, §4, §4.2, §4.3, §5, §6.6, §7, §8, `ER-D8` y `ER-R7`: las imágenes se ven en el portal, en un camino de demostración del objetivo M.4.1.18 preparado por el equipo con acciones de docente, y reemplazan a I1–I4; se muestran también una guía de video y una figura, sin puntuarlas; la parte 3 pasa después del recorrido; la sesión pasa de unos 48 a unos 50 minutos. | Idea del equipo: valorar las imágenes como aparecen en la plataforma y no sueltas en el formulario. Cambio posterior a la aprobación de `ER-R2`: requiere la conformidad del tutor, que se pide con `ER-D8`. | Sí |
| 2026-11-11 | 0.8 | §4, §4.3, §5 y §7: el camino de demostración tiene 2 imágenes, no 3 o más; la parte 3 tiene 4 ítems; `ER-R7` en parte. | Resultado de la preparación: ningún nodo cumplía la regla del guion para pedir una tercera imagen, y `CD-9` manda usar lo obtenido y declararlo. | Sí |
| 2026-11-11 | 0.9 | §1, §4, §4.3, §5, §6.6, §7, `ER-D8` y `ER-R7`: se añade un video de muestra del nodo 2, producido por el autor y el compañero en Google Flow con la guía rehecha a 30 s y editado en Flow según la guía (`CD-19` a `CD-23`), reproducido en el portal y valorado con 3.3 y 3.4; la parte 3 pasa a 6 ítems y 7 minutos, y la sesión a unos 52. | Decisión del autor: que los expertos vean un video hecho con la guía, como lo vería el estudiante. Requiere ADR-021 (originalmente ADR-019) y la conformidad del tutor con `ER-D8`. | Sí |
| 2026-11-11 | 0.9 | §4.3 y texto de la parte 3 del cuestionario y de los formularios: guía final de 30 s (`CD-22`) y video producido por el autor y el compañero, editado en Flow según la guía (`CD-23`). | Decisiones del autor durante la preparación del video. | Sí |
| 2026-11-11 | 0.9 | §4.3: resultado de la producción del video (24 s en 4 tramos, escena 6 omitida, voz de las escenas 1 a 3 cambiada al español en Flow) y semilla con el video. | Fase 3b del plan: registro de la producción. | Sí |
| 2026-11-11 | 0.9 | Cuestionario v0.8 y formularios: la presentación de la parte 3 dice que el video no incluye la escena de la recta numérica. §10: `ER-R6` con los 7 minutos de la parte 3 y `ER-R7` con la semilla del video. | Decisión del autor: el texto del recurso promete la recta numérica y los expertos valoran el video frente al propósito del nodo. | Sí |
| 2026-11-11 | 0.9 | `ER-D10` en parte, §5.2 y §7: un experto en persona el 2026-11-16 y el otro probablemente por videollamada; nueva amenaza por el medio distinto; el video lo produjo el compañero, sin la escena de la recta numérica. | Disponibilidad de los expertos informada por el autor. | Sí |
| 2026-11-13 | 0.10 | Cuestionario v0.9, que integra la v0.6 de la rama `feature/expert-review-deployment` (2026-11-11, numerada allí como protocolo v0.7): bajo cada 3.1, una pregunta opcional sobre qué cambiaría o por qué reemplazaría o eliminaría la imagen, que se guarda como comentario de 3.1 y el análisis informa por imagen (§6.6); en el cierre, tras los minutos totales, una pregunta sobre si el tiempo que tardó el portal en generar el contenido le parece prudente y otra sobre si el portal ayudaría a un docente a reducir el tiempo que dedica a preparar sus materiales. | Propuesta del autor: la decisión sobre la imagen no decía qué la motivaba, y el recorrido no recogía la opinión del experto sobre la espera de la generación ni sobre el ahorro de tiempo. Ninguna entra en el indicador de RNF-10, y la del ahorro es una percepción del experto: no mide el tiempo real de preparación de un docente. | Sí |
| 2026-11-13 | 0.11 | §6, puntos 8 y 9: codificación de los comentarios con categoría y gravedad, por dos autores, y tabla de triangulación por criterio de RNF-10 con cuatro fuentes. | Decisiones `RD-22` y `RD-21` del autor (`PLAN-decisiones-redaccion.md`, en `main`); se fijan antes de la primera sesión. | Sí |
| 2026-11-14 | 0.12 | §6, puntos 8 y 9: se fijan qué comentarios se codifican (todos los libres de los formularios y todas las notas del observador, no el SUS ni lo del portal), cuáles entran en la tabla de triangulación (fichas y preguntas de cierre sobre el material), cómo se informa la fila de errores (respuestas al ítem 2.6, sin puntuación) y que las comprobaciones automáticas llenan solo esa fila. `ER-R3`: el programa implementa los puntos 8 y 9. | Decisiones del autor del 2026-11-14 al implementar los puntos 8 y 9; se fijan antes de la primera sesión. | Sí |
| 2026-11-15 | 0.13 | §6, punto 7: las respuestas del cierre sobre el portal (minutos totales, tiempo de generación, ahorro de tiempo y qué cambiaría en el portal) se informan por experto, tal como se respondieron. §2 (`RE3`) y §4 nombran el video, que la v0.9 añadió sin actualizar esos textos. Cuestionario v0.10 y formularios: el tiempo estimado pasa de 48 a 52 minutos, como la §5; la presentación nombra el video; la 2.4 dice solo Matemática. | Revisión de coherencia antes de la primera sesión: la v0.10 añadió las preguntas de tiempo sin decir cómo se informan, y el formulario anunciaba 48 minutos cuando la §5 estima 52. No cambia ningún ítem, escala ni regla de análisis de las partes 1 a 3. | Sí |
| 2026-11-15 | 0.13 | Formularios y cuestionario v0.10: la tarea del recorrido (parte 4) se presenta con los nombres y el orden de los campos del asistente del portal (área, grado, destreza del currículo oficial con su código, objetivo de aprendizaje y nivel cognitivo meta a elección del experto). El objetivo de la tarea y la regla de la §4.1 no cambian. | Ensayo del autor del 2026-11-15 con material de prueba: la tarea daba «Objetivo», «Grado y materia» y «Destreza», pero el asistente pide buscar la destreza en el currículo oficial y no tiene un campo con ese texto, lo que confundía antes de empezar el paso. | Sí |
| 2026-11-15 | 0.13 | Formularios: en los mapas (parte 1), el enunciado de cada nodo va en un solo párrafo y una línea en blanco separa los nodos. Las palabras del enunciado no cambian. | Mismo ensayo: los saltos de línea del enunciado hacían que su última frase pareciera el comienzo del nodo siguiente. | Sí |
| 2026-11-15 | 0.13 | §9 y §10: `ER-D2`, `ER-D3`, `ER-D4` y `ER-D8` cerradas con el acuerdo del tutor; `ER-D9` pasa a unos 52 minutos; `ER-D10` decidida (cada experto usa su propio equipo); §5.2 lo recoge; `ER-R6` y `ER-R7` cumplidos. | Acuerdos del tutor (informado por el autor el 2026-11-15) y tercer ensayo cronometrado. Ninguna regla de selección ni de análisis cambia. | Sí |
| 2026-11-15 | 1.0 | Congelación. El material real se construye una sola vez con `expert_review.py build` y los formularios reales se generan de él. | Decisiones de la §9 cerradas y prerrequisitos de la §10 cumplidos; decisión del autor. La congelación no la revisó el compañero antes de la primera sesión. | Sí |
| 2026-11-16 | 1.0 | Sesión de `E1`, presencial y en el equipo del experto: los dos primeros arranques del servicio (`e1-2026-11-16` y `e1-2026-11-16-b`) fallaron por el túnel y quedaron sin respuestas; la sesión se hizo con un almacenamiento nuevo (`e1-2026-11-16-c`), sin caídas del túnel. | En el primero, la red del lugar no resolvió `api.trycloudflare.com` y el script mostró esa dirección como la del experto; en el segundo, el túnel se cerró 8 veces en 10 minutos y respondió 530, y un segundo `cloudflared` en el mismo puerto lo restableció. No cambia el material, los formularios ni el análisis. | No |
| 2026-11-16 | 1.0 | Sesión de `E1`, paso `aprobar` (§5.1): el experto eligió un video al crear el camino, y la aprobación quedó bloqueada (409) porque el artefacto de video no tenía el video final subido; el borrador `606b66a2` quedó en `PENDING_REVIEW`. El paso termina, como fija la guía del observador (§4), cuando el portal muestra los motivos; se registra sin `segundos` porque no se cronometró. | Regla de gobierno del portal, no falla del servicio: solo se aprueba un camino cuyos videos tienen su material final (RF-24). La tarea del recorrido no preveía ese caso. No cambia el material, los formularios ni el análisis. | No |
| 2026-11-21 | 1.0 | `expert_review_serve.sh`: la dirección del experto ya no puede ser `api.trycloudflare.com`, y si `cloudflared` no obtiene un túnel el script se detiene con el motivo en lugar de esperar. Para `E2`, si la aprobación se bloquea por un video sin material final, se procede como con `E1`: el paso termina cuando el portal muestra el motivo, se cronometra y se anota en `problemas` si el experto lo entendió. | Error del script en la sesión de `E1` (§11, fila del 2026-11-16). Comprobado con los registros del túnel de `e1-2026-11-16` (rechaza) y `e1-2026-11-16-c` (devuelve la dirección real). Decisión del autor de no cambiar la tarea entre expertos. No cambia el material, los formularios ni el análisis. | No |
| 2026-11-16 | 1.0 | Sesión de `E1`: se grabó en audio con el consentimiento del experto (según el autor), aunque la guía del observador no prevé grabar; al responder el cierre del formulario, el autor preguntó de palabra cuánto tiempo le tomaba antes preparar sus materiales, una pregunta que no está en el cuestionario. Solo ese intercambio (46:39–47:15) se transcribió, y el audio no entra al repositorio (fragmento, con el SHA-256 del audio). Registrada el 2026-11-24. | Iniciativa de los autores durante la sesión; el anexo F del manuscrito decía que no se graba. El intercambio no entra en el análisis de la §6: es un dato descriptivo de `D-23` del plan de evidencia. No cambia el material, los formularios ni el análisis. | No |
| 2026-12-01 | 1.0 | `E2` responde a distancia, sin sesión ni observador, en una versión de su formulario enviada por correo: inicio, partes 1 y 2 en el orden de `E2` de `orden.json`, parte 3 al final del formulario y las preguntas 4 y 5 de «Para terminar». Se quitan el recorrido (parte 4), el SUS y las preguntas 1, 2, 3 y 6 del cierre, que tratan del portal. En la parte 3, `E2` no ve el portal: cada imagen se muestra a tamaño completo con el título del nodo, el tipo de recurso y el texto del recurso tal como lo ve el estudiante, con la posición de la imagen marcada; el video se ve con un enlace al mismo archivo (SHA-256 `ea0be218…`), con el título del nodo y el texto del recurso de video. No hay notas del observador sobre la figura. | `E2` no tiene tiempo para una sesión y aceptó responder por correo (informado por el autor; Kevin y el tutor están al tanto). El recorrido y el SUS necesitan observador y uso del portal, así que no se piden. Las partes 1 y 2, las obligatorias de la §5, no cambian. | Sí |
| 2026-12-01 | 1.0 | Se suma un tercer experto, `E3`, con una sesión completa como la de `E1` (presencial, unos 52 minutos), pero en el equipo del autor (`expert_review_serve.sh --local`) y no en el suyo (`ER-D10`), con el código congelado de la rama `feature/expert-review-showcase` (`cd0346b`). Su formulario es una copia del de `E1` y recibe el orden de mapas y fichas de `E1`. Su perfil se registra con el cuestionario, como el de los otros dos. | Respaldo conseguido por el equipo ante la respuesta a distancia de `E2` (decisión del autor). El orden de `E1` permite copiar el formulario sin generar uno nuevo el mismo día. | Sí |
| 2026-12-01 | 1.0 | §6 con tres expertos, fijado antes de recibir respuestas de `E2` y `E3`: (a) entran todos los expertos que respondan y ninguno se excluye después; (b) las medias por dimensión y el indicador de RNF-10 (punto 4) se calculan sobre todos los expertos que puntuaron el ítem; (c) el acuerdo exacto y a un punto o menos (punto 2) se informa por cada par de expertos (`E1`–`E2`, `E1`–`E3`, `E2`–`E3`); (d) los pasos del recorrido y el SUS (punto 7) se informan para `E1` y `E3`, y para `E2` como «no aplica», sin imputar; (e) la parte 3 se informa por experto, indicando que `E2` la vio fuera del portal; (f) la codificación de comentarios (punto 8) y la tabla de triangulación (punto 9) incluyen a los tres; (g) el programa de análisis se ajusta para aceptar a `E3` (con el orden de `E1`) y el formulario reducido de `E2` antes de leer sus respuestas. | Consecuencia de las dos filas anteriores; decisión del autor. | Sí |
| 2026-12-01 | 1.0 | `CB-D7`: la pregunta de tiempo que se hizo de palabra a `E1` se añade como pregunta opcional al final de los formularios de `E2` y `E3`, con este texto: «Sin herramientas de inteligencia artificial, ¿cuánto tiempo le toma (o le tomaba) preparar sus materiales de clase? Indique, si puede, qué material y qué cantidad». No entra en el análisis de la §6: es un dato descriptivo de `D-23` del plan de evidencia, como la respuesta de `E1`. | Decisión del autor: dejar la respuesta por escrito. Se declara que `E1` la recibió de palabra y con otras palabras. | Sí |
| 2026-12-01 | 1.0 | Sesión de `E3` (`e3-2026-12-01`, `--local`): por el tiempo del experto, el camino de demostración no se cargó en el portal y la parte 3 se respondió en el formulario. A la copia del formulario de `E1` se le añadieron las descripciones de la parte 3 del formulario a distancia de `E2` (nodo, recurso y texto del recurso de cada imagen) y el video, por el mismo enlace de Drive que el de `E2` (confirmado por el autor el 2026-12-02); no hay notas del observador sobre la figura, que `E3` no vio. Así, `E2` y `E3` vieron las imágenes y el video fuera del portal, y solo `E1` dentro de él. El análisis la informa por experto con esa indicación, como fija la fila del 2026-12-01 sobre la §6 (e). | Tiempo disponible del experto (informado por el autor). No cambia los ítems de la parte 3 ni el análisis. | No |
| 2026-12-01 | 1.0 | Sesión de `E3`: se grabó la pantalla con el consentimiento del experto (según el autor); la guía del observador no prevé grabar. La grabación no entra al repositorio (dato personal). Los registros del observador (`portal.csv` y notas) se llenan después de la sesión. En el registro del servicio, la aprobación del borrador devolvió 409 tres veces, como con `E1`; el paso se trata como fija la fila del 2026-11-21. | Decisión de los autores durante la sesión. No cambia el material, los formularios ni el análisis. | No |
| 2026-12-02 | 1.0 | Corte para el formulario de `E2`: 2026-12-03, 23:59 (hora de Ecuador), según la marca de tiempo de Google Forms. Si `E2` envía antes del corte, el análisis de la §6 se hace con `E1`, `E2` y `E3`, como fija la fila del 2026-12-01 sobre la §6. Si no, la revisión se cierra con `E1` y `E3`: las medias y el indicador de RNF-10 se calculan sobre los dos, el acuerdo se informa para el par `E1`–`E3` y `E2` se declara invitado sin respuesta, sin imputar. Una respuesta de `E2` posterior al corte no entra en el análisis; solo se anota en el registro de respuestas que llegó después. | Decisión del autor con el acuerdo del tutor (informado por el autor el 2026-12-02), por la fecha de entrega del manuscrito. Se fija antes de recibir respuesta de `E2` y antes de ejecutar `expert_review.py analyze` sobre `E1` y `E3`. Con dos expertos se cumple el diseño congelado en la v1.0 (§3), aunque solo `E1` fue propuesto por el tutor. | Sí |
| 2026-12-03 | 1.0 | Análisis provisional antes del corte de `E2`: `convert`, `coding-sheet` y `analyze` se ejecutan con `E1` y `E3` el 2026-12-03 por la tarde, antes de las 23:59, en [`expert_review_analisis_2026-12-03`](../data/results/expert_review_analisis_2026-12-03/README.md), y el manuscrito (6.4, 6.5 y los pasajes que dependían de `E2`) se escribe con `E2` sin respuesta, con marcas `% PROVISIONAL`. Si `E2` envía antes del corte, ese análisis se reemplaza por uno con los tres en un directorio nuevo y el manuscrito se rehace con él; si no, el análisis con `E1` y `E3` queda como definitivo, sin volver a ejecutarse. No cambia ninguna regla de la fila del 2026-12-02 ni ningún dato de `E1` o `E3`; `E2` responde por su cuenta y no conoce estos resultados. | Decisión del autor (2026-12-03): el manuscrito se envía ese día al reporte antiplagio. | No (`E1` y `E3` ya recolectados; `E2` aún podía responder) |
| 2026-12-03 | 1.0 | Corrección de la fila del 2026-11-16: la sesión de `E1` se hizo en un portátil de los autores, no en el equipo del experto que preveía `ER-D10`. El servicio se publicó por el túnel, como registra esa fila; `E3` también usó un portátil de los autores, con el servicio local (`--local`). | Confirmado por el autor el 2026-12-03 al revisar el capítulo 3; la fila original se conserva. Los tiempos por paso siguen sin compararse entre `E1` y `E3`, por la diferencia de red. No cambia el material, los formularios ni el análisis. | No |
| 2026-12-03 | 1.0 | Corrección de los README de `expert_review_e1_fragmento_tiempo_2026-11-24` y `expert_review_respuestas_2026-11-16`: en las dos sesiones se grabaron la pantalla y el audio, con el consentimiento de cada experto. De la grabación de `E1` solo se transcribió el fragmento registrado, y la de `E3` completó `portal.csv`. | Los README registraban solo el audio de `E1` y la pantalla de `E3`; no se editan porque `data/` es evidencia de solo lectura. No cambia el material, los formularios ni el análisis. | No |

---

## 12. Cambios derivados al aprobarse

Se aplican después de `ER-R2`, no antes:

- `MANUSCRIPT_EVIDENCE_PLAN.md`: `C-07`, `C-10`, `E-14`, `E-17`, `G-02`, `G-03`, `T-15`, `T-16`, `D-05`, `D-14`, `D-18`,
  las secciones 6.4 y 6.5 y la nota sobre el juez; una entrada nueva para las imágenes.
- `PLAN-validity.md`: la mitad 2 de `V-07`, que este protocolo sustituye, y `V-03`, que se cierra sin línea base.
- Manuscrito: `sec:met_expertos` del capítulo 3 (incluida la comparación con el juez que se retira), `sec:met_usabilidad`
  y su fila en la tabla de instrumentos, amenazas a la validez, capítulo 6, anexos B, C y F. El método del recorrido por
  el portal necesita una fuente verificada antes de citarse.
- Requisitos y trazabilidad: la nota de `RNF-09` como no evaluado con su población objetivo.

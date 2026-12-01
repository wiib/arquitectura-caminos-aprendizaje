# Guía del Observador de la Revisión con Expertos

> **Borrador v0.4 (2026-11-15), para revisión del equipo y del tutor.** Guía de las partes 4 y 3 del
> [protocolo de revisión breve](EXPERT_REVIEW_PROTOCOL.md) (§4.3, §5.2, `ER-R5`), que se hacen en ese orden. Los
> expertos no ven este documento.

## 1. Objetivo

El observador registra, paso por paso, cómo un experto recorre el portal docente con el flujo esqueleto-primero. El
resultado alimenta `RE4`. No mide si un docente sin formación técnica completaría las tareas: `RNF-09` se informa como no
evaluado con su población objetivo. Después del recorrido, carga el camino de demostración y anota los comentarios del
experto sobre la figura (§7).

## 2. Preparación

El servicio y el portal corren en el equipo del autor y se arrancan con un solo guion, desde la versión del código que
se congela con el protocolo (hoy, la rama `feature/expert-review-showcase`). Los comandos se ejecutan desde
`prototypes/reference_implementation/`.

### 2.1 El día anterior

- [ ] El límite de gasto del proyecto de OpenAI está activo (`DP-6` del
      plan de despliegue). Con `--public` es la única protección de la clave.
- [ ] `prototypes/reference_implementation/.env` tiene el grupo completo de OpenAI, de modo que el servicio use el modelo
      vigente (`ADR-016`), y `OPENAI_IMAGE_MODEL` con el valor del adaptador de imágenes.
- [ ] Recorrido de comprobación completo en una sesión propia (`scripts/expert_review_serve.sh --session
      comprobacion-<fecha> --local`), con los seis pasos de la §4 y, al terminar, la carga de la semilla (§7) y la
      reproducción del video con sonido. Comprueba también que la clave no ha caducado. Hace llamadas de pago.
- [ ] Están creados los formularios de Google de `E1` y `E2`, y se sabe cuál corresponde a cada experto: el orden de
      mapas y fichas de `E2` es el inverso del de `E1`.
- [ ] Está decidido si la sesión es la de 52 minutos o la de 40 (§6).

### 2.2 Antes de que llegue el experto

- [ ] Sesión nueva, con almacenamiento vacío. El nombre no se puede repetir:

      ```bash
      scripts/expert_review_serve.sh --session e1-<fecha> --public   # el experto usa su propio equipo
      scripts/expert_review_serve.sh --session e1-<fecha> --local    # el experto usa el equipo del autor
      ```

      El guion compila el portal con el flujo esqueleto-primero, impide que el equipo se suspenda y, con `--public`,
      muestra la dirección que se entrega al experto. Esa dirección cambia en cada sesión y solo se comparte con él.
- [ ] El portal abre en el equipo que usará el experto: navegador actual, ventana de 1280 px de ancho o más, y sonido o
      auriculares para el video.
- [ ] La lista de caminos está vacía.
- [ ] El experto entra con el identificador que el portal propone, `docente.demo`, sin cambiarlo. Con otro
      identificador no verá el camino de demostración de la parte 3 (`CD-11` del
      plan).
- [ ] Está abierto el formulario del experto, y a mano la tarea: el campo `tarea_portal` de `material.json`, que el
      formulario muestra en la parte 4 con los campos del asistente (área, grado, destreza con su código y objetivo).
- [ ] Están abiertas una copia de `plantilla_portal.csv` y otra de `notas_demostracion.csv`, y hay un cronómetro.
- [ ] Está preparado, sin ejecutarlo, el comando que carga el camino de demostración (§7). No se carga antes del
      recorrido.

Cada recorrido hace llamadas reales y de pago a un modelo. Como referencia, tres caminos de `node-v4` costaron entre
USD 0,004 y 0,007 cada uno y tardaron entre 53 y 86 segundos (`E-23`, medido con el arnés y no con el portal).

### 2.3 Sesión por videollamada

- La sesión se arranca con `--public` y la dirección se envía al experto al empezar la parte 4, no antes.
- El experto comparte su pantalla completa durante las partes 4 y 3, para que el observador vea el portal y tome los
  tiempos. El formulario lo responde en su equipo; no hace falta que lo muestre.
- El video de la parte 3 se reproduce en el equipo del experto: basta con que él lo oiga.
- Una conexión lenta alarga los tiempos. Si la espera se debe a la red y no al portal, se anota en `problemas`.

### 2.4 Si el servicio o el túnel se caen

El guion detiene la sesión completa cuando uno de sus procesos termina, y no admite reutilizar el nombre. Se arranca
otra sesión con un nombre nuevo (`e1-<fecha>-b`), con `--public` se entrega la dirección nueva, y el recorrido se retoma
desde `crear_plan`: lo que el experto había hecho no se conserva. El tiempo perdido y la causa se anotan en `problemas`,
como falla técnica, y en el registro de desviaciones del protocolo.

## 3. Reglas durante la sesión

- El observador no explica la interfaz ni anticipa el paso siguiente.
- **Ayuda:** solo si el experto la pide o si pasa 2 minutos sin avanzar. Se da la mínima que le permita continuar y se
  describe en `problemas`. Ese paso queda como `CON_AYUDA`.
- No se mencionan el modelo, el proveedor, los prompts ni los tokens.
- Si el experto pregunta por la calidad del contenido, se responde: «Valórelo como lo haría con cualquier borrador».
- El experto elige el nivel cognitivo meta en el asistente, porque la tarea no lo fija.
- Si la generación falla por una causa técnica, se usa **Reintentar los nodos pendientes** o, si falló la creación de la
  estructura, se pulsa de nuevo **Crear estructura del camino**. El tiempo perdido y la causa se anotan en `problemas`. Una
  falla técnica no cuenta como dificultad del experto.

Texto para empezar:

> «Ahora usará el portal con el que un docente prepara un camino de aprendizaje. Trabaje como lo haría por su cuenta y
> diga en voz alta lo que le resulte confuso. Estamos evaluando el portal, no a usted. Recibirá ayuda solo si se queda sin
> poder continuar.»

## 4. Pasos

El tiempo se detiene al terminar el paso, antes de hacer la pregunta.

| `paso` | Empieza cuando | Termina cuando |
| :--- | :--- | :--- |
| `crear_plan` | El experto abre **Crear camino**. | Aparece la revisión de estructura. |
| `revisar_estructura` | Aparece la revisión de estructura. | Pulsa **Aprobar estructura**. |
| `aprobar_estructura` | Pulsa **Aprobar estructura**. | La aprobación se confirma y se habilita **Generar contenido**. |
| `materializar` | Pulsa **Generar contenido**. | Aparece el enlace **Revisar el contenido**. |
| `revisar_contenido` | Abre **Revisar el contenido**. | Pulsa **Aprobar y publicar**. |
| `aprobar` | Pulsa **Aprobar y publicar**. | El portal muestra el borrador aprobado o los motivos que lo impiden. |

Los pasos `crear_plan` y `materializar` incluyen la espera de la generación. Si la espera domina el tiempo del paso, se
indica en `problemas`.

Al terminar cada paso se pregunta:

> «¿Un docente sin formación técnica podría completar este paso sin ayuda? Sí, con dificultad o no. ¿Qué le costaría?»

## 5. Registro

Una fila por experto y paso en `plantilla_portal.csv`:

| Columna | Valores |
| :--- | :--- |
| `experto` | `E1` o `E2`. |
| `paso` | Los seis de la §4. |
| `resultado` | `SIN_AYUDA`, `CON_AYUDA` o `NO_COMPLETADO`. |
| `segundos` | Duración del paso, en segundos. |
| `docente_podria` | `SI`, `CON_DIFICULTAD` o `NO`. |
| `problemas` | Problemas observados, ayuda dada, espera o falla técnica, y lo que el experto dijo que le costaría a un docente. |

Un paso que no se alcanzó queda como `NO_COMPLETADO`, con el motivo en `problemas`. No se imputa nada.

## 6. Tiempo

La parte dura unos 15 minutos, dentro de una sesión de unos 52. Si se usa la versión de 40 minutos (§5 del protocolo,
`ER-D9`), el experto revisa el contenido de un
solo nodo, en la parte 3 solo valora las imágenes y el video, y se omite el SUS. La decisión se toma antes de la sesión, no durante
ella.

Al terminar, el observador carga el camino de demostración (§7) y el experto vuelve al formulario, en la parte 3.

## 7. Parte 3: camino de demostración

1. Con el recorrido terminado, el observador carga la semilla en la sesión, desde otra terminal y sin detener el
   servicio:

   ```bash
   scripts/expert_review_seed.sh --session e1-<fecha> \
     --seed ../../data/results/expert_review_showcase_2026-11-11_video
   ```

   Después pide al experto que vuelva a la lista de caminos y la recargue. El borrador de potencias de números
   racionales aparece junto al que creó el experto.
2. El experto abre el borrador, recorre los nodos en orden y mira la vista del estudiante. Responde la parte 3 en el
   formulario, imagen por imagen, y después el video, que reproduce completo en el nodo 2 antes de responder.
3. El observador no explica las imágenes, el video ni la figura. Si el experto pregunta, se responde: «Valórelo como lo
   haría con cualquier borrador». No hace falta usar los botones del portal; si el experto los usa, no se registra.
4. El observador anota en `notas_demostracion.csv`, una fila por comentario: `experto` (`E1` o `E2`), `elemento`
   (`VIDEO`, `FIGURA` u `OTRO`) y `comentario`, con lo que el experto dijo en voz alta sobre el video, la figura o el
   camino. Estas notas no se puntúan; el video se valora en el formulario. Después de las sesiones, cada nota se lista
   con los comentarios del formulario (`expert_review.py coding-sheet`) y los dos autores la codifican con categoría y
   gravedad ([protocolo](EXPERT_REVIEW_PROTOCOL.md), §6, punto 8), así que cada fila debe ser un solo comentario.

La parte dura unos 7 minutos. Al terminar, el experto continúa con la página «Para terminar».

## 8. Al terminar la sesión

1. Cuando el experto envía el formulario, se detiene la sesión con Ctrl+C. Con `--public`, la dirección deja de
   funcionar. El almacenamiento y los registros quedan en `~/expert_review_sessions/<sesión>/`.
2. Se guardan las filas de `plantilla_portal.csv` y de `notas_demostracion.csv` con el código del experto. Las de `E2`
   se añaden a los mismos archivos: el análisis lee un solo archivo de cada tipo.
3. Se descargan las respuestas del formulario como CSV (`E1.csv` o `E2.csv`).
4. Se anota lo que se apartó de esta guía (falla técnica, versión de 40 minutos, medio de la sesión) para el registro
   de desviaciones del protocolo (§11).
5. No se comenta con el segundo experto nada de la primera sesión. El análisis se ejecuta cuando están las dos:
   `expert_review_forms.py convert` pide los dos archivos de respuestas, y después siguen `coding-sheet` y `analyze`
   ([protocolo](EXPERT_REVIEW_PROTOCOL.md), §6).

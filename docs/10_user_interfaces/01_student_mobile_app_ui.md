# Especificación de Interfaz: App Móvil del Estudiante (VP-01 / Edge Móvil)

Este documento define las pantallas, flujos, estados y reglas de interacción de la **App Móvil Educativa** (contenedor `mobile_ui`, Android 10+, Kotlin + Jetpack Compose) utilizada por estudiantes de **EGB Superior (12 a 15 años)** en zonas rurales o de recursos limitados (STK-02). Concreta en la capa de presentación los requisitos RF-08 a RF-21, RF-26, RF-27 y los atributos RNF-01, RNF-06, RNF-07 y RNF-14.

> **Principio rector de la interfaz:** *la app nunca hace esperar ni hace sentir mal al estudiante.* Todo lo esencial funciona sin conexión, la retroalimentación aparece de inmediato (plantilla en < 200 ms; reformulación local en segundo plano con tope de 8 s según [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)) y el lenguaje evita la culpa ("todavía no", en lugar de "incorrecto").

---

## 1. Perfil del Usuario y Restricciones de Diseño

| Restricción | Implicación en la interfaz |
| :--- | :--- |
| Edad 12 a 15 años, lectura en desarrollo | Frases cortas (≤ 20 palabras), vocabulario de EGB, iconografía con etiqueta de texto, nunca solo ícono |
| Teléfonos de 2 GB a 6 GB de RAM, pantallas de 5" a 6.5" (360 × 640 dp mínimo) | Diseño de una columna, sin animaciones costosas, listas perezosas (`LazyColumn`), imágenes ≤ 720p |
| Conectividad escasa o nula | Toda pantalla tiene un estado "sin conexión" válido; la red solo es necesaria en Sincronización (E-09) y Descarga del modelo (E-10) |
| Uso compartido del teléfono en la familia | Sesión con seudónimo y PIN opcional de 4 dígitos; ningún dato personal visible en pantalla de bloqueo ni notificaciones (RNF-14) |
| Luz solar directa, batería limitada | Contraste mínimo 4.5:1 (WCAG AA), tema oscuro disponible, modo ahorro que desactiva la IA local |
| Accesibilidad | Áreas táctiles ≥ 48 × 48 dp, texto base 16 sp escalable hasta 200 %, compatibilidad con TalkBack (`contentDescription` en todo control) |

---

## 2. Mapa de Navegación

```mermaid
flowchart TD
    E01["E-01 Bienvenida y vinculación"] --> E02["E-02 Inicio: Mis caminos"]
    E02 --> E03["E-03 Mapa del camino"]
    E03 --> E04["E-04 Lección (visor de artefactos)"]
    E04 --> E05["E-05 Actividad / Evaluación formativa"]
    E05 --> E06["E-06 Retroalimentación"]
    E06 -->|Reintentar| E05
    E06 -->|Avance / Aceleración| E07["E-07 Nodo completado"]
    E06 -->|Remediación| E04
    E07 --> E03
    E02 --> E08["E-08 Mi progreso"]
    E02 --> E09["E-09 Sincronización y descargas"]
    E02 --> E10["E-10 Ajustes"]
    E10 --> E11["E-11 Diagnóstico del dispositivo (oculto)"]
```

La barra de navegación inferior tiene **tres destinos**: *Aprender* (E-02/E-03), *Mi progreso* (E-08) y *Más* (E-09, E-10). Durante una actividad (E-05/E-06) la barra se oculta para mantener el foco.

---

## 3. Catálogo de Pantallas

### E-01 Bienvenida y vinculación (primer uso)
**Objetivo:** vincular el dispositivo a la clase del docente sin pedir datos personales.

| Elemento | Detalle |
| :--- | :--- |
| Código de clase | Campo de 6 caracteres que entrega el docente (D-03). Validación en línea si hay red; si no, se guarda y se valida en la primera sincronización |
| Apodo | Seudónimo libre (≤ 15 caracteres), con la ayuda «Inventa un apodo; no escribas tu nombre real.» ([ADR-022](../08_adrs/ADR-022-proteccion-de-datos-del-menor.md)). El servidor solo conoce un identificador seudonimizado |
| PIN opcional | 4 dígitos, para teléfonos compartidos |
| Perfilado de hardware | Se ejecuta en segundo plano (RF-18) mientras el estudiante completa el formulario; no muestra resultados técnicos |
| Primera descarga | Si hay red, descarga los bundles asignados con barra de progreso y verificación SHA-256 (RF-14). Si no hay red, muestra "Pide a tu docente que te comparta el contenido cuando tengas internet" |
| Estado en el prototipo | Pide el apodo y el código de clase; no hay PIN. Con red, el código se valida con `GET /api/v1/sync/classes/{class_code}` y se muestra el nombre del curso; sin red, se guarda y se valida al sincronizar. El servidor recibe un `client_id` aleatorio guardado en el teléfono, nunca el apodo. Al guardar el código con red, la sincronización automática en primer plano (`AutoSyncPolicy`, `CM-D11`) descarga los caminos asignados; también está disponible «Sincronizar ahora» (E-09). |

### E-02 Inicio: Mis caminos
**Objetivo:** retomar el aprendizaje en un toque.

- **Tarjeta "Continuar"** destacada con el nodo actual, asignatura y porcentaje del camino.
- **Lista de caminos instalados** (`installed_bundle`): título, asignatura (color + ícono), grado, progreso, versión. Insignia "Nuevo" si llegó en la última sincronización.
- **Indicador de conexión** en la barra superior: `Sin conexión · 12 avances por enviar` o `Sincronizado hace 2 h`. Nunca bloquea la navegación.
- **Estado vacío:** ilustración + "Todavía no tienes caminos. Conéctate a internet y toca Sincronizar".
- **Estado en el prototipo:** los caminos instalados aparecen en Cursos como unidades con la etiqueta «De tu docente», delante de las unidades de ejercicios del protocolo del teléfono; cada camino guarda su propio avance. El índice es la tabla `installed_bundle` de `edge_local.db` (SQLite, columnas de [03_offline_sync_model.md](../03_data_model/03_offline_sync_model.md) §4.1). El camino de ejemplo de `assets` solo aparece en la compilación de depuración o si se activa en Diagnóstico (RNF-15). Faltan la tarjeta «Continuar», la insignia «Nuevo» y el indicador de conexión.

### E-03 Mapa del camino (grafo DAG)
**Objetivo:** mostrar el recorrido como un sendero comprensible, no como un grafo técnico.

| Estado del nodo | Representación |
| :--- | :--- |
| Completado | Círculo relleno con ✓ y nivel de dominio en estrellas (1 a 3) |
| Actual | Círculo con anillo animado (una sola vez) y botón "Empezar" |
| Bloqueado (prerrequisito) | Candado gris, texto "Completa el paso anterior" |
| Refuerzo (`REMEDIATION`) inyectado | Nodo lateral color ámbar con etiqueta "Refuerzo", se inserta bajo el nodo que lo originó (RF-16b) |
| Atajo (`ACCELERATION`) | Nodo violeta con etiqueta "Desafío"; el sendero muestra el salto (RF-16c) |
| Punto de control (`CHECKPOINT`) | Bandera |

El nivel de Bloom se muestra con verbos para el estudiante ("Recordar", "Aplicar"...), no con el código. El orden se calcula en el dispositivo (RF-17); la pantalla solo refleja el estado de `graph_traversal`.

### E-04 Lección (visor de artefactos)
**Objetivo:** consumir los artefactos del nodo en orden.

- **Carrusel horizontal paginado** con indicador de pasos (p. ej. "2 de 4").
- **Plantillas por tipo de artefacto:**
  - `THEORETICAL_EXPLANATION`: texto con fórmulas renderizadas (subconjunto LaTeX → texto enriquecido local, sin web).
  - `CONTEXTUAL_ANALOGY`: tarjeta ilustrada con encabezado "Imagina que…".
  - `WORKED_EXAMPLE`: pasos numerados que se revelan uno a uno ("Ver siguiente paso").
  - `VIDEO_LESSON`: reproductor local (ExoPlayer) del archivo `media/` del bundle; sin streaming.
  - `PRACTICE_EXERCISE` / `FORMATIVE_ASSESSMENT`: botón "Resolver" que abre E-05.
- **Cuerpo por bloques (ADR-014):** si el artefacto trae `blocks`, la app dibuja cada parte en su orden: texto (el enunciado en negrita; «Error frecuente» en una tarjeta ámbar), pasos numerados con su resultado, la gráfica cartesiana, la recta numérica (puntos, intervalos y saltos), la simulación (Newton o flotación, con controles solo para los parámetros que el docente deja mover) y el diagrama de bloques, y la imagen de un espacio `MEDIA` (ADR-015) tomada del propio paquete (`media/`, sin conexión), solo si su tamaño y su SHA-256 coinciden con `manifest.json` → `media_assets`; si no la encuentra, si no coincide o si el espacio es de video, muestra una tarjeta con el texto alternativo, que también es la descripción de la imagen para lectores de pantalla. En el prototipo, las imágenes se leen del `.bundle` instalado (`LocalBundleMedia`); el camino de ejemplo de `assets` no trae imágenes y muestra la tarjeta. La pregunta se presenta en E-05.
- **Nodo sin pregunta:** los caminos que genera el servidor pueden tener nodos de solo lectura (explicación, analogía, ejemplo resuelto). La lección termina con **Continuar**, que avanza por la arista de prerrequisito como tras un acierto; un refuerzo de solo lectura vuelve a su nodo de origen (`GraphNavigator.advanceWithoutAssessment`). Un bloque de clase desconocida se omite sin avisar al estudiante. Sin `blocks`, se muestran `text_content` y `rich_content` como antes.
- **Origen del material:** no se muestra al estudiante (el campo `origin` es para el docente).
- **Leer en voz alta:** botón opcional con TTS del sistema (offline si el paquete de voz está instalado).

### E-05 Actividad / Evaluación formativa
**Objetivo:** responder con el mínimo de fricción y con andamiaje.

| Zona | Comportamiento |
| :--- | :--- |
| Enunciado | `question_prompt` de la rúbrica; tamaño 18 sp |
| Opciones | 2 a 5 tarjetas seleccionables de ancho completo (radio), con letra A–E |
| Pistas | Botón "Necesito una pista" que revela `hints` de una en una; muestra "Pista 1 de 2". Cada pista usada se registra (`hints_used`) y alimenta el modelo de decisión (RF-27) |
| Botón Comprobar | Habilitado al seleccionar; evalúa localmente contra la rúbrica (RF-11) en < 10 ms |
| Temporizador | No visible (evita ansiedad); el tiempo se mide internamente para `time_spent_seconds` |

### E-06 Retroalimentación
**Objetivo:** entregar retroalimentación inmediata, precisa y empática, y comunicar la decisión del motor de adaptación.

**Secuencia de presentación (alineada con RNF-01 y RNF-07):**
1. **t = 0 ms:** aparece la hoja inferior con el resultado (✓ "¡Lo lograste!" verde, o "Todavía no" ámbar; nunca rojo intenso ni ✗).
2. **Modo determinista:** el texto de la plantilla interpolada aparece completo de inmediato.
3. **Modo inteligente (EDGE):** el texto de la plantilla interpolada aparece completo de inmediato, igual que en el modo determinista, y la reformulación se genera en segundo plano. Si termina dentro de 8 s y supera los guardrails, reemplaza a la plantilla con una transición suave; si no, la plantilla queda sin aviso (R-GD04, [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)). El estudiante nunca ve texto que no haya pasado los guardrails ni espera frente a un marcador de carga. Hasta 2026-11-07 esta secuencia mostraba un marcador de carga y *streaming*, con la plantilla solo a los 2.5 s.
4. **Decisión del motor:** franja inferior con la siguiente acción:
   - Avance: "Siguiente paso: *Despeje con fracciones*" → **Continuar**.
   - Remediación: "Vamos a reforzar *operaciones inversas* con un ejemplo" → **Ver refuerzo**.
   - Aceleración: "¡Vas muy bien! Puedes saltar al desafío" → **Aceptar desafío** / Seguir el camino normal.
   - Reintento permitido: **Intentar de nuevo**.
5. **Explicación pedagógica** (`pedagogical_explanation`) disponible en un plegable "¿Por qué?".
6. **Ayuda del modelo (extensión experimental, fuera de la arquitectura entregada — [ADR-020](../08_adrs/ADR-020-correccion-de-la-resolucion-por-el-modelo-del-servidor.md), `RA-02`):** implementada en el prototipo y no evaluada; no forma parte de la arquitectura defendida porque envía texto generado por el servidor sin revisión humana previa (`ADR-006`, `RNF-15`). El manuscrito la describe como extensión experimental.
7. **Reformulación en el servidor (regla 7 de [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)):** con internet, si el modelo local no está listo o su reformulación no se acepta, la plantilla se queda en pantalla y la app pide su reformulación al servidor; el texto la reemplaza solo si llega dentro de los 8 s y pasa los guardrails. El estudiante no hace nada.

**Etiqueta de procedencia:** un ícono discreto indica cómo se produjo el texto (`feedback_source`) solo cuando el modo *Diagnóstico* está activado (E-11), para la validación experimental; en uso normal no se muestra para no distraer.

### E-07 Nodo completado
Tarjeta de logro con estrellas (dominio `M_c` → 1 a 3 estrellas: < 0.5, 0.5–0.8, > 0.8), concepto dominado y botón "Volver al camino". Sin rankings entre compañeros.

### E-08 Mi progreso
- Lista de conceptos (`concept_key` con nombre legible) con barra de dominio y estado: *Aprendiendo*, *Casi lo tienes*, *Dominado*.
- Racha de días de estudio (motivación intrínseca, sin penalizar días perdidos).
- Sin porcentajes de error ni comparación con otros estudiantes (bienestar del menor).
- **Estado en el prototipo:** el progreso de sesión se mantiene en memoria (`UiState`) y `SharedPreferences`; no existe persistencia SQLite del perfil cognitivo ni envío *upstream* (`05_prototype_realization.md` §3).

### E-09 Sincronización y descargas
| Elemento | Detalle |
| :--- | :--- |
| Estado | Último sync, eventos pendientes en `sync_outbox`, bundles nuevos disponibles |
| Botón "Sincronizar ahora" | Ejecuta upstream y downstream (RF-14); se recomienda solo con Wi-Fi para bundles > 50 MB |
| Lista de descargas | Por bundle: tamaño, progreso, "Verificado ✓" tras SHA-256; error → "Se reintentará automáticamente" |
| Espacio | Barra de almacenamiento usado por bundles y por el modelo local |
| Estado en el prototipo | Se abre desde la tarjeta de sincronización de Cursos o desde Configuración. La app sincroniza sola mientras está a la vista (al abrirla, al volver el internet, al guardar el código o el servidor y cada 15 minutos; solo con código de clase; PLAN-consumo-material.md, CM-D11) y avisa solo cuando llegan caminos nuevos. Si llegan durante una actividad, E-04 muestra «Tu docente actualizó este camino. Sal de la actividad para recibir la nueva versión.» con «Salir y actualizar», y el camino se actualiza cuando el estudiante sale. No sincroniza con la app cerrada: es una desviación del agente con Android WorkManager de la vista de contenedores. Muestra el código de clase (con el curso vinculado), la fecha de la última sincronización, el estado de la sincronización automática, «Sincronizar ahora» como opción, el resultado por camino («Verificado ✓» o «No se instaló» con el motivo) y los caminos instalados con su versión. Solo hace la parte descendente (`POST /api/v1/sync/downstream` con `class_code` y la descarga del `.bundle`); no hay bandeja de salida, progreso ni barra de espacio. La URL del servidor se cambia en Configuración; la compilación de depuración admite HTTP sin cifrar y la de entrega exige HTTPS (CM-D5, CM-D6) |

### E-10 Ajustes
- Apariencia: tamaño de letra, tema claro/oscuro/alto contraste.
- **Ayuda inteligente en el teléfono** (interruptor): visible solo si el perfilador determinó que el dispositivo cumple los umbrales (RF-19). Estados: *No disponible en este teléfono* · *Requiere descargar 2.6 GB (solo Wi-Fi)* · *Descargando 43 %* · *Activa* · *Pausada por batería baja*.
- Modo ahorro de batería: fuerza el modo determinista (`intelligent_enabled = false`).
- Sincronización: caminos instalados, dirección del servidor y **código de clase**. Cambiar el código vincula el
  teléfono a otro curso sin cerrar sesión: con red se valida en el momento y se muestra el curso; sin red, se
  guarda y se valida en la próxima sincronización (como en E-01). Los caminos del curso anterior se conservan.
- Cambiar PIN, cerrar sesión (los avances no sincronizados se conservan y se advierten).

### E-11 Diagnóstico del dispositivo (oculto, para investigación — STK-04)
Se activa tocando 7 veces la versión de la app. Muestra el resultado del perfilador (RAM total/disponible, ABI, almacenamiento), backend del modelo (CPU/GPU), métricas por inferencia (TTFT, tiempo total, tokens/s, RAM pico, guardrails), y permite **exportar CSV** para la validación experimental de viabilidad (Objetivo específico 1).

---

## 4. Estados Transversales

| Estado | Comportamiento de UI |
| :--- | :--- |
| Sin conexión | Banda superior neutra (no alarmante) solo en E-02 y E-09; el resto de pantallas no cambia |
| Modelo local cargándose | No bloquea nada; la primera retroalimentación inteligente usa plantilla si el motor aún no está listo |
| Presión de memoria / OOM (RF-21) | Conmutación silenciosa a plantilla; se registra el evento; el interruptor de E-10 pasa a "Pausada" |
| Bundle corrupto (SHA no coincide) | El bundle no se instala; mensaje en E-09 y reintento automático. En el prototipo se verifica la suma del paquete y la de cada archivo de `manifest.json` → `file_checksums`; la instalación es atómica y conserva la versión anterior; el paquete rechazado se vuelve a pedir en la siguiente sincronización automática o con «Sincronizar ahora» |
| Error inesperado | Pantalla amable con "Volver al inicio"; los datos del intento ya están persistidos (Room) |

---

## 5. Microcopia Pedagógica (reglas de redacción)

1. Hablar en segunda persona y en presente: "Revisa el signo al pasar el 4".
2. Errores como oportunidades: "Todavía no", "Casi", "Probemos otra forma".
3. Prohibido: "mal", "incorrecto", "fallaste", comparaciones con otros. (Coincide con la lista R-GD03 de los guardrails.)
4. Toda retroalimentación termina con una acción o pregunta guía.

---

## 6. Componentes de Diseño (Design System móvil)

| Componente | Uso | Notas Compose |
| :--- | :--- | :--- |
| `PathNode` | Nodos del mapa (E-03) | Estados: done, current, locked, remediation, acceleration, checkpoint |
| `ArtifactCard` | Visor E-04 | Variante por `artifact_type` |
| `OptionTile` | Opciones de respuesta | Seleccionable, 56 dp de alto mínimo |
| `HintButton` | Pistas progresivas | Contador de pistas |
| `FeedbackSheet` | E-06 | `ModalBottomSheet`; variantes success / retry / remediation / acceleration |
| `MasteryBar` / `MasteryStars` | E-07, E-08 | Escala amigable, nunca numérica para el estudiante |
| `SyncStatusChip` | Barra superior | offline / pendientes / sincronizado |

**Paleta por asignatura:** Matemática azul, Física naranja, Química verde azulado, Ciencias Naturales verde, Tecnología violeta. Colores de estado: éxito verde, "todavía no" ámbar (nunca rojo), refuerzo ámbar claro, desafío violeta.

---

## 7. Trazabilidad Pantalla ↔ Requisito

| Pantalla | Requisitos |
| :--- | :--- |
| E-01 | RF-14, RF-18, RNF-14 |
| E-02 | RF-08, RF-13, RF-14 |
| E-03 | RF-08, RF-15, RF-16, RF-17 |
| E-04 | RF-08, RF-23 (material manual / video) |
| E-05 | RF-11, RF-12 |
| E-06 | RF-09, RF-10, RF-16, RF-20, RF-21, RF-25, RF-26, RF-27, RNF-01, RNF-07, RNF-14 |
| E-07, E-08 | RF-12, RF-15 |
| E-09 | RF-14, RNF-08 |
| E-10 | RF-18, RF-19, RF-27 (desactivación) |
| E-11 | RF-18, RNF-01, RNF-03 (medición experimental) |

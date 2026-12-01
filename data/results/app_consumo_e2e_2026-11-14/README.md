# Prueba de extremo a extremo: del portal docente a la app (F5)

- **Fecha:** 2026-11-14.
- **Plan:** `PLAN-consumo-material.md`, fase F5.
- **Pregunta:** ¿un camino aprobado por el docente y asignado a un curso llega a la app del estudiante tras vincularse
  con el código de clase, se verifica, se instala y se puede recorrer?
- **Resultado:** sí, con los alcances de la sección 5. La prueba encontró un fallo de la app (los nodos de solo lectura
  se veían en blanco), que se corrigió antes de completar el recorrido.

## 1. Entorno

| Elemento | Valor |
| :--- | :--- |
| Servidor | Servicio de referencia (`uvicorn`) en `127.0.0.1:8000`, rama `feature/app-consumo-material` sobre `47472dc`, con almacenamiento temporal fuera del repositorio (variables `*_STORAGE_DIR`). Sin `.env`: no se hizo ninguna llamada a un LLM. |
| Dispositivo | Emulador Android `Budget-1-POCO_C85` (Android 14, API 34), sin ventana. La app llega al servidor por `http://10.0.2.2:8000`, la URL por omisión de la compilación de depuración. |
| App | `ec.edu.ucuenca.tesis.edge` 0.1.0 (`versionCode` 1, `minSdk` 28, `targetSdk` 36), compilación de depuración con la corrección de la sección 4. |
| Camino | `bundle_node_v5_smoke.json`: el camino de inecuaciones en Q generado con node-v5 en `node_v5_smoke_2026-11-07` (4 nodos, 7 artefactos, sin imágenes). |

## 2. Pasos

1. **Borrador.** `tools/sembrar_borrador_prueba.py docente.demo` cargó el camino como borrador `PENDING_REVIEW`
   (`draft_id a3656111-3bf1-4298-a3ac-9b9960cfb3d0`, `bundle_id df9433e8-a25c-4db6-b91f-16e65fe4ad7a`). Así se evita
   generar uno nuevo con un LLM de pago.
2. **Aprobación.** `POST /api/v1/drafts/{draft_id}/review` con `APPROVE`, como `docente.demo`, que es la misma ruta que
   usa el portal. El servidor empaquetó la versión 1 (SHA-256 del `.bundle`:
   `c1b6647d4a7271b4fd513efa2385161a6bfc7420f692ede60395d048da9390f0`).
3. **Curso.** `POST /api/v1/courses` creó «9no A – Matemática (prueba F5)» con el código `E5ZYD8`.
   `PUT /api/v1/courses/{course_id}/bundles/{bundle_id}` le asignó el camino. El estado final está en
   [`curso.json`](curso.json).
4. **Ingreso.** En la app, apodo y código de clase (`01_ingreso`, `02_ingreso_completo`). Cursos muestra
   «Vinculado a 9no A – Matemática (prueba F5)» (`03_cursos_vinculado`).
5. **Sincronización.** «Sincronizar ahora» (`04_sincronizacion_antes`). La app pidió `sync/downstream` con el
   código, descargó el `.bundle`, comprobó la suma y lo instaló: «Verificado ✓» y «Recibiste 1 camino nuevo»
   (`05_sincronizacion_verificado`). Una segunda sincronización respondió «Ya tienes todos tus caminos» y no descargó
   nada (`06_segunda_sincronizacion`).
6. **Unidades.** El camino aparece primero, con la etiqueta «De tu docente», delante de las unidades de ejercicios
   del protocolo del teléfono (`07_cursos_con_camino`, `08_unidades`).
7. **Recorrido.** El grafo muestra los 4 pasos con el primero como actual (`09_grafo`). El nodo 1 solo tiene lecturas.
   Se leen hasta el final y se toca «Continuar» (`10_nodo_lectura_inicio`, `10_nodo_lectura_final`). El grafo marca el
   paso 1 como hecho y el 2 como actual (`11_grafo_tras_lectura`). El nodo 2 abre con su ejemplo resuelto
   (`12_nodo2_inicio`) y termina en una pregunta de opción múltiple (`12b_pregunta`). Se eligió la respuesta correcta,
   x ≥ −2, y la app mostró «¡Lo lograste!» con la retroalimentación de plantilla (`13_retroalimentacion`).

Cada captura `NN_*.png` tiene al lado su árbol de interfaz `NN_*.xml` (volcado de `uiautomator`). Las capturas se
tomaron con `tools/ui_adb.py`, que busca los elementos por su texto. `servidor.log` es el registro del
servidor: la aprobación, el curso, la asignación, las validaciones del código, las dos sincronizaciones
(«1 bundles pendientes» y luego «0») y una sola descarga. El registro incluye un reinicio del servidor tras corregir
la app; el almacenamiento se conservó.

## 3. Rutas ejercidas

| Ruta | Quién la llama | Resultado |
| :--- | :--- | :--- |
| `POST /api/v1/drafts/{draft_id}/review` | prueba (en lugar del portal) | 200; versión 1 empaquetada |
| `POST /api/v1/courses` | prueba (en lugar del portal) | 201; código `E5ZYD8` |
| `PUT /api/v1/courses/{course_id}/bundles/{bundle_id}` | prueba (en lugar del portal) | 200 |
| `GET /api/v1/sync/classes/E5ZYD8` | app (validación del código) | 200, cuatro veces |
| `POST /api/v1/sync/downstream` con `class_code` | app | 200; 1 camino pendiente y, la segunda vez, 0 |
| `GET /api/v1/curriculum/bundles/{bundle_id}/download?version=1` | app | 200; una sola descarga |

## 4. Fallo encontrado y corregido

**Síntoma.** Al abrir el nodo 1 del camino la pantalla quedaba en blanco y no había forma de avanzar.

**Causa.** Los caminos de ejercicios de la app traen siempre una pregunta por nodo; la pantalla de actividad y la
navegación suponían que existía. Los caminos que genera el servidor tienen nodos de solo lectura (aquí, una
explicación y una analogía). Sin pregunta no había nada que mostrar debajo de las lecturas ni una decisión de avance.

**Corrección.** La actividad marca los nodos sin pregunta como de solo lectura. La pantalla muestra las lecturas y
un botón «Continuar». `GraphNavigator.advanceWithoutAssessment` avanza por la arista de prerrequisito, como tras un
acierto, completa el camino si no hay salida y, si el nodo es un refuerzo, vuelve a su nodo de origen. Lo cubre
`ReadingNodeTest` (3 pruebas). Tras la corrección: 211 pruebas JVM, 1 omitida, 0 fallos.

## 5. Alcance y límites

- **El portal no se usó con la interfaz.** La aprobación, el curso y la asignación se hicieron con las mismas rutas
  que llama el portal, pero desde la línea de comandos. La pantalla Cursos (D-03) solo tiene sus pruebas automáticas.
- **El camino no se generó en esta prueba.** Es un camino ya generado con node-v5 y cargado como borrador. Generar
  uno nuevo cuesta una llamada a un LLM y no cambia lo que se prueba aquí (el reparto).
- **Sin imágenes.** El paquete no trae `media/`, así que la carga de imágenes desde el `.bundle` solo está probada
  con las pruebas JVM.
- **Rechazos.** Que un paquete alterado se rechace sin perder la versión instalada, y que un camino no asignado al
  curso no llegue, están cubiertos por `BundleStoreTest`, `DownstreamSyncTest` y `test_courses.py`. No se repitieron
  aquí.
- **Recorrido parcial.** Se recorrieron los nodos 1 y 2 de 4. No se probó una respuesta incorrecta ni la
  retroalimentación del modelo en el teléfono.
- **Emulador, no teléfono.** La red del emulador (`10.0.2.2`) no reproduce la de un aula.
- **Detalle visto, sin corregir.** La retroalimentación escribe el concepto en minúsculas («resolución algebraica de
  inecuaciones en q») porque la app pasa `activity.title.lowercase()` como variable `{concept}`
  (`AppViewModel.kt`). La misma variable entra a las plantillas y al prompt del modelo en el teléfono
  (`BenchmarkRunner.kt`), así que cambiarla queda fuera de esta rama.

## 6. Cómo repetirla

```bash
# 1. Servidor con almacenamiento temporal (sin .env)
export DRAFTS_STORAGE_DIR=$TMP/e2e/drafts BUNDLES_STORAGE_DIR=$TMP/e2e/bundles MATERIALS_STORAGE_DIR=$TMP/e2e/materials \
       PLANS_STORAGE_DIR=$TMP/e2e/plans MEDIA_STORAGE_DIR=$TMP/e2e/media COURSES_STORAGE_DIR=$TMP/e2e/courses
cd prototypes/reference_implementation && ../../.venv/bin/uvicorn src.cloud_generation_service.main:app --port 8000

# 2. Borrador, aprobación, curso y asignación (identidad del docente en la cabecera X-User-Id)
.venv/bin/python prototypes/edge_feedback_prototype/android/tools/sembrar_borrador_prueba.py docente.demo
# POST /api/v1/drafts/{draft_id}/review, POST /api/v1/courses, PUT /api/v1/courses/{course_id}/bundles/{bundle_id}

# 3. App de depuración en el emulador; ingreso con el código y sincronización desde Cursos
cd prototypes/edge_feedback_prototype/android && ./gradlew installDebug
python -I tools/ui_adb.py --adb <adb> --out <carpeta> "tap:Sincronizar ahora" "wait:Verificado" shot:sync
```

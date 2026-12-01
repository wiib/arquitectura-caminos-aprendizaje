# Sincronización automática en un teléfono real (Realme 7)

- **Fecha:** 2026-11-21, de 17:27 a 17:37.
- **Plan:** `PLAN-consumo-material.md`, F8 y
  decisión CM-D11.
- **Pregunta:** ¿la app recibe los caminos del docente sin que el estudiante toque «Sincronizar ahora», y qué pasa si
  llega una versión nueva mientras está en una actividad?
- **Resultado:** sí, con la app a la vista. El camino llegó al guardar el código, al volver a la app tras un rato en
  segundo plano y al recuperar internet. La versión 2 llegó durante una actividad: la app avisó, pidió salir y la
  instaló al salir. En segundo plano la app no hizo ninguna petición: con la app cerrada no se sincroniza
  (desviación del agente con Android WorkManager de la vista de contenedores, ver sección 4).

## 1. Entorno

| Elemento | Valor |
| :--- | :--- |
| Servidor | Servicio de referencia (`uvicorn`) en `127.0.0.1:8000`, rama `feature/sincronizacion-automatica` sobre `9b840c4`, almacenamiento temporal (variables `*_STORAGE_DIR`, que tienen prioridad sobre el `.env`). No se llamó ninguna ruta de generación ni ningún LLM. |
| Teléfono | Realme 7 (`RMX2151`, Android 12) por USB, con `adb reverse tcp:8000 tcp:8000` y la URL `http://127.0.0.1:8000` en Configuración. El teléfono tenía además Wi-Fi y datos móviles: la app solo sincroniza con internet validado. |
| App | `ec.edu.ucuenca.tesis.edge` 0.1.0, compilación de depuración instalada con `./gradlew installDebug` sobre la anterior (se conservaron el perfil, el modelo y los dos caminos de pruebas previas). |
| Caminos | Dos copias de `bundle_node_v5_smoke.json` (4 nodos) sembradas con `tools/sembrar_borrador_prueba.py docente.demo` ([`sembrado.txt`](sembrado.txt)): A `e2f4887c-…` y B `0a935834-…`, aprobadas en versión 1. |
| Curso | «9no A - Matematica (sincronizacion automatica)», código `DDHVPX` ([`curso_inicial.json`](curso_inicial.json)), primero solo con A. |

## 2. Pasos y resultado

Nadie tocó «Sincronizar ahora». El registro del servidor está en [`registro_servidor.txt`](registro_servidor.txt).

| # | Acción | Qué hizo la app | Captura |
| :--- | :--- | :--- | :--- |
| 0 | Guardar la URL local en Configuración. | Intentó sincronizar en el acto con el código que tenía (`GET /sync/classes/D4SYQU` → 404, código de otro servidor); en modo automático no muestra el rechazo. | `01_servidor_local` |
| 1 | Cambiar el código a `DDHVPX` y guardarlo. | Validó el código, sincronizó, descargó A v1, la verificó e instaló: «Recibiste 1 camino nuevo», 3 caminos instalados. | `02_codigo_guardado_camino_recibido` |
| 2 | Asignar B al curso con la app en segundo plano (botón Inicio) por 65 s; volver a abrirla. | En segundo plano, ninguna petición (4 líneas de sincronización antes y después). Al volver: B v1 descargada e instalada, 4 caminos. | `03_vuelve_a_la_app_camino_recibido` |
| 3 | Publicar la versión 2 de A y de B (`POST /drafts/{id}/new-version` y aprobación); con el modo avión activo, abrir el nodo 1 (lectura) de la unidad 4. | Sin internet no sincroniza. | `04_actividad_sin_internet` |
| 4 | Desactivar el modo avión con la actividad abierta. | Descargó A v2 y B v2. En la actividad apareció «Tu docente actualizó este camino. Sal de la actividad para recibir la nueva versión.» con «Salir y actualizar»; el contenido siguió en pantalla. | `05_aviso_en_la_actividad` |
| 5 | Tocar «Salir y actualizar». | Volvió al grafo del camino con la versión nueva y el mensaje «Tus caminos se actualizaron». | `06_salio_camino_actualizado` |
| 6 | Abrir la pantalla de sincronización. | A y B en versión 2; los dos caminos anteriores en versión 1. | `07_versiones_instaladas` |

El mensaje del paso 4 confirma que la unidad abierta era A o B: la app solo dice «actualizó este camino» cuando la
versión nueva es la del camino activo.

## 3. Pruebas automáticas de la misma rama

`./gradlew testDebugUnitTest`: 236 pruebas JVM, 0 fallos, con `AutoSyncPolicyTest` (5: cuándo sincronizar) y
`PathUpdateTest` (2: el avance sobre la versión nueva). `assembleDebug` arma. La misma rama se probó antes en el
emulador `Budget-1-POCO_C85` (ingreso con código, vuelta del segundo plano y modo avión), sin capturas guardadas.

## 4. Límites

- **Desviación de la vista de contenedores.** La figura C4 de contenedores
  ([`02_c4_container_architecture.puml`](../../../docs/diagrams/c4/02_c4_container_architecture.puml)) y la de
  componentes del móvil ([`03_c4_component_mobile_client.puml`](../../../docs/diagrams/c4/03_c4_component_mobile_client.puml))
  ponen la sincronización en un agente con Android WorkManager, que corre aunque la app esté cerrada. El prototipo
  sincroniza solo con la app a la vista (CM-D11): WorkManager sería una dependencia nueva. El paso 2 muestra el efecto:
  un camino asignado con la app en segundo plano espera a que el estudiante la abra.
- Solo sincronización descendente: la ascendente (bandeja de salida) sigue fuera del prototipo.
- Un teléfono, por USB; no se probó la red local ni el túnel. Los caminos son copias del mismo camino, con el mismo
  título.
- No se probó un camino cuya versión nueva elimine el nodo en que está el estudiante; ese caso lo cubre
  `PathUpdateTest`.
- Al terminar se restauraron la URL y el código originales del teléfono; los dos caminos de prueba quedaron
  instalados.

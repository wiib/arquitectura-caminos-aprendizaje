# Continuidad del trabajo sin conexión

29 de diciembre de 2026 · R4 · RF-07, RF-14, RNF-06 y RNF-08

En Python se cumplieron los criterios de los diez componentes en las 30 ejecuciones. Los diez escenarios integrales en Android están bloqueados y se excluyen de ese recuento. RNF-06 y RNF-08 siguen en cumplimiento parcial.

## Resultados por entorno

En cada fila se muestran los tres tiempos de operación en milisegundos, en orden de ejecución. La columna de recuperación muestra el intervalo observado desde el reintento hasta la verificación, incluidos los arranques del receptor en OFF-08. Los tiempos describen el transporte local y el procesamiento del ensayo. El límite operativo de 30 s por repetición solo detecta bloqueos.

| Caso | Resultado en Python | Cumplidas | Operación (ms) | Recuperación (ms) | Android |
|---|---|---|---|---|---|
| OFF-01 | Se leyeron el grafo y el ejercicio del paquete instalado. | 3/3 | 2.488, 2.643, 3.304 | — | Bloqueado (equipo) |
| OFF-02 | Se calificó la respuesta de la muestra y quedó un pendiente. | 3/3 | 34.102, 30.942, 29.957 | — | Bloqueado (equipo) |
| OFF-03 | El fallo inducido en la llamada devolvió la plantilla local. | 3/3 | 0.668, 0.619, 2.525 | — | Bloqueado (equipo) |
| OFF-04 | Al cortar la descarga a los 32 bytes, se conservó la versión 1. | 3/3 | 2.752, 3.283, 2.791 | — | Bloqueado (equipo) |
| OFF-05 | Tras la salida abrupta (17) se recuperó un pendiente. | 3/3 | 3.718, 1.968, 1.599 | — | Bloqueado (equipo y persistencia) |
| OFF-06 | Tras la salida normal (0) se reabrió la base sin cambios de perfil, dominio, intento ni bandeja. | 3/3 | 1.12, 0.996, 1.104 | — | Bloqueado (equipo y persistencia) |
| OFF-07 | Dos intentos pendientes antes de guardar, dos recibidos al reintentar. | 3/3 | 146.69, 140.504, 156.061 | 73.726–77.147 | Bloqueado (equipo y persistencia) |
| OFF-08 | Se descartó el acuse después del guardado. El nuevo proceso recibió el reenvío y quedó una copia. | 3/3 | 3259.129, 3282.737, 3295.021 | 1590.377–1617.171 | Bloqueado (equipo y persistencia) |
| OFF-09 | Se entregaron tres intentos, uno por día simulado. | 3/3 | 195.991, 199.624, 201.338 | 76.53–81.299 | Bloqueado (equipo y persistencia) |
| OFF-10 | Cinco ciclos por repetición con cortes alternos antes y después de guardar. Cinco intentos únicos al final. | 3/3 | 591.521, 555.593, 642.228 | 55.156–81.167 | Bloqueado (equipo y persistencia) |

En OFF-07 a OFF-10 hubo 3 × (2 + 1 + 3 + 5) = 33 intentos previstos. Se tomó la última lectura de cada base independiente para evitar contar varias veces el acumulado de OFF-10. La comparación de identificadores, contenido y pertenencia al perfil dio cero faltantes, duplicados, registros inesperados o alterados y cero pendientes al final de cada ciclo. Los reenvíos no se contaron como intentos nuevos.

## Alcance y límites

El cliente de referencia usó SQLite local y la ruta FastAPI con almacenamiento temporal de [ADR-024](../08_adrs/ADR-024-telemetria-sintetica.md). Los cortes fueron inducidos. OFF-02 usa la muestra del ejercicio tras abrir el paquete. OFF-03 sustituye la llamada al modelo por un fallo de conexión. OFF-05 termina el proceso después de la escritura local. OFF-06 reabre la base en otro proceso sin reiniciar el dispositivo. En OFF-09 se fecharon los intentos en días sucesivos y se representó la reconexión a las 72 horas, sin espera real ni medición de batería.

Faltaron un equipo Android y un emulador. Además, Android carece de persistencia de intentos y de envío de progreso. El [ensayo previo del Realme 7](../../data/results/app_sincronizacion_automatica_2026-11-21/README.md) documenta una lectura en modo avión y la instalación diferida al salir de la actividad tras recuperar la conexión. La [revisión ES-1](04_external_architecture_review.md) evaluó el diseño. Ninguna de las dos fuentes acredita la recuperación del progreso en Android.

## Reproducción

Usar el [protocolo y guion manual](../../thesis/PROTOCOL-continuidad-offline.md) y el [ejecutor](../../prototypes/reference_implementation/scripts/evaluate_offline_continuity.py) desde la raíz del repositorio.

```bash
.venv/bin/python prototypes/reference_implementation/scripts/evaluate_offline_continuity.py
```

El [manifiesto](../../data/results/continuidad_offline_20261229_094211/manifest.json) identifica la base f13eeea y las huellas de los archivos con los cambios locales, Python 3.14.10 y SQLite 3.54.0. El [registro por repetición](../../data/results/continuidad_offline_20261229_094211/results.jsonl) contiene los tiempos y las observaciones. Cada corrida crea un directorio nuevo.

Como comprobación adicional, al iniciar la aplicación en memoria con una sesión ficticia se observó 503 sin almacén, 200 al guardar, 200 al reenviar y 409 al cambiar el cliente. Se verificó una sola fila con el cliente original. Esta comprobación queda fuera de las 30 ejecuciones.

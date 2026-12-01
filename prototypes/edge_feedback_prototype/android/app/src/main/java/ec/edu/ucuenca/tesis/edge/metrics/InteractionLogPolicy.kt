package ec.edu.ucuenca.tesis.edge.metrics

import ec.edu.ucuenca.tesis.edge.BuildConfig

/**
 * Registros CSV del uso normal de la app: `edge_interactivo.csv` (una fila por retroalimentación) y
 * `edge_ayuda_modelo.csv` (cada «Pedir ayuda al modelo»). Guardan datos de aprendizaje del estudiante (actividad, opción,
 * acierto) con el `ANDROID_ID` en `getExternalFilesDir`, que no es almacenamiento interno. Por el punto 3 de ADR-022
 * (decisión CB-D5 de PLAN-cierre-brechas.md), solo la compilación de depuración los escribe; la de entrega no deja datos
 * del estudiante fuera del almacenamiento interno. Las corridas del estudio de viabilidad no pasan por aquí.
 */
object InteractionLogPolicy {
    fun enabled(debugBuild: Boolean = BuildConfig.DEBUG): Boolean = debugBuild
}

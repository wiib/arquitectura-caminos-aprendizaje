package ec.edu.ucuenca.tesis.edge.sync

/**
 * Cuándo la app sincroniza sola, sin que el estudiante toque «Sincronizar ahora» (RF-14 (b), ADR-002;
 * PLAN-consumo-material.md, CM-D11). El `AppViewModel` lo consulta al abrir la app, al volver el internet, al guardar
 * el código de clase o la dirección del servidor y cada [PERIOD_MS] mientras la app sigue abierta.
 *
 * - Solo con la app en primer plano: no hay trabajo en segundo plano (WorkManager sería una dependencia nueva).
 * - Solo con internet validado ([ConnectivityMonitor]).
 * - Solo con código de clase: sin código el servidor devuelve todo lo aprobado (CM-D10), así que esa sincronización
 *   queda para el botón.
 * - No repite si hubo un intento hace menos de [MIN_GAP_MS] (giro de pantalla, red que va y viene), salvo [force],
 *   que se usa cuando el estudiante acaba de cambiar el código o el servidor.
 */
object AutoSyncPolicy {
    /** Cada cuánto se vuelve a preguntar al servidor mientras la app está abierta. */
    const val PERIOD_MS = 15 * 60_000L

    /** Separación mínima entre dos intentos automáticos. */
    const val MIN_GAP_MS = 60_000L

    fun shouldSync(
        foreground: Boolean,
        online: Boolean,
        classCode: String,
        syncing: Boolean,
        lastAttemptMs: Long?,
        nowMs: Long,
        force: Boolean = false,
    ): Boolean {
        if (!foreground || !online || syncing || classCode.isBlank()) return false
        if (force || lastAttemptMs == null) return true
        return nowMs - lastAttemptMs >= MIN_GAP_MS
    }
}

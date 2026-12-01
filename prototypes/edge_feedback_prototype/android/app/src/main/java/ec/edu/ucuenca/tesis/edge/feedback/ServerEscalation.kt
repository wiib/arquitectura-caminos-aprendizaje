package ec.edu.ucuenca.tesis.edge.feedback

/**
 * Cuándo la reformulación escala al servidor (regla 7 de la enmienda de ADR-017; RN-D1 y RN-D10 de
 * PLAN-reformulacion-servidor.md):
 *  - solo en modo inteligente, cuando el modelo local no está listo (STATIC_TEMPLATE_OFFLINE) o su reformulación
 *    falló, venció o no superó los guardrails (STATIC_TEMPLATE_FALLBACK);
 *  - solo con internet, código de clase y servidor configurado.
 * Desde RN-D10 (2026-11-30, decisión del autor) la llamada no se corta al cerrarse la ventana de [WINDOW_MS]: cortarla
 * paga el modelo sin entregar el texto. El texto remoto reemplaza a la plantilla cuando llega, si el estudiante sigue en
 * la misma retroalimentación; [CALL_CEILING_MS] solo protege de una conexión colgada. Si llegó dentro de la ventana
 * queda en el registro ([inWindow]).
 * Con la ayuda inteligente apagada, el ahorro de batería o el modo determinista, la fuente es
 * STATIC_TEMPLATE_DETERMINISTIC y no se escala.
 */
object ServerEscalation {
    /** La ventana del modelo local (R-GD04, ADR-017); para el servidor solo se registra. */
    const val WINDOW_MS = TemplateReformulationRequest.TIMEOUT_MS
    /** Cota de seguridad de la llamada: BACK + NUBE con 30 s cada uno en el servidor, más la red. */
    const val CALL_CEILING_MS = 70_000L

    private val ESCALATES = setOf(FeedbackSource.STATIC_TEMPLATE_OFFLINE, FeedbackSource.STATIC_TEMPLATE_FALLBACK)

    /** true si la plantilla se mostró en modo inteligente y el servidor se puede usar. */
    fun mayEscalate(mode: FeedbackMode, serverAvailable: Boolean): Boolean =
        mode == FeedbackMode.INTELLIGENT && serverAvailable

    /** Tiempo máximo de la llamada al servidor, o null si no se escala. */
    fun callTimeoutMs(localSource: FeedbackSource, serverAvailable: Boolean): Long? =
        CALL_CEILING_MS.takeIf { serverAvailable && localSource in ESCALATES }

    /** true si el texto llegó dentro de la ventana de 8 s desde que se mostró la plantilla (solo para el registro). */
    fun inWindow(elapsedMs: Long): Boolean = elapsedMs <= WINDOW_MS

    /** Fuente del texto remoto (05_feedback_decision_model.md §4). */
    fun sourceOf(serverSource: String): FeedbackSource =
        if (serverSource == FeedbackSource.BACK_SERVER.name) FeedbackSource.BACK_SERVER else FeedbackSource.CLOUD_FALLBACK
}

package ec.edu.ucuenca.tesis.edge.metrics

import java.io.File
import java.time.Instant
import java.util.Locale

/**
 * Registro de cada reformulación pedida al servidor (regla 7 de la enmienda de ADR-017;
 * PLAN-reformulacion-servidor.md) en `exports/edge_reformulacion_servidor.csv`. `edge_interactivo.csv` sigue
 * registrando el intento local sin cambios en sus columnas (compatibles con LLMBenchCollector); esta fila dice por qué
 * se escaló (fuente y regla del intento local), con qué presupuesto y qué devolvió el servidor.
 */
data class ServerReformulationRow(
    val activityId: String,
    val activityKind: String,
    val attempt: Int,
    val studentCorrect: Boolean,
    val localSource: String,
    val localReason: String,
    /** Cota de seguridad de la llamada (ServerEscalation.CALL_CEILING_MS); desde RN-D10 no es la ventana de 8 s. */
    val budgetMs: Long,
    /** OK (reemplaza a la plantilla, aunque llegue después de 8 s; RN-D10) o FALLO (la plantilla se queda). */
    val result: String,
    /** true si el texto aceptado llegó dentro de 8 s desde que se mostró la plantilla. */
    val withinWindow: Boolean,
    val httpStatus: Int?,
    val tier: String,
    val source: String,
    val serverLatencyMs: Long?,
    val totalLatencyMs: Long,
    val model: String,
    val promptTokens: Int?,
    val completionTokens: Int?,
    val costUsd: Double?,
    val detail: String,
    val text: String,
    val atEpochMs: Long = System.currentTimeMillis(),
) {
    fun toCsvRow(): String = listOf(
        Instant.ofEpochMilli(atEpochMs).toString(), activityId, activityKind, attempt.toString(), studentCorrect.toString(),
        localSource, localReason, budgetMs.toString(), result, withinWindow.toString(), httpStatus?.toString().orEmpty(), tier, source,
        serverLatencyMs?.toString().orEmpty(), totalLatencyMs.toString(), model, promptTokens?.toString().orEmpty(),
        completionTokens?.toString().orEmpty(), costUsd?.let { String.format(Locale.US, "%.6f", it) }.orEmpty(), detail, text,
    ).joinToString(",") { RunRecord.csvEscape(it) }

    companion object {
        const val RESULT_OK = "OK"
        const val RESULT_FAILED = "FALLO"
        const val CSV_HEADER = "fecha_utc,actividad_id,tipo_actividad,intento,respuesta_estudiante_correcta,fuente_local," +
            "motivo_local,presupuesto_ms,resultado,dentro_8s,http,nivel,fuente_feedback,latencia_servidor_ms,latencia_total_ms,modelo," +
            "tokens_entrada,tokens_salida,costo_usd,detalle,texto"
    }
}

class ServerReformulationLog(val file: File) {
    @Synchronized
    fun append(row: ServerReformulationRow) {
        file.parentFile?.mkdirs()
        val isNew = !file.exists() || file.length() == 0L
        file.appendText((if (isNew) ServerReformulationRow.CSV_HEADER + "\n" else "") + row.toCsvRow() + "\n", Charsets.UTF_8)
    }
}

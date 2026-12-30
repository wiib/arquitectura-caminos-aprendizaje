package ec.edu.ucuenca.tesis.edge.metrics

import java.io.File
import java.time.Instant
import java.util.Locale

/**
 * Registro de cada «Pedir ayuda al modelo» (ADR-020) en `exports/edge_ayuda_modelo.csv`, aparte de
 * `edge_interactivo.csv` para no alterar sus columnas (compatibles con LLMBenchCollector). El desarrollo que escribió el
 * estudiante no se guarda: solo si lo escribió y si fue el de ejemplo del banco.
 */
data class ModelHelpRow(
    val activityId: String,
    val activityKind: String,
    val attempt: Int,
    val studentCorrect: Boolean,
    val withWork: Boolean,
    val exampleWork: Boolean,
    val ok: Boolean,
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
        withWork.toString(), exampleWork.toString(), if (ok) "OK" else "FALLO", httpStatus?.toString().orEmpty(), tier, source,
        serverLatencyMs?.toString().orEmpty(), totalLatencyMs.toString(), model, promptTokens?.toString().orEmpty(),
        completionTokens?.toString().orEmpty(), costUsd?.let { String.format(Locale.US, "%.6f", it) }.orEmpty(), detail, text,
    ).joinToString(",") { RunRecord.csvEscape(it) }

    companion object {
        const val CSV_HEADER = "fecha_utc,actividad_id,tipo_actividad,intento,respuesta_estudiante_correcta,con_desarrollo," +
            "desarrollo_ejemplo,resultado,http,nivel,fuente_feedback,latencia_servidor_ms,latencia_total_ms,modelo," +
            "tokens_entrada,tokens_salida,costo_usd,detalle,texto"
    }
}

class ModelHelpLog(val file: File) {
    @Synchronized
    fun append(row: ModelHelpRow) {
        file.parentFile?.mkdirs()
        val isNew = !file.exists() || file.length() == 0L
        file.appendText((if (isNew) ModelHelpRow.CSV_HEADER + "\n" else "") + row.toCsvRow() + "\n", Charsets.UTF_8)
    }
}

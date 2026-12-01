package com.example.llmbenchcollector.data

import java.util.Locale

/**
 * Una fila del archivo exportado, siguiendo la tabla "Esquema propuesto del
 * archivo exportado" de la sección "Protocolo". Se agregaron tres campos
 * adicionales, marcados explícitamente abajo, que no rompen el esquema
 * pero facilitan el Paso 10 (evaluación de calidad) y el análisis de
 * outliers:
 *   - [groundTruth]: necesario para que el modelo juez califique GSM8K/MT-Bench.
 *   - [esWarmup] y [turnoNumero]: ya previstos en el texto del documento
 *     ("marcada con una bandera es_warmup") pero no listados en la tabla.
 *   - [versionPrompt]: identifica qué texto de instrucción (ver
 *     PromptBank.VERSION_PROMPT) generó la fila. Se agregó al introducir un
 *     segundo formato de prompt (JSON con "pasos_verificados" antes que
 *     "veredicto") para que, al consolidar archivos de varias corridas, no
 *     se mezclen sin etiqueta filas de prompts distintos — TTFT/tokens/s no
 *     son directamente comparables entre versiones de prompt, porque cambia
 *     cuánto "texto de formato" genera el modelo además de la respuesta.
 */
data class RunRecord(
    val runId: String,
    val deviceId: String,
    val modalidad: String,
    val gama: String,
    val chipset: String,
    val ramTotalMb: Long,
    val soVersion: String,
    val modelo: String,
    val parametros: String,
    val cuantizacion: String,
    val categoriaPrompt: String,
    val nivelDificultad: Int,
    val promptId: String,
    val versionPrompt: String, // adición: ver comentario de clase arriba
    val turnoNumero: Int,
    val timestampInicio: Long,
    val timestampPrimerToken: Long?,
    val timestampFin: Long,
    val ttftMs: Long?,
    val tokensGenerados: Int,
    val tokensPorSegundo: Double,
    val ramPicoMb: Long,
    val bateriaPctInicio: Int?,
    val bateriaPctFin: Int?,
    val bateriaCorrienteUa: Int?,
    val estadoTermicoAndroid: String,
    val tempCarcasaC: String, // manual, con termómetro externo; queda vacío para completar después
    val respuestaGenerada: String,
    val groundTruth: String, // adición: no se envía al modelo, solo se exporta
    val esWarmup: Boolean,
    val timestampExportacion: Long,
    // Adiciones al FINAL (columnas 32 a 34): el prototipo exige que las 31
    // primeras sigan idénticas y en el mismo orden para consolidar ambos CSV.
    val nThreads: Int? = null, // hilos de llama.cpp; vacío en LiteRT-LM (no los expone)
    val llamaSystemInfo: String = "", // llama_print_system_info: NEON, DOTPROD… de la compilación nativa
    val semilla: Int? = null // semilla del muestreo (una por repetición)
) {
    companion object {
        val CSV_HEADER = listOf(
            "run_id", "device_id", "modalidad", "gama", "chipset", "ram_total_mb",
            "so_version", "modelo", "parametros", "cuantizacion", "categoria_prompt",
            "nivel_dificultad", "prompt_id", "version_prompt", "turno_numero", "timestamp_inicio",
            "timestamp_primer_token", "timestamp_fin", "ttft_ms", "tokens_generados",
            "tokens_por_segundo", "ram_pico_mb", "bateria_pct_inicio", "bateria_pct_fin",
            "bateria_corriente_ua", "estado_termico_android", "temp_carcasa_c",
            "respuesta_generada", "ground_truth", "es_warmup", "timestamp_exportacion",
            "n_threads", "llama_system_info", "semilla"
        ).joinToString(",")
    }

    /** Escapa comillas/comas/saltos de línea para una celda CSV válida (RFC 4180). */
    private fun csvEscape(value: String): String {
        val needsQuoting = value.contains(",") || value.contains("\"") || value.contains("\n")
        val escaped = value.replace("\"", "\"\"")
        return if (needsQuoting) "\"$escaped\"" else escaped
    }

    fun toCsvRow(): String {
        val fields = listOf(
            runId, deviceId, modalidad, gama, chipset, ramTotalMb.toString(),
            soVersion, modelo, parametros, cuantizacion, categoriaPrompt,
            nivelDificultad.toString(), promptId, versionPrompt, turnoNumero.toString(),
            timestampInicio.toString(), (timestampPrimerToken ?: "").toString(),
            timestampFin.toString(), (ttftMs ?: "").toString(), tokensGenerados.toString(),
            String.format(Locale.US, "%.2f", tokensPorSegundo), ramPicoMb.toString(),
            (bateriaPctInicio ?: "").toString(), (bateriaPctFin ?: "").toString(),
            (bateriaCorrienteUa ?: "").toString(), estadoTermicoAndroid, tempCarcasaC,
            respuestaGenerada, groundTruth, esWarmup.toString(), timestampExportacion.toString(),
            (nThreads ?: "").toString(), llamaSystemInfo, (semilla ?: "").toString()
        )
        return fields.joinToString(",") { csvEscape(it) }
    }

    /** Línea JSONL equivalente, por si se prefiere ese formato de exportación. */
    fun toJsonLine(): String {
        fun s(v: String) = "\"" + v.replace("\\", "\\\\").replace("\"", "\\\"")
            .replace("\n", "\\n") + "\""
        fun n(v: Number?) = v?.toString() ?: "null"
        return "{" +
            "\"run_id\":${s(runId)}," +
            "\"device_id\":${s(deviceId)}," +
            "\"modalidad\":${s(modalidad)}," +
            "\"gama\":${s(gama)}," +
            "\"chipset\":${s(chipset)}," +
            "\"ram_total_mb\":${n(ramTotalMb)}," +
            "\"so_version\":${s(soVersion)}," +
            "\"modelo\":${s(modelo)}," +
            "\"parametros\":${s(parametros)}," +
            "\"cuantizacion\":${s(cuantizacion)}," +
            "\"categoria_prompt\":${s(categoriaPrompt)}," +
            "\"nivel_dificultad\":${n(nivelDificultad)}," +
            "\"prompt_id\":${s(promptId)}," +
            "\"version_prompt\":${s(versionPrompt)}," +
            "\"turno_numero\":${n(turnoNumero)}," +
            "\"timestamp_inicio\":${n(timestampInicio)}," +
            "\"timestamp_primer_token\":${n(timestampPrimerToken)}," +
            "\"timestamp_fin\":${n(timestampFin)}," +
            "\"ttft_ms\":${n(ttftMs)}," +
            "\"tokens_generados\":${n(tokensGenerados)}," +
            "\"tokens_por_segundo\":${n(tokensPorSegundo)}," +
            "\"ram_pico_mb\":${n(ramPicoMb)}," +
            "\"bateria_pct_inicio\":${n(bateriaPctInicio)}," +
            "\"bateria_pct_fin\":${n(bateriaPctFin)}," +
            "\"bateria_corriente_ua\":${n(bateriaCorrienteUa)}," +
            "\"estado_termico_android\":${s(estadoTermicoAndroid)}," +
            "\"temp_carcasa_c\":${s(tempCarcasaC)}," +
            "\"respuesta_generada\":${s(respuestaGenerada)}," +
            "\"ground_truth\":${s(groundTruth)}," +
            "\"es_warmup\":$esWarmup," +
            "\"timestamp_exportacion\":${n(timestampExportacion)}," +
            "\"n_threads\":${n(nThreads)}," +
            "\"llama_system_info\":${s(llamaSystemInfo)}," +
            "\"semilla\":${n(semilla)}" +
            "}"
    }
}

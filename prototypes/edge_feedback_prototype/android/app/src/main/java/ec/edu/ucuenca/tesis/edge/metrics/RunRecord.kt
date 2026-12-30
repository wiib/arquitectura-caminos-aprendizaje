package ec.edu.ucuenca.tesis.edge.metrics

import ec.edu.ucuenca.tesis.edge.slm.OutputGrammar
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import java.io.File
import java.util.Locale

/**
 * Una fila del CSV de métricas.
 *
 * Las 31 primeras columnas son EXACTAMENTE las de RunRecord de LLMBenchCollector (mismos nombres,
 * orden y formato), para consolidar ambos conjuntos de datos sin transformar. Las columnas siguientes son
 * propias del prototipo (backend, modo de retroalimentación, guardrails, conteo real de tokens del motor…).
 *
 * Diferencias de medición documentadas respecto a LLMBenchCollector:
 *  - ram_pico_mb usa Debug.getPss() cada 200 ms (misma magnitud: PSS total del proceso). Se evita
 *    ActivityManager.getProcessMemoryInfo porque desde Android 10 limita su frecuencia y devuelve valores
 *    en caché si se llama más seguido.
 *  - tokens_generados / tokens_por_segundo conservan la aproximación por palabras de LLMBenchCollector
 *    (palabras / tiempo total). El conteo real del tokenizador va en tokens_decode_motor y
 *    decode_tokens_por_segundo_motor (BenchmarkInfo de LiteRT-LM).
 */
data class RunRecord(
    // ---- Esquema LLMBenchCollector (31 columnas)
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
    val versionPrompt: String,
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
    val tempCarcasaC: String = "", // manual, con termómetro externo
    val respuestaGenerada: String,
    val groundTruth: String,
    val esWarmup: Boolean,
    val timestampExportacion: Long,
    // ---- Columnas propias del prototipo
    val backend: String = "",
    val tipoInferencia: String = "",          // verificacion_procedimiento | reformulacion_plantilla | ninguna
    val origen: String = "",                  // benchmark_banco | benchmark_reformulacion | interactivo
    val repeticion: Int? = null,
    val opcionId: String = "",
    val respuestaEstudianteCorrecta: Boolean? = null,
    val categoriaFeedback: String = "",
    val modoDecision: String = "",
    val pScore: Double? = null,
    val fuenteFeedback: String = "",
    val guardrailsOk: Boolean? = null,
    val reglaGuardrail: String = "",
    val timeout: Boolean? = null,
    val textoMostrado: String = "",
    val plantillaInterpolada: String = "",
    val tokensPrefillMotor: Int? = null,
    val tokensDecodeMotor: Int? = null,
    val prefillTokensPorSegundoMotor: Double? = null,
    val decodeTokensPorSegundoMotor: Double? = null,
    val ttftMotorMs: Long? = null,
    val fragmentosStream: Int? = null,
    val cargaModeloMs: Long? = null,
    val ramPicoCargaMb: Long? = null,
    val preflightRam: String = "",
    val precondicionesOk: Boolean? = null,
    val jsonValido: Boolean? = null,
    val veredictoModelo: String = "",
    val restriccionSalida: String = "",     // gbnf | regex | json_schema | ninguna (desde la v5)
    val tokensPrefijoCache: Int? = null,     // tokens del prompt de sistema restaurados de la caché (llama.cpp)
    val nThreads: Int? = null,               // hilos de llama.cpp; vacío en LiteRT-LM (no los expone)
    val llamaSystemInfo: String = "",        // llama_print_system_info: NEON, DOTPROD… de la compilación nativa
    val nThreadsBatch: Int? = null,          // hilos del prefill de llama.cpp (n_threads son los de la generación)
    val configCpu: String = "",              // reparto en CPU (CpuConfig.label / LiteRtChoice.label) y si es calibrado
    val semilla: Int? = null,                // semilla del muestreo (una por repetición en el banco; nueva en la app)
    val salidaTruncada: Boolean? = null,     // algún campo llegó al tope de la gramática (texto cortado, v7)
    val muestreo: String? = null,            // muestreo efectivo, p. ej. "t0.7 k20 p0.8 pp1.5" (Sampling.label)
    // ---- v9 (PLAN-banco-v9-verificador.md, F4)
    val modoT1: String = "",                 // T1 | T1-H_sin_slm | T1-H_comentario | T1-H_respaldo_T1 (HybridTurn.Mode)
    val estadoVerificador: String = "",      // veredicto del verificador determinista o no_verificable (solo T1-H)
    val pasoErrorVerificador: String = "",   // paso o pregunta del primer error según el verificador (solo T1-H)
    val tokensForzadosLote: Int? = null,     // tokens del texto forzado procesados en lote (avance rápido de llama.cpp)
    val tempBateriaC: Double? = null,        // temperatura de la batería al cerrar la fila (ACTION_BATTERY_CHANGED), °C
    // ---- VR5 (protocolo del teléfono v0.16, §2.4 y EV-P8)
    val posicionCaso: Int? = null,           // posición del caso (T2/T0) o del ítem (T1) en el orden de la sesión, desde 1
    val conmutacionPlantillaMs: Long? = null, // ms hasta que la plantilla interpolada estuvo lista para mostrarse (T2/T0)
) {
    companion object {
        val LLMBENCH_COLUMNS = listOf(
            "run_id", "device_id", "modalidad", "gama", "chipset", "ram_total_mb",
            "so_version", "modelo", "parametros", "cuantizacion", "categoria_prompt",
            "nivel_dificultad", "prompt_id", "version_prompt", "turno_numero", "timestamp_inicio",
            "timestamp_primer_token", "timestamp_fin", "ttft_ms", "tokens_generados",
            "tokens_por_segundo", "ram_pico_mb", "bateria_pct_inicio", "bateria_pct_fin",
            "bateria_corriente_ua", "estado_termico_android", "temp_carcasa_c",
            "respuesta_generada", "ground_truth", "es_warmup", "timestamp_exportacion",
        )
        val EXTRA_COLUMNS = listOf(
            "backend", "tipo_inferencia", "origen", "repeticion", "opcion_id", "respuesta_estudiante_correcta",
            "categoria_feedback", "modo_decision", "p_score", "fuente_feedback", "guardrails_ok", "regla_guardrail",
            "timeout", "texto_mostrado", "plantilla_interpolada", "tokens_prefill_motor", "tokens_decode_motor",
            "prefill_tokens_por_segundo_motor", "decode_tokens_por_segundo_motor", "ttft_motor_ms",
            "fragmentos_stream", "carga_modelo_ms", "ram_pico_carga_mb", "preflight_ram", "precondiciones_ok",
            "json_valido", "veredicto_modelo", "restriccion_salida", "tokens_prefijo_cache", "n_threads",
            "llama_system_info", "n_threads_batch", "config_cpu", "semilla", "salida_truncada", "muestreo",
            "modo_t1", "estado_verificador", "paso_error_verificador", "tokens_forzados_lote", "temp_bateria_c",
            "posicion_caso", "conmutacion_plantilla_ms",
        )
        val CSV_HEADER = (LLMBENCH_COLUMNS + EXTRA_COLUMNS).joinToString(",")

        /** Escapa comillas/comas/saltos de línea (RFC 4180), igual que LLMBenchCollector. */
        fun csvEscape(value: String): String {
            val needsQuoting = value.contains(",") || value.contains("\"") || value.contains("\n")
            val escaped = value.replace("\"", "\"\"")
            return if (needsQuoting) "\"$escaped\"" else escaped
        }

        private fun f2(d: Double?) = d?.let { String.format(Locale.US, "%.2f", it) }.orEmpty()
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
            // extras
            backend, tipoInferencia, origen, (repeticion ?: "").toString(), opcionId,
            (respuestaEstudianteCorrecta ?: "").toString(), categoriaFeedback, modoDecision,
            pScore?.let { String.format(Locale.US, "%.3f", it) }.orEmpty(), fuenteFeedback,
            (guardrailsOk ?: "").toString(), reglaGuardrail, (timeout ?: "").toString(), textoMostrado,
            plantillaInterpolada, (tokensPrefillMotor ?: "").toString(), (tokensDecodeMotor ?: "").toString(),
            f2(prefillTokensPorSegundoMotor), f2(decodeTokensPorSegundoMotor), (ttftMotorMs ?: "").toString(),
            (fragmentosStream ?: "").toString(), (cargaModeloMs ?: "").toString(), (ramPicoCargaMb ?: "").toString(),
            preflightRam, (precondicionesOk ?: "").toString(), (jsonValido ?: "").toString(), veredictoModelo,
            restriccionSalida, (tokensPrefijoCache ?: "").toString(), (nThreads ?: "").toString(), llamaSystemInfo,
            (nThreadsBatch ?: "").toString(), configCpu, (semilla ?: "").toString(), (salidaTruncada ?: "").toString(), muestreo ?: "",
            modoT1, estadoVerificador, pasoErrorVerificador, (tokensForzadosLote ?: "").toString(),
            tempBateriaC?.let { String.format(Locale.US, "%.1f", it) }.orEmpty(),
            (posicionCaso ?: "").toString(), (conmutacionPlantillaMs ?: "").toString(),
        )
        return fields.joinToString(",") { csvEscape(it) }
    }
}

/**
 * Escribe cada fila a disco en cuanto se produce (append + flush), como IncrementalCsvWriter de
 * LLMBenchCollector: si el proceso muere, se pierde como máximo la corrida en curso.
 */
class IncrementalCsvWriter(val file: File) {
    @Synchronized
    fun append(record: RunRecord) {
        file.parentFile?.mkdirs()
        val isNew = !file.exists() || file.length() == 0L
        file.appendText((if (isNew) RunRecord.CSV_HEADER + "\n" else "") + record.toCsvRow() + "\n", Charsets.UTF_8)
    }
}

/**
 * Revisión automática del formato de la v5: {"pasos":[{"calc":"…","ok":true}],"comentario":"…","veredicto":"…"}
 * (la calidad la califica luego el modelo juez o tools/evaluar_veredictos.py contra el veredicto esperado del banco).
 * Con gramática el JSON sale válido por construcción; esta revisión detecta los turnos sin restricción.
 */
object VerdictParser {
    private val VALID = setOf("correcto", "incorrecto", "parcialmente_correcto")
    private val json = Json { ignoreUnknownKeys = true }

    /** Un elemento de "pasos": el cálculo del modelo y si el estudiante obtuvo lo mismo. */
    data class Step(val calc: String, val ok: Boolean)

    data class Result(
        val strictJsonValid: Boolean,
        val verdict: String,
        val comentario: String = "",
        val pasos: List<Step> = emptyList(),
    ) {
        /** Algún campo llegó al tope de la gramática: el texto quedó cortado (OutputGrammar.isTruncated). */
        val truncated: Boolean get() = OutputGrammar.isTruncated(pasos.map { it.calc }, comentario)
    }

    private fun isStep(e: kotlinx.serialization.json.JsonElement): Boolean {
        val o = e as? JsonObject ?: return false
        return (o["calc"] as? JsonPrimitive)?.isString == true &&
            (o["ok"] as? JsonPrimitive)?.let { !it.isString && it.content in setOf("true", "false") } == true
    }

    fun parse(response: String): Result {
        val trimmed = response.trim()
        val strict = runCatching { json.parseToJsonElement(trimmed) as? JsonObject }.getOrNull()
        val steps = strict?.get("pasos") as? JsonArray
        val strictValid = strict != null && steps != null && steps.isNotEmpty() && steps.all(::isStep) &&
            (strict["comentario"] as? JsonPrimitive)?.isString == true &&
            (strict["veredicto"] as? JsonPrimitive)?.content in VALID
        // Lectura tolerante del veredicto aunque haya texto o ``` alrededor del objeto.
        val lenient = strict ?: run {
            val start = trimmed.indexOf('{')
            val end = trimmed.lastIndexOf('}')
            if (start in 0 until end) runCatching { json.parseToJsonElement(trimmed.substring(start, end + 1)) as? JsonObject }.getOrNull()
            else null
        }
        val verdict = (lenient?.get("veredicto") as? JsonPrimitive)?.content?.takeIf { it in VALID }.orEmpty()
        val comentario = (lenient?.get("comentario") as? JsonPrimitive)?.takeIf { it.isString }?.content.orEmpty()
        val pasos = (lenient?.get("pasos") as? JsonArray).orEmpty().filter(::isStep).map {
            val o = it as JsonObject
            Step((o["calc"] as JsonPrimitive).content, (o["ok"] as JsonPrimitive).content == "true")
        }
        return Result(strictValid, verdict, comentario, pasos)
    }
}

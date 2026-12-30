package ec.edu.ucuenca.tesis.edge.slm

import android.content.Context
import android.os.Build
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.File

/**
 * Reparto de la inferencia de llama.cpp en la CPU ([LlamaCpp.nativeConfigure]). Prefill y generación se configuran
 * por separado porque se comportan distinto: el prefill procesa lotes y aprovecha más núcleos; la generación procesa
 * un token a la vez, está limitada por la memoria y un hilo en un núcleo lento frena a todos (FINDINGS.md F7).
 */
@Serializable
data class CpuConfig(
    /** Hilos de la generación. */
    val threads: Int,
    /** Hilos del prefill. */
    val threadsBatch: Int = threads,
    /** Núcleos permitidos para la generación; vacío = sin restricción (decide el planificador de Android). */
    val cores: List<Int> = emptyList(),
    /** Núcleos permitidos para el prefill. */
    val coresBatch: List<Int> = cores,
    /** Espera activa de los hilos entre cálculos: 0 = duermen enseguida; 100 = esperan girando más tiempo. */
    val poll: Int = DEFAULT_POLL,
) {
    val mask: Long get() = maskOf(cores)
    val maskBatch: Long get() = maskOf(coresBatch)

    /** Etiqueta corta para la UI y el CSV, p. ej. "tg 4h@4-7 p50 · pp 4h@4-7". */
    val label: String get() = "tg ${phase(threads, cores)} p$poll · pp ${phase(threadsBatch, coresBatch)}"

    companion object {
        /** Valor por defecto de ggml (ggml_threadpool_params_init). */
        const val DEFAULT_POLL = 50

        /** La misma configuración en ambas fases: cada prueba de la calibración las mide a la vez. */
        fun both(threads: Int, cores: List<Int> = emptyList(), poll: Int = DEFAULT_POLL) =
            CpuConfig(threads, threads, cores, cores, poll)

        fun maskOf(cores: List<Int>): Long = cores.filter { it in 0..63 }.fold(0L) { m, c -> m or (1L shl c) }

        /** "0-3,6" a partir de [0, 1, 2, 3, 6]. */
        internal fun ranges(cores: List<Int>): String {
            val sorted = cores.distinct().sorted()
            val out = mutableListOf<String>()
            var i = 0
            while (i < sorted.size) {
                var j = i
                while (j + 1 < sorted.size && sorted[j + 1] == sorted[j] + 1) j++
                out += if (j == i) "${sorted[i]}" else "${sorted[i]}-${sorted[j]}"
                i = j + 1
            }
            return out.joinToString(",")
        }

        private fun phase(n: Int, cores: List<Int>) = "${n}h@" + if (cores.isEmpty()) "todos" else ranges(cores)
    }
}

/** Backend de LiteRT-LM y, en CPU, el número de hilos (null = el valor por defecto del motor). */
@Serializable
data class LiteRtChoice(val backend: String, val threads: Int? = null) {
    val isGpu: Boolean get() = backend == GPU
    val label: String get() = if (isGpu) GPU else "CPU " + (threads?.let { "${it}h" } ?: "hilos por defecto")

    companion object {
        const val GPU = "GPU"
        const val CPU = "CPU"
    }
}

/** Resultado de la calibración guardado para este dispositivo y este archivo de modelo. */
@Serializable
data class RuntimeTuning(
    /** llama.cpp: reparto elegido. */
    val cpu: CpuConfig? = null,
    /** LiteRT-LM: backend e hilos elegidos. */
    val liteRt: LiteRtChoice? = null,
    /** Etiqueta de la configuración elegida y de la de referencia (la que se usaba sin calibrar). */
    val label: String,
    val baselineLabel: String,
    /** Tiempo estimado de un turno típico del banco (prefill del turno + [CpuCalibrator.TYPICAL_OUTPUT_TOKENS]). */
    val estTurnMs: Long,
    val baselineEstTurnMs: Long,
    /** La referencia varió más de un 15 % entre el inicio y el final: térmica o carga en segundo plano. */
    val unstable: Boolean,
    val timestamp: Long,
    val csv: String,
) {
    val speedup: Double get() = if (estTurnMs > 0) baselineEstTurnMs.toDouble() / estTurnMs else 1.0
}

/** Calibraciones guardadas, una por dispositivo (huella de compilación de Android) y archivo de modelo. */
class TuningStore(context: Context) {
    private val prefs = context.getSharedPreferences("calibracion", Context.MODE_PRIVATE)
    private val json = Json { ignoreUnknownKeys = true }

    fun get(model: File): RuntimeTuning? = prefs.getString(key(model), null)
        ?.let { runCatching { json.decodeFromString(RuntimeTuning.serializer(), it) }.getOrNull() }

    fun put(model: File, tuning: RuntimeTuning) =
        prefs.edit().putString(key(model), json.encodeToString(RuntimeTuning.serializer(), tuning)).apply()

    fun clear(model: File) = prefs.edit().remove(key(model)).apply()

    /** Cambia si cambia el equipo, la versión de Android, el modelo o el método de calibración. */
    private fun key(model: File) = "${Build.FINGERPRINT}|${model.name}|${model.length()}|${CpuCalibrator.VERSION}"
}

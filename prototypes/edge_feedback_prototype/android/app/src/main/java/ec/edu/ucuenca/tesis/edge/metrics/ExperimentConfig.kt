package ec.edu.ucuenca.tesis.edge.metrics

import android.content.Context
import java.io.File

/**
 * Celda de la matriz "dispositivo × modelo × cuantización × modalidad" (equivalente a BenchmarkConfig de
 * LLMBenchCollector). Aquí la gama se edita desde Diagnóstico y se guarda en SharedPreferences, y modalidad
 * y chipset se detectan, así no hay que recompilar por cada teléfono.
 */
data class ExperimentConfig(
    val gama: String,
    val modalidad: String,
    val chipset: String,
    val model: ModelDescriptor,
    val repetitions: Int,
) {
    companion object {
        const val REAL = "real"
        const val EMULADOR = "emulador"
        val GAMAS = listOf("ultra-budget", "budget", "mid-range")
        val REPETITION_OPTIONS = listOf(1, 2, 5, 10)
        const val DEFAULT_REPETITIONS = 2 // N_REPETICIONES de LLMBenchCollector
        const val MIN_BATTERY_PCT = 50
        const val COOLDOWN_MAX_WAIT_MS = 5 * 60 * 1000L

        private const val PREFS = "experimento"
        private const val KEY_GAMA = "gama"
        private const val KEY_REPS = "repeticiones"

        fun load(context: Context, modelFile: File?): ExperimentConfig {
            val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            return ExperimentConfig(
                gama = prefs.getString(KEY_GAMA, null) ?: "mid-range",
                modalidad = if (DeviceMetadata.isEmulator()) EMULADOR else REAL,
                chipset = DeviceMetadata.detectedChipset(),
                model = ModelDescriptor.fromFile(modelFile),
                repetitions = prefs.getInt(KEY_REPS, DEFAULT_REPETITIONS),
            )
        }

        fun save(context: Context, config: ExperimentConfig) {
            context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                .putString(KEY_GAMA, config.gama)
                .putInt(KEY_REPS, config.repetitions)
                .apply()
        }
    }
}

/** Nombre, parámetros y cuantización del modelo, con los mismos textos que BenchmarkConfig de LLMBenchCollector. */
data class ModelDescriptor(val name: String, val parameters: String, val quantization: String) {
    companion object {
        fun fromFile(file: File?): ModelDescriptor {
            val fileName = file?.name.orEmpty()
            return when {
                fileName.contains("gemma-4-E2B", ignoreCase = true) ->
                    ModelDescriptor("Gemma 4 E2B", "2B efectivos (5.1B totales, PLE)", "INT4 dynamic_wi4_afp32 (litert-community)")
                fileName.contains("Ternary-Bonsai-2-4B", ignoreCase = true) ->
                    ModelDescriptor(
                        "Ternary Bonsai 2 4B", "~4.21B (modelo de lenguaje; base Qwen3.5-4B)",
                        "Ternario {-1,0,+1} ${bonsaiPack(fileName)} GGUF (prism-ml, llama.cpp PrismML)",
                    )
                fileName.contains("Ternary-Bonsai-2-2B", ignoreCase = true) ->
                    ModelDescriptor(
                        "Ternary Bonsai 2 2B", "1.88B (modelo de lenguaje; base Qwen3.5-2B)",
                        "Ternario {-1,0,+1} ${bonsaiPack(fileName)} GGUF (prism-ml, llama.cpp PrismML)",
                    )
                fileName.contains("gemma-4-E4B", ignoreCase = true) ->
                    ModelDescriptor(
                        "Gemma 4 E4B", "4B efectivos (ver ficha del modelo para el detalle de parámetros totales)",
                        "INT4 (verificar esquema exacto en la ficha del modelo)",
                    )
                else -> ModelDescriptor(fileName.ifBlank { "sin modelo" }, "", "")
            }
        }

        /** Empaquetado del GGUF de Bonsai: mismos pesos ternarios, distinta disposición en memoria. */
        private fun bonsaiPack(fileName: String): String = when {
            fileName.contains("PTQ1_0", ignoreCase = true) -> "PTQ1_0 (~1.83 bpw)"
            fileName.contains("PQ2_0", ignoreCase = true) -> "PQ2_0 (~2.20 bpw)"
            fileName.contains("Q2_0", ignoreCase = true) -> "Q2_0 (~2.33 bpw)"
            else -> ""
        }
    }
}

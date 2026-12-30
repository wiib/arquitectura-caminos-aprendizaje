package ec.edu.ucuenca.tesis.edge.slm

import ec.edu.ucuenca.tesis.edge.BuildConfig
import android.app.ActivityManager
import android.content.Context
import android.os.Build
import android.os.StatFs
import java.io.File

/**
 * Perfilador de hardware (RF-18, RF-19).
 *
 * Umbrales recalibrados para Gemma 4 E2B (LiteRT-LM): el archivo pesa ~2.6 GB y la RAM pico reportada por
 * Google es ~1.7 GB en CPU y ~0.7 GB en GPU (Samsung S26 Ultra, contexto 2048). Los umbrales de ADR-003
 * (RAM ≥ 3 GB, disponible ≥ 1.5 GB) se definieron para un GGUF de ~1.1 GB y no son suficientes aquí.
 * Estos valores son PUNTO DE PARTIDA: deben ajustarse con las mediciones del experimento de viabilidad.
 */
data class SlmThresholds(
    val minTotalRamMb: Long = 4096,
    val minAvailRamMb: Long = 2048,
    val minFreeStorageMbWithoutModel: Long = 3000,
    val requireArm64: Boolean = true,
) {
    companion object {
        /**
         * Ternary Bonsai 2 2B (.gguf) pesa ~0.55 GB y su contexto de 2048 tokens ocupa pocos MB (solo 6 de sus
         * 24 capas usan atención completa), por eso los umbrales de ADR-003 bastan. También es PUNTO DE PARTIDA.
         */
        fun forModel(model: File?): SlmThresholds =
            if (model != null && model.name.endsWith(".gguf", ignoreCase = true)) {
                SlmThresholds(minTotalRamMb = 3072, minAvailRamMb = 1536, minFreeStorageMbWithoutModel = 1000)
            } else SlmThresholds()
    }
}

data class HardwareSpecs(
    val deviceModel: String,
    val sdkInt: Int,
    val totalRamMb: Long,
    val availRamMb: Long,
    val lowRamDevice: Boolean,
    val abis: List<String>,
    val freeStorageMb: Long,
    /** Producto punto int8 (asimddp) en todos los núcleos; null si no se pudo leer /proc/cpuinfo. */
    val dotProd: Boolean? = null,
) {
    val isArm64: Boolean get() = abis.contains("arm64-v8a")
}

data class Eligibility(val eligible: Boolean, val reasons: List<String>)

class HardwareProfiler(private val context: Context) {

    fun read(): HardwareSpecs {
        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val mem = ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }
        val stat = StatFs((context.getExternalFilesDir(null) ?: context.filesDir).path)
        return HardwareSpecs(
            deviceModel = "${Build.MANUFACTURER} ${Build.MODEL}",
            sdkInt = Build.VERSION.SDK_INT,
            totalRamMb = mem.totalMem / MB,
            availRamMb = mem.availMem / MB,
            lowRamDevice = am.isLowRamDevice,
            abis = Build.SUPPORTED_ABIS.toList(),
            freeStorageMb = stat.availableBytes / MB,
            dotProd = CpuInfo.hasDotProd(),
        )
    }

    fun evaluate(specs: HardwareSpecs, model: File?): Eligibility {
        val t = SlmThresholds.forModel(model)
        val modelPresent = model != null
        val reasons = buildList {
            if (specs.totalRamMb < t.minTotalRamMb) add("RAM total ${specs.totalRamMb} MB < ${t.minTotalRamMb} MB")
            if (specs.availRamMb < t.minAvailRamMb) add("RAM disponible ${specs.availRamMb} MB < ${t.minAvailRamMb} MB")
            if (specs.lowRamDevice) add("El sistema marca el equipo como 'low RAM'")
            if (t.requireArm64 && !specs.isArm64) add("CPU sin arm64-v8a (${specs.abis.joinToString()})")
            val gguf = model?.let(LocalSlmEngine::isGguf) == true
            if (specs.dotProd == false && dotProdRequired(gguf, BuildConfig.DEBUG, BuildConfig.LLAMA_REQUIRES_DOTPROD)) {
                add("CPU sin producto punto int8 (asimddp): llama.cpp no corre o no responde en 8 s en este equipo (ADR-003)")
            }
            if (!modelPresent && specs.freeStorageMb < t.minFreeStorageMbWithoutModel) {
                add("Almacenamiento libre ${specs.freeStorageMb} MB < ${t.minFreeStorageMbWithoutModel} MB para el modelo")
            }
        }
        return Eligibility(reasons.isEmpty(), reasons)
    }

    companion object {
        private const val MB = 1024L * 1024L

        /**
         * ¿La puerta exige `asimddp` para este modelo? (RF-19, ADR-003; decisión CB-D2 de PLAN-cierre-brechas.md.)
         * En la muestra formal ninguna celda de llama.cpp sin `asimddp` respondió en 8 s (§5.3 del protocolo del
         * teléfono), así que la compilación de entrega lo exige siempre para un GGUF. En depuración solo lo exige la
         * compilación `armv82`, que no corre sin dotprod; la `armv80` lo omite para poder seguir probando.
         */
        fun dotProdRequired(isGgufModel: Boolean, debugBuild: Boolean, buildRequiresDotProd: Boolean): Boolean =
            isGgufModel && (!debugBuild || buildRequiresDotProd)
    }
}

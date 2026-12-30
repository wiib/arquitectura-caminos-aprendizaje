package ec.edu.ucuenca.tesis.edge.metrics

import android.app.ActivityManager
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.Build
import android.os.Debug
import android.os.PowerManager
import android.provider.Settings
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.io.File
import java.util.concurrent.atomic.AtomicLong

/**
 * Lectores del dispositivo con la misma semántica que LLMBenchCollector
 * (collection/BatteryReader, ThermalReader, DeviceMetadata, PreconditionChecker, RamPreflightChecker).
 */
object BatteryReader {
    fun levelPct(context: Context): Int? {
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        return if (pct in 0..100) pct else null
    }

    /** Corriente instantánea en µA; null si el fabricante no la expone (0 o Int.MIN_VALUE). */
    fun currentNowUa(context: Context): Int? {
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val value = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW)
        return if (value == Int.MIN_VALUE || value == 0) null else value
    }

    /** Temperatura de la batería en °C (EXTRA_TEMPERATURE viene en décimas); null si el equipo no la informa. */
    fun temperatureC(context: Context): Double? {
        val intent = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED)) ?: return null
        val tenths = intent.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, Int.MIN_VALUE)
        return if (tenths == Int.MIN_VALUE || tenths <= 0) null else tenths / 10.0
    }

    /**
     * Espera a que la batería baje a [maxC] °C o menos, con un tope de [maxWaitMs]. Es el umbral de enfriamiento que
     * usaba el script del PC (29 °C en el Realme 7), ahora dentro de la prueba. Devuelve la temperatura final, o null
     * si el equipo no la informa (entonces no espera).
     */
    suspend fun waitForTemperature(context: Context, maxC: Double, maxWaitMs: Long, onTick: (String) -> Unit): Double? {
        val start = System.currentTimeMillis()
        var t = temperatureC(context) ?: return null.also { onTick("Batería: temperatura no disponible; se continúa sin esperar") }
        while (t > maxC) {
            if (System.currentTimeMillis() - start > maxWaitMs) {
                onTick("Batería a $t °C: se alcanzó el tope de espera, se continúa de todas formas")
                return t
            }
            onTick("Batería a $t °C; se espera hasta $maxC °C")
            delay(30_000)
            t = temperatureC(context) ?: return null
        }
        onTick("Batería a $t °C (umbral $maxC °C)")
        return t
    }
}

object ThermalReader {
    /** Valor registrado cuando el estado térmico no se puede leer (API < 29, p. ej. Galaxy J4+ con Android 9). */
    const val NOT_AVAILABLE = "NO_DISPONIBLE"

    fun status(context: Context): String {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return NOT_AVAILABLE
        val pm = context.getSystemService(Context.POWER_SERVICE) as PowerManager
        return when (pm.currentThermalStatus) {
            PowerManager.THERMAL_STATUS_NONE -> "NONE"
            PowerManager.THERMAL_STATUS_LIGHT -> "LIGHT"
            PowerManager.THERMAL_STATUS_MODERATE -> "MODERATE"
            PowerManager.THERMAL_STATUS_SEVERE -> "SEVERE"
            PowerManager.THERMAL_STATUS_CRITICAL -> "CRITICAL"
            PowerManager.THERMAL_STATUS_EMERGENCY -> "EMERGENCY"
            PowerManager.THERMAL_STATUS_SHUTDOWN -> "SHUTDOWN"
            else -> "DESCONOCIDO"
        }
    }

    /** Margen sobre la temperatura de la batería al inicio de la sesión (protocolo del teléfono §2.5, punto 4; VR5). */
    const val BATTERY_MARGIN_C = 1.0

    /** Temperatura de la batería a la que se espera volver en API < 29: la del inicio de la sesión + [BATTERY_MARGIN_C]. */
    fun batteryTargetC(sessionStartC: Double?): Double? = sessionStartC?.plus(BATTERY_MARGIN_C)

    /**
     * Paso 7 del protocolo: espera a que el estado térmico vuelva a NONE, con un tope de espera. No aplica en emulador.
     * Sin estado térmico (API < 29) espera a que la batería vuelva a [batteryStartC] + [BATTERY_MARGIN_C] °C, con el
     * mismo tope (§2.5, punto 4; VR5); sin esa temperatura, continúa sin esperar.
     */
    suspend fun waitForCooldown(context: Context, config: ExperimentConfig, onTick: (String) -> Unit, batteryStartC: Double? = null) {
        if (config.modalidad == ExperimentConfig.EMULADOR) return
        if (status(context) == NOT_AVAILABLE) {
            val target = batteryTargetC(batteryStartC)
            if (target == null) {
                onTick("Enfriamiento: sin estado térmico ni temperatura de la batería al inicio; se continúa sin esperar")
                return
            }
            BatteryReader.waitForTemperature(context, target, ExperimentConfig.COOLDOWN_MAX_WAIT_MS, onTick)
            return
        }
        val start = System.currentTimeMillis()
        while (status(context) != "NONE") {
            if (System.currentTimeMillis() - start > ExperimentConfig.COOLDOWN_MAX_WAIT_MS) {
                onTick("Enfriamiento: se alcanzó el tope de espera, se continúa de todas formas")
                return
            }
            onTick("Enfriamiento: estado térmico ${status(context)}, esperando…")
            delay(5_000)
        }
    }
}

object DeviceMetadata {
    /** ANDROID_ID: identificador por app y dispositivo (no es PII), como en LLMBenchCollector. */
    fun deviceId(context: Context): String =
        Settings.Secure.getString(context.contentResolver, Settings.Secure.ANDROID_ID) ?: "desconocido"

    fun ramTotalMb(context: Context): Long {
        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        return ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }.totalMem / MB
    }

    fun soVersion(): String = "Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})"

    /** Build.SOC_MODEL en API 31+; si no, HARDWARE / BOARD. */
    fun detectedChipset(): String {
        val soc = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) Build.SOC_MODEL else null
        return if (!soc.isNullOrBlank() && soc != Build.UNKNOWN) soc else "${Build.HARDWARE} / ${Build.BOARD}"
    }

    fun isEmulator(): Boolean = Build.FINGERPRINT.contains("generic") || Build.HARDWARE.contains("ranchu") ||
        Build.HARDWARE.contains("goldfish") || Build.MODEL.contains("sdk_gphone")
}

data class PreconditionResult(val passed: Boolean, val reasons: List<String>)

/** Batería ≥ 50 % y modo avión activo (protocolo v1.0, 2026-11-22); en emulador se relajan ambas. */
object PreconditionChecker {
    fun check(context: Context, config: ExperimentConfig): PreconditionResult {
        if (config.modalidad == ExperimentConfig.EMULADOR) return PreconditionResult(true, emptyList())
        val reasons = mutableListOf<String>()
        val battery = BatteryReader.levelPct(context) ?: 0
        if (battery < ExperimentConfig.MIN_BATTERY_PCT) {
            reasons += "Batería al $battery % (se requiere ≥ ${ExperimentConfig.MIN_BATTERY_PCT} %)"
        }
        val airplane = Settings.Global.getInt(context.contentResolver, Settings.Global.AIRPLANE_MODE_ON, 0) != 0
        if (!airplane) reasons += "Modo avión desactivado (la inferencia debe ser estrictamente local)"
        return PreconditionResult(reasons.isEmpty(), reasons)
    }
}

data class RamPreflightResult(val safe: Boolean, val detail: String)

/**
 * Estimación conservadora de LLMBenchCollector (tamaño del modelo × 1.6 ≤ RAM disponible).
 * En este prototipo se REGISTRA en cada fila pero no bloquea la carga: el umbral de uso lo decide
 * HardwareProfiler. Gemma 4 E2B mapea los pesos y su PSS real queda por debajo de esa estimación
 * (≈ 2.1 GB medidos en un Realme 7 con GPU frente a ≈ 3.9 GB estimados).
 */
object RamPreflightChecker {
    private const val SAFETY_FACTOR = 1.6

    fun evaluate(context: Context, modelFile: File): RamPreflightResult {
        if (!modelFile.exists()) return RamPreflightResult(false, "El modelo no existe en ${modelFile.absolutePath}")
        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val info = ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }
        val modelMb = modelFile.length() / MB
        val availMb = info.availMem / MB
        val requiredMb = (modelMb * SAFETY_FACTOR).toLong()
        val safe = !info.lowMemory && requiredMb <= availMb
        val detail = "${if (safe) "ok" else "insuficiente"}: modelo≈${modelMb}MB, requerimiento_estimado≈${requiredMb}MB " +
            "(factor ${SAFETY_FACTOR}x), ram_disponible=${availMb}MB, lowMemory=${info.lowMemory}"
        return RamPreflightResult(safe, detail)
    }
}

/** Pico de PSS total del proceso, muestreado cada 200 ms mientras dura la operación medida. */
class RamPeakMonitor {
    private val peakKb = AtomicLong(0)
    private var job: Job? = null

    fun start(scope: CoroutineScope = CoroutineScope(Dispatchers.Default)): RamPeakMonitor {
        peakKb.set(Debug.getPss())
        job = scope.launch {
            while (isActive) {
                peakKb.accumulateAndGet(Debug.getPss()) { a, b -> maxOf(a, b) }
                delay(200)
            }
        }
        return this
    }

    fun stopAndGetPeakMb(): Long {
        job?.cancel()
        job = null
        peakKb.accumulateAndGet(Debug.getPss()) { a, b -> maxOf(a, b) }
        return peakKb.get() / 1024
    }
}

private const val MB = 1024L * 1024L

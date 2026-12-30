package com.example.llmbenchcollector.collection

import android.content.Context
import android.os.BatteryManager
import android.provider.Settings
import com.example.llmbenchcollector.BenchmarkConfig

data class PreconditionResult(val passed: Boolean, val reasons: List<String>)

/**
 * Implementa "Verificación automática de precondiciones por la APK antes de
 * habilitar cada corrida (batería >= 95%, modo avión activo); si falla, la
 * app bloquea el inicio y lo registra, sustituyendo la revisión manual por
 * un control programático" (sección "Condiciones").
 *
 * En modalidad emulador, el nivel de batería del AVD suele fijarse en un
 * valor constante y el modo avión no siempre es representativo, así que
 * ambas condiciones se relajan automáticamente para esa modalidad (el
 * propio documento indica que en emulador estas variables no son
 * relevantes).
 */
object PreconditionChecker {

    fun check(context: Context): PreconditionResult {
        if (BenchmarkConfig.MODALIDAD == "emulador") {
            return PreconditionResult(passed = true, reasons = emptyList())
        }

        val reasons = mutableListOf<String>()

        val batteryManager = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val batteryPct = batteryManager.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        if (batteryPct < BenchmarkConfig.BATERIA_MINIMA_PCT) {
            reasons.add(
                "Batería al $batteryPct% (se requiere >= ${BenchmarkConfig.BATERIA_MINIMA_PCT}%)"
            )
        }

        val airplaneModeOn = Settings.Global.getInt(
            context.contentResolver,
            Settings.Global.AIRPLANE_MODE_ON,
            0
        ) != 0
        if (!airplaneModeOn) {
            reasons.add("Modo avión desactivado (la inferencia debe ser estrictamente local)")
        }

        return PreconditionResult(passed = reasons.isEmpty(), reasons = reasons)
    }
}

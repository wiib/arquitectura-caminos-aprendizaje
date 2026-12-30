package com.example.llmbenchcollector.collection

import android.content.Context
import android.os.Build
import android.os.PowerManager
import com.example.llmbenchcollector.BenchmarkConfig
import kotlinx.coroutines.delay

/**
 * "Estado térmico: PowerManager.getCurrentThermalStatus() (Android 10+) ...
 * esta API solo devuelve un estado categórico (NONE/LIGHT/MODERATE/SEVERE/
 * CRITICAL), no una temperatura en °C" (sección "Protocolo"). El campo
 * `temp_carcasa_c` en °C sigue siendo manual (termómetro infrarrojo externo,
 * solo dispositivos reales); este lector es un complemento automatizado,
 * no un sustituto, tal como advierte el documento.
 */
object ThermalReader {

    fun estadoActual(context: Context): String {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return "no_disponible_api<29"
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

    /**
     * Paso 7 ("Enfriamiento"): espera hasta que el estado térmico regrese a
     * NONE, con un tope máximo de espera para no bloquear la app si el SO
     * nunca reporta NONE explícitamente. No aplica en emulador (no hay
     * envolvente térmica real que gestionar).
     */
    suspend fun esperarEnfriamiento(context: Context, onTick: (String) -> Unit) {
        if (BenchmarkConfig.MODALIDAD == "emulador") return
        val inicio = System.currentTimeMillis()
        while (estadoActual(context) != "NONE") {
            if (System.currentTimeMillis() - inicio > BenchmarkConfig.COOLDOWN_MAX_ESPERA_MS) {
                onTick("Cooldown: se alcanzó el tope máximo de espera, continuando de todas formas")
                return
            }
            onTick("Cooldown: estado térmico = ${estadoActual(context)}, esperando...")
            delay(5_000)
        }
    }
}

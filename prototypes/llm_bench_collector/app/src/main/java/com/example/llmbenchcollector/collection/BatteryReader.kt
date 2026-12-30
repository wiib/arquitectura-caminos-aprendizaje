package com.example.llmbenchcollector.collection

import android.content.Context
import android.os.BatteryManager

/**
 * "Batería: BatteryManager — nivel (EXTRA_LEVEL) al inicio y fin de cada
 * corrida, y corriente instantánea (BATTERY_PROPERTY_CURRENT_NOW) cuando el
 * fabricante la expone, para estimar energía por token" (sección
 * "Protocolo").
 */
object BatteryReader {

    fun nivelPct(context: Context): Int? {
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        return if (pct in 0..100) pct else null
    }

    /**
     * Corriente instantánea en microamperios. No todos los fabricantes la
     * exponen de forma fiable (algunos devuelven 0 o Integer.MIN_VALUE); en
     * ese caso se devuelve null y el campo queda vacío en el export, tal
     * como anticipa el documento ("cuando el fabricante la expone").
     */
    fun corrienteInstantaneaUa(context: Context): Int? {
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val value = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW)
        return if (value == Int.MIN_VALUE || value == 0) null else value
    }
}

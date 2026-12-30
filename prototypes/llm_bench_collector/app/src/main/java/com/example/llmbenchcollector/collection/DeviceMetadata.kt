package com.example.llmbenchcollector.collection

import android.app.ActivityManager
import android.content.Context
import android.os.Build
import android.provider.Settings

object DeviceMetadata {

    /** Identificador estable del equipo (no es PII: es el ANDROID_ID por app+dispositivo). */
    fun deviceId(context: Context): String =
        Settings.Secure.getString(context.contentResolver, Settings.Secure.ANDROID_ID) ?: "desconocido"

    fun ramTotalMb(context: Context): Long {
        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val info = ActivityManager.MemoryInfo()
        am.getMemoryInfo(info)
        return info.totalMem / (1024 * 1024)
    }

    fun soVersion(): String = "Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})"

    /** Best-effort: en API 31+ existe Build.SOC_MODEL; si no, se usa BOARD/HARDWARE. */
    fun chipsetDetectado(): String {
        return try {
            val socModel = Build::class.java.getField("SOC_MODEL").get(null) as? String
            if (!socModel.isNullOrBlank()) socModel else "${Build.HARDWARE} / ${Build.BOARD}"
        } catch (e: Exception) {
            "${Build.HARDWARE} / ${Build.BOARD}"
        }
    }
}

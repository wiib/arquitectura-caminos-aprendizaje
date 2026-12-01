package com.example.llmbenchcollector

import android.app.Application

class BenchApplication : Application() {

    override fun onCreate() {
        super.onCreate()

        val handlerPorDefecto = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, throwable ->
            try {
                CrashLogger.logCrash(applicationContext, throwable)
            } catch (e: Throwable) {
                // Best-effort: si ni siquiera esto se puede escribir (por ejemplo,
                // porque el crash original ES falta de memoria), no queda más
                // remedio que dejar que el proceso termine igual.
            } finally {
                // Delegamos al manejador por defecto de Android para que el
                // comportamiento visible (diálogo de "la app dejó de
                // funcionar", reporte en Logcat/Play Vitals, etc.) siga siendo
                // el normal.
                handlerPorDefecto?.uncaughtException(thread, throwable)
            }
        }
    }
}

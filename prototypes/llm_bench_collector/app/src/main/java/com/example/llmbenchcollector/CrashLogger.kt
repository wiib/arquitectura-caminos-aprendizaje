package com.example.llmbenchcollector

import android.content.Context
import java.io.File
import java.io.PrintWriter
import java.io.StringWriter
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * IMPORTANTE — límite real de esta clase: solo captura excepciones no
 * atrapadas a nivel Java/Kotlin (Thread.UncaughtExceptionHandler). Un
 * crash nativo del motor de inferencia (JNI, SIGSEGV/SIGABRT) o un
 * SIGKILL del sistema operativo por presión de memoria NUNCA llegan a
 * este handler, porque matan el proceso sin pasar por la JVM. Para esos
 * dos casos, la única defensa es IncrementalCsvWriter (lo ya corrido
 * queda a salvo) + RamPreflightChecker (evitar el intento cuando es
 * predeciblemente inviable) — este logger es un complemento, no una
 * red de seguridad completa.
 */
object CrashLogger {

    fun logCrash(context: Context, throwable: Throwable) {
        val dir = File(context.getExternalFilesDir(null), "exports")
        if (!dir.exists()) dir.mkdirs()
        val timestamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        val file = File(dir, "crash_${timestamp}.txt")

        val sw = StringWriter()
        throwable.printStackTrace(PrintWriter(sw))

        file.writeText(
            "Timestamp: ${Date()}\n" +
                "BenchmarkConfig: gama=${BenchmarkConfig.GAMA} modalidad=${BenchmarkConfig.MODALIDAD} " +
                "modelo=${BenchmarkConfig.MODELO_NOMBRE}\n\n" +
                sw.toString()
        )
    }
}

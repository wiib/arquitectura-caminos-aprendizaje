package com.example.llmbenchcollector.collection

import android.app.ActivityManager
import android.content.Context
import android.os.Debug
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.util.concurrent.atomic.AtomicLong

/**
 * "Memoria: Debug.getMemoryInfo() / ActivityManager.getMemoryInfo() para el
 * pico de RAM usado durante la carga y la generación" (sección
 * "Protocolo"). Se muestrea cada 200 ms en una corrutina en paralelo
 * mientras dura la operación medida (carga del modelo o generación de una
 * respuesta), y se conserva el máximo observado (PSS total del proceso).
 */
class RamPeakMonitor(private val context: Context) {

    private val peakKb = AtomicLong(0)
    private var job: Job? = null

    fun start(scope: CoroutineScope) {
        peakKb.set(0)
        job = scope.launch {
            val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
            while (true) {
                val pid = android.os.Process.myPid()
                val info = am.getProcessMemoryInfo(intArrayOf(pid)).firstOrNull()
                val totalPssKb = info?.totalPss?.toLong() ?: Debug.getPss()
                var prev = peakKb.get()
                while (totalPssKb > prev && !peakKb.compareAndSet(prev, totalPssKb)) {
                    prev = peakKb.get()
                }
                delay(200)
            }
        }
    }

    /** Detiene el muestreo y devuelve el pico observado, en MB. */
    fun stopAndGetPeakMb(): Long {
        job?.cancel()
        job = null
        return peakKb.get() / 1024
    }
}

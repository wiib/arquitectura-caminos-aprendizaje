package com.example.llmbenchcollector.collection

import android.app.ActivityManager
import android.content.Context
import java.io.File

data class RamPreflightResult(val seguro: Boolean, val detalle: String)

/**
 * Un crash nativo del motor de inferencia durante la carga (JNI, fuera de
 * la JVM) NO se puede interceptar con try/catch de Kotlin — la única
 * defensa real es evitar el intento cuando es predeciblemente inviable.
 * Esto además coincide exactamente con el criterio que ya usa el
 * documento en "Diseño": "los modelos que no quepan en la RAM disponible
 * de una gama determinada simplemente no se evalúan en esa celda, y esa
 * ausencia de resultado ya es en sí misma un dato relevante".
 *
 * FACTOR_SEGURIDAD es una estimación conservadora, no una cifra medida
 * empíricamente: en la práctica el proceso en ejecución consume bastante
 * más que el tamaño del archivo en disco (KV-cache, buffers de
 * activaciones, overhead del runtime, Android en segundo plano). Ajusta
 * este valor si observas, en tus propias corridas, que el margen real es
 * distinto.
 */
object RamPreflightChecker {

    private const val FACTOR_SEGURIDAD = 1.6

    fun evaluar(context: Context, modelFile: File): RamPreflightResult {
        if (!modelFile.exists()) {
            return RamPreflightResult(
                seguro = false,
                detalle = "El archivo del modelo no existe en ${modelFile.absolutePath}"
            )
        }

        val am = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val info = ActivityManager.MemoryInfo()
        am.getMemoryInfo(info)

        val tamanoModeloMb = modelFile.length() / (1024 * 1024)
        val ramDisponibleMb = info.availMem / (1024 * 1024)
        val requerimientoEstimadoMb = (tamanoModeloMb * FACTOR_SEGURIDAD).toLong()

        val detalle = "modelo≈${tamanoModeloMb}MB, requerimiento_estimado≈${requerimientoEstimadoMb}MB " +
            "(factor ${FACTOR_SEGURIDAD}x), ram_disponible=${ramDisponibleMb}MB, " +
            "lowMemory_del_sistema=${info.lowMemory}"

        val seguro = !info.lowMemory && requerimientoEstimadoMb <= ramDisponibleMb
        return RamPreflightResult(seguro, detalle)
    }
}

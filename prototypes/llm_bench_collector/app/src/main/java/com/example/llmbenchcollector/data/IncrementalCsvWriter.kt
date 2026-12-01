package com.example.llmbenchcollector.data

import java.io.BufferedWriter
import java.io.File
import java.io.FileWriter

/**
 * Defensa principal contra pérdida de datos por crash/OOM/SIGKILL a mitad
 * de la recolección: en vez de acumular los RunRecord en memoria y recién
 * escribir el CSV al final (como hacía la primera versión de
 * BenchmarkRunner), cada fila se escribe y se hace flush() a disco
 * INMEDIATAMENTE después de completarse esa corrida.
 *
 * Esto no protege contra la corrida que está EN CURSO en el momento exacto
 * del crash (esa sí se pierde, porque su RunRecord aún no se ha terminado
 * de construir), pero sí protege todo lo que ya se corrió con éxito antes.
 *
 * Nota sobre durabilidad: flush() empuja el buffer de la app al buffer del
 * sistema operativo, pero no fuerza un fsync físico al almacenamiento. Para
 * el caso de uso (crash de la propia app, no un corte de energía a mitad
 * de una escritura) esto es suficiente y evita el costo de latencia/desgaste
 * de flash de forzar fsync en cada fila. Si te preocupa también un corte de
 * energía real, puedes llamar a `fsync(FileDescriptor)` cada N filas.
 */
class IncrementalCsvWriter(private val file: File) {

    private val writer: BufferedWriter

    init {
        val existiaConContenido = file.exists() && file.length() > 0
        writer = BufferedWriter(FileWriter(file, /* append = */ true))
        if (!existiaConContenido) {
            writer.write(RunRecord.CSV_HEADER)
            writer.newLine()
            writer.flush()
        }
    }

    @Synchronized
    fun append(record: RunRecord) {
        writer.write(record.toCsvRow())
        writer.newLine()
        writer.flush()
    }

    @Synchronized
    fun close() {
        try {
            writer.flush()
            writer.close()
        } catch (e: Exception) {
            // Best-effort: si ya estamos cerrando por un crash, no hay mucho más que hacer.
        }
    }
}

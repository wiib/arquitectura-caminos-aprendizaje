package com.example.llmbenchcollector.data

import android.content.Context
import android.content.Intent
import androidx.core.content.FileProvider
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Implementa el Paso 9 del protocolo: "al cerrar cada bloque, la app
 * exporta el archivo (CSV/JSON) ... y se comparte hacia un repositorio
 * centralizado (ej. una carpeta de Drive)". Usamos el Sharesheet estándar
 * de Android (ACTION_SEND + FileProvider) para no depender de tener
 * internet permanente durante las pruebas (se puede compartir luego por
 * Bluetooth, o abrir el archivo con la app de Drive/Gmail cuando haya red).
 *
 * NOTA: BenchmarkRunner ya NO usa exportCsv/exportJsonl para su archivo
 * principal — desde la corrección de robustez, escribe cada fila de
 * inmediato con IncrementalCsvWriter (para no perder datos si el proceso
 * muere a mitad de la recolección). exportCsv/exportJsonl se mantienen
 * aquí como utilidades de export "todo de una vez" por si las necesitas
 * para otro flujo. `share()` sí se sigue usando (Paso 9: Sharesheet).
 */
object Exporter {

    private fun exportsDir(context: Context): File {
        val dir = File(context.getExternalFilesDir(null), "exports")
        if (!dir.exists()) dir.mkdirs()
        return dir
    }

    /** Devuelve el archivo CSV escrito (una fila por corrida, incluyendo warm-up marcado). */
    fun exportCsv(context: Context, records: List<RunRecord>): File {
        val timestamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        val file = File(exportsDir(context), "llmbench_${timestamp}.csv")
        file.bufferedWriter().use { writer ->
            writer.write(RunRecord.CSV_HEADER)
            writer.newLine()
            for (r in records) {
                writer.write(r.toCsvRow())
                writer.newLine()
            }
        }
        return file
    }

    /** Alternativa JSON Lines, mencionada como formato válido en el documento. */
    fun exportJsonl(context: Context, records: List<RunRecord>): File {
        val timestamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        val file = File(exportsDir(context), "llmbench_${timestamp}.jsonl")
        file.bufferedWriter().use { writer ->
            for (r in records) {
                writer.write(r.toJsonLine())
                writer.newLine()
            }
        }
        return file
    }

    /** Abre el Sharesheet de Android para el archivo exportado. */
    fun share(context: Context, file: File) {
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "text/csv"
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(Intent.createChooser(intent, "Compartir resultados de benchmark"))
    }
}

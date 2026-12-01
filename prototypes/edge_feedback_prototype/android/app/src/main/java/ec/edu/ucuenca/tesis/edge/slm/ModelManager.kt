package ec.edu.ucuenca.tesis.edge.slm

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

/**
 * Localiza los modelos en el almacenamiento de la app: Gemma 4 E2B (.litertlm, LiteRT-LM) y
 * Ternary Bonsai 2 2B (.gguf, llama.cpp). Si hay varios, se usa el elegido en Diagnóstico.
 *
 * Opción A (desarrollo): adb push <modelo> /sdcard/Android/data/ec.edu.ucuenca.tesis.edge/files/models/
 * Opción B (en el teléfono): botón "Importar modelo" → selector de archivos → se copia aquí.
 */
class ModelManager(private val context: Context) {

    companion object {
        val EXTENSIONS = listOf(".litertlm", ".gguf")
        private const val PREFS = "modelos"
        private const val KEY_SELECTED = "seleccionado"
    }

    private val prefs get() = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    val modelsDir: File
        get() = File(context.getExternalFilesDir(null) ?: context.filesDir, "models").apply { mkdirs() }

    fun listModels(): List<File> = modelsDir.listFiles()
        ?.filter { f -> f.isFile && f.length() > 0 && EXTENSIONS.any { f.name.endsWith(it, ignoreCase = true) } }
        ?.sortedBy { it.name }
        .orEmpty()

    /** El modelo elegido en Diagnóstico; si no hay elección, el más grande (comportamiento anterior). */
    fun findModel(): File? {
        val models = listModels()
        val selected = prefs.getString(KEY_SELECTED, null)
        return models.firstOrNull { it.name == selected } ?: models.maxByOrNull { it.length() }
    }

    fun select(fileName: String) = prefs.edit().putString(KEY_SELECTED, fileName).apply()

    suspend fun importFrom(uri: Uri, onProgress: (Float) -> Unit): File = withContext(Dispatchers.IO) {
        val resolver = context.contentResolver
        var name = "gemma-4-E2B-it.litertlm"
        var size = -1L
        resolver.query(uri, null, null, null, null)?.use { c ->
            if (c.moveToFirst()) {
                val n = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                val s = c.getColumnIndex(OpenableColumns.SIZE)
                if (n >= 0) name = c.getString(n) ?: name
                if (s >= 0) size = c.getLong(s)
            }
        }
        require(EXTENSIONS.any { name.endsWith(it, ignoreCase = true) }) {
            "El archivo debe ser .litertlm (LiteRT-LM) o .gguf (llama.cpp)"
        }
        val target = File(modelsDir, name)
        val tmp = File(modelsDir, "$name.part")
        resolver.openInputStream(uri).use { input ->
            requireNotNull(input) { "No se pudo abrir el archivo" }
            tmp.outputStream().use { out ->
                val buffer = ByteArray(1 shl 20)
                var copied = 0L
                while (true) {
                    val read = input.read(buffer)
                    if (read < 0) break
                    out.write(buffer, 0, read)
                    copied += read
                    if (size > 0) onProgress(copied.toFloat() / size)
                }
            }
        }
        if (target.exists()) target.delete()
        check(tmp.renameTo(target)) { "No se pudo mover el modelo a ${target.path}" }
        target
    }
}

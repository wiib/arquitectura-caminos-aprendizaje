package ec.edu.ucuenca.tesis.edge.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import java.io.File
import java.security.MessageDigest
import java.util.zip.ZipFile

/** Entrada de `manifest.json` → `media_assets` (ADR-015 §6): dónde está la imagen y su suma SHA-256. */
@Serializable
data class MediaAssetEntry(
    val path: String,
    @SerialName("mime_type") val mimeType: String,
    val sha256: String,
    @SerialName("size_bytes") val sizeBytes: Long,
    val width: Int = 0,
    val height: Int = 0,
    val origin: String = "",
)

/**
 * Imágenes empaquetadas de un bundle (ADR-015, RNF-06): resuelve el `asset_id` de un espacio `MEDIA` a los
 * bytes de `media/<asset_id>.<ext>` sin conexión. Solo entrega un archivo si su ruta está bajo `media/`, su tipo
 * es PNG, JPEG o WebP y su tamaño y SHA-256 coinciden con el manifiesto; si no, devuelve null y la app muestra el
 * texto alternativo del espacio.
 *
 * El prototipo carga hoy el bundle de ejemplo desde `assets` (sin imágenes), así que la app usa [EMPTY] hasta que
 * exista la importación del `.bundle` (RF-13/RF-14); [fromZip] y [fromDirectory] leen un paquete real.
 */
class BundleMedia(
    private val entries: Map<String, MediaAssetEntry>,
    private val read: (String) -> ByteArray?,
) {
    val assetIds: Set<String> get() = entries.keys

    fun imageBytes(assetId: String): ByteArray? {
        val entry = entries[assetId] ?: return null
        if (!isSafe(entry)) return null
        val bytes = runCatching { read(entry.path) }.getOrNull() ?: return null
        if (bytes.size.toLong() != entry.sizeBytes) return null
        return bytes.takeIf { sha256(it) == entry.sha256.lowercase() }
    }

    companion object {
        val EMPTY = BundleMedia(emptyMap()) { null }

        private val IMAGE_TYPES = setOf("image/png", "image/jpeg", "image/webp")
        private const val MANIFEST = "manifest.json"

        /** `media_assets` de un `manifest.json`; un manifiesto sin imágenes da un mapa vacío. */
        fun parseManifest(text: String): Map<String, MediaAssetEntry> {
            val assets = BundleJson.parseToJsonElement(text).jsonObject["media_assets"] as? JsonObject ?: return emptyMap()
            return assets.mapValues { (_, value) -> BundleJson.decodeFromJsonElement(MediaAssetEntry.serializer(), value) }
        }

        /** Lee el `.bundle` (ZIP) sin extraerlo; cada imagen se lee al pedirla. */
        fun fromZip(file: File): BundleMedia {
            val manifest = ZipFile(file).use { zip ->
                val entry = zip.getEntry(MANIFEST) ?: return EMPTY
                zip.getInputStream(entry).use { it.readBytes() }.toString(Charsets.UTF_8)
            }
            return BundleMedia(parseManifest(manifest)) { path ->
                ZipFile(file).use { zip -> zip.getEntry(path)?.let { entry -> zip.getInputStream(entry).use { it.readBytes() } } }
            }
        }

        /** Lee un `.bundle` ya extraído en [dir]. */
        fun fromDirectory(dir: File): BundleMedia {
            val manifest = File(dir, MANIFEST).takeIf { it.isFile } ?: return EMPTY
            val root = dir.canonicalFile
            return BundleMedia(parseManifest(manifest.readText(Charsets.UTF_8))) { path ->
                File(root, path).canonicalFile.takeIf { it.isFile && it.path.startsWith(root.path + File.separator) }?.readBytes()
            }
        }

        private fun isSafe(entry: MediaAssetEntry): Boolean =
            entry.mimeType in IMAGE_TYPES &&
                entry.path.startsWith("media/") &&
                '\\' !in entry.path &&
                entry.path.split('/').none { it == ".." || it.isEmpty() }

        internal fun sha256(bytes: ByteArray): String =
            MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
    }
}

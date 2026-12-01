package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleJson
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonObject
import java.io.File
import java.security.MessageDigest
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import java.util.zip.ZipOutputStream

/**
 * Paquete de prueba armado con el empaquetador real del servidor (`tools/generar_bundle_prueba.py`) y utilidades para
 * alterarlo en las pruebas de [ec.edu.ucuenca.tesis.edge.data.BundleArchive] y [ec.edu.ucuenca.tesis.edge.data.BundleStore].
 */
object BundlePackageFixtures {
    const val RESOURCE = "bundle_node_v5_smoke.bundle"
    const val SOURCE_JSON = "bundle_node_v5_smoke.json"

    fun copyTo(dir: File, name: String = RESOURCE): File {
        val target = File(dir, name)
        resourceStream(RESOURCE).use { input -> target.outputStream().use { input.copyTo(it) } }
        return target
    }

    fun resourceText(name: String): String = resourceStream(name).use { it.readBytes().toString(Charsets.UTF_8) }

    private fun resourceStream(name: String) =
        requireNotNull(javaClass.classLoader?.getResourceAsStream(name)) { "Falta el recurso de prueba $name" }

    fun sha256(bytes: ByteArray) = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    fun entries(file: File): LinkedHashMap<String, ByteArray> = ZipFile(file).use { zip ->
        val out = LinkedHashMap<String, ByteArray>()
        zip.entries().asSequence().forEach { e -> out[e.name] = zip.getInputStream(e).use { it.readBytes() } }
        out
    }

    fun write(entries: Map<String, ByteArray>, file: File): File {
        ZipOutputStream(file.outputStream()).use { zip ->
            for ((name, bytes) in entries) {
                zip.putNextEntry(ZipEntry(name))
                zip.write(bytes)
                zip.closeEntry()
            }
        }
        return file
    }

    fun json(bytes: ByteArray): JsonObject = BundleJson.parseToJsonElement(bytes.toString(Charsets.UTF_8)).jsonObject

    fun bytes(obj: JsonElement): ByteArray = obj.toString().toByteArray(Charsets.UTF_8)

    fun with(obj: JsonObject, key: String, value: JsonElement) = JsonObject(obj + (key to value))

    /**
     * Reemplaza [path] por [content] y actualiza su suma en `manifest.json`, como lo haría un empaquetador que armó
     * un paquete coherente pero con otro contenido.
     */
    fun replaceConsistently(entries: LinkedHashMap<String, ByteArray>, path: String, content: ByteArray) {
        entries[path] = content
        val manifest = json(entries.getValue("manifest.json"))
        val checksums = manifest.getValue("file_checksums").jsonObject
        entries["manifest.json"] = bytes(with(manifest, "file_checksums", JsonObject(checksums + (path to JsonPrimitive(sha256(content))))))
    }

    /** El mismo camino con otra versión, coherente en `graph.json` y `manifest.json`. */
    fun withVersion(source: File, version: Int, target: File): File {
        val entries = entries(source)
        val graph = json(entries.getValue("graph.json"))
        replaceConsistently(entries, "graph.json", bytes(with(graph, "version", JsonPrimitive(version))))
        val manifest = json(entries.getValue("manifest.json"))
        entries["manifest.json"] = bytes(with(manifest, "version", JsonPrimitive(version)))
        return write(entries, target)
    }
}

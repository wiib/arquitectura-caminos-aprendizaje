package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleMedia
import ec.edu.ucuenca.tesis.edge.data.MediaAssetEntry
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.nio.file.Files
import java.security.MessageDigest
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

/**
 * Imágenes empaquetadas (ADR-015 §6, RNF-06): la app solo muestra un archivo de `media/` cuyo tamaño y SHA-256
 * coinciden con `manifest.json`; cualquier otra cosa cae al texto alternativo del espacio.
 */
class BundleMediaTest {

    private val png = byteArrayOf(0x89.toByte(), 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 1, 2, 3, 4)

    private fun sha(bytes: ByteArray) = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    private fun manifest(path: String = "media/img_1.png", digest: String = sha(png), size: Int = png.size, mime: String = "image/png") = """
        {
          "bundle_id": "b1",
          "file_checksums": {},
          "media_assets": {
            "img_1": {"path": "$path", "mime_type": "$mime", "sha256": "$digest", "size_bytes": $size,
                      "width": 640, "height": 480, "origin": "AI_GENERATED"}
          }
        }
    """.trimIndent()

    private fun media(manifestText: String, files: Map<String, ByteArray>) =
        BundleMedia(BundleMedia.parseManifest(manifestText)) { files[it] }

    @Test
    fun `lee las entradas de media_assets del manifiesto`() {
        val entries = BundleMedia.parseManifest(manifest())
        assertEquals(
            MediaAssetEntry("media/img_1.png", "image/png", sha(png), png.size.toLong(), 640, 480, "AI_GENERATED"),
            entries["img_1"],
        )
    }

    @Test
    fun `un manifiesto sin imagenes no tiene entradas`() {
        assertTrue(BundleMedia.parseManifest("""{"bundle_id": "b1", "media_assets": {}}""").isEmpty())
        assertTrue(BundleMedia.parseManifest("""{"bundle_id": "b1"}""").isEmpty())
    }

    @Test
    fun `entrega la imagen cuando el tamano y la suma coinciden`() {
        assertArrayEquals(png, media(manifest(), mapOf("media/img_1.png" to png)).imageBytes("img_1"))
    }

    @Test
    fun `rechaza un archivo alterado, de otro tamano o ausente`() {
        val altered = png.copyOf().also { it[11] = 9 }
        assertNull(media(manifest(), mapOf("media/img_1.png" to altered)).imageBytes("img_1"))
        assertNull(media(manifest(size = png.size + 1), mapOf("media/img_1.png" to png)).imageBytes("img_1"))
        assertNull(media(manifest(), emptyMap()).imageBytes("img_1"))
        assertNull(media(manifest(), mapOf("media/img_1.png" to png)).imageBytes("img_desconocida"))
    }

    @Test
    fun `rechaza rutas fuera de media y tipos que no son imagen`() {
        for (path in listOf("graph.json", "media/../manifest.json", "media//img.png", "media\\img.png")) {
            assertNull(path, media(manifest(path = path.replace("\\", "\\\\")), mapOf(path to png)).imageBytes("img_1"))
        }
        assertNull(media(manifest(mime = "image/svg+xml"), mapOf("media/img_1.png" to png)).imageBytes("img_1"))
    }

    @Test
    fun `lee la imagen desde el bundle zip sin extraerlo`() {
        val zip = File.createTempFile("ruta", ".bundle").apply { deleteOnExit() }
        ZipOutputStream(zip.outputStream()).use { out ->
            out.putNextEntry(ZipEntry("manifest.json")); out.write(manifest().toByteArray()); out.closeEntry()
            out.putNextEntry(ZipEntry("media/img_1.png")); out.write(png); out.closeEntry()
        }
        val media = BundleMedia.fromZip(zip)
        assertEquals(setOf("img_1"), media.assetIds)
        assertArrayEquals(png, media.imageBytes("img_1"))
    }

    @Test
    fun `lee la imagen desde un bundle extraido y no sale de su carpeta`() {
        val dir = Files.createTempDirectory("ruta").toFile().apply { deleteOnExit() }
        File(dir, "manifest.json").writeText(manifest())
        File(dir, "media").mkdirs()
        File(dir, "media/img_1.png").writeBytes(png)
        assertArrayEquals(png, BundleMedia.fromDirectory(dir).imageBytes("img_1"))

        assertTrue(BundleMedia.fromDirectory(File(dir, "no-existe")).assetIds.isEmpty())
        dir.deleteRecursively()
    }
}

package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.BundlePackageFixtures.bytes
import ec.edu.ucuenca.tesis.edge.BundlePackageFixtures.json
import ec.edu.ucuenca.tesis.edge.BundlePackageFixtures.replaceConsistently
import ec.edu.ucuenca.tesis.edge.BundlePackageFixtures.with
import ec.edu.ucuenca.tesis.edge.data.BundleArchive
import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

/**
 * Lectura del `.bundle` que arma el servidor al aprobar (PLAN-consumo-material.md, F1): la app reconstruye el mismo
 * camino que se empaquetó y rechaza el paquete entero si un archivo falta, cambió o no está protegido por el manifiesto.
 */
class BundleArchiveTest {

    @get:Rule
    val tmp = TemporaryFolder()

    private fun rejected(result: BundleArchive.Result, fragment: String) {
        assertTrue("Se esperaba un rechazo, llegó $result", result is BundleArchive.Result.Rejected)
        val reason = (result as BundleArchive.Result.Rejected).reason
        assertTrue("El motivo «$reason» no menciona «$fragment»", fragment in reason)
    }

    private fun altered(change: (LinkedHashMap<String, ByteArray>) -> Unit): BundleArchive.Result {
        val entries = BundlePackageFixtures.entries(BundlePackageFixtures.copyTo(tmp.root))
        change(entries)
        return BundleArchive.open(BundlePackageFixtures.write(entries, tmp.newFile("alterado.bundle")))
    }

    @Test
    fun `reconstruye el mismo camino que empaqueto el servidor`() {
        val result = BundleArchive.open(BundlePackageFixtures.copyTo(tmp.root))
        assertTrue("$result", result is BundleArchive.Result.Ok)
        val ok = result as BundleArchive.Result.Ok
        val source = BundleJson.decodeFromString(LearningPathBundle.serializer(), BundlePackageFixtures.resourceText(BundlePackageFixtures.SOURCE_JSON))

        assertEquals(source.bundleId, ok.bundle.bundleId)
        assertEquals(source.version, ok.bundle.version)
        assertEquals(source.metadata, ok.bundle.metadata)
        assertEquals(source.edges, ok.bundle.edges)
        assertEquals(source.nodes.map { it.nodeId }, ok.bundle.nodes.map { it.nodeId })
        assertEquals(source.nodes, ok.bundle.nodes)
        assertEquals(source.metadata.title, ok.manifest.curriculumUnit)
    }

    @Test
    fun `conserva los valores de las plantillas de ADR-018`() {
        val ok = BundleArchive.open(BundlePackageFixtures.copyTo(tmp.root)) as BundleArchive.Result.Ok
        val withValues = ok.bundle.nodes.flatMap { it.artifacts }.filter { it.payload.feedbackVariables.isNotEmpty() }
        assertTrue("El camino node-v5 debería traer valores de las plantillas", withValues.isNotEmpty())
    }

    @Test
    fun `rechaza un artefacto alterado`() {
        rejected(altered { it["artifacts/art_01_01.json"] = it.getValue("artifacts/art_01_01.json") + ' '.code.toByte() }, "no coincide")
    }

    @Test
    fun `rechaza un paquete al que le falta un artefacto`() {
        rejected(altered { it.remove("artifacts/art_01_02.json") }, "Falta artifacts/art_01_02.json")
    }

    @Test
    fun `rechaza un paquete sin manifiesto`() {
        rejected(altered { it.remove("manifest.json") }, "manifest.json")
    }

    @Test
    fun `rechaza una ruta insegura en el manifiesto`() {
        rejected(altered { entries ->
            val manifest = json(entries.getValue("manifest.json"))
            val checksums = manifest.getValue("file_checksums").jsonObject
            entries["manifest.json"] = bytes(with(manifest, "file_checksums", JsonObject(checksums + ("../fuera.json" to JsonPrimitive("0".repeat(64))))))
        }, "Ruta no permitida")
    }

    @Test
    fun `rechaza un grafo de otra version que el manifiesto`() {
        rejected(altered { entries ->
            replaceConsistently(entries, "graph.json", bytes(with(json(entries.getValue("graph.json")), "version", JsonPrimitive(9))))
        }, "no describen el mismo camino")
    }

    @Test
    fun `rechaza un nodo sin artefactos aunque el paquete sea coherente`() {
        rejected(altered { entries ->
            val graph = json(entries.getValue("graph.json"))
            val nodes = graph.getValue("nodes").jsonArray.mapIndexed { i, n ->
                if (i == 0) with(n.jsonObject, "artifact_ids", JsonArray(emptyList())) else n
            }
            replaceConsistently(entries, "graph.json", bytes(with(graph, "nodes", JsonArray(nodes))))
        }, "no tiene artefactos")
    }

    @Test
    fun `rechaza un archivo que no es ZIP`() {
        val file = tmp.newFile("no_es_zip.bundle").apply { writeText("hola") }
        assertTrue(BundleArchive.open(file) is BundleArchive.Result.Rejected)
    }

    @Test
    fun `acepta solo rutas relativas sin saltos`() {
        assertTrue(BundleArchive.isSafePath("artifacts/art_01.json"))
        assertTrue(BundleArchive.isSafePath("media/img_1.png"))
        listOf("", "/etc/passwd", "../x.json", "media/../../x", "media\\x.png", "media//x.png").forEach {
            assertFalse("«$it» no debería aceptarse", BundleArchive.isSafePath(it))
        }
    }
}

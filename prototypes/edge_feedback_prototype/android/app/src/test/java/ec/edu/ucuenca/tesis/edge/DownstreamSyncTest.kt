package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleArchive
import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.BundleStore
import ec.edu.ucuenca.tesis.edge.data.InMemoryInstalledBundleIndex
import ec.edu.ucuenca.tesis.edge.sync.DownstreamSync
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.mockwebserver.Dispatcher
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.RecordedRequest
import okhttp3.mockwebserver.SocketPolicy
import okio.Buffer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

/**
 * Sincronización descendente contra un servidor HTTP falso (PLAN-consumo-material.md, F3; RF-14 (b)). El servidor
 * imita `GET /api/v1/sync/classes/{code}`, `POST /api/v1/sync/downstream` y la descarga del `.bundle`, con el paquete de
 * prueba armado por el empaquetador real.
 */
class DownstreamSyncTest {

    @get:Rule
    val tmp = TemporaryFolder()

    private lateinit var server: MockWebServer
    private lateinit var store: BundleStore
    private lateinit var bundleBytes: ByteArray
    private lateinit var bundleId: String
    private val requests = mutableListOf<RecordedRequest>()

    /** Lo que responde el servidor falso; cada prueba lo ajusta. */
    private var pendingJson: () -> String = { "" }
    private var download: () -> MockResponse = { MockResponse().setBody(Buffer().write(bundleBytes)) }
    private var downstreamStatus = 200
    private var downstreamBody: (() -> String)? = null

    private val code = "K7MP2Q"

    @Before
    fun setUp() {
        val file = BundlePackageFixtures.copyTo(tmp.newFolder())
        bundleBytes = file.readBytes()
        bundleId = (BundleArchive.open(file) as BundleArchive.Result.Ok).manifest.bundleId
        store = BundleStore(File(tmp.root, "bundles"), InMemoryInstalledBundleIndex())
        pendingJson = { pending(bundleId, 1, BundlePackageFixtures.sha256(bundleBytes)) }

        server = MockWebServer()
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                requests += request
                val path = request.path.orEmpty()
                return when {
                    path == "/api/v1/sync/classes/$code" ->
                        json(200, """{"class_code": "$code", "course_name": "9no A – Matemática", "assigned_bundles": 1}""")
                    path.startsWith("/api/v1/sync/classes/") ->
                        json(404, """{"detail": "No existe un curso con ese código. Revisa el código con tu docente."}""")
                    path == "/api/v1/sync/downstream" ->
                        json(downstreamStatus, downstreamBody?.invoke() ?: """{"client_id": "c1", "pending_bundles": [${pendingJson()}]}""")
                    path.startsWith("/api/v1/curriculum/bundles/") -> download()
                    else -> MockResponse().setResponseCode(500)
                }
            }
        }
        server.start()
    }

    @After
    fun tearDown() {
        runCatching { server.shutdown() }
    }

    private fun json(status: Int, body: String) =
        MockResponse().setResponseCode(status).setHeader("Content-Type", "application/json").setBody(body)

    private fun pending(id: String, version: Int, sha: String) =
        """{"bundle_id": "$id", "version": $version, "payload_sha256": "$sha", "curriculum_unit": "Inecuaciones",
           "download_url": "/api/v1/curriculum/bundles/$id/download?version=$version"}"""

    private fun sync() = DownstreamSync(server.url("/"), store)

    private fun downstreamRequest() = BundleJson.parseToJsonElement(
        requests.last { it.path == "/api/v1/sync/downstream" }.body.readUtf8(),
    ).jsonObject

    // ------------------------------------------------------------------ código de clase
    @Test
    fun `un codigo valido devuelve el nombre del curso`() {
        val result = sync().validate(code)
        assertEquals(DownstreamSync.LinkResult.Linked(code, "9no A – Matemática", 1), result)
    }

    @Test
    fun `un codigo desconocido devuelve el mensaje del servidor`() {
        val result = sync().validate("ZZZZZZ") as DownstreamSync.LinkResult.Rejected
        assertTrue(result.message.contains("código"))
    }

    @Test
    fun `sin servidor el codigo queda para validarse despues`() {
        val client = sync()
        server.shutdown()
        assertTrue(client.validate(code) is DownstreamSync.LinkResult.Offline)
    }

    // ------------------------------------------------------------------ sincronización
    @Test
    fun `descarga verifica e instala lo pendiente y envia el codigo y lo instalado`() {
        val report = sync().sync("c1", code)

        assertNull(report.error)
        assertEquals(listOf(bundleId), report.installed.map { it.bundleId })
        assertEquals(listOf(bundleId), store.installed().map { it.bundleId })
        val sent = downstreamRequest()
        assertEquals("c1", sent["client_id"]!!.jsonPrimitive.content)
        assertEquals(code, sent["class_code"]!!.jsonPrimitive.content)
        assertTrue(sent["installed_bundles"]!!.jsonArray.isEmpty())

        pendingJson = { "" }
        sync().sync("c1", code)
        val second = downstreamRequest()["installed_bundles"]!!.jsonArray.single().jsonObject
        assertEquals(bundleId, second["bundle_id"]!!.jsonPrimitive.content)
        assertEquals(1, second["version"]!!.jsonPrimitive.int)
    }

    @Test
    fun `rechaza una descarga con otra suma y no instala nada`() {
        pendingJson = { pending(bundleId, 1, "0".repeat(64)) }
        val report = sync().sync("c1", code)
        assertNull(report.error)
        assertTrue(report.installed.isEmpty())
        assertEquals(1, report.rejected.size)
        assertTrue(report.rejected.single().reason.contains("no coincide"))
        assertTrue(store.installed().isEmpty())
    }

    @Test
    fun `rechaza un paquete que no es el camino anunciado`() {
        pendingJson = { pending("otro-camino", 1, BundlePackageFixtures.sha256(bundleBytes)) }
        val report = sync().sync("c1", code)
        assertTrue(report.rejected.single().reason.contains("anunció"))
        assertTrue(store.installed().isEmpty())
    }

    @Test
    fun `un corte durante la descarga detiene el ciclo sin instalar el paquete a medias`() {
        download = { MockResponse().setBody(Buffer().write(bundleBytes)).setSocketPolicy(SocketPolicy.DISCONNECT_DURING_RESPONSE_BODY) }
        val report = sync().sync("c1", code)
        assertTrue(report.error!!.contains("conexión"))
        assertTrue(store.installed().isEmpty())
        assertTrue(store.dir.listFiles().orEmpty().none { it.name.startsWith(".tmp-") })
    }

    @Test
    fun `un corte en la siguiente sincronizacion conserva lo ya instalado`() {
        val client = sync()
        client.sync("c1", code)
        server.shutdown()
        val report = client.sync("c1", code)
        assertTrue(report.error!!.contains("Sin conexión"))
        assertEquals(listOf(bundleId), store.installed().map { it.bundleId })
    }

    @Test
    fun `un codigo rechazado al sincronizar devuelve el mensaje del servidor`() {
        downstreamStatus = 404
        downstreamBody = { """{"detail": "No existe un curso con ese código. Revisa el código con tu docente."}""" }
        val report = sync().sync("c1", "ZZZZZZ")
        assertTrue(report.error!!.contains("código"))
        assertTrue(store.installed().isEmpty())
    }

    @Test
    fun `sin codigo envia class_code nulo`() {
        pendingJson = { "" }
        sync().sync("c1", null)
        assertEquals("null", downstreamRequest()["class_code"].toString())
    }

    @Test
    fun `la url del servidor se lee de Ajustes`() {
        assertEquals("http://10.0.2.2:8000/", DownstreamSync.parseServerUrl(DownstreamSync.DEFAULT_SERVER_URL).toString())
        assertEquals("http://192.168.1.20:8000/", DownstreamSync.parseServerUrl(" http://192.168.1.20:8000/ ").toString())
        assertNull(DownstreamSync.parseServerUrl("192.168.1.20:8000"))
        assertNull(DownstreamSync.parseServerUrl("ftp://servidor"))
    }
}

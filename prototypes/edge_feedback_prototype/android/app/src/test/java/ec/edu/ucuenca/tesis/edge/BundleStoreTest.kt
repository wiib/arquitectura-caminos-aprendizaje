package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleArchive
import ec.edu.ucuenca.tesis.edge.data.BundleStore
import ec.edu.ucuenca.tesis.edge.data.InMemoryInstalledBundleIndex
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

/**
 * Instalación de caminos en el teléfono (PLAN-consumo-material.md, F1; ADR-002): atómica, con índice, sin perder la
 * versión anterior ante un paquete corrupto o una suma distinta, y sin aceptar versiones viejas.
 */
class BundleStoreTest {

    @get:Rule
    val tmp = TemporaryFolder()

    private val now = 1_800_000_000_000L

    /** Un mismo índice para todas las instancias de la prueba, como la tabla SQLite en el teléfono. */
    private val index = InMemoryInstalledBundleIndex()
    private fun store() = BundleStore(File(tmp.root, "bundles"), index, clock = { now })
    private fun fixture() = BundlePackageFixtures.copyTo(tmp.newFolder())

    private fun installed(result: BundleStore.InstallResult): BundleStore.InstallResult.Installed {
        assertTrue("Se esperaba una instalación, llegó $result", result is BundleStore.InstallResult.Installed)
        return result as BundleStore.InstallResult.Installed
    }

    private fun rejected(result: BundleStore.InstallResult, fragment: String) {
        assertTrue("Se esperaba un rechazo, llegó $result", result is BundleStore.InstallResult.Rejected)
        val reason = (result as BundleStore.InstallResult.Rejected).reason
        assertTrue("El motivo «$reason» no menciona «$fragment»", fragment in reason)
    }

    private fun leftovers(store: BundleStore) = store.dir.listFiles().orEmpty().filter { it.name.startsWith(".tmp-") || it.name.endsWith(".tmp") }

    @Test
    fun `instala un camino verificado y lo registra en el indice`() {
        val store = store()
        val source = fixture()
        val result = installed(store.install(source, expectedSha256 = BundleArchive.sha256(source)))

        assertNull(result.previousVersion)
        assertEquals(1, result.entry.version)
        assertEquals(now, result.entry.installedAtMs)
        assertEquals(listOf(result.entry), store.installed())
        assertTrue(store.fileOf(result.entry).exists())
        assertTrue(store.open(result.entry.bundleId) is BundleArchive.Result.Ok)
        assertTrue(leftovers(store).isEmpty())
    }

    @Test
    fun `otra instancia ve lo instalado a traves del indice`() {
        val entry = installed(store().install(fixture())).entry
        assertEquals(listOf(entry), store().installed())
    }

    @Test
    fun `rechaza una suma distinta a la anunciada y no deja nada`() {
        val store = store()
        rejected(store.install(fixture(), expectedSha256 = "0".repeat(64)), "no coincide")
        assertTrue(store.installed().isEmpty())
        assertTrue(leftovers(store).isEmpty())
    }

    @Test
    fun `rechaza la misma version y conserva la instalada`() {
        val store = store()
        val first = installed(store.install(fixture())).entry
        rejected(store.install(fixture()), "Ya está instalada la versión 1")
        assertEquals(listOf(first), store.installed())
    }

    @Test
    fun `una version nueva reemplaza a la anterior y borra su archivo`() {
        val store = store()
        val v1 = installed(store.install(fixture())).entry
        val v2File = BundlePackageFixtures.withVersion(fixture(), 2, File(tmp.newFolder(), "v2.bundle"))

        val v2 = installed(store.install(v2File))
        assertEquals(1, v2.previousVersion)
        assertEquals(listOf(2), store.installed().map { it.version })
        assertFalse(store.fileOf(v1).exists())
        val reopened = store.open(v2.entry.bundleId) as BundleArchive.Result.Ok
        assertEquals(2, reopened.bundle.version)
    }

    @Test
    fun `un paquete corrupto no reemplaza a la version instalada`() {
        val store = store()
        val v1 = installed(store.install(fixture())).entry
        val v2File = BundlePackageFixtures.withVersion(fixture(), 2, File(tmp.newFolder(), "v2.bundle"))
        val entries = BundlePackageFixtures.entries(v2File)
        entries["artifacts/art_01_01.json"] = "{}".toByteArray()
        BundlePackageFixtures.write(entries, v2File)

        rejected(store.install(v2File), "no coincide")
        assertEquals(listOf(v1), store.installed())
        assertTrue(store.open(v1.bundleId) is BundleArchive.Result.Ok)
        assertTrue(leftovers(store).isEmpty())
    }

    @Test
    fun `detecta un archivo instalado que se altero despues`() {
        val store = store()
        val entry = installed(store.install(fixture())).entry
        val entries = BundlePackageFixtures.entries(store.fileOf(entry))
        entries["graph.json"] = entries.getValue("graph.json") + ' '.code.toByte()
        BundlePackageFixtures.write(entries, store.fileOf(entry))
        assertTrue(store.open(entry.bundleId) is BundleArchive.Result.Rejected)
    }

    @Test
    fun `un camino que no esta instalado no se abre`() {
        assertTrue(store().open("no-existe") is BundleArchive.Result.Rejected)
    }
}

package ec.edu.ucuenca.tesis.edge

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import ec.edu.ucuenca.tesis.edge.data.InstalledBundle
import ec.edu.ucuenca.tesis.edge.data.SqliteInstalledBundleIndex
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/**
 * Tabla `installed_bundle` de la base local (PLAN-consumo-material.md, CM-D4). Corre en el teléfono o el emulador:
 *
 *     adb shell am instrument -w -e class ec.edu.ucuenca.tesis.edge.InstalledBundleIndexTest \
 *         ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
 *
 * Usa una base de prueba aparte; no toca `edge_local.db`.
 */
@RunWith(AndroidJUnit4::class)
class InstalledBundleIndexTest {

    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private lateinit var index: SqliteInstalledBundleIndex

    private fun entry(id: String, version: Int, title: String) = InstalledBundle(
        bundleId = id, version = version, sha256 = "a".repeat(64), title = title, subject = "MATHEMATICS",
        gradeLevel = "NOVENO_EGB", file = "learning_path_${id}_v$version.bundle", installedAtMs = 1_800_000_000_000L,
    )

    @Before
    fun setUp() {
        context.deleteDatabase(DB)
        index = SqliteInstalledBundleIndex(context, DB)
    }

    @After
    fun tearDown() {
        index.close()
        context.deleteDatabase(DB)
    }

    @Test
    fun guardaYLeeUnCamino() {
        val e = entry("b1", 1, "Ecuaciones")
        index.upsert(e)
        assertEquals(e, index.get("b1"))
        assertEquals(listOf(e), index.all())
    }

    @Test
    fun unaVersionNuevaReemplazaLaFila() {
        index.upsert(entry("b1", 1, "Ecuaciones"))
        val v2 = entry("b1", 2, "Ecuaciones")
        index.upsert(v2)
        assertEquals(listOf(v2), index.all())
    }

    @Test
    fun ordenaPorTituloSinDistinguirMayusculas() {
        index.upsert(entry("b2", 1, "sistemas"))
        index.upsert(entry("b1", 1, "Ecuaciones"))
        assertEquals(listOf("b1", "b2"), index.all().map { it.bundleId })
    }

    @Test
    fun persisteEntreInstancias() {
        index.upsert(entry("b1", 1, "Ecuaciones"))
        index.close()
        index = SqliteInstalledBundleIndex(context, DB)
        assertEquals(1, index.all().size)
        assertNull(index.get("otro"))
    }

    private companion object {
        const val DB = "edge_local_test.db"
    }
}

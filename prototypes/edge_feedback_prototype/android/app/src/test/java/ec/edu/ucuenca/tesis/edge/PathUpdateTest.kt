package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.core.GraphNavigator
import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import ec.edu.ucuenca.tesis.edge.data.PathProgress
import org.junit.Assert.assertEquals
import org.junit.Test

/**
 * Avance del estudiante cuando llega otra versión del camino (PLAN-consumo-material.md, CM-D11): la app lo actualiza
 * al salir de la actividad y retoma donde iba, salvo que el nodo ya no exista en la nueva versión.
 */
class PathUpdateTest {

    private val bundle = BundleJson.decodeFromString(
        LearningPathBundle.serializer(), BundlePackageFixtures.resourceText(BundlePackageFixtures.SOURCE_JSON),
    )
    private val entry = GraphNavigator.entryNodeId(bundle)

    @Test
    fun `si los nodos siguen en la nueva version, el avance no cambia`() {
        val progress = PathProgress("node_03", setOf("node_01", "node_02"))
        assertEquals(progress, progress.alignedTo(bundle, entry))
    }

    @Test
    fun `si el nodo actual ya no existe, vuelve a la entrada y conserva los completados que siguen`() {
        val progress = PathProgress("node_eliminado", setOf("node_01", "otro_eliminado"))
        assertEquals(PathProgress(entry, setOf("node_01")), progress.alignedTo(bundle, entry))
    }
}

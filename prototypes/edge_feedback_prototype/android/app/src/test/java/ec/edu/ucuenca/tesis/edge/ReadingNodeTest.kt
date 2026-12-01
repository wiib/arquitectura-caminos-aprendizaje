package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.core.GraphNavigator
import ec.edu.ucuenca.tesis.edge.core.TransitionType
import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/**
 * Nodos sin evaluación en un camino generado por el servidor (PLAN-consumo-material.md, F5): la prueba de extremo a
 * extremo mostró que el primer nodo del camino node-v5 solo trae lecturas y la app dejaba la pantalla en blanco. El
 * estudiante lo lee, toca «Continuar» y avanza por el prerrequisito como tras un acierto.
 */
class ReadingNodeTest {

    private val bundle = BundleJson.decodeFromString(
        LearningPathBundle.serializer(), BundlePackageFixtures.resourceText(BundlePackageFixtures.SOURCE_JSON),
    )

    @Test
    fun `el camino del servidor tiene un nodo de solo lectura`() {
        val first = bundle.node(GraphNavigator.entryNodeId(bundle))
        assertNull(first.assessment)
        assertEquals(2, first.readings.size)
    }

    @Test
    fun `un nodo de lectura avanza al siguiente por el prerrequisito`() {
        val decision = GraphNavigator(bundle).advanceWithoutAssessment("node_01")
        assertEquals(TransitionType.STANDARD_ADVANCE, decision.transition)
        assertEquals("node_02", decision.nextNodeId)
    }

    @Test
    fun `el ultimo nodo sin salida completa el camino`() {
        val decision = GraphNavigator(bundle).advanceWithoutAssessment("node_04")
        assertEquals(TransitionType.PATH_COMPLETED, decision.transition)
        assertNull(decision.nextNodeId)
    }
}

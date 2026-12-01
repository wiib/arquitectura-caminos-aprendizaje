package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.BundleRepository
import ec.edu.ucuenca.tesis.edge.data.CourseCatalog
import ec.edu.ucuenca.tesis.edge.data.ExerciseBank
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import ec.edu.ucuenca.tesis.edge.data.NodeKind
import ec.edu.ucuenca.tesis.edge.data.NodeState
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.data.UnitProgress
import ec.edu.ucuenca.tesis.edge.ui.GraphLayout
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Cursos y unidades (pantallas Cursos → Unidades → grafo): catálogo, estados de los nodos y disposición del grafo. */
class UnitsTest {
    private fun asset(name: String) = File("src/main/assets/$name").readText()
    private val bundle = BundleJson.decodeFromString(LearningPathBundle.serializer(), asset(BundleRepository.SAMPLE_ASSET))
    private val exercises = ExerciseBank.parse(asset(ExerciseBank.ASSET), PromptBank.parse(asset(PromptBank.ASSET)))
    private val course = CourseCatalog.parse(asset(CourseCatalog.ASSET), bundle, exercises)

    @Test fun mathCourseUsesEveryExerciseOnceAndTheSamplePath() {
        assertEquals("Matemática", course.title)
        val exerciseNodes = course.units.filter { !it.isBundle }.flatMap { it.nodes }.map { it.id }
        assertEquals(exercises.map { it.id }.sorted(), exerciseNodes.sorted())
        val path = course.units.single { it.isBundle }
        assertEquals(bundle.nodes.map { it.nodeId }, path.nodes.map { it.id })
        assertEquals("Ecuaciones de primer grado", path.title)
    }

    @Test fun exerciseUnitsFollowPrerequisites() {
        val unit = course.unit("u_numeros")
        var states = UnitProgress.states(unit, emptySet(), emptySet(), "", unlockAll = false)
        assertEquals(NodeState.CURRENT, states["corta_racionales_decimal"])
        assertEquals(NodeState.LOCKED, states["multiturno_racionalizacion"])

        states = UnitProgress.states(unit, setOf("corta_racionales_decimal", "corta_propiedad_distributiva"), emptySet(), "", false)
        assertEquals(NodeState.DONE, states["corta_racionales_decimal"])
        assertEquals(NodeState.CURRENT, states["corta_notacion_cientifica"])
        assertEquals("necesita sus dos prerrequisitos", NodeState.LOCKED, states["multiturno_racionalizacion"])
        assertEquals(2 to 4, UnitProgress.progress(unit, states))
    }

    @Test fun samplePathShowsRemediationAndChallengeAsOptional() {
        val unit = course.unit("u_ecuaciones")
        val states = UnitProgress.states(unit, emptySet(), setOf("node_01_concept"), "node_02_practice", unlockAll = false)
        assertEquals(NodeState.DONE, states["node_01_concept"])
        assertEquals(NodeState.CURRENT, states["node_02_practice"])
        assertEquals(NodeState.OPTIONAL, states["node_02_remediation"])
        assertEquals(NodeState.OPTIONAL, states["node_03_advanced"])
        assertEquals(NodeState.LOCKED, states["node_04_checkpoint"])
        assertFalse(UnitProgress.canOpen(states.getValue("node_04_checkpoint")))
        assertEquals("refuerzo y desafío no cuentan", 1 to 3, UnitProgress.progress(unit, states))

        val all = UnitProgress.states(unit, emptySet(), emptySet(), "node_01_concept", unlockAll = true)
        assertTrue(all.values.all { UnitProgress.canOpen(it) })
    }

    @Test fun graphLayoutPutsEachNodeBelowItsPrerequisites() {
        course.units.forEach { unit ->
            val slots = GraphLayout.layout(unit)
            assertEquals(unit.id, unit.nodes.size, slots.size)
            unit.edges.filter { unit.node(it.source).kind != NodeKind.REMEDIATION }.forEach { e ->
                assertTrue("${unit.id}: ${e.source} → ${e.target}", slots.getValue(e.target).level > slots.getValue(e.source).level)
            }
            slots.values.groupBy { it.level }.values.forEach { row -> assertEquals(row.map { it.index }.sorted(), row.indices.toList()) }
        }
        val path = GraphLayout.layout(course.unit("u_ecuaciones"))
        assertEquals("refuerzo y desafío en la misma fila", path.getValue("node_02_remediation").level, path.getValue("node_03_advanced").level)
        assertTrue("refuerzo a la izquierda", path.getValue("node_02_remediation").x < path.getValue("node_03_advanced").x)
        assertTrue("el punto de control va al final", path.getValue("node_04_checkpoint").level > path.getValue("node_03_advanced").level)
    }

    @Test fun backReturnsToTheParentScreen() {
        assertEquals(Screen.GRAPH, Screen.ARTIFACT.parent())
        assertEquals(Screen.UNITS, Screen.GRAPH.parent())
        assertEquals(Screen.COURSES, Screen.UNITS.parent())
        assertEquals(Screen.SETTINGS, Screen.DIAGNOSTICS.parent())
        assertEquals(null, Screen.LOGIN.parent())
    }
}

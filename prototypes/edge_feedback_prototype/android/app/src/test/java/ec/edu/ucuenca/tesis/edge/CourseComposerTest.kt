package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BundleArchive
import ec.edu.ucuenca.tesis.edge.data.Course
import ec.edu.ucuenca.tesis.edge.data.CourseCatalog
import ec.edu.ucuenca.tesis.edge.data.CourseComposer
import ec.edu.ucuenca.tesis.edge.data.LearningUnit
import ec.edu.ucuenca.tesis.edge.data.UnitSource
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

/**
 * Curso que ve el estudiante (PLAN-consumo-material.md, F4; CM-D8): primero los caminos del docente instalados, luego
 * los ejercicios, y el camino de ejemplo solo si se pidió mostrarlo.
 */
class CourseComposerTest {

    @get:Rule
    val tmp = TemporaryFolder()

    private val catalog = Course(
        "matematica", "Matemática", "EGB Superior", "",
        listOf(
            LearningUnit("u_numeros", "Números", "", emptyList(), emptyList(), isBundle = false),
            LearningUnit("u_ecuaciones", "Ecuaciones", "", emptyList(), emptyList(), isBundle = true),
        ),
    )

    private fun installed() = (BundleArchive.open(BundlePackageFixtures.copyTo(tmp.root)) as BundleArchive.Result.Ok).bundle

    @Test
    fun `los caminos del docente van primero y el ejemplo se oculta`() {
        val bundle = installed()
        val course = CourseComposer.compose(catalog, listOf(bundle), showSample = false)

        assertEquals(listOf(CourseCatalog.INSTALLED_PREFIX + bundle.bundleId, "u_numeros"), course.units.map { it.id })
        val teacher = course.units.first()
        assertEquals(UnitSource.INSTALLED, teacher.source)
        assertEquals(bundle.bundleId, teacher.bundleId)
        assertEquals(bundle.metadata.title, teacher.title)
        assertTrue(teacher.isBundle)
        assertEquals(bundle.nodes.map { it.nodeId }, teacher.nodes.map { it.id })
    }

    @Test
    fun `el ejemplo aparece solo si se pide`() {
        val course = CourseComposer.compose(catalog, emptyList(), showSample = true)
        assertEquals(listOf("u_numeros", "u_ecuaciones"), course.units.map { it.id })
        assertEquals(UnitSource.SAMPLE, course.units.last().source)
        assertFalse(CourseComposer.compose(catalog, emptyList(), showSample = false).units.any { it.source == UnitSource.SAMPLE })
    }
}

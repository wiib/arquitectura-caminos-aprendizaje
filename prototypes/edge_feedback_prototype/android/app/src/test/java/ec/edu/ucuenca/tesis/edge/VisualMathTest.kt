package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.BlockDiagramSpec
import ec.edu.ucuenca.tesis.edge.data.DiagramEdge
import ec.edu.ucuenca.tesis.edge.data.DiagramNode
import ec.edu.ucuenca.tesis.edge.data.NumberLineInterval
import ec.edu.ucuenca.tesis.edge.data.RichContentAccessibility
import ec.edu.ucuenca.tesis.edge.ui.FloatOutcome
import ec.edu.ucuenca.tesis.edge.ui.IntervalEnd
import ec.edu.ucuenca.tesis.edge.ui.SIMULATION_PARAMETERS
import ec.edu.ucuenca.tesis.edge.ui.densityFloatSink
import ec.edu.ucuenca.tesis.edge.ui.diagramPlacements
import ec.edu.ucuenca.tesis.edge.ui.formatVisualNumber
import ec.edu.ucuenca.tesis.edge.ui.intervalEnds
import ec.edu.ucuenca.tesis.edge.ui.newtonAcceleration
import ec.edu.ucuenca.tesis.edge.ui.numberLineTicks
import org.junit.Assert.assertEquals
import org.junit.Test

/** Los mismos vectores que `domain/visualSpecs.test.ts` del portal: ambos clientes deben coincidir. */
class VisualMathTest {

    private val accessibility = RichContentAccessibility("Diagrama de ejemplo.", "Diagrama de ejemplo con pasos conectados.")
    private fun node(key: String, shape: String = "STEP") = DiagramNode(key, "Paso $key", shape)
    private fun edge(from: String, to: String) = DiagramEdge(from, to)

    @Test
    fun numberLineTicksHaveNoFloatingPointNoise() {
        assertEquals(listOf(-5.0, -4.0, -3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0), numberLineTicks(-5.0, 5.0, 1.0))
        assertEquals(listOf(0.0, 0.25, 0.5, 0.75, 1.0), numberLineTicks(0.0, 1.0, 0.25))
        assertEquals(11, numberLineTicks(0.0, 1.0, 0.1).size)
        assertEquals(1.0, numberLineTicks(0.0, 1.0, 0.1).last(), 0.0)
        assertEquals(listOf(0.0, 3.0, 6.0, 9.0), numberLineTicks(0.0, 10.0, 3.0))
    }

    @Test
    fun unboundedSidesEndInAnArrowAndIgnoreTheOpenFlag() {
        assertEquals(IntervalEnd.OPEN to IntervalEnd.CLOSED, intervalEnds(NumberLineInterval(0.0, 4.0, startOpen = true)))
        assertEquals(
            IntervalEnd.OPEN to IntervalEnd.ARROW,
            intervalEnds(NumberLineInterval(1.0, 5.0, startOpen = true, endOpen = true, unboundedEnd = true)),
        )
        assertEquals(IntervalEnd.ARROW to IntervalEnd.CLOSED, intervalEnds(NumberLineInterval(-5.0, 2.0, unboundedStart = true)))
        assertEquals(
            IntervalEnd.ARROW to IntervalEnd.ARROW,
            intervalEnds(NumberLineInterval(-5.0, 5.0, unboundedStart = true, unboundedEnd = true)),
        )
    }

    @Test
    fun newtonAccelerationIsForceOverMass() {
        assertEquals(5.0, newtonAcceleration(2.0, 10.0), 0.0)
        assertEquals(20.0, newtonAcceleration(0.5, 10.0), 0.0)
        assertEquals(0.0, newtonAcceleration(100.0, 0.0), 0.0)
    }

    @Test
    fun densityFloatSinkDecidesFloatsSinksOrNeutral() {
        val floats = densityFloatSink(0.8, 1.0)
        assertEquals(FloatOutcome.FLOATS, floats.outcome)
        assertEquals(0.8, floats.submergedFraction, 0.0)
        assertEquals(0.9, densityFloatSink(0.9, 1.0).submergedFraction, 0.0)
        assertEquals(FloatOutcome.SINKS, densityFloatSink(2.7, 1.0).outcome)
        assertEquals(1.0, densityFloatSink(2.7, 1.0).submergedFraction, 0.0)
        assertEquals(FloatOutcome.NEUTRAL, densityFloatSink(1.0, 1.0).outcome)
    }

    @Test
    fun parameterRangesAreTheServers() {
        assertEquals(0.1 to 100.0, SIMULATION_PARAMETERS.getValue("mass_kg").let { it.min to it.max })
        assertEquals(0.0 to 500.0, SIMULATION_PARAMETERS.getValue("force_n").let { it.min to it.max })
        assertEquals(0.1 to 20.0, SIMULATION_PARAMETERS.getValue("object_density_g_cm3").let { it.min to it.max })
        assertEquals(0.5 to 14.0, SIMULATION_PARAMETERS.getValue("fluid_density_g_cm3").let { it.min to it.max })
    }

    @Test
    fun chainIsOneColumnTopToBottom() {
        val spec = BlockDiagramSpec("CHAIN", listOf(node("a"), node("b"), node("c")), listOf(edge("a", "b"), edge("b", "c")), accessibility)

        val places = diagramPlacements(spec)

        assertEquals(listOf(0.0, 0.5, 1.0), places.map { it.y })
        assertEquals(listOf(0.5, 0.5, 0.5), places.map { it.x })
    }

    @Test
    fun branchSpreadsEachLayerAcrossTheWidth() {
        val spec = BlockDiagramSpec(
            "BRANCH",
            listOf(node("ini"), node("ok"), node("si"), node("no")),
            listOf(edge("ini", "ok"), edge("ok", "si"), edge("ok", "no")),
            accessibility,
        )

        val places = diagramPlacements(spec).associateBy { it.key }

        assertEquals(0.5, places.getValue("ok").x, 1e-9)
        assertEquals(0.5, places.getValue("ok").y, 1e-9)
        assertEquals(1.0 / 3, places.getValue("si").x, 1e-9)
        assertEquals(2.0 / 3, places.getValue("no").x, 1e-9)
        assertEquals(1.0, places.getValue("no").y, 1e-9)
    }

    @Test
    fun cycleIsARingStartingAtTheTop() {
        val spec = BlockDiagramSpec(
            "CYCLE",
            listOf(node("a"), node("b"), node("c"), node("d")),
            listOf(edge("a", "b"), edge("b", "c"), edge("c", "d"), edge("d", "a")),
            accessibility,
        )

        val (a, b, c, d) = diagramPlacements(spec)

        assertEquals(0.5, a.x, 1e-9); assertEquals(0.12, a.y, 1e-9)
        assertEquals(0.88, b.x, 1e-9); assertEquals(0.5, b.y, 1e-9)
        assertEquals(0.5, c.x, 1e-9); assertEquals(0.88, c.y, 1e-9)
        assertEquals(0.12, d.x, 1e-9); assertEquals(0.5, d.y, 1e-9)
    }

    @Test
    fun numbersShowOneDecimalAtMost() {
        assertEquals("5", formatVisualNumber(5.0))
        assertEquals("0.5", formatVisualNumber(0.5))
        assertEquals("-2", formatVisualNumber(-2.0))
    }
}

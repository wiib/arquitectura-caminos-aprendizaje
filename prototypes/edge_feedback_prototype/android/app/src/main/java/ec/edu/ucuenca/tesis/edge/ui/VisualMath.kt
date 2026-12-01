package ec.edu.ucuenca.tesis.edge.ui

import ec.edu.ucuenca.tesis.edge.data.BlockDiagramSpec
import ec.edu.ucuenca.tesis.edge.data.NumberLineInterval
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.round
import kotlin.math.sin

/**
 * Cálculo puro de las visualizaciones de ADR-014 §6: marcas de la recta numérica, ecuaciones de las
 * plantillas de simulación y disposición del diagrama de bloques. Repite `domain/visualSpecs.ts` del
 * portal y ambos se prueban con los mismos vectores; el servidor valida los rangos.
 */
data class SimulationParameterInfo(val min: Double, val max: Double, val step: Double, val label: String, val unit: String)

/** Rango físico y control de cada parámetro; es la misma tabla que `SIMULATION_PARAMETER_RANGES` del servidor. */
val SIMULATION_PARAMETERS = mapOf(
    "mass_kg" to SimulationParameterInfo(0.1, 100.0, 0.1, "Masa", "kg"),
    "force_n" to SimulationParameterInfo(0.0, 500.0, 1.0, "Fuerza", "N"),
    "object_density_g_cm3" to SimulationParameterInfo(0.1, 20.0, 0.1, "Densidad del objeto", "g/cm³"),
    "fluid_density_g_cm3" to SimulationParameterInfo(0.5, 14.0, 0.1, "Densidad del líquido", "g/cm³"),
)

fun simulationParameterNames(template: String): List<String> =
    if (template == "NEWTON_SECOND_LAW") listOf("mass_kg", "force_n") else listOf("object_density_g_cm3", "fluid_density_g_cm3")

fun numberLineTicks(xMin: Double, xMax: Double, tickStep: Double): List<Double> {
    val count = floor((xMax - xMin) / tickStep + 1e-9).toInt()
    return (0..count).map { round((xMin + it * tickStep) * 1e9) / 1e9 }
}

/** Cómo termina cada lado de un intervalo en el dibujo. */
enum class IntervalEnd { CLOSED, OPEN, ARROW }

/**
 * Extremos izquierdo y derecho de un intervalo: un lado sin cota (B-D16) termina en flecha y su marca de abierto
 * no se usa; los demás, en punto lleno o hueco. Repite la regla de `VisualFigures.tsx` del portal.
 */
fun intervalEnds(interval: NumberLineInterval): Pair<IntervalEnd, IntervalEnd> {
    fun end(unbounded: Boolean, open: Boolean) = when {
        unbounded -> IntervalEnd.ARROW
        open -> IntervalEnd.OPEN
        else -> IntervalEnd.CLOSED
    }
    return end(interval.unboundedStart, interval.startOpen) to end(interval.unboundedEnd, interval.endOpen)
}

/** Segunda ley de Newton sin rozamiento: a = F / m, en m/s². */
fun newtonAcceleration(massKg: Double, forceN: Double): Double = forceN / massKg

enum class FloatOutcome { FLOATS, SINKS, NEUTRAL }

/** [submergedFraction]: ρ_objeto / ρ_líquido si flota; 1 en otro caso. */
data class FloatSinkResult(val outcome: FloatOutcome, val submergedFraction: Double)

fun densityFloatSink(objectDensity: Double, fluidDensity: Double): FloatSinkResult = when {
    abs(objectDensity - fluidDensity) < 1e-9 -> FloatSinkResult(FloatOutcome.NEUTRAL, 1.0)
    objectDensity < fluidDensity -> FloatSinkResult(FloatOutcome.FLOATS, objectDensity / fluidDensity)
    else -> FloatSinkResult(FloatOutcome.SINKS, 1.0)
}

/** Posición normalizada en [0, 1] de un nodo; la capa 0 queda arriba. */
data class DiagramPlacement(val key: String, val x: Double, val y: Double)

/**
 * Coloca los nodos de arriba abajo. `CHAIN`: una capa por nodo; `BRANCH`: capa = camino más largo desde el
 * nodo inicial, repartiendo cada capa a lo ancho; `CYCLE`: anillo en el orden en que se recorre el ciclo.
 */
fun diagramPlacements(spec: BlockDiagramSpec): List<DiagramPlacement> {
    val keys = spec.nodes.map { it.key }
    val outgoing = keys.associateWith { mutableListOf<String>() }
    val incoming = keys.associateWith { 0 }.toMutableMap()
    for (edge in spec.edges) {
        outgoing[edge.source]?.add(edge.target)
        incoming[edge.target] = (incoming[edge.target] ?: 0) + 1
    }

    if (spec.layout == "CYCLE") {
        val order = mutableListOf(keys[0])
        var next = outgoing[keys[0]]?.firstOrNull()
        while (next != null && next != keys[0] && order.size <= keys.size) {
            order.add(next)
            next = outgoing[next]?.firstOrNull()
        }
        return order.mapIndexed { index, key ->
            val angle = -PI / 2 + 2 * PI * index / order.size
            DiagramPlacement(key, 0.5 + 0.38 * cos(angle), 0.5 + 0.38 * sin(angle))
        }
    }

    val layer = mutableMapOf<String, Int>()
    val root = keys.firstOrNull { incoming[it] == 0 } ?: keys[0]
    layer[root] = 0
    val pending = ArrayDeque(listOf(root))
    while (pending.isNotEmpty()) {
        val current = pending.removeFirst()
        for (target in outgoing[current].orEmpty()) {
            val depth = (layer[current] ?: 0) + 1
            if (depth > (layer[target] ?: -1)) {
                layer[target] = depth
                pending.addLast(target)
            }
        }
    }
    val depthCount = (layer.values.maxOrNull() ?: 0) + 1
    val byLayer = keys.groupBy { layer[it] ?: 0 }
    return keys.map { key ->
        val depth = layer[key] ?: 0
        val siblings = byLayer.getValue(depth)
        DiagramPlacement(
            key,
            (siblings.indexOf(key) + 1.0) / (siblings.size + 1),
            if (depthCount == 1) 0.5 else depth.toDouble() / max(depthCount - 1, 1),
        )
    }
}

/** Un decimal como máximo y sin ceros sobrantes, como en la gráfica cartesiana. */
fun formatVisualNumber(value: Double): String {
    val rounded = round(value * 10) / 10
    return if (rounded == floor(rounded)) rounded.toLong().toString() else String.format(java.util.Locale.US, "%.1f", rounded)
}

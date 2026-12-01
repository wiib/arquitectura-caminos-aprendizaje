package ec.edu.ucuenca.tesis.edge.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ec.edu.ucuenca.tesis.edge.data.BlockDiagramSpec
import ec.edu.ucuenca.tesis.edge.data.NumberLineSpec
import ec.edu.ucuenca.tesis.edge.data.RichContent
import ec.edu.ucuenca.tesis.edge.data.SimulationSpec
import ec.edu.ucuenca.tesis.edge.data.VisualSpec
import kotlin.math.abs
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/**
 * Visualizaciones declarativas de ADR-014 §6 (recta numérica, simulación y diagrama de bloques). Como
 * [CartesianPlot], solo interpretan datos: las ecuaciones viven en [VisualMath] y nunca se ejecuta código
 * generado por el modelo. Cada figura trae su descripción larga como respaldo textual.
 */
@Composable
internal fun VisualSpecView(spec: VisualSpec) {
    when (spec) {
        is RichContent -> CartesianPlot(spec)
        is NumberLineSpec -> NumberLineFigure(spec)
        is SimulationSpec -> SimulationFigure(spec)
        is BlockDiagramSpec -> BlockDiagramFigure(spec)
    }
}

private val LABEL = TextStyle(fontSize = 12.sp, color = C.Ink)
private val TICK = TextStyle(fontSize = 11.sp, color = C.InkSoft)

@Composable
private fun FigureCard(spec: VisualSpec, content: @Composable () -> Unit) {
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface)
            .border(1.dp, C.Line, RoundedCornerShape(18.dp)).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        content()
        Text(spec.accessibility.longDescription, style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
    }
}

private fun DrawScope.centeredText(measurer: TextMeasurer, text: String, centerX: Float, top: Float, style: TextStyle) {
    val layout = measurer.measure(text, style, maxLines = 1, overflow = TextOverflow.Ellipsis)
    drawText(layout, topLeft = Offset(centerX - layout.size.width / 2f, top))
}

// ---------------------------------------------------------------------------
// Recta numérica
// ---------------------------------------------------------------------------

@Composable
internal fun NumberLineFigure(spec: NumberLineSpec) {
    val measurer = rememberTextMeasurer()
    FigureCard(spec) {
        Canvas(
            Modifier.fillMaxWidth().height(150.dp).clipToBounds()
                .semantics { contentDescription = spec.accessibility.altText },
        ) {
            val pad = 24.dp.toPx()
            val axisY = size.height * 0.6f
            fun mapX(value: Double) = (pad + ((value - spec.xMin) / (spec.xMax - spec.xMin)) * (size.width - 2 * pad)).toFloat()

            drawLine(C.InkSoft, Offset(pad / 2, axisY), Offset(size.width - pad / 2, axisY), strokeWidth = 2.dp.toPx())
            val ticks = numberLineTicks(spec.xMin, spec.xMax, spec.tickStep)
            val labelEvery = max(1, kotlin.math.ceil(ticks.size / 8.0).toInt())
            ticks.forEachIndexed { index, tick ->
                drawLine(C.InkSoft, Offset(mapX(tick), axisY - 5.dp.toPx()), Offset(mapX(tick), axisY + 5.dp.toPx()), strokeWidth = 1.5.dp.toPx())
                if (index % labelEvery == 0) centeredText(measurer, formatVisualNumber(tick), mapX(tick), axisY + 8.dp.toPx(), TICK)
            }
            val radius = 6.dp.toPx()
            // Un lado sin cota (B-D16) sigue hasta el borde del lienzo y termina en flecha, sin punto.
            val arrowTip = 4.dp.toPx()
            val arrowLength = 12.dp.toPx()
            spec.intervals.forEach { interval ->
                val (startEnd, endEnd) = intervalEnds(interval)
                val x1 = if (startEnd == IntervalEnd.ARROW) arrowTip + arrowLength else mapX(interval.start)
                val x2 = if (endEnd == IntervalEnd.ARROW) size.width - arrowTip - arrowLength else mapX(interval.end)
                drawLine(C.Math.copy(alpha = 0.55f), Offset(x1, axisY), Offset(x2, axisY), strokeWidth = 6.dp.toPx())
                listOf(Triple(x1, startEnd, arrowTip), Triple(x2, endEnd, size.width - arrowTip)).forEach { (x, kind, tip) ->
                    when (kind) {
                        IntervalEnd.ARROW -> drawPath(
                            Path().apply {
                                moveTo(tip, axisY)
                                lineTo(x, axisY - 8.dp.toPx())
                                lineTo(x, axisY + 8.dp.toPx())
                                close()
                            },
                            C.Math.copy(alpha = 0.8f),
                        )
                        IntervalEnd.OPEN -> {
                            drawCircle(C.Surface, radius, Offset(x, axisY))
                            drawCircle(C.Math, radius, Offset(x, axisY), style = Stroke(2.dp.toPx()))
                        }
                        IntervalEnd.CLOSED -> drawCircle(C.Math, radius, Offset(x, axisY))
                    }
                }
                interval.label?.let { centeredText(measurer, it, (x1 + x2) / 2, axisY - 26.dp.toPx(), LABEL) }
            }
            spec.jumps.forEach { jump ->
                val from = mapX(jump.start)
                val to = mapX(jump.end)
                val arc = Path().apply {
                    moveTo(from, axisY - 8.dp.toPx())
                    quadraticTo((from + to) / 2, axisY - 70.dp.toPx(), to, axisY - 8.dp.toPx())
                }
                drawPath(arc, C.Challenge, style = Stroke(2.dp.toPx()))
                centeredText(measurer, jump.label, (from + to) / 2, axisY - 52.dp.toPx(), LABEL)
            }
            spec.points.forEach { point ->
                val center = Offset(mapX(point.value), axisY)
                if (point.filled) {
                    drawCircle(C.NotYet, 7.dp.toPx(), center)
                } else {
                    drawCircle(C.Surface, 7.dp.toPx(), center)
                    drawCircle(C.NotYet, 7.dp.toPx(), center, style = Stroke(2.dp.toPx()))
                }
                centeredText(measurer, point.label, center.x, axisY + 26.dp.toPx(), LABEL)
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Simulación
// ---------------------------------------------------------------------------

@Composable
internal fun SimulationFigure(spec: SimulationSpec) {
    val measurer = rememberTextMeasurer()
    val names = simulationParameterNames(spec.template)
    val values = remember(spec) {
        mutableStateMapOf<String, Float>().also { map ->
            names.forEach { name ->
                val limits = SIMULATION_PARAMETERS.getValue(name)
                val initial = spec.parameters.firstOrNull { it.name == name }?.value ?: limits.min
                map[name] = initial.coerceIn(limits.min, limits.max).toFloat()
            }
        }
    }
    fun value(name: String) = values.getValue(name).toDouble()

    val newton = spec.template == "NEWTON_SECOND_LAW"
    val result = if (newton) {
        "a = F / m = ${formatVisualNumber(value("force_n"))} N / ${formatVisualNumber(value("mass_kg"))} kg = " +
            "${formatVisualNumber(newtonAcceleration(value("mass_kg"), value("force_n")))} m/s²"
    } else {
        val outcome = densityFloatSink(value("object_density_g_cm3"), value("fluid_density_g_cm3")).outcome
        val verdict = when (outcome) {
            FloatOutcome.FLOATS -> "El objeto flota."
            FloatOutcome.SINKS -> "El objeto se hunde."
            FloatOutcome.NEUTRAL -> "El objeto queda en equilibrio dentro del líquido."
        }
        "$verdict Objeto ${formatVisualNumber(value("object_density_g_cm3"))} g/cm³, " +
            "líquido ${formatVisualNumber(value("fluid_density_g_cm3"))} g/cm³."
    }

    FigureCard(spec) {
        Canvas(
            Modifier.fillMaxWidth().height(170.dp).clipToBounds()
                .semantics { contentDescription = spec.accessibility.altText },
        ) {
            if (newton) drawNewton(measurer, value("mass_kg"), value("force_n"))
            else drawDensity(value("object_density_g_cm3"), value("fluid_density_g_cm3"))
        }
        Text(result, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
        names.forEach { name ->
            val adjustable = spec.parameters.firstOrNull { it.name == name }?.adjustable != false
            if (adjustable) {
                val limits = SIMULATION_PARAMETERS.getValue(name)
                val label = "${limits.label} (${limits.unit})"
                Text(label, fontSize = 12.sp, color = C.InkSoft)
                Slider(
                    value = values.getValue(name),
                    onValueChange = { values[name] = it },
                    valueRange = limits.min.toFloat()..limits.max.toFloat(),
                    modifier = Modifier.semantics { contentDescription = label },
                )
            }
        }
    }
}

private fun DrawScope.drawNewton(measurer: TextMeasurer, mass: Double, force: Double) {
    val groundY = size.height * 0.85f
    drawLine(C.InkSoft, Offset(8.dp.toPx(), groundY), Offset(size.width - 8.dp.toPx(), groundY), strokeWidth = 2.dp.toPx())
    val cartWidth = (60 + log10(mass / 0.1) / 3 * 100).toFloat().dp.toPx()
    val cartHeight = 50.dp.toPx()
    val left = 24.dp.toPx()
    drawRoundRect(C.MathSoft, Offset(left, groundY - cartHeight), Size(cartWidth, cartHeight), CornerRadius(6.dp.toPx()))
    drawRoundRect(C.Math, Offset(left, groundY - cartHeight), Size(cartWidth, cartHeight), CornerRadius(6.dp.toPx()), style = Stroke(2.dp.toPx()))
    centeredText(measurer, "${formatVisualNumber(mass)} kg", left + cartWidth / 2, groundY - cartHeight / 2 - 8.dp.toPx(), LABEL)
    val arrow = (force / 500.0 * (size.width - left - cartWidth - 40.dp.toPx())).toFloat()
    if (arrow > 0f) {
        val y = groundY - cartHeight / 2
        val start = left + cartWidth
        drawLine(Color(0xFFC23B2F), Offset(start, y), Offset(start + arrow, y), strokeWidth = 4.dp.toPx())
        val head = Path().apply {
            moveTo(start + arrow + 10.dp.toPx(), y)
            lineTo(start + arrow, y - 7.dp.toPx())
            lineTo(start + arrow, y + 7.dp.toPx())
            close()
        }
        drawPath(head, Color(0xFFC23B2F))
        centeredText(measurer, "${formatVisualNumber(force)} N", start + arrow / 2, y - 28.dp.toPx(), LABEL)
    }
}

private fun DrawScope.drawDensity(objectDensity: Double, fluidDensity: Double) {
    val tankLeft = size.width / 2 - 90.dp.toPx()
    val tankRight = size.width / 2 + 90.dp.toPx()
    val tankTop = 12.dp.toPx()
    val tankBottom = size.height - 10.dp.toPx()
    val surface = tankTop + 44.dp.toPx()
    val side = 48.dp.toPx()
    drawRect(Color(0xFFE8F0FB), Offset(tankLeft, surface), Size(tankRight - tankLeft, tankBottom - surface))
    val tank = Path().apply {
        moveTo(tankLeft, tankTop); lineTo(tankLeft, tankBottom); lineTo(tankRight, tankBottom); lineTo(tankRight, tankTop)
    }
    drawPath(tank, C.InkSoft, style = Stroke(3.dp.toPx()))
    val result = densityFloatSink(objectDensity, fluidDensity)
    val top = when (result.outcome) {
        FloatOutcome.FLOATS -> surface - side * (1 - result.submergedFraction).toFloat()
        FloatOutcome.SINKS -> tankBottom - side
        FloatOutcome.NEUTRAL -> (surface + tankBottom - side) / 2
    }
    val x = size.width / 2 - side / 2
    drawRoundRect(C.MathSoft, Offset(x, top), Size(side, side), CornerRadius(4.dp.toPx()))
    drawRoundRect(C.Math, Offset(x, top), Size(side, side), CornerRadius(4.dp.toPx()), style = Stroke(2.dp.toPx()))
}

// ---------------------------------------------------------------------------
// Diagrama de bloques
// ---------------------------------------------------------------------------

@Composable
internal fun BlockDiagramFigure(spec: BlockDiagramSpec) {
    val measurer = rememberTextMeasurer()
    val placements = remember(spec) { diagramPlacements(spec).associateBy { it.key } }
    val layers = remember(spec) { placements.values.map { (it.y * 1000).roundToInt() }.toSet().size }
    val cycle = spec.layout == "CYCLE"
    FigureCard(spec) {
        Canvas(
            Modifier.fillMaxWidth().height((if (cycle) 400 else 76 * layers + 24).dp).clipToBounds()
                .semantics { contentDescription = spec.accessibility.altText },
        ) {
            val nodeHeight = 44.dp.toPx()
            fun center(key: String): Offset {
                val place = placements[key] ?: return Offset(size.width / 2, size.height / 2)
                return Offset(
                    (place.x * size.width).toFloat(),
                    (nodeHeight / 2 + 6.dp.toPx() + place.y * (size.height - nodeHeight - 12.dp.toPx())).toFloat(),
                )
            }
            // El ancho del nodo se reduce hasta que no pise a los vecinos que están a su misma altura.
            val centers = spec.nodes.map { center(it.key) }
            var nodeWidth = 140.dp.toPx()
            for (i in centers.indices) for (j in i + 1 until centers.size) {
                if (abs(centers[i].y - centers[j].y) < nodeHeight * 1.2f) {
                    nodeWidth = min(nodeWidth, abs(centers[i].x - centers[j].x) * 0.9f)
                }
            }
            nodeWidth = max(nodeWidth, 64.dp.toPx())
            // Punto donde el segmento centro→centro sale del rectángulo del nodo.
            fun clip(from: Offset, to: Offset): Offset {
                val dx = to.x - from.x
                val dy = to.y - from.y
                if (dx == 0f && dy == 0f) return from
                val scale = min(
                    if (dx == 0f) Float.MAX_VALUE else (nodeWidth / 2 + 4.dp.toPx()) / abs(dx),
                    if (dy == 0f) Float.MAX_VALUE else (nodeHeight / 2 + 6.dp.toPx()) / abs(dy),
                )
                return Offset(from.x + dx * scale, from.y + dy * scale)
            }

            spec.edges.forEach { edge ->
                val source = center(edge.source)
                val target = center(edge.target)
                val start = clip(source, target)
                val end = clip(target, source)
                drawLine(C.InkSoft, start, end, strokeWidth = 1.8.dp.toPx())
                val angle = kotlin.math.atan2((end.y - start.y).toDouble(), (end.x - start.x).toDouble())
                val size = 8.dp.toPx()
                val head = Path().apply {
                    moveTo(end.x, end.y)
                    lineTo(end.x - size * kotlin.math.cos(angle - 0.45).toFloat(), end.y - size * kotlin.math.sin(angle - 0.45).toFloat())
                    lineTo(end.x - size * kotlin.math.cos(angle + 0.45).toFloat(), end.y - size * kotlin.math.sin(angle + 0.45).toFloat())
                    close()
                }
                drawPath(head, C.InkSoft)
                edge.label?.let { centeredText(measurer, it, (start.x + end.x) / 2 + 14.dp.toPx(), (start.y + end.y) / 2 - 8.dp.toPx(), LABEL) }
            }
            spec.nodes.forEach { node ->
                val c = center(node.key)
                val fill = when (node.shape) {
                    "START", "END" -> C.SuccessSoft
                    "DECISION" -> C.NotYetSoft
                    else -> C.Ground
                }
                val line = when (node.shape) {
                    "START", "END" -> C.Success
                    "DECISION" -> C.NotYet
                    else -> C.Line
                }
                val topLeft = Offset(c.x - nodeWidth / 2, c.y - nodeHeight / 2)
                val box = Size(nodeWidth, nodeHeight)
                if (node.shape == "DECISION") {
                    val diamond = Path().apply {
                        moveTo(c.x, c.y - nodeHeight / 2 - 4.dp.toPx()); lineTo(c.x + nodeWidth / 2 + 6.dp.toPx(), c.y)
                        lineTo(c.x, c.y + nodeHeight / 2 + 4.dp.toPx()); lineTo(c.x - nodeWidth / 2 - 6.dp.toPx(), c.y); close()
                    }
                    drawPath(diamond, fill)
                    drawPath(diamond, line, style = Stroke(1.5.dp.toPx()))
                } else {
                    val round = CornerRadius(if (node.shape == "STEP") 6.dp.toPx() else nodeHeight / 2)
                    drawRoundRect(fill, topLeft, box, round)
                    drawRoundRect(line, topLeft, box, round, style = Stroke(1.5.dp.toPx()))
                }
                val layout: TextLayoutResult = measurer.measure(
                    node.label, LABEL.copy(textAlign = TextAlign.Center),
                    constraints = Constraints(maxWidth = (nodeWidth - 12.dp.toPx()).toInt().coerceAtLeast(1)),
                    maxLines = 3, overflow = TextOverflow.Ellipsis,
                )
                drawText(layout, topLeft = Offset(c.x - layout.size.width / 2f, c.y - layout.size.height / 2f))
            }
        }
    }
}

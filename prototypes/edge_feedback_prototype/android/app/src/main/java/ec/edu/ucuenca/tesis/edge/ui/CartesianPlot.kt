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
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ec.edu.ucuenca.tesis.edge.data.RichContent
import java.util.Locale

/**
 * Renderizador confiable de `rich_content` (tipo CARTESIAN_PLOT) para el cliente móvil.
 *
 * Interpreta únicamente la especificación declarativa: dibuja la cuadrícula, los ejes y cada serie
 * lineal con `Canvas`, y cuando el contenido es interactivo permite ajustar pendiente e intersección
 * con deslizadores. No evalúa expresiones ni ejecuta código generado por el modelo; el texto del
 * artefacto sigue funcionando como respaldo.
 */
@Composable
fun CartesianPlot(content: RichContent, modifier: Modifier = Modifier) {
    var params by remember(content) {
        mutableStateOf(content.series.map { SeriesParams(it.slope.toSlider(), it.intercept.toSlider()) })
    }

    Column(
        modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface)
            .border(1.dp, C.Line, RoundedCornerShape(18.dp)).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Canvas(
            Modifier.fillMaxWidth().height(200.dp).clipToBounds()
                .semantics { contentDescription = content.accessibility.altText },
        ) {
            val width = size.width
            val height = size.height
            val gridStroke = 1.dp.toPx()

            // Cuadrícula: 10 divisiones sobre cada eje del rango declarado.
            for (i in 0..10) {
                val gx = width * i / 10f
                val gy = height * i / 10f
                drawLine(C.Line, Offset(gx, 0f), Offset(gx, height), strokeWidth = gridStroke)
                drawLine(C.Line, Offset(0f, gy), Offset(width, gy), strokeWidth = gridStroke)
            }

            // Ejes en x = 0 e y = 0 solo si el rango los contiene.
            if (0.0 in content.xMin..content.xMax) {
                val axisX = content.mapX(0.0, width)
                drawLine(C.InkSoft, Offset(axisX, 0f), Offset(axisX, height), strokeWidth = 2.dp.toPx())
            }
            if (0.0 in content.yMin..content.yMax) {
                val axisY = content.mapY(0.0, height)
                drawLine(C.InkSoft, Offset(0f, axisY), Offset(width, axisY), strokeWidth = 2.dp.toPx())
            }

            params.forEachIndexed { index, series ->
                val segment = content.clipSegment(series.slope.toDouble(), series.intercept.toDouble())
                    ?: return@forEachIndexed
                drawLine(
                    SERIES_COLORS[index % SERIES_COLORS.size],
                    Offset(content.mapX(segment.x0, width), content.mapY(segment.y0, height)),
                    Offset(content.mapX(segment.x1, width), content.mapY(segment.y1, height)),
                    strokeWidth = 2.5.dp.toPx(),
                    cap = StrokeCap.Round,
                )
            }
        }

        content.series.forEachIndexed { index, series ->
            val current = params[index]
            Text(
                "${series.label}: ${equation(current.slope, current.intercept)}",
                style = MaterialTheme.typography.bodySmall, color = C.Ink, fontWeight = FontWeight.Bold,
            )
            if (content.interactive) {
                SliderRow(
                    label = "${series.label}: pendiente",
                    value = current.slope,
                    onChange = { value ->
                        params = params.toMutableList().also { it[index] = it[index].copy(slope = value) }
                    },
                )
                SliderRow(
                    label = "${series.label}: intersección",
                    value = current.intercept,
                    onChange = { value ->
                        params = params.toMutableList().also { it[index] = it[index].copy(intercept = value) }
                    },
                )
            }
        }

        Text(content.accessibility.longDescription, style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
    }
}

@Composable
private fun SliderRow(label: String, value: Float, onChange: (Float) -> Unit) {
    Text(label, fontSize = 12.sp, color = C.InkSoft)
    Slider(
        value = value,
        onValueChange = onChange,
        valueRange = -20f..20f,
        modifier = Modifier.semantics { contentDescription = label },
    )
}

/** Pendiente e intersección efectivas de una serie; se recortan al rango del deslizador. */
private data class SeriesParams(val slope: Float, val intercept: Float)

/** Segmento de una recta dentro del área visible, en coordenadas del dominio. */
private data class PlotSegment(val x0: Double, val y0: Double, val x1: Double, val y1: Double)

private fun Double.toSlider(): Float = coerceIn(-20.0, 20.0).toFloat()

private fun equation(slope: Float, intercept: Float): String {
    val sign = if (intercept < 0f) "−" else "+"
    return "y = ${number(slope)}x $sign ${number(if (intercept < 0f) -intercept else intercept)}"
}

private fun number(value: Float): String =
    if (value == value.toLong().toFloat()) value.toLong().toString()
    else String.format(Locale.US, "%.1f", value)

private val SERIES_COLORS = listOf(Color(0xFF2563EB), Color(0xFFDC2626), Color(0xFF059669))

/** Mapea x del dominio declarado al ancho del lienzo (0 = x_min). */
private fun RichContent.mapX(x: Double, width: Float): Float =
    (((x - xMin) / (xMax - xMin)) * width).toFloat()

/** Mapea y del dominio declarado al alto del lienzo (0 = y_max, eje invertido). */
private fun RichContent.mapY(y: Double, height: Float): Float =
    (height - ((y - yMin) / (yMax - yMin)) * height).toFloat()

/**
 * Recorta la recta al rango vertical declarado y devuelve el segmento visible, o `null` si la
 * recta no cruza el área de dibujo.
 */
private fun RichContent.clipSegment(slope: Double, intercept: Double): PlotSegment? {
    val y0 = slope * xMin + intercept
    val y1 = slope * xMax + intercept
    val dy = y1 - y0
    var lo = 0.0
    var hi = 1.0
    if (dy == 0.0) {
        if (y0 < yMin || y0 > yMax) return null
    } else {
        val ta = (yMin - y0) / dy
        val tb = (yMax - y0) / dy
        lo = maxOf(0.0, minOf(ta, tb))
        hi = minOf(1.0, maxOf(ta, tb))
        if (lo >= hi) return null
    }
    val dx = xMax - xMin
    return PlotSegment(xMin + lo * dx, y0 + lo * dy, xMin + hi * dx, y0 + hi * dy)
}

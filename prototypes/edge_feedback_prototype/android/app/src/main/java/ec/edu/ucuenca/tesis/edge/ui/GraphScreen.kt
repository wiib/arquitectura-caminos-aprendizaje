package ec.edu.ucuenca.tesis.edge.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.min
import androidx.compose.ui.unit.sp
import ec.edu.ucuenca.tesis.edge.AppViewModel
import ec.edu.ucuenca.tesis.edge.UiState
import ec.edu.ucuenca.tesis.edge.data.EdgeKind
import ec.edu.ucuenca.tesis.edge.data.LearningUnit
import ec.edu.ucuenca.tesis.edge.data.NodeKind
import ec.edu.ucuenca.tesis.edge.data.NodeState
import ec.edu.ucuenca.tesis.edge.data.UnitNode
import ec.edu.ucuenca.tesis.edge.data.UnitProgress

private val NodeSize = 56.dp
private val SideNodeSize = 48.dp
private val Amber = Color(0xFFB45309)
private val EdgeIdle = Color(0xFFC9D3E0)

/**
 * Mapa de la unidad (E-03): el camino de aprendizaje como grafo de arriba abajo. Cada nodo abre su artefacto; los
 * bloqueados piden completar el paso anterior y el refuerzo y el desafío del camino adaptativo aparecen cuando el
 * motor de adaptación los activa.
 */
@Composable
internal fun GraphScreen(s: UiState, vm: AppViewModel) {
    val course = s.course ?: return
    val unit = course.units.firstOrNull { it.id == s.unitId } ?: return
    val states = unitStates(s, unit)
    val slots = remember(unit) { GraphLayout.layout(unit) }
    val (done, total) = UnitProgress.progress(unit, states)
    val current = unit.nodes.firstOrNull { states[it.id] == NodeState.CURRENT }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        TopBar(unit.title, "${course.title} · ${course.level}") { vm.back() }
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            ProgressBar(if (total == 0) 0f else done.toFloat() / total, C.Math, C.Line, 8.dp)
            Text("$done de $total pasos" + if (s.unlockAll) " · modo de prueba: todo desbloqueado" else "",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
        }
        Legend(unit)
        Graph(unit, slots, states, s, vm)
        if (current != null) {
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).border(1.dp, Color(0xFFC9D6FB), RoundedCornerShape(18.dp)).padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Text("SIGUIENTE PASO", color = C.Math, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                Text(current.title, style = MaterialTheme.typography.titleMedium)
                Text(current.subtitle, style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                Button(
                    onClick = { vm.openNode(current.id) }, modifier = Modifier.fillMaxWidth().height(48.dp), shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = C.Math),
                ) { Text("Seguir aprendiendo", fontWeight = FontWeight.Bold) }
            }
        } else if (total > 0 && done == total) {
            Text("¡Completaste esta unidad!", style = MaterialTheme.typography.titleMedium, color = C.Success)
        }
        Spacer(Modifier.height(8.dp))
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Legend(unit: LearningUnit) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        LegendDot(C.Math, null, "Hecho")
        LegendDot(C.Surface, C.Math, "Actual")
        LegendDot(C.Line, null, "Bloqueado")
        if (unit.nodes.any { it.kind == NodeKind.REMEDIATION }) LegendDot(C.NotYetSoft, Amber, "Refuerzo")
        if (unit.nodes.any { it.kind == NodeKind.ACCELERATION }) LegendDot(C.ChallengeSoft, C.Challenge, "Desafío")
    }
}

@Composable
private fun LegendDot(fill: Color, border: Color?, label: String) {
    Row(horizontalArrangement = Arrangement.spacedBy(4.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(12.dp).clip(CircleShape).background(fill).then(if (border != null) Modifier.border(2.dp, border, CircleShape) else Modifier))
        Text(label, fontSize = 12.sp, color = C.InkSoft)
    }
}

@Composable
private fun Graph(unit: LearningUnit, slots: Map<String, NodeSlot>, states: Map<String, NodeState>, s: UiState, vm: AppViewModel) {
    val levels = (slots.values.maxOfOrNull { it.level } ?: 0) + 1
    val fontScale = LocalDensity.current.fontScale
    // Bajo cada nodo va su rótulo (etiqueta, título en 2 líneas y estado): las aristas salen debajo del rótulo.
    fun labelBlock(node: UnitNode): Dp = ((if (sideNode(node)) 26 else 0) + 76 * fontScale).dp
    val rowHeight = NodeSize + 12.dp + (26 + 76 * fontScale).dp + 36.dp
    val topPad = 12.dp
    // Número de cada paso del recorrido principal, en orden de lectura.
    val numbers = remember(unit, slots) {
        unit.nodes.filter { it.kind == NodeKind.STANDARD || it.kind == NodeKind.CHECKPOINT }
            .sortedWith(compareBy({ slots.getValue(it.id).level }, { slots.getValue(it.id).index }))
            .mapIndexed { i, n -> n.id to i + 1 }.toMap()
    }
    BoxWithConstraints(Modifier.fillMaxWidth().height(rowHeight * levels + topPad)) {
        val width = maxWidth
        fun center(id: String): Pair<Dp, Dp> {
            val slot = slots.getValue(id)
            return width * slot.x to (topPad + rowHeight * slot.level + NodeSize / 2)
        }
        Canvas(Modifier.fillMaxSize()) {
            unit.edges.forEach { e ->
                val (sx, sy) = center(e.source)
                val (tx, ty) = center(e.target)
                val back = slots.getValue(e.target).level <= slots.getValue(e.source).level
                val color = when {
                    e.kind == EdgeKind.REMEDIATION || unit.node(e.source).kind == NodeKind.REMEDIATION -> Amber
                    e.kind == EdgeKind.ACCELERATION -> C.Challenge
                    states[e.source] == NodeState.DONE -> C.Math
                    else -> EdgeIdle
                }
                val dashed = e.kind != EdgeKind.PREREQUISITE || back
                val source = unit.node(e.source)
                val fromOffset = if (back) sizeOf(source) / 2 else sizeOf(source) / 2 + 6.dp + labelBlock(source)
                drawEdge(Offset(sx.toPx(), sy.toPx()), Offset(tx.toPx(), ty.toPx()), back,
                    radiusFrom = fromOffset.toPx(), radiusTo = sizeOf(unit.node(e.target)).toPx() / 2,
                    color = color, dashed = dashed)
            }
        }
        unit.nodes.forEach { node ->
            val slot = slots.getValue(node.id)
            val (cx, cy) = center(node.id)
            val labelWidth = min(width / slot.count - 8.dp, 172.dp)
            Column(
                Modifier.offset(x = cx - labelWidth / 2, y = cy - sizeOf(node) / 2 - 6.dp).width(labelWidth),
                horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                PathNode(node, states.getValue(node.id), numbers[node.id], s.mastery[node.conceptKey]) { vm.openNode(node.id) }
                NodeLabel(node, states.getValue(node.id), s.mastery[node.conceptKey])
            }
        }
    }
}

private fun sideNode(node: UnitNode) = node.kind == NodeKind.REMEDIATION || node.kind == NodeKind.ACCELERATION

private fun sizeOf(node: UnitNode): Dp = if (sideNode(node)) SideNodeSize else NodeSize

/** Arista con punta de flecha; las que vuelven hacia arriba (refuerzo → paso) se curvan por la izquierda. */
private fun DrawScope.drawEdge(from: Offset, to: Offset, back: Boolean, radiusFrom: Float, radiusTo: Float, color: Color, dashed: Boolean) {
    val stroke = Stroke(width = 3.dp.toPx(), cap = StrokeCap.Round,
        pathEffect = if (dashed) PathEffect.dashPathEffect(floatArrayOf(10.dp.toPx(), 8.dp.toPx())) else null)
    val path = Path()
    val end: Offset
    val tangent: Offset
    if (back) {
        val start = Offset(from.x - radiusFrom, from.y)
        end = Offset(to.x - radiusTo - 2.dp.toPx(), to.y)
        val bulge = 48.dp.toPx()
        path.moveTo(start.x, start.y)
        path.cubicTo(start.x - bulge, start.y, end.x - bulge, end.y, end.x, end.y)
        tangent = Offset(1f, 0f)
    } else {
        val start = Offset(from.x, from.y + radiusFrom)
        end = Offset(to.x, to.y - radiusTo - 2.dp.toPx())
        val dy = (end.y - start.y) / 2
        path.moveTo(start.x, start.y)
        path.cubicTo(start.x, start.y + dy, end.x, end.y - dy, end.x, end.y)
        tangent = Offset(0f, 1f)
    }
    drawPath(path, color, style = stroke)
    val a = 7.dp.toPx()
    val normal = Offset(-tangent.y, tangent.x)
    val arrow = Path().apply {
        moveTo(end.x, end.y)
        lineTo(end.x - tangent.x * a * 1.4f + normal.x * a, end.y - tangent.y * a * 1.4f + normal.y * a)
        lineTo(end.x - tangent.x * a * 1.4f - normal.x * a, end.y - tangent.y * a * 1.4f - normal.y * a)
        close()
    }
    drawPath(arrow, color)
}

/** Nodo del mapa (componente PathNode del design system: hecho, actual, disponible, bloqueado, refuerzo, desafío, control). */
@Composable
private fun PathNode(node: UnitNode, state: NodeState, number: Int?, mastery: Double?, onClick: () -> Unit) {
    val side = node.kind == NodeKind.REMEDIATION || node.kind == NodeKind.ACCELERATION
    val accent = when (node.kind) { NodeKind.REMEDIATION -> Amber; NodeKind.ACCELERATION -> C.Challenge; else -> C.Math }
    val soft = when (node.kind) { NodeKind.REMEDIATION -> C.NotYetSoft; NodeKind.ACCELERATION -> C.ChallengeSoft; else -> C.Surface }
    val nodeSize = sizeOf(node)
    val description = "${node.title}: " + when (state) {
        NodeState.DONE -> "hecho" + (mastery?.let { ", dominio ${masteryWords(it).lowercase()}" } ?: "")
        NodeState.CURRENT -> "paso actual"
        NodeState.AVAILABLE -> "disponible"
        NodeState.LOCKED -> "bloqueado"
        NodeState.OPTIONAL -> "aparece si el camino lo necesita"
    }
    Box(
        Modifier.size(nodeSize + 12.dp).clip(CircleShape).clickable(onClickLabel = "Abrir ${node.title}", role = Role.Button, onClick = onClick)
            .semantics { contentDescription = description },
        contentAlignment = Alignment.Center,
    ) {
        Canvas(Modifier.size(nodeSize + 12.dp)) {
            val r = nodeSize.toPx() / 2
            val c = center
            when (state) {
                NodeState.DONE -> drawCircle(accent, r, c)
                NodeState.CURRENT -> {
                    drawCircle(if (side) soft else C.MathSoft, r + 6.dp.toPx(), c)
                    drawCircle(if (side) soft else C.Surface, r, c)
                    drawCircle(accent, r - 2.dp.toPx(), c, style = Stroke(4.dp.toPx()))
                }
                NodeState.AVAILABLE -> {
                    drawCircle(soft, r, c)
                    drawCircle(accent, r - 1.dp.toPx(), c, style = Stroke(2.dp.toPx()))
                }
                NodeState.LOCKED -> drawCircle(C.Line, r, c)
                NodeState.OPTIONAL -> {
                    drawCircle(soft, r, c)
                    drawCircle(accent, r - 1.dp.toPx(), c, style = Stroke(2.dp.toPx(),
                        pathEffect = PathEffect.dashPathEffect(floatArrayOf(6.dp.toPx(), 5.dp.toPx()))))
                }
            }
        }
        when {
            state == NodeState.DONE -> SvgIcon(Icons.Check, Color.White, 26.dp, strokeWidth = 2.8f)
            state == NodeState.LOCKED -> SvgIcon(Icons.Lock, C.InkSoft, 22.dp)
            node.kind == NodeKind.CHECKPOINT -> SvgIcon(Icons.Flag, accent, 24.dp)
            node.kind == NodeKind.REMEDIATION -> SvgIcon(Icons.Refresh, accent, 22.dp)
            node.kind == NodeKind.ACCELERATION -> SvgIcon(Icons.Bolt, accent, 22.dp)
            else -> Text("${number ?: ""}", color = accent, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        }
    }
}

@Composable
private fun NodeLabel(node: UnitNode, state: NodeState, mastery: Double?) {
    when (node.kind) {
        NodeKind.REMEDIATION -> Tag("Refuerzo", Color(0xFF8A3F07), C.NotYetSoft)
        NodeKind.ACCELERATION -> Tag("Desafío", Color(0xFF5A32A8), C.ChallengeSoft)
        else -> Unit
    }
    Text(
        node.title, textAlign = TextAlign.Center, maxLines = 2, overflow = TextOverflow.Ellipsis,
        fontSize = 14.sp, lineHeight = 18.sp, fontWeight = FontWeight.Bold,
        color = if (state == NodeState.LOCKED) C.InkSoft else C.Ink,
    )
    val (status, color) = when (state) {
        NodeState.DONE -> (mastery?.let { "${masteryWords(it)} ${masteryStars(it)}" } ?: "Hecho") to C.Success
        NodeState.CURRENT -> "Empezar · ${node.subtitle}" to C.Math
        NodeState.AVAILABLE -> node.subtitle to C.InkSoft
        NodeState.LOCKED -> "Completa el paso anterior" to C.InkSoft
        NodeState.OPTIONAL -> (if (node.kind == NodeKind.REMEDIATION) "Aparece si lo necesitas" else "Atajo si dominas el paso") to C.InkSoft
    }
    Text(status, textAlign = TextAlign.Center, fontSize = 12.sp, lineHeight = 15.sp, color = color, maxLines = 2,
        fontWeight = if (state == NodeState.CURRENT) FontWeight.Bold else FontWeight.Normal)
}

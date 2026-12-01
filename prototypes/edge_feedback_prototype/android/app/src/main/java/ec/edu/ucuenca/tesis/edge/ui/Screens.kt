package ec.edu.ucuenca.tesis.edge.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import ec.edu.ucuenca.tesis.edge.AppViewModel
import ec.edu.ucuenca.tesis.edge.Screen
import ec.edu.ucuenca.tesis.edge.parent
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import java.util.Locale

/**
 * Navegación del estudiante: inicio de sesión → cursos → unidades → grafo de la unidad → artefacto, y configuración
 * (con el diagnóstico de IA local). La barra inferior (Cursos · Configuración) se oculta en el inicio de sesión, en el
 * artefacto (foco en la actividad) y en el diagnóstico.
 */
@Composable
fun AppRoot(vm: AppViewModel) {
    val s by vm.ui.collectAsStateWithLifecycle()
    BackHandler(enabled = s.screen.parent() != null) { vm.back() }
    // Durante una recolección la pantalla queda encendida: si la app pasa a segundo plano, Android puede
    // congelarla o matarla y el benchmark se corta (LLMBenchCollector usa un servicio en primer plano).
    val view = LocalView.current
    DisposableEffect(s.collecting) {
        view.keepScreenOn = s.collecting
        onDispose { view.keepScreenOn = false }
    }
    val density = LocalDensity.current
    CompositionLocalProvider(
        LocalDensity provides Density(density.density, density.fontScale * s.fontScale),
        // Imágenes del camino abierto, leídas de su .bundle (ADR-015; PLAN-consumo-material.md, F4).
        LocalBundleMedia provides s.media,
    ) {
        Surface(color = C.Ground, modifier = Modifier.fillMaxSize()) {
            Column(Modifier.fillMaxSize().safeDrawingPadding()) {
                Box(Modifier.weight(1f).fillMaxWidth()) {
                    when (s.screen) {
                        Screen.LOGIN -> LoginScreen(s, vm)
                        Screen.COURSES -> CoursesScreen(s, vm)
                        Screen.UNITS -> UnitsScreen(s, vm)
                        Screen.GRAPH -> GraphScreen(s, vm)
                        Screen.ARTIFACT -> ArtifactScreen(s, vm)
                        Screen.SETTINGS -> SettingsScreen(s, vm)
                        Screen.DIAGNOSTICS -> DiagnosticsScreen(s, vm)
                        Screen.SYNC -> SyncScreen(s, vm)
                    }
                    s.message?.let { msg ->
                        Row(
                            Modifier.align(Alignment.BottomCenter).padding(16.dp).fillMaxWidth()
                                .clip(RoundedCornerShape(14.dp)).background(C.Ink).padding(horizontal = 16.dp, vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Text(msg, color = Color.White, modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
                            TextButton(onClick = vm::dismissMessage) { Text("OK", color = Color(0xFF9DB6FF)) }
                        }
                    }
                }
                if (s.screen in setOf(Screen.COURSES, Screen.UNITS, Screen.GRAPH, Screen.SETTINGS)) {
                    BottomBar(learning = s.screen != Screen.SETTINGS, onCourses = { vm.goTo(Screen.COURSES) }, onSettings = { vm.goTo(Screen.SETTINGS) })
                }
            }
        }
    }
}

@Composable
private fun BottomBar(learning: Boolean, onCourses: () -> Unit, onSettings: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().background(C.Surface).border(1.dp, C.Line).height(72.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        BottomItem("Cursos", Icons.Path, learning, onCourses, Modifier.weight(1f))
        BottomItem("Configuración", Icons.Settings, !learning, onSettings, Modifier.weight(1f))
    }
}

@Composable
private fun BottomItem(label: String, icon: List<String>, selected: Boolean, onClick: () -> Unit, modifier: Modifier) {
    val color = if (selected) C.Math else C.InkSoft
    Column(
        modifier.fillMaxSize().selectable(selected, role = Role.Tab, onClick = onClick),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center,
    ) {
        SvgIcon(icon, color, 24.dp)
        Text(label, color = color, fontSize = 13.sp, fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal)
    }
}

// ============================================================================ componentes compartidos
/** Íconos de trazo en un lienzo de 24 × 24 (las rutas de la maqueta de interfaces). */
object Icons {
    val Back = listOf("M15 18l-6-6 6-6")
    val Forward = listOf("M5 12h14", "M13 6l6 6-6 6")
    val Path = listOf("M3 18c4 0 4-12 9-12s5 12 9 12", "M14 6a2 2 0 1 1-4 0a2 2 0 1 1 4 0")
    val Settings = listOf("M4 6h16", "M4 12h16", "M4 18h16", "M9 4v4", "M15 10v4", "M7 16v4")
    val Check = listOf("M5 12.5l4.5 4.5L19 7.5")
    val Lock = listOf("M8 11V8a4 4 0 0 1 8 0v3", "M6 11h12v9H6z")
    val Flag = listOf("M6 21V4", "M6 4h11l-2.5 4 2.5 4H6")
    val Plus = listOf("M4 12h16", "M12 4v16")
    val Bulb = listOf("M9 18h6", "M10 21h4", "M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z")
    val Bolt = listOf("M13 2L4 14h7l-1 8 9-12h-7l1-8z")
    val Refresh = listOf("M20 11a8 8 0 1 0-2.3 5.7", "M20 4v7h-7")
}

@Composable
fun SvgIcon(paths: List<String>, color: Color, size: Dp, strokeWidth: Float = 2f, modifier: Modifier = Modifier) {
    val parsed = remember(paths) { paths.map { PathParser().parsePathString(it).toPath() } }
    Canvas(modifier.size(size)) {
        scale(this.size.width / 24f, this.size.height / 24f, pivot = androidx.compose.ui.geometry.Offset.Zero) {
            parsed.forEach { drawPath(it, color, style = Stroke(width = strokeWidth, cap = StrokeCap.Round, join = StrokeJoin.Round)) }
        }
    }
}

@Composable
fun TopBar(title: String, subtitle: String, onBack: () -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Box(
            Modifier.size(44.dp).clip(CircleShape).background(C.Surface).clickable(onClickLabel = "Volver", onClick = onBack),
            contentAlignment = Alignment.Center,
        ) { SvgIcon(Icons.Back, C.Ink, 22.dp) }
        Column {
            if (subtitle.isNotBlank()) Text(subtitle, style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            Text(title, style = MaterialTheme.typography.titleMedium)
        }
    }
}

@Composable
fun PrimaryButton(label: String, onClick: () -> Unit, enabled: Boolean = true) {
    Button(
        onClick = onClick, enabled = enabled, modifier = Modifier.fillMaxWidth().height(56.dp),
        shape = RoundedCornerShape(16.dp), colors = ButtonDefaults.buttonColors(containerColor = C.Ink),
    ) { Text(label, style = MaterialTheme.typography.labelLarge) }
}

@Composable
fun Section(title: String, content: @Composable () -> Unit) {
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(18.dp)).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text(title, style = MaterialTheme.typography.titleMedium)
        content()
    }
}

@Composable
fun KV(k: String, v: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(k, style = MaterialTheme.typography.bodySmall, color = C.InkSoft, modifier = Modifier.weight(0.45f))
        Text(v, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Bold, modifier = Modifier.weight(0.55f))
    }
}

@Composable
fun Toggle(label: String, value: Boolean, onChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth().heightIn(min = 48.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(label, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
        Switch(checked = value, onCheckedChange = onChange)
    }
}

@Composable
fun ChoiceRow(options: List<String>, selected: String, enabled: Boolean, onSelect: (String) -> Unit) {
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        options.forEach { option ->
            val isSelected = option == selected
            Text(
                option, fontSize = 13.sp, fontWeight = FontWeight.Bold,
                color = if (isSelected) Color.White else C.Ink,
                modifier = Modifier.clip(RoundedCornerShape(10.dp)).background(if (isSelected) C.Math else C.Ground)
                    .selectable(isSelected, enabled = enabled, role = Role.RadioButton) { onSelect(option) }
                    .heightIn(min = 40.dp).padding(horizontal = 12.dp, vertical = 10.dp),
            )
        }
    }
}

/** Barra de progreso redondeada de la maqueta. */
@Composable
fun ProgressBar(fraction: Float, color: Color, track: Color, height: Dp = 6.dp) {
    Box(Modifier.fillMaxWidth().height(height).clip(RoundedCornerShape(height / 2)).background(track)) {
        Box(Modifier.fillMaxWidth(fraction.coerceIn(0f, 1f)).height(height).clip(RoundedCornerShape(height / 2)).background(color))
    }
}

/** Etiqueta pequeña (Refuerzo, Desafío, Básico…). */
@Composable
fun Tag(text: String, color: Color, background: Color) {
    Text(text, color = color, fontSize = 12.sp, fontWeight = FontWeight.Bold,
        modifier = Modifier.clip(RoundedCornerShape(8.dp)).background(background).padding(horizontal = 8.dp, vertical = 2.dp))
}

@Composable
fun AiChip(status: LocalSlmEngine.Status, onClick: () -> Unit) {
    val (label, color) = when (status) {
        LocalSlmEngine.Status.READY -> "IA local activa" to C.Success
        LocalSlmEngine.Status.LOADING -> "Cargando IA…" to C.Math
        LocalSlmEngine.Status.FAILED -> "IA local no disponible" to C.NotYet
        else -> "Solo plantillas" to C.InkSoft
    }
    Row(
        Modifier.clip(RoundedCornerShape(20.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(20.dp))
            .clickable(onClickLabel = "Abrir configuración", onClick = onClick).heightIn(min = 40.dp).padding(horizontal = 12.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Box(Modifier.size(8.dp).clip(CircleShape).background(color))
        Text(label, fontSize = 13.sp, color = C.InkSoft)
    }
}

fun artifactEs(type: String) = when (type) {
    "THEORETICAL_EXPLANATION" -> "Explicación"; "CONTEXTUAL_ANALOGY" -> "Imagina que…"
    "WORKED_EXAMPLE" -> "Ejemplo resuelto"; "VIDEO_LESSON" -> "Video"
    "PRACTICE_EXERCISE" -> "Práctica"; "FORMATIVE_ASSESSMENT" -> "Actividad"; else -> "Recurso"
}

/** Escala amigable para el estudiante: nunca se muestra el número (01_student_mobile_app_ui.md §3 E-08). */
fun masteryWords(m: Double) = when {
    m < 0.5 -> "Aprendiendo"; m < 0.8 -> "Casi lo tienes"; else -> "Dominado"
}

/** Estrellas de dominio (E-07): < 0.5 → 1, 0.5–0.8 → 2, > 0.8 → 3. */
fun masteryStars(m: Double) = "★".repeat(if (m < 0.5) 1 else if (m <= 0.8) 2 else 3)

fun fmt(d: Double, n: Int) = String.format(Locale.US, "%.${n}f", d)

fun percentile(values: List<Long>, p: Double): Long {
    val sorted = values.sorted()
    return sorted[((sorted.size - 1) * p).toInt()]
}

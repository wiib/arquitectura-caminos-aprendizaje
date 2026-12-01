package ec.edu.ucuenca.tesis.edge.ui

import androidx.compose.animation.Crossfade
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ec.edu.ucuenca.tesis.edge.ActivityKind
import ec.edu.ucuenca.tesis.edge.AppViewModel
import ec.edu.ucuenca.tesis.edge.FeedbackUi
import ec.edu.ucuenca.tesis.edge.ModelHelpState
import ec.edu.ucuenca.tesis.edge.Screen
import ec.edu.ucuenca.tesis.edge.UiState
import ec.edu.ucuenca.tesis.edge.core.TransitionType
import ec.edu.ucuenca.tesis.edge.core.GraphNavigator
import ec.edu.ucuenca.tesis.edge.data.LearningUnit
import ec.edu.ucuenca.tesis.edge.data.NodeState
import ec.edu.ucuenca.tesis.edge.data.PathProgress
import ec.edu.ucuenca.tesis.edge.data.UnitSource
import androidx.compose.ui.text.input.KeyboardCapitalization
import ec.edu.ucuenca.tesis.edge.data.UnitProgress
import ec.edu.ucuenca.tesis.edge.data.bloomEs
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource
import ec.edu.ucuenca.tesis.edge.sync.ModelHelpAvailability
import ec.edu.ucuenca.tesis.edge.sync.ModelHelpClient

internal fun unitStates(s: UiState, unit: LearningUnit): Map<String, NodeState> {
    // Cada camino tiene su avance: el abierto está en s.completed y s.currentNodeId; los demás, en s.paths.
    if (unit.isBundle && unit.id != s.activePathUnitId) {
        val progress = s.paths[unit.id]
            ?: s.pathBundles[unit.id]?.let { PathProgress(GraphNavigator.entryNodeId(it)) }
            ?: PathProgress("")
        return UnitProgress.states(unit, s.completedExercises, progress.completed, progress.currentNodeId, s.unlockAll)
    }
    return UnitProgress.states(unit, s.completedExercises, s.completed, s.currentNodeId, s.unlockAll)
}

// ============================================================================ Inicio de sesión (E-01, sin credenciales)
@Composable
internal fun LoginScreen(s: UiState, vm: AppViewModel) {
    var nickname by rememberSaveable { mutableStateOf(s.nickname) }
    var classCode by rememberSaveable { mutableStateOf(s.classCode) }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 24.dp, vertical = 32.dp),
        verticalArrangement = Arrangement.spacedBy(24.dp),
    ) {
        Spacer(Modifier.height(24.dp))
        Box(Modifier.size(72.dp).clip(RoundedCornerShape(22.dp)).background(C.Ink), contentAlignment = Alignment.Center) {
            SvgIcon(Icons.Path, Color(0xFF7FA2FF), 40.dp, strokeWidth = 2.2f)
        }
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Caminos de aprendizaje", style = MaterialTheme.typography.headlineMedium)
            Text("Aprende a tu ritmo, incluso sin internet.", style = MaterialTheme.typography.bodyLarge, color = C.InkSoft)
        }
        Column(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(22.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(22.dp)).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text("¿Cómo quieres que te llamemos?", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(
                value = nickname, onValueChange = { nickname = it.take(15) }, singleLine = true,
                label = { Text("Apodo (opcional)") }, modifier = Modifier.fillMaxWidth(),
                // ADR-022 (CB-D4): el apodo es texto libre; se pide que no sea el nombre real.
                supportingText = { Text("Inventa un apodo; no escribas tu nombre real.") },
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next),
            )
            OutlinedTextField(
                value = classCode, onValueChange = { classCode = it.uppercase().take(8) }, singleLine = true,
                label = { Text("Código de clase (te lo da tu docente)") }, modifier = Modifier.fillMaxWidth(),
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Characters, imeAction = ImeAction.Done),
                keyboardActions = KeyboardActions(onDone = { vm.login(nickname, classCode) }),
            )
            Text("No necesitas usuario ni contraseña. Tu apodo se queda en este teléfono; si no tienes internet, el código se valida después.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            PrimaryButton("Ingresar", { vm.login(nickname, classCode) })
        }
        Text("Prototipo de tesis · Universidad de Cuenca", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
    }
}

// ============================================================================ Cursos (E-02)
@Composable
internal fun CoursesScreen(s: UiState, vm: AppViewModel) {
    val course = s.course ?: return
    val progress = course.units.map { u -> UnitProgress.progress(u, unitStates(s, u)) }
    val done = progress.sumOf { it.first }
    val total = progress.sumOf { it.second }
    val resume = course.units.firstOrNull { it.id == s.unitId }
        ?: course.units.zip(progress).firstOrNull { (_, p) -> p.first < p.second }?.first
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(22.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Hola,", color = C.InkSoft, style = MaterialTheme.typography.bodyMedium)
                Text(s.nickname.ifBlank { "Estudiante" }, style = MaterialTheme.typography.headlineMedium)
            }
            AiChip(s.engine.status) { vm.goTo(Screen.SETTINGS) }
        }

        resume?.let { unit ->
            val (d, t) = UnitProgress.progress(unit, unitStates(s, unit))
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(22.dp)).background(C.Ink).padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Tag("${course.title} · ${course.level}", Color.White, C.Math)
                    Text("Paso ${minOf(d + 1, t)} de $t", color = Color(0xFFB9C6D8), fontSize = 13.sp)
                }
                Text(unit.title, color = Color.White, style = MaterialTheme.typography.titleLarge)
                ProgressBar(if (t == 0) 0f else d.toFloat() / t, Color(0xFF7FA2FF), Color(0xFF2A3C58), 8.dp)
                Button(
                    onClick = { vm.openUnit(unit.id) }, modifier = Modifier.fillMaxWidth().height(52.dp), shape = RoundedCornerShape(16.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color.White, contentColor = C.Ink),
                ) {
                    Text("Continuar", style = MaterialTheme.typography.labelLarge)
                    Spacer(Modifier.size(8.dp))
                    SvgIcon(Icons.Forward, C.Ink, 20.dp, strokeWidth = 2.2f)
                }
            }
        }

        // E-02 y E-09: acceso a la sincronización y estado vacío si todavía no hay caminos del docente.
        Row(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(18.dp))
                .clickable(onClickLabel = "Abrir la sincronización") { vm.goTo(Screen.SYNC) }.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Box(Modifier.size(44.dp).clip(RoundedCornerShape(12.dp)).background(C.MathSoft), contentAlignment = Alignment.Center) {
                SvgIcon(Icons.Refresh, C.Math, 22.dp)
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Caminos de tu docente", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                Text(
                    when {
                        s.syncing -> "Sincronizando…"
                        s.installedBundles.isEmpty() -> "Todavía no tienes caminos. Llegarán solos cuando tengas internet."
                        else -> "${s.installedBundles.size} en este teléfono" + (s.courseName?.let { " · $it" } ?: "")
                    },
                    style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
                )
            }
            SvgIcon(Icons.Forward, C.InkSoft, 20.dp)
        }

        Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.Bottom) {
                Text("Mis cursos", style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
                Text("1 curso", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            }
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(18.dp))
                    .clickable(onClickLabel = "Abrir ${course.title}") { vm.goTo(Screen.UNITS) }.padding(16.dp),
                verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Box(Modifier.size(48.dp).clip(RoundedCornerShape(14.dp)).background(C.MathSoft), contentAlignment = Alignment.Center) {
                    SvgIcon(Icons.Plus, C.Math, 24.dp)
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(course.title, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                    ProgressBar(if (total == 0) 0f else done.toFloat() / total, C.Math, C.Line)
                    Text("${course.units.size} unidades · ${course.level} · ${if (total == 0) 0 else done * 100 / total} %",
                        style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
                SvgIcon(Icons.Forward, C.InkSoft, 20.dp)
            }
        }
    }
}

// ============================================================================ Unidades (caminos de aprendizaje)
@Composable
internal fun UnitsScreen(s: UiState, vm: AppViewModel) {
    val course = s.course ?: return
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        TopBar(course.title, course.level) { vm.back() }
        Text(course.description, style = MaterialTheme.typography.bodyMedium, color = C.InkSoft)
        course.units.forEachIndexed { i, unit ->
            val (d, t) = UnitProgress.progress(unit, unitStates(s, unit))
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface)
                    .border(if (unit.id == s.unitId) 2.dp else 1.dp, if (unit.id == s.unitId) C.Math else C.Line, RoundedCornerShape(18.dp))
                    .clickable(onClickLabel = "Abrir el camino ${unit.title}") { vm.openUnit(unit.id) }.padding(16.dp),
                horizontalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Box(
                    Modifier.size(40.dp).clip(CircleShape).background(if (d == t && t > 0) C.Math else C.MathSoft),
                    contentAlignment = Alignment.Center,
                ) {
                    if (d == t && t > 0) SvgIcon(Icons.Check, Color.White, 22.dp, strokeWidth = 2.6f)
                    else Text("${i + 1}", color = C.Math, fontWeight = FontWeight.Bold)
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(unit.title, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f, fill = false))
                        when (unit.source) {
                            UnitSource.INSTALLED -> Tag("De tu docente", C.Success, C.SuccessSoft)
                            UnitSource.SAMPLE -> Tag("Ejemplo", C.Challenge, C.ChallengeSoft)
                            UnitSource.EXERCISES -> Unit
                        }
                    }
                    Text(unit.description, style = MaterialTheme.typography.bodySmall, color = C.InkSoft, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    ProgressBar(if (t == 0) 0f else d.toFloat() / t, C.Math, C.Line)
                    Text("$d de $t pasos · ${unit.nodes.size} nodos", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
            }
        }
        Spacer(Modifier.height(8.dp))
    }
}

// ============================================================================ Artefacto (E-04 lección + E-05 actividad + E-06 retroalimentación)
@Composable
internal fun ArtifactScreen(s: UiState, vm: AppViewModel) {
    val activity = s.activity ?: return
    val art = activity.artifact
    val rubric = art.payload.rubric
    if (rubric == null && !activity.readingOnly) return
    val unit = s.course?.units?.firstOrNull { it.id == s.unitId }
    val readings = if (activity.kind == ActivityKind.PATH) s.bundle?.node(activity.id)?.readings.orEmpty() else emptyList()
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        val step = if (activity.readingOnly) "Lectura" else "Intento ${s.attemptNumber}"
        TopBar(activity.title, listOfNotNull(unit?.title, step).joinToString(" · ")) { vm.back() }

        // Llegó una actualización durante la actividad (CM-D11): se pide salir; el camino se actualiza al hacerlo.
        s.pathUpdateNotice?.let { notice ->
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.MathSoft).padding(16.dp)
                    .semantics { liveRegion = LiveRegionMode.Polite },
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Text(notice, style = MaterialTheme.typography.bodyMedium, color = C.Ink)
                OutlinedButton(onClick = { vm.back() }, shape = RoundedCornerShape(14.dp)) {
                    Text("Salir y actualizar", color = C.Ink, fontWeight = FontWeight.Bold)
                }
            }
        }

        readings.forEach { r ->
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(18.dp)).padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text(artifactEs(r.artifactType).uppercase(), color = C.Math, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                ArtifactBody(r.payload)
            }
        }

        // Nodo de solo lectura (sin evaluación): se continúa al siguiente paso del camino.
        if (activity.readingOnly || rubric == null) {
            PrimaryButton("Continuar", vm::completeReading)
            Spacer(Modifier.height(8.dp))
            return@Column
        }

        val label = if (activity.kind == ActivityKind.PATH) "${bloomEs(activity.label)} · ${artifactEs(art.artifactType)}" else activity.label
        Text(label.uppercase(), color = C.Math, fontSize = 13.sp, fontWeight = FontWeight.Bold)
        if (art.payload.blocks != null) {
            ArtifactBody(art.payload)
        } else {
            if (activity.kind == ActivityKind.EXERCISE && art.payload.textContent.isNotBlank()) {
                Text(art.payload.textContent, style = MaterialTheme.typography.bodyLarge, color = C.InkSoft)
            }
            art.payload.richContent?.let { CartesianPlot(it) }
        }
        Text(rubric.questionPrompt, style = MaterialTheme.typography.titleLarge)

        rubric.options.forEachIndexed { i, opt ->
            val selected = s.selectedOption == opt.optionId
            Row(
                Modifier.fillMaxWidth().heightIn(min = 60.dp).clip(RoundedCornerShape(16.dp))
                    .background(if (selected) C.MathSoft else C.Surface)
                    .border(2.dp, if (selected) C.Math else C.Line, RoundedCornerShape(16.dp))
                    .selectable(selected = selected, enabled = s.feedback == null && !s.evaluating, role = Role.RadioButton) { vm.selectOption(opt.optionId) }
                    .padding(horizontal = 16.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Box(
                    Modifier.size(32.dp).clip(RoundedCornerShape(10.dp)).background(if (selected) C.Math else C.Ground),
                    contentAlignment = Alignment.Center,
                ) { Text(('A' + i).toString(), color = if (selected) Color.White else C.Ink, fontWeight = FontWeight.Bold) }
                Text(opt.text, style = MaterialTheme.typography.bodyLarge)
            }
        }

        art.payload.hints.take(s.hintsShown).forEachIndexed { i, hint ->
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.NotYetSoft).border(1.dp, Color(0xFFF3DDB5), RoundedCornerShape(16.dp)).padding(14.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                SvgIcon(Icons.Bulb, C.NotYet, 22.dp)
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("Pista ${i + 1} de ${art.payload.hints.size}", color = C.NotYet, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    Text(hint, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }

        when {
            s.evaluating -> Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).padding(18.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically,
            ) {
                CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 3.dp)
                Text(if (s.showStreaming && s.partialText.isNotBlank()) s.partialText else "Preparando tu mensaje…",
                    style = MaterialTheme.typography.bodyMedium, color = C.InkSoft)
            }
            s.feedback != null -> FeedbackPanel(s.feedback, s, vm)
            else -> {
                if (s.hintsShown < art.payload.hints.size) {
                    OutlinedButton(onClick = vm::showHint, modifier = Modifier.fillMaxWidth().height(48.dp), shape = RoundedCornerShape(14.dp)) {
                        Text(if (s.hintsShown == 0) "Necesito una pista" else "Necesito otra pista", color = C.Ink, fontWeight = FontWeight.Bold)
                    }
                }
                PrimaryButton("Comprobar", vm::submit, enabled = s.selectedOption != null)
            }
        }
        Spacer(Modifier.height(8.dp))
    }
}

/** Retroalimentación (E-06): resultado, mensaje, "¿Por qué?", decisión del motor y siguiente acción. */
@Composable
private fun FeedbackPanel(fb: FeedbackUi, s: UiState, vm: AppViewModel) {
    var showWhy by remember(fb) { mutableStateOf(false) }
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(24.dp)).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Row(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier.size(48.dp).clip(CircleShape).background(if (fb.isCorrect) C.SuccessSoft else C.NotYetSoft),
                contentAlignment = Alignment.Center,
            ) {
                if (fb.isCorrect) SvgIcon(Icons.Check, C.Success, 26.dp, strokeWidth = 2.6f) else SvgIcon(Icons.Bulb, C.NotYet, 26.dp)
            }
            Column {
                Text(if (fb.isCorrect) "¡Lo lograste!" else "Todavía no",
                    color = if (fb.isCorrect) C.Success else C.NotYet, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
                Text("Elegiste ${fb.selectedText}", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            }
        }
        // ADR-017: la plantilla aparece de inmediato; si la reformulación llega a tiempo, la reemplaza con un fundido.
        Crossfade(targetState = fb.outcome.text, animationSpec = tween(400), label = "retroalimentacion") { texto ->
            Text(texto, style = MaterialTheme.typography.bodyLarge)
        }

        TextButton(onClick = { showWhy = !showWhy }) { Text(if (showWhy) "Ocultar explicación" else "¿Por qué?", fontWeight = FontWeight.Bold) }
        if (showWhy) Text(fb.explanation, style = MaterialTheme.typography.bodyMedium, color = C.InkSoft)

        val (banner, bg) = when (fb.transition) {
            TransitionType.REMEDIATION_INJECTED -> "Vamos a reforzar esta idea con un recurso corto: aparece en el camino." to C.NotYetSoft
            TransitionType.ACCELERATION -> "¡Vas muy bien! Se abrió el desafío en el camino." to C.ChallengeSoft
            TransitionType.STANDARD_ADVANCE -> "Siguiente paso desbloqueado." to C.SuccessSoft
            TransitionType.PATH_COMPLETED -> "¡Terminaste el camino!" to C.SuccessSoft
            TransitionType.RETRY -> "Inténtalo otra vez: tú puedes." to C.Ground
            null -> if (fb.isCorrect) "Paso completado: se abren los siguientes del camino." to C.SuccessSoft
                else "Puedes reintentarlo o volver al camino." to C.Ground
        }
        Text(banner, style = MaterialTheme.typography.bodyMedium,
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(bg).padding(12.dp))

        ProvenanceLine(fb, vm.ui.value.config?.model?.name)

        if (fb.helpAttempt != null) ModelHelpSection(s, vm)

        val primaryLabel = when (fb.transition) {
            TransitionType.REMEDIATION_INJECTED -> "Ver refuerzo en el camino"
            TransitionType.ACCELERATION -> "Ver el desafío"
            TransitionType.RETRY -> "Intentar de nuevo"
            else -> "Volver al camino"
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            if (!fb.isCorrect && fb.transition != TransitionType.RETRY) {
                OutlinedButton(onClick = vm::retry, modifier = Modifier.weight(1f).height(52.dp), shape = RoundedCornerShape(14.dp)) {
                    Text("Reintentar", color = C.Ink, fontWeight = FontWeight.Bold)
                }
            }
            Button(onClick = vm::continueAfterFeedback, modifier = Modifier.weight(1f).height(52.dp), shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(containerColor = C.Ink)) { Text(primaryLabel) }
        }
    }
}

/**
 * «Pedir ayuda al modelo» (ADR-020): campo opcional con el desarrollo, desarrollo de ejemplo del banco (pruebas) y el
 * botón, deshabilitado con su motivo sin internet, sin código de clase o sin servidor. El texto llega validado y se
 * rotula «Ayuda del modelo», sin nombre de modelo ni tokens.
 */
@Composable
private fun ModelHelpSection(s: UiState, vm: AppViewModel) {
    val help = s.modelHelp
    val availability = ModelHelpAvailability.of(s.online, s.classCode, s.serverUrl)
    val loading = help == ModelHelpState.Loading
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.MathSoft).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Text("¿Quieres que el modelo revise tu resolución?", fontWeight = FontWeight.Bold, color = C.Ink)
        if (help is ModelHelpState.Done) {
            Text("Ayuda del modelo", fontSize = 13.sp, fontWeight = FontWeight.Bold, color = C.Math)
            Text(help.text, style = MaterialTheme.typography.bodyLarge)
            Text("Es una ayuda automática: compárala con la explicación de tu docente.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            return@Column
        }
        OutlinedTextField(
            value = s.helpWork, onValueChange = vm::setHelpWork, enabled = !loading,
            label = { Text("¿Cómo lo resolviste? (opcional)") },
            supportingText = { Text("No escribas tu nombre ni datos personales · ${s.helpWork.length}/${ModelHelpClient.MAX_WORK_CHARS}") },
            minLines = 3, maxLines = 8, modifier = Modifier.fillMaxWidth(),
        )
        if (s.activity?.exampleWork != null) {
            TextButton(onClick = vm::useExampleWork, enabled = !loading) { Text("Usar desarrollo de ejemplo", fontWeight = FontWeight.Bold) }
        }
        Button(
            onClick = vm::requestModelHelp, enabled = availability == ModelHelpAvailability.Available && !loading,
            modifier = Modifier.fillMaxWidth().height(52.dp), shape = RoundedCornerShape(14.dp),
            colors = ButtonDefaults.buttonColors(containerColor = C.Math),
        ) {
            if (loading) {
                CircularProgressIndicator(Modifier.size(20.dp), color = Color.White, strokeWidth = 2.5.dp)
                Spacer(Modifier.size(10.dp))
                Text("Pidiendo ayuda…")
            } else Text("Pedir ayuda al modelo")
        }
        if (availability is ModelHelpAvailability.Unavailable) {
            Text(availability.reason, style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
        }
        if (help is ModelHelpState.Failed) {
            Text(help.message, style = MaterialTheme.typography.bodySmall, color = C.NotYet)
        }
    }
}

/** Etiqueta de procedencia (feedback_source). En el prototipo es visible para la validación experimental. */
@Composable
private fun ProvenanceLine(fb: FeedbackUi, modelName: String?) {
    val o = fb.outcome
    val label = if (fb.refiningOnServer) "Plantilla (reformulando en el servidor)"
    else if (fb.refining) "Plantilla (el modelo local está reformulando)" else when (o.source) {
        FeedbackSource.ON_DEVICE_SLM -> "${modelName ?: "Modelo local"} en el teléfono"
        FeedbackSource.BACK_SERVER -> "Reformulada en el servidor del sistema"
        FeedbackSource.CLOUD_FALLBACK -> "Reformulada en la nube"
        FeedbackSource.STATIC_TEMPLATE_DETERMINISTIC -> "Plantilla (modelo de decisión)"
        FeedbackSource.STATIC_TEMPLATE_OFFLINE -> "Plantilla (IA local no disponible)"
        FeedbackSource.STATIC_TEMPLATE_FALLBACK -> "Plantilla (respaldo: ${o.guardrail?.rule ?: "guardrails"})"
    }
    val ttft = o.metrics?.timeToFirstTokenMs?.let { " · TTFT $it ms" }.orEmpty()
    Text("$label · ${o.latencyMs} ms$ttft · p=${fmt(o.decision.personalizationScore, 2)}",
        fontSize = 12.sp, color = C.InkSoft, fontFamily = FontFamily.Monospace)
}

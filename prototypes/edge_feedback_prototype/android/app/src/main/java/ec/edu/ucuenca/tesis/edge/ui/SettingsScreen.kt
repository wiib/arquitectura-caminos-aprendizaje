package ec.edu.ucuenca.tesis.edge.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.OutlinedTextField
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import ec.edu.ucuenca.tesis.edge.AppViewModel
import ec.edu.ucuenca.tesis.edge.Screen
import ec.edu.ucuenca.tesis.edge.sync.DownstreamSync
import ec.edu.ucuenca.tesis.edge.UiState
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import java.util.Locale

/** Configuración del estudiante (E-10). El diagnóstico de IA local (E-11) se abre desde aquí. */
@Composable
internal fun SettingsScreen(s: UiState, vm: AppViewModel) {
    val context = LocalContext.current
    val version = remember { runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }.getOrNull() ?: "0.1.0" }
    var versionTaps by remember { mutableIntStateOf(0) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text("Configuración", style = MaterialTheme.typography.headlineMedium)

        Card {
            Row(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(44.dp).clip(RoundedCornerShape(12.dp)).background(C.MathSoft), contentAlignment = Alignment.Center) {
                    SvgIcon(Icons.Bolt, C.Math, 22.dp)
                }
                Column(Modifier.weight(1f)) {
                    Text("Ayuda inteligente en el teléfono", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                    Text("Mensajes más personales, sin internet", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
                Switch(checked = s.intelligentEnabled, onCheckedChange = vm::setIntelligentEnabled)
            }
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Ground).padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                InfoRow("Estado", aiStatus(s))
                InfoRow("Modelo", s.modelPath?.substringAfterLast('/')?.let { name -> vm.modelSizeMb()?.let { "$name · ${gb(it)}" } ?: name } ?: "Ninguno")
                InfoRow("Este teléfono", s.specs?.let { sp ->
                    "${if (s.eligibility?.eligible == true) "Apto" else "No apto"} (${gb(sp.totalRamMb)} de RAM)"
                } ?: "Sin medir")
            }
            Text("Si el teléfono se queda sin memoria o batería, la app usa los mensajes preparados por tu docente.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            if (s.engine.status != LocalSlmEngine.Status.READY && s.engine.status != LocalSlmEngine.Status.LOADING &&
                s.modelPath != null && s.eligibility?.eligible == true && s.intelligentEnabled && !s.batterySaver) {
                OutlinedButton(onClick = { vm.loadModel(force = false) }, shape = RoundedCornerShape(14.dp)) {
                    Text("Cargar el modelo", color = C.Ink, fontWeight = FontWeight.Bold)
                }
            }
        }

        Card {
            Row(Modifier.fillMaxWidth().heightIn(min = 48.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Ahorro de batería", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                    Text("Usa siempre los mensajes del docente", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
                Switch(checked = s.batterySaver, onCheckedChange = vm::setBatterySaver)
            }
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Tamaño de letra", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                listOf(1f to "Letra normal", 1.15f to "Letra grande", 1.3f to "Letra muy grande").forEachIndexed { i, (scale, label) ->
                    val selected = kotlin.math.abs(s.fontScale - scale) < 0.01f
                    Box(
                        Modifier.padding(start = 6.dp).size(44.dp).clip(RoundedCornerShape(12.dp))
                            .background(if (selected) C.Math else C.Ground)
                            .selectable(selected, role = Role.RadioButton, onClick = { vm.setFontScale(scale) }),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text("A", fontSize = (14 + 4 * i).sp, fontWeight = FontWeight.Bold, color = if (selected) C.Surface else C.Ink,
                            modifier = Modifier.semantics { contentDescription = label })
                    }
                }
            }
            Row(Modifier.fillMaxWidth().heightIn(min = 40.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("Tema", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                Text("Claro", style = MaterialTheme.typography.bodyMedium, color = C.InkSoft)
            }
        }

        // Sincronización (E-09; PLAN-consumo-material.md, CM-D6 y CM-D7): la dirección del servidor y el código de
        // clase se cambian aquí. El código se valida con la dirección guardada, por eso va después de ella.
        Card {
            var serverUrl by rememberSaveable(s.serverUrl) { mutableStateOf(s.serverUrl) }
            var classCode by rememberSaveable(s.classCode) { mutableStateOf(s.classCode) }
            Text("Sincronización", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
            InfoRow("Caminos instalados", s.installedBundles.size.toString())
            OutlinedTextField(
                value = serverUrl, onValueChange = { serverUrl = it.trim() }, singleLine = true,
                label = { Text("Dirección del servidor") }, modifier = Modifier.fillMaxWidth(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
            )
            Text("En el emulador, ${DownstreamSync.DEFAULT_SERVER_URL}; en un teléfono, la IP del computador con el servidor (por ejemplo, http://192.168.1.20:8000).",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(onClick = { vm.setServerUrl(serverUrl) }, enabled = serverUrl != s.serverUrl, shape = RoundedCornerShape(14.dp)) {
                    Text("Guardar dirección", color = C.Ink, fontWeight = FontWeight.Bold)
                }
                OutlinedButton(onClick = { vm.goTo(Screen.SYNC) }, shape = RoundedCornerShape(14.dp)) {
                    Text("Sincronizar", color = C.Ink, fontWeight = FontWeight.Bold)
                }
            }
            OutlinedTextField(
                value = classCode, onValueChange = { classCode = it.uppercase().take(8) }, singleLine = true,
                label = { Text("Código de clase") }, modifier = Modifier.fillMaxWidth(),
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Characters),
            )
            Text(
                s.courseName?.let { "Vinculado a «$it». Para cambiar de curso, escribe el código que te dio tu docente." }
                    ?: if (s.classCode.isEmpty()) "Escribe el código que te dio tu docente." else "Se validará al sincronizar.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
            )
            OutlinedButton(
                onClick = { vm.setClassCode(classCode) },
                enabled = classCode.isNotBlank() && classCode.trim() != s.classCode, shape = RoundedCornerShape(14.dp),
            ) {
                Text("Guardar código", color = C.Ink, fontWeight = FontWeight.Bold)
            }
        }

        Card {
            Text("Espacio usado", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
            val model = vm.modelSizeMb() ?: 0L
            val free = s.specs?.freeStorageMb ?: 0L
            val modelFraction = if (model + free == 0L) 0f else model.toFloat() / (model + free)
            Row(Modifier.fillMaxWidth().height(10.dp).clip(RoundedCornerShape(5.dp)).background(C.Line)) {
                if (modelFraction > 0f) Box(Modifier.weight(modelFraction).fillMaxHeight().background(C.Math))
                if (modelFraction < 1f) Spacer(Modifier.weight(1f - modelFraction))
            }
            Text("Modelo ${gb(model)} · Libre ${gb(free)}", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
        }

        Card {
            Text("Prototipo", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
            Row(Modifier.fillMaxWidth().heightIn(min = 48.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Desbloquear todos los nodos", style = MaterialTheme.typography.bodyMedium)
                    Text("Modo de prueba: abre cualquier paso del camino", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
                Switch(checked = s.unlockAll, onCheckedChange = vm::setUnlockAll)
            }
            Row(
                Modifier.fillMaxWidth().heightIn(min = 48.dp).clip(RoundedCornerShape(12.dp))
                    .clickable(onClickLabel = "Abrir diagnóstico") { vm.goTo(Screen.DIAGNOSTICS) },
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Text("Diagnóstico de IA local", style = MaterialTheme.typography.bodyMedium)
                    Text("Modelo, calibración, banco de prompts y CSV", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
                SvgIcon(Icons.Forward, C.InkSoft, 20.dp)
            }
        }

        OutlinedButton(onClick = vm::logout, modifier = Modifier.fillMaxWidth().height(48.dp), shape = RoundedCornerShape(14.dp)) {
            Text("Cerrar sesión", color = C.Ink, fontWeight = FontWeight.Bold)
        }
        Text(
            "Versión $version · Toca 7 veces para diagnóstico", style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
            modifier = Modifier.clickable {
                versionTaps++
                if (versionTaps >= 7) { versionTaps = 0; vm.goTo(Screen.DIAGNOSTICS) }
            }.padding(vertical = 8.dp),
        )
    }
}

@Composable
private fun Card(content: @Composable () -> Unit) {
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(20.dp)).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) { content() }
}

@Composable
private fun InfoRow(k: String, v: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(k, style = MaterialTheme.typography.bodySmall, color = C.InkSoft, modifier = Modifier.weight(0.4f))
        Text(v, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Bold, modifier = Modifier.weight(0.6f))
    }
}

private fun aiStatus(s: UiState): String = when {
    s.batterySaver -> "Pausada por ahorro de batería"
    !s.intelligentEnabled -> "Desactivada"
    s.engine.status == LocalSlmEngine.Status.READY -> "Activa"
    s.engine.status == LocalSlmEngine.Status.LOADING -> "Cargando…"
    s.eligibility?.eligible == false -> "No disponible en este teléfono"
    s.modelPath == null -> "Falta descargar el modelo"
    s.engine.status == LocalSlmEngine.Status.FAILED -> "No se pudo cargar"
    else -> "En pausa (modelo sin cargar)"
}

private fun gb(mb: Long) = if (mb >= 1024) String.format(Locale.US, "%.1f GB", mb / 1024.0) else "$mb MB"

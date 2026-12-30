package ec.edu.ucuenca.tesis.edge.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import ec.edu.ucuenca.tesis.edge.AppViewModel
import ec.edu.ucuenca.tesis.edge.UiState
import java.text.DateFormat
import java.util.Date

/**
 * E-09 Sincronización y descargas (docs/10_user_interfaces/01_student_mobile_app_ui.md; PLAN-consumo-material.md, F4):
 * código de clase, estado, resultado de cada descarga y caminos instalados. La app sincroniza sola (CM-D11);
 * «Sincronizar ahora» queda para no esperar al siguiente intento.
 */
@Composable
internal fun SyncScreen(s: UiState, vm: AppViewModel) {
    var code by rememberSaveable { mutableStateOf(s.classCode) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        TopBar("Sincronización", "Recibe los caminos de tu docente") { vm.back() }

        SyncCard {
            Text("Código de clase", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
            Text(
                s.courseName?.let { "Vinculado a «$it»" } ?: if (s.classCode.isEmpty()) "Escribe el código que te dio tu docente." else "Se validará cuando haya internet.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
            )
            OutlinedTextField(
                value = code, onValueChange = { code = it.uppercase().take(8) }, singleLine = true,
                label = { Text("Código (6 letras o números)") }, modifier = Modifier.fillMaxWidth(),
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Characters, imeAction = ImeAction.Done),
                keyboardActions = KeyboardActions(onDone = { vm.setClassCode(code) }),
            )
            OutlinedButton(onClick = { vm.setClassCode(code) }, enabled = code.isNotBlank() && code.trim() != s.classCode, shape = RoundedCornerShape(14.dp)) {
                Text("Guardar código", color = C.Ink, fontWeight = FontWeight.Bold)
            }
        }

        SyncCard {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Column(Modifier.weight(1f)) {
                    Text("Estado", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                    Text(
                        s.lastSync?.let { "Última sincronización: ${time(it.atMs)}" } ?: "Todavía no has sincronizado.",
                        style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
                    )
                }
                if (s.syncing) CircularProgressIndicator(Modifier.size(24.dp), strokeWidth = 3.dp)
            }
            Text(
                when {
                    s.classCode.isEmpty() -> "Guarda tu código de clase y tus caminos llegarán solos."
                    !s.online -> "Sin internet. Se sincronizará sola cuando vuelva la conexión."
                    else -> "Se sincroniza sola al abrir la app, al volver el internet y cada 15 minutos."
                },
                style = MaterialTheme.typography.bodySmall, color = C.Ink,
            )
            OutlinedButton(onClick = vm::syncNow, enabled = !s.syncing, shape = RoundedCornerShape(14.dp)) {
                Text(if (s.syncing) "Sincronizando…" else "Sincronizar ahora", color = C.Ink, fontWeight = FontWeight.Bold)
            }
            Text("Servidor: ${s.serverUrl} (se cambia en Configuración).", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            s.lastSync?.let { last ->
                last.installedTitles.forEach { Line("Verificado ✓ · $it", C.Success) }
                last.rejected.forEach { Line("No se instaló: $it", C.NotYet) }
                last.error?.let { Line(it, C.NotYet) }
                if (last.error == null && last.installedTitles.isEmpty() && last.rejected.isEmpty()) Line("No había caminos nuevos.", C.InkSoft)
            }
        }

        SyncCard {
            Text("Caminos en este teléfono", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
            if (s.installedBundles.isEmpty()) {
                Text("Todavía no tienes caminos. Llegarán solos cuando tengas internet.", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            }
            s.installedBundles.forEach { b ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text(b.title, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                    Text("Versión ${b.version} · ${time(b.installedAtMs)}", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
            }
        }
    }
}

@Composable
private fun SyncCard(content: @Composable () -> Unit) {
    Column(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(C.Surface).border(1.dp, C.Line, RoundedCornerShape(20.dp)).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) { content() }
}

@Composable
private fun Line(text: String, color: androidx.compose.ui.graphics.Color) {
    Text(text, style = MaterialTheme.typography.bodySmall, color = color)
}

private fun time(ms: Long): String = DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT).format(Date(ms))

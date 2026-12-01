package ec.edu.ucuenca.tesis.edge.ui

import android.content.Intent
import android.speech.tts.TextToSpeech
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.selection.selectable
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import ec.edu.ucuenca.tesis.edge.tts.TtsSessionKind
import ec.edu.ucuenca.tesis.edge.tts.TtsSessionRunner
import ec.edu.ucuenca.tesis.edge.tts.TtsViewModel

/**
 * Medición del lector integrado (`D0`, AR4a; AUDIO_SYNTHESIS_PROTOCOL.md §2.6, §8 y Anexo A). Pantalla para el
 * equipo de evaluación, no para el estudiante: muestra nombres técnicos del motor a propósito.
 */
@Composable
internal fun TtsMeasurementSection(vm: TtsViewModel = viewModel()) {
    val s by vm.ui.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.start() }
    val view = LocalView.current
    DisposableEffect(s.running) {
        view.keepScreenOn = s.running
        onDispose { view.keepScreenOn = false }
    }
    val installer = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { vm.afterInstallAttempt() }

    Section("Medición de voz (D0, lector integrado)") {
        Text(
            "Protocolo de síntesis de voz, AR4a. Motor por defecto del teléfono, voz en español sin red según AU-D3. " +
                "Latencia: 36 ítems × 3 con speak(); archivos: 60 ítems con synthesizeToFile(). Cada sesión queda en su " +
                "propia carpeta de exports/.",
            style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
        )
        if (!s.ready) {
            Text(s.error ?: "Conectando con el motor TTS…", style = MaterialTheme.typography.bodyMedium)
            return@Section
        }
        KV("Motor por defecto", s.engine)
        KV("Versión del motor", s.engineVersion)
        s.availability.forEach { (tag, result) -> KV("isLanguageAvailable($tag)", result) }
        KV("Voces en español sin red", "${s.usableCount}")
        KV("Descarga de es-EC", s.esEcDownload)
        OutlinedButton(
            onClick = { installer.launch(Intent(TextToSpeech.Engine.ACTION_INSTALL_TTS_DATA).setPackage(s.engine)) },
            enabled = !s.running,
        ) { Text("Abrir datos de voz del motor (es-EC)") }

        Text("Candidatas (mejor variante de AU-D3): escuche y elija una voz femenina",
            style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
        if (s.candidates.isEmpty()) {
            Text("No hay voces en español sin red: se registra como resultado de AU-P1.", color = C.NotYet,
                style = MaterialTheme.typography.bodyMedium)
        }
        s.candidates.forEach { voice ->
            Row(
                Modifier.fillMaxWidth().selectable(s.chosen == voice.name, enabled = !s.running, role = Role.RadioButton) { vm.choose(voice.name) }
                    .heightIn(min = 44.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                RadioButton(selected = s.chosen == voice.name, onClick = null)
                Spacer(Modifier.width(8.dp))
                Text("${voice.name} · ${voice.localeTag} · calidad ${voice.quality}", style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.weight(1f))
                TextButton(onClick = { vm.play(voice.name) }, enabled = !s.running) { Text("Escuchar") }
            }
        }

        KV("Corpus", s.corpusPath)
        Text(s.corpusStatus, color = if (s.corpusOk) C.Success else C.NotYet, style = MaterialTheme.typography.bodySmall)
        Text("adb push corpus_congelado.json ${s.corpusPath.replace("/storage/emulated/0", "/sdcard")}",
            fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = C.InkSoft)
        if (s.startProblems.isNotEmpty()) {
            Text("✗ " + s.startProblems.joinToString("; "), color = C.NotYet, style = MaterialTheme.typography.bodyMedium)
        }
        OutlinedButton(onClick = vm::refresh, enabled = !s.running) { Text("Volver a verificar") }

        Text("Prueba corta (${TtsSessionRunner.SHORT_TEST_JOBS} síntesis, no es muestra)", style = MaterialTheme.typography.bodyMedium,
            fontWeight = FontWeight.Bold)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { vm.run(TtsSessionKind.LATENCY, shortTest = true) }, enabled = !s.running) { Text("Latencia") }
            OutlinedButton(onClick = { vm.run(TtsSessionKind.FILES, shortTest = true) }, enabled = !s.running) { Text("Archivos") }
        }
        Text("Muestra", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { vm.run(TtsSessionKind.LATENCY, shortTest = false) }, enabled = !s.running) { Text("Latencia (108)") }
            Button(onClick = { vm.run(TtsSessionKind.FILES, shortTest = false) }, enabled = !s.running) { Text("Archivos (60)") }
        }
        s.progress?.let {
            Text(it, color = C.Math, style = MaterialTheme.typography.bodyMedium)
            if (s.running) Text("No salgas de la app: la pantalla queda encendida hasta terminar.", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
        }
        s.error?.let { Text(it, color = C.NotYet, style = MaterialTheme.typography.bodyMedium) }
        s.lastDir?.let {
            KV("Última sesión", it.substringAfterLast('/'))
            Text("adb pull ${it.replace("/storage/emulated/0", "/sdcard")}", fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = C.InkSoft)
        }
    }
}

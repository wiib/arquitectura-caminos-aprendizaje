package ec.edu.ucuenca.tesis.edge.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import ec.edu.ucuenca.tesis.edge.tts.KokoroEngine
import ec.edu.ucuenca.tesis.edge.tts.KokoroSessionKind
import ec.edu.ucuenca.tesis.edge.tts.KokoroViewModel

/**
 * Kokoro-82M en el teléfono (`D1`, AR4b; PLAN-audio-kokoro-android.md). Pantalla del equipo de evaluación, no del
 * estudiante: muestra nombres técnicos a propósito.
 */
@Composable
internal fun KokoroSection(vm: KokoroViewModel = viewModel()) {
    val s by vm.ui.collectAsStateWithLifecycle()
    val view = LocalView.current
    DisposableEffect(s.running) {
        view.keepScreenOn = s.running
        onDispose { view.keepScreenOn = false }
    }

    Section("Kokoro-82M (D1, sherpa-onnx ${KokoroEngine.SHERPA_ONNX_VERSION})") {
        Text(
            "Protocolo de síntesis de voz, AR4b. Voz ${KokoroEngine.SPEAKER}, ${KokoroEngine.THREADS} hilos, texto dividido por " +
                "oraciones. Primero se mide el factor de tiempo real con 6 ítems.",
            style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
        )
        KV("Pesos", s.weightsDir)
        Text(s.weightsStatus, color = if (s.weightsOk) C.Success else C.NotYet, style = MaterialTheme.typography.bodySmall)
        KV("Corpus", s.corpusStatus)
        OutlinedButton(onClick = vm::verify, enabled = !s.running) { Text("Verificar pesos y corpus") }

        Text("Variante del español (lang de espeak-ng)", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
        ChoiceRow(KokoroViewModel.LANGS, s.lang, enabled = !s.running) { vm.setLang(it) }
        OutlinedButton(onClick = vm::playTestPhrase, enabled = !s.running && s.weightsOk) { Text("Escuchar la frase de prueba") }

        if (s.startProblems.isNotEmpty()) {
            Text("✗ " + s.startProblems.joinToString("; "), color = C.NotYet, style = MaterialTheme.typography.bodyMedium)
        }
        Text("Primero", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { vm.run(KokoroSessionKind.RTF) }, enabled = !s.running) { Text("Factor (6)") }
            OutlinedButton(onClick = { vm.run(KokoroSessionKind.FILES_SHORT) }, enabled = !s.running) { Text("Archivos (3)") }
        }
        Text("Muestra", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { vm.run(KokoroSessionKind.LATENCY) }, enabled = !s.running) { Text("Latencia (108)") }
            Button(onClick = { vm.run(KokoroSessionKind.FILES) }, enabled = !s.running) { Text("Archivos (60)") }
        }
        s.progress?.let {
            Text(it, color = C.Math, style = MaterialTheme.typography.bodyMedium)
            if (s.running) Text("No salgas de la app: la pantalla queda encendida hasta terminar.", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
        }
        s.summary?.let { Text(it, style = MaterialTheme.typography.bodyMedium) }
        s.error?.let { Text(it, color = C.NotYet, style = MaterialTheme.typography.bodyMedium) }
        s.lastDir?.let {
            KV("Última sesión", it.substringAfterLast('/'))
            Text("adb pull ${it.replace("/storage/emulated/0", "/sdcard")}", fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = C.InkSoft)
        }
    }
}

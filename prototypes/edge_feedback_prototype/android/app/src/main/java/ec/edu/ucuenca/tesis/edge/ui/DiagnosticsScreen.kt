package ec.edu.ucuenca.tesis.edge.ui

import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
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
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import ec.edu.ucuenca.tesis.edge.ActivityKind
import ec.edu.ucuenca.tesis.edge.AppViewModel
import ec.edu.ucuenca.tesis.edge.FeedbackUi
import ec.edu.ucuenca.tesis.edge.Screen
import ec.edu.ucuenca.tesis.edge.UiState
import ec.edu.ucuenca.tesis.edge.categoryEs
import ec.edu.ucuenca.tesis.edge.core.TransitionType
import ec.edu.ucuenca.tesis.edge.data.PromptBank
import ec.edu.ucuenca.tesis.edge.feedback.DecisionOverride
import ec.edu.ucuenca.tesis.edge.feedback.FeedbackSource
import ec.edu.ucuenca.tesis.edge.metrics.ExperimentConfig
import ec.edu.ucuenca.tesis.edge.slm.LocalSlmEngine
import java.util.Locale

// ============================================================================ E-11 Diagnóstico
@Composable
internal fun DiagnosticsScreen(s: UiState, vm: AppViewModel) {
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> uri?.let { vm.importModel(it) } }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        TopBar("Diagnóstico de IA local", "Gemma 4 E2B (LiteRT-LM) · Ternary Bonsai 2 2B (llama.cpp)") { vm.back() }

        // CM-D8: el camino de ejemplo no tiene aprobación docente; solo se muestra para pruebas.
        Section("Contenido de prueba") {
            Toggle("Mostrar el camino de ejemplo (sin aprobación docente)", s.showSamplePath, vm::setShowSamplePath)
        }

        Section("Dispositivo (perfilador de hardware)") {
            s.specs?.let { sp ->
                KV("Modelo", sp.deviceModel)
                KV("Android", "API ${sp.sdkInt}")
                KV("RAM total / disponible", "${sp.totalRamMb} / ${sp.availRamMb} MB")
                KV("ABI", sp.abis.joinToString())
                KV("Almacenamiento libre", "${sp.freeStorageMb} MB")
            }
            val e = s.eligibility
            Text(
                if (e?.eligible == true) "✓ Cumple los umbrales para IA local" else "✗ No cumple: " + e?.reasons?.joinToString("; ").orEmpty(),
                color = if (e?.eligible == true) C.Success else C.NotYet, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold,
            )
            OutlinedButton(onClick = { vm.refreshHardware() }) { Text("Volver a medir") }
        }

        Section("Modelo") {
            KV("Archivo", s.modelPath ?: "No encontrado en ${vm.modelsDirPath}")
            if (s.availableModels.size > 1) {
                Text("Modelo activo (.litertlm = LiteRT-LM, .gguf = llama.cpp)", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                ChoiceRow(s.availableModels, s.modelPath?.substringAfterLast('/').orEmpty(), enabled = !s.collecting) { vm.selectModel(it) }
            }
            KV("Estado", s.engine.status.name)
            s.engine.backend?.let { KV("Backend", it) }
            s.engine.cpuConfig?.let { KV("Reparto en CPU", if (s.engine.tuned) "$it (calibrado)" else it) }
            s.engine.loadTimeMs?.let { KV("Tiempo de carga", "$it ms") }
            s.engine.error?.let { Text("Error: $it", color = C.NotYet, style = MaterialTheme.typography.bodySmall) }
            s.importProgress?.let {
                LinearProgressIndicator(progress = { it }, modifier = Modifier.fillMaxWidth())
                Text("Copiando modelo… ${(it * 100).toInt()} %", style = MaterialTheme.typography.bodySmall)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { vm.loadModel(force = false) }, enabled = s.engine.status != LocalSlmEngine.Status.LOADING) { Text("Cargar") }
                OutlinedButton(onClick = { vm.loadModel(force = true) }) { Text("Cargar de todos modos") }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { vm.releaseModel() }) { Text("Liberar") }
                OutlinedButton(onClick = { picker.launch(arrayOf("*/*")) }) { Text("Importar .litertlm / .gguf") }
            }
            var confirmClear by remember { mutableStateOf(false) }
            OutlinedButton(
                onClick = { confirmClear = true },
                enabled = !s.collecting && s.engine.status != LocalSlmEngine.Status.LOADING,
            ) { Text("Eliminar caché") }
            if (confirmClear) {
                AlertDialog(
                    onDismissRequest = { confirmClear = false },
                    title = { Text("Eliminar caché") },
                    text = {
                        Text("Se libera el modelo y se borra la caché de la app (archivos de LiteRT-LM, incluidos los .xnnpack_cache junto al modelo, y estado del " +
                            "prompt de sistema de llama.cpp). No se borran los modelos, los CSV ni la calibración. " +
                            "La próxima carga será más lenta.")
                    },
                    confirmButton = { TextButton(onClick = { confirmClear = false; vm.clearCache() }) { Text("Eliminar") } },
                    dismissButton = { TextButton(onClick = { confirmClear = false }) { Text("Cancelar") } },
                )
            }
        }

        Section("Calibración (prueba inicial)") {
            Text(
                "Warm-up que genera la caché del prompt de sistema y luego prueba cada reparto de la inferencia con un turno " +
                    "del banco: hilos y núcleos de prefill y generación y espera activa (llama.cpp), o backend e hilos " +
                    "(LiteRT-LM, recargando el modelo). Se guarda la configuración más rápida para este equipo y modelo.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
            )
            val t = s.tuning
            if (t == null) {
                Text("Sin calibrar: se usan los valores por defecto.", style = MaterialTheme.typography.bodyMedium, color = C.NotYet)
            } else {
                KV("Configuración", t.label)
                KV("Turno estimado", "${t.estTurnMs} ms (referencia ${t.baselineEstTurnMs} ms · ×${fmt(t.speedup, 2)})")
                KV("Referencia", t.baselineLabel)
                KV("Fecha", java.text.SimpleDateFormat("yyyy-MM-dd HH:mm", java.util.Locale.US).format(java.util.Date(t.timestamp)))
                KV("CSV", t.csv)
                if (t.unstable) {
                    Text("La referencia varió más de 15 % durante la prueba (térmica o procesos en segundo plano): conviene repetirla.",
                        color = C.NotYet, style = MaterialTheme.typography.bodySmall)
                }
            }
            Toggle("Calibrar automáticamente la primera vez que se carga un modelo", s.autoCalibrate, vm::setAutoCalibrate)
            Button(
                onClick = { vm.calibrate() },
                enabled = s.engine.status == LocalSlmEngine.Status.READY && !s.collecting,
            ) { Text(if (t == null) "Calibrar ahora" else "Calibrar de nuevo") }
        }

        Section("Parámetros del experimento") {
            Toggle("Preferir GPU (OpenCL) si está disponible (solo .litertlm; .gguf corre en CPU)", s.preferGpu, vm::setPreferGpu)
            Toggle("Presupuesto de 8000 ms (R-GD04)", s.timeoutEnabled, vm::setTimeoutEnabled)
            Toggle("Mostrar texto en streaming (depuración)", s.showStreaming, vm::setShowStreaming)
            Text("Modo de retroalimentación", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
            listOf(
                DecisionOverride.AUTO to "Automático (modelo de decisión)",
                DecisionOverride.ALWAYS_TEMPLATE to "Siempre plantilla",
                DecisionOverride.ALWAYS_INTELLIGENT to "Siempre inteligente (modelo local)",
            ).forEach { (mode, label) ->
                Row(
                    Modifier.fillMaxWidth().selectable(s.override == mode, role = Role.RadioButton) { vm.setOverride(mode) }.heightIn(min = 44.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    RadioButton(selected = s.override == mode, onClick = null)
                    Spacer(Modifier.width(8.dp)); Text(label, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }

        Section("Celda del experimento") {
            s.config?.let { c ->
                KV("Modelo", c.model.name)
                if (c.model.parameters.isNotBlank()) KV("Parámetros", c.model.parameters)
                if (c.model.quantization.isNotBlank()) KV("Cuantización", c.model.quantization)
                KV("Modalidad", c.modalidad)
                KV("Chipset", c.chipset)
                Text("Gama del dispositivo", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                ChoiceRow(ExperimentConfig.GAMAS, c.gama, enabled = !s.collecting) { vm.setGama(it) }
                Text("Repeticiones del banco", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                ChoiceRow(ExperimentConfig.REPETITION_OPTIONS.map { it.toString() }, c.repetitions.toString(), enabled = !s.collecting) {
                    vm.setRepetitions(it.toInt())
                }
            }
            s.engine.preflight?.let { KV("Preflight de RAM", it) }
            s.engine.loadPeakRamMb?.let { KV("RAM pico en la carga", "$it MB") }
        }

        Section("Precondiciones") {
            val p = s.preconditions
            Text(
                if (p?.passed == true) "✓ Batería ≥ ${ExperimentConfig.MIN_BATTERY_PCT} % y modo avión activo"
                else "✗ " + p?.reasons?.joinToString("; ").orEmpty(),
                color = if (p?.passed == true) C.Success else C.NotYet, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold,
            )
            OutlinedButton(onClick = vm::refreshPreconditions) { Text("Volver a verificar") }
        }

        Section("Banco de prompts (protocolo LLMBenchCollector)") {
            Text(
                "${s.prompts.size} ítems del Banco_Prompts_Retroalimentacion_v9.xlsx con la instrucción ${PromptBank.VERSION_PROMPT} (respuesta correcta en la " +
                    "entrada y salida restringida por gramática), una conversación por turno, warm-up y " +
                    "${s.config?.repetitions ?: 0} repetición(es). Sin presupuesto de tiempo; salida ≤ ${LocalSlmEngine.MAX_OUTPUT_TOKENS} " +
                    "tokens por turno. Un CSV por sesión.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { vm.runPromptBank(force = false) }, enabled = !s.collecting) { Text("Iniciar recolección") }
                if (s.preconditions?.passed == false) {
                    OutlinedButton(onClick = { vm.runPromptBank(force = true) }, enabled = !s.collecting) { Text("Ignorar precondiciones") }
                }
            }
            BankSummary(s)
        }

        Section("Retroalimentación de los ejercicios (flujo de la app)") {
            Text("T2: reformula la plantilla del docente para cada opción de los ejercicios de prueba, como si la hubiera " +
                "elegido el estudiante (camino de producción: plantilla inmediata, guardrails y presupuesto de 8 s). " +
                "T0: los mismos 45 casos con el modelo desactivado.",
                style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { vm.runExerciseBenchmark(10) }, enabled = !s.collecting) { Text("10 inferencias") }
                OutlinedButton(onClick = { vm.runExerciseBenchmark(45) }, enabled = !s.collecting) { Text("45 (todas)") }
            }
            OutlinedButton(onClick = { vm.runExerciseBenchmark(45, modelOff = true) }, enabled = !s.collecting) { Text("T0: 45 sin modelo") }
            BenchmarkSummary(s)
        }

        TtsMeasurementSection()
        KokoroSection()

        if (s.benchmarkProgress != null || s.benchmarkLog.isNotEmpty()) {
            Section("Registro") {
                s.benchmarkProgress?.let {
                    Text(it, color = C.Math, style = MaterialTheme.typography.bodyMedium)
                    Text("No salgas de la app: la pantalla queda encendida hasta terminar.", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
                }
                s.benchmarkLog.takeLast(12).forEach {
                    Text(it, fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = C.InkSoft)
                }
            }
        }

        Section("Datos") {
            KV("Carpeta", vm.exportsDirPath)
            KV("Interactivo", "edge_interactivo.csv")
            s.lastCsv?.let { KV("Última sesión", it.substringAfterLast('/')) }
            Text("adb pull ${vm.exportsDirPath.replace("/storage/emulated/0", "/sdcard")}",
                fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = C.InkSoft)
        }
        Spacer(Modifier.height(40.dp))
    }
}

@Composable
private fun BenchmarkSummary(s: UiState) {
    val r = s.benchmarkResults
    if (r.isEmpty()) return
    val withMetrics = r.mapNotNull { it.metrics }
    val ttft = withMetrics.mapNotNull { it.timeToFirstTokenMs }
    val tps = withMetrics.mapNotNull { it.tokensPerSecond }
    val passed = r.count { it.source == FeedbackSource.ON_DEVICE_SLM }
    HorizontalDivider()
    KV("Corridas", "${r.size}")
    KV("Aprobadas por guardrails", "$passed (${passed * 100 / r.size} %)")
    KV("Timeouts", "${r.count { it.timedOut }}")
    if (ttft.isNotEmpty()) KV("TTFT medio / p95", "${ttft.average().toLong()} / ${percentile(ttft, 0.95)} ms")
    if (withMetrics.isNotEmpty()) {
        KV("Inferencia media", "${withMetrics.map { it.totalInferenceMs }.average().toLong()} ms")
        KV("PSS pico", "${fmt(withMetrics.maxOf { it.peakPssMb }, 0)} MB")
    }
    if (tps.isNotEmpty()) KV("Velocidad media", "${fmt(tps.average(), 1)} tokens/s")
    val rules = r.mapNotNull { it.guardrail?.takeIf { g -> !g.passed }?.rule }.groupingBy { it }.eachCount()
    if (rules.isNotEmpty()) KV("Rechazos por regla", rules.entries.joinToString { "${it.key}: ${it.value}" })
    r.takeLast(3).reversed().forEach {
        Text("• ${it.rawModelOutput ?: it.text}", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
    }
}

@Composable
private fun BankSummary(s: UiState) {
    val r = s.bankResults.filter { it.promptId != "warmup" }
    if (r.isEmpty()) return
    val ok = r.filter { !it.failed }
    val ttft = ok.mapNotNull { it.ttftMs }
    val decode = ok.mapNotNull { it.decodeTokensPerSecond }
    HorizontalDivider()
    KV("Turnos", "${r.size} (${r.count { it.failed }} con fallo)")
    if (ttft.isNotEmpty()) KV("TTFT mediana / p95", "${percentile(ttft, 0.5)} / ${percentile(ttft, 0.95)} ms")
    if (ok.isNotEmpty()) KV("tok/s aprox. (palabras)", fmt(ok.map { it.approxTokensPerSecond }.average(), 1))
    if (decode.isNotEmpty()) KV("tok/s decode (motor)", fmt(decode.average(), 1))
    if (ok.isNotEmpty()) KV("RAM pico", "${ok.maxOf { it.peakRamMb }} MB")
    val judged = ok.mapNotNull { it.jsonValid }
    if (judged.isNotEmpty()) KV("JSON válido", "${judged.count { it }} de ${judged.size}")
    r.takeLast(3).reversed().forEach {
        Text("• ${it.promptId} t${it.turn}: ${it.verdict.ifBlank { "sin veredicto" }}", style = MaterialTheme.typography.bodySmall, color = C.InkSoft)
    }
}

package com.example.llmbenchcollector.collection

import android.content.Context
import com.example.llmbenchcollector.BenchmarkConfig
import com.example.llmbenchcollector.data.IncrementalCsvWriter
import com.example.llmbenchcollector.data.PromptBank
import com.example.llmbenchcollector.data.PromptItem
import com.example.llmbenchcollector.data.RunRecord
import com.example.llmbenchcollector.inference.CpuInfo
import com.example.llmbenchcollector.inference.LlmEngineWrapper
import kotlinx.coroutines.CoroutineScope
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID

/**
 * Implementa los pasos 3 a 9 de la sección "Protocolo":
 *  3. Carga del modelo (con pico de RAM y tamaño en disco).
 *  4. Corrida de calentamiento (marcada es_warmup=true, no descartada).
 *  5. Ejecución automatizada del banco de prompts (sección "Prompts").
 *  6. (El monitoreo con termómetro infrarrojo externo es manual y queda
 *     fuera del alcance de la app; ver README.md).
 *  7. Enfriamiento entre corridas, gobernado por el estado térmico real
 *     (se salta automáticamente si ya está en NONE, y se omite en
 *     modalidad emulador).
 *  8. Repetición (BenchmarkConfig.N_REPETICIONES).
 *  9. Exportación del archivo CSV.
 *
 * El Paso 10 (evaluación de calidad por un modelo juez en la nube) queda
 * fuera de esta app a propósito: el documento es explícito en que ese paso
 * requiere internet y se ejecuta DESPUÉS de la recolección local, nunca
 * durante ella.
 *
 * --- Robustez ante crash/OOM/SIGKILL a mitad de la recolección ---
 * Cada RunRecord se escribe a disco INMEDIATAMENTE vía IncrementalCsvWriter
 * (no se acumula en memoria hasta el final). Antes de intentar cargar el
 * modelo se corre RamPreflightChecker: si la RAM disponible es
 * predeciblemente insuficiente, se registra una fila especial en vez de
 * intentar una carga que probablemente termine en un crash nativo
 * incapturable. Las excepciones Java/Kotlin capturables durante la carga o
 * la generación (por ejemplo OutOfMemoryError si el heap se agota antes de
 * llegar al motor nativo) se registran como filas de fallo en vez de
 * perderse en silencio. Lo que NO se puede evitar con código: un crash
 * nativo del motor de inferencia (JNI) o que el sistema operativo mate el
 * proceso con SIGKILL — ninguno de los dos pasa por la JVM, así que la
 * única fila que se pierde en esos casos es la que estaba en curso en ese
 * preciso instante; todo lo anterior ya quedó a salvo en el CSV.
 */
class BenchmarkRunner(
    private val context: Context,
    private val modelFile: File,
    private val onLog: (String) -> Unit,
    private val onProgress: (actual: Int, total: Int) -> Unit
) {

    private val deviceId = DeviceMetadata.deviceId(context)
    private val ramTotalMb = DeviceMetadata.ramTotalMb(context)
    private val soVersion = DeviceMetadata.soVersion()

    private lateinit var csvWriter: IncrementalCsvWriter
    private lateinit var csvFile: File

    // Configuración nativa del motor cargado (columnas n_threads y llama_system_info); vacía hasta la carga.
    private var hilosMotor: Int? = null
    private var systemInfoMotor = ""

    /** true si terminó sin abortar por precondiciones fallidas a mitad de camino. */
    suspend fun ejecutar(scope: CoroutineScope): File? {
        val precheck = PreconditionChecker.check(context)
        if (!precheck.passed) {
            onLog("Precondiciones fallidas, abortando: ${precheck.reasons.joinToString("; ")}")
            return null
        }

        csvFile = crearArchivoCsv()
        csvWriter = IncrementalCsvWriter(csvFile)
        onLog("Archivo de exportación abierto en modo incremental: ${csvFile.absolutePath}")

        // --- Preflight de RAM: evita intentar una carga predeciblemente inviable ---
        val preflight = RamPreflightChecker.evaluar(context, modelFile)
        onLog("Preflight de RAM: ${preflight.detalle}")
        if (!preflight.seguro) {
            registrarFallo(
                categoria = "preflight",
                promptId = "no_carga_ram_insuficiente",
                nivel = 0,
                turno = 0,
                detalle = preflight.detalle
            )
            onLog("RAM insuficiente estimada: no se intenta cargar el modelo en esta celda.")
            csvWriter.close()
            return csvFile
        }

        // --- Preflight de CPU (solo .gguf): sin dotprod la carga sería un SIGILL incapturable (FINDINGS.md F5) ---
        val cpuNoApta = if (modelFile.name.endsWith(".gguf", ignoreCase = true)) CpuInfo.ggufUnsupportedReason() else null
        if (cpuNoApta != null) {
            registrarFallo(
                categoria = "preflight",
                promptId = "no_carga_cpu_sin_dotprod",
                nivel = 0,
                turno = 0,
                detalle = cpuNoApta
            )
            onLog("$cpuNoApta. No se intenta cargar el modelo en esta celda.")
            csvWriter.close()
            return csvFile
        }

        onLog("Cargando modelo desde ${modelFile.absolutePath} (${modelFile.length() / (1024 * 1024)} MB en disco)...")
        val engine = LlmEngineWrapper(modelFile.absolutePath)
        val ramMonitorCarga = RamPeakMonitor(context)
        ramMonitorCarga.start(scope)
        val inicioCarga = System.currentTimeMillis()
        try {
            engine.cargar()
        } catch (t: Throwable) {
            // Cubre excepciones Java/Kotlin capturables (p.ej. OutOfMemoryError
            // si el heap se agota ANTES de llegar al código nativo). Un crash
            // nativo real del motor (JNI) no llega hasta aquí: mata el proceso
            // directamente y este catch nunca se ejecuta para ese caso.
            ramMonitorCarga.stopAndGetPeakMb()
            registrarFallo(
                categoria = "carga_modelo",
                promptId = "excepcion_durante_carga",
                nivel = 0,
                turno = 0,
                detalle = "${t.javaClass.simpleName}: ${t.message}"
            )
            onLog("Excepción capturada durante la carga del modelo: ${t.javaClass.simpleName}: ${t.message}")
            csvWriter.close()
            return csvFile
        }
        val duracionCargaMs = System.currentTimeMillis() - inicioCarga
        val ramPicoCargaMb = ramMonitorCarga.stopAndGetPeakMb()
        hilosMotor = engine.hilos
        systemInfoMotor = engine.systemInfo.orEmpty()
        onLog("Modelo cargado en ${duracionCargaMs} ms. Pico de RAM durante la carga: ${ramPicoCargaMb} MB")
        hilosMotor?.let { onLog("llama.cpp: $it hilos | $systemInfoMotor") }

        // --- Paso 4: calentamiento ---
        onLog("Ejecutando corrida de calentamiento (warm-up)...")
        ejecutarPrompt(scope, engine, PromptBank.warmup, repeticion = 0, esWarmup = true)

        // --- Pasos 5-8: banco de prompts x repeticiones ---
        val totalCorridas = BenchmarkConfig.N_REPETICIONES * PromptBank.items.sumOf { it.turnos.size }
        var progresoActual = 0

        for (rep in 1..BenchmarkConfig.N_REPETICIONES) {
            for (prompt in PromptBank.items) {
                val precheckRun = PreconditionChecker.check(context)
                if (!precheckRun.passed) {
                    onLog(
                        "Precondiciones fallidas en repetición $rep, prompt ${prompt.id}: " +
                            "${precheckRun.reasons.joinToString("; ")}. Deteniendo la recolección."
                    )
                    engine.cerrar()
                    csvWriter.close()
                    return csvFile
                }

                progresoActual += ejecutarPrompt(scope, engine, prompt, repeticion = rep, esWarmup = false)
                onProgress(progresoActual, totalCorridas)
            }
            onLog("Repetición $rep/${BenchmarkConfig.N_REPETICIONES} completada.")
        }

        engine.cerrar()
        csvWriter.close()
        onLog("Recolección completa. Archivo final: ${csvFile.absolutePath}")
        return csvFile
    }

    /**
     * Ejecuta todos los turnos de un [PromptItem] y escribe cada RunRecord a disco de inmediato. Desde la v5 cada
     * turno va en su propia conversación (el turno 2 trae una línea de contexto en lugar del historial) y su salida
     * se restringe con la gramática de su estructura (PromptItem.estructuras).
     */
    private suspend fun ejecutarPrompt(
        scope: CoroutineScope,
        engine: LlmEngineWrapper,
        prompt: PromptItem,
        repeticion: Int,
        esWarmup: Boolean
    ): Int {
        prompt.turnos.forEachIndexed { index, mensaje ->
            val turnoNumero = index + 1
            val runId = UUID.randomUUID().toString()

            val ramMonitor = RamPeakMonitor(context)
            ramMonitor.start(scope)
            val bateriaInicio = BatteryReader.nivelPct(context)
            val timestampInicio = System.currentTimeMillis()

            val semilla = LlmEngineWrapper.semillaDeRepeticion(repeticion)
            val conversation = engine.nuevaConversacion(PromptBank.systemPrompt(), semilla)
            val resultado = try {
                engine.enviarYMedir(conversation, mensaje, prompt.estructuras.getOrNull(index))
            } catch (t: Throwable) {
                // Igual que en la carga: cubre solo excepciones Java/Kotlin
                // capturables durante la generación. Se registra como fila
                // de fallo (con lo poco que sí se pudo medir) y se continúa
                // con el siguiente ítem en vez de perder toda la sesión.
                ramMonitor.stopAndGetPeakMb()
                onLog(
                    "Excepción capturada generando ${prompt.id} turno $turnoNumero: " +
                        "${t.javaClass.simpleName}: ${t.message}"
                )
                registrarFallo(
                    categoria = prompt.categoria,
                    promptId = prompt.id,
                    nivel = prompt.nivel,
                    turno = turnoNumero,
                    detalle = "${t.javaClass.simpleName}: ${t.message}"
                )
                return@forEachIndexed
            } finally {
                conversation.close()
            }

            val timestampFin = System.currentTimeMillis()
            val bateriaFin = BatteryReader.nivelPct(context)
            val corrienteUa = BatteryReader.corrienteInstantaneaUa(context)
            val estadoTermico = ThermalReader.estadoActual(context)
            val ramPicoMb = ramMonitor.stopAndGetPeakMb()

            csvWriter.append(
                RunRecord(
                    runId = runId,
                    deviceId = deviceId,
                    modalidad = BenchmarkConfig.MODALIDAD,
                    gama = BenchmarkConfig.GAMA,
                    chipset = BenchmarkConfig.CHIPSET_REFERENCIA,
                    ramTotalMb = ramTotalMb,
                    soVersion = soVersion,
                    modelo = BenchmarkConfig.MODELO_NOMBRE,
                    parametros = BenchmarkConfig.MODELO_PARAMETROS,
                    cuantizacion = BenchmarkConfig.MODELO_CUANTIZACION,
                    categoriaPrompt = prompt.categoria,
                    nivelDificultad = prompt.nivel,
                    promptId = prompt.id,
                    versionPrompt = PromptBank.VERSION_PROMPT,
                    turnoNumero = turnoNumero,
                    timestampInicio = timestampInicio,
                    timestampPrimerToken = resultado.ttftMs?.let { timestampInicio + it },
                    timestampFin = timestampFin,
                    ttftMs = resultado.ttftMs,
                    tokensGenerados = resultado.tokensGeneradosAprox,
                    tokensPorSegundo = resultado.tokensPorSegundo,
                    ramPicoMb = ramPicoMb,
                    bateriaPctInicio = bateriaInicio,
                    bateriaPctFin = bateriaFin,
                    bateriaCorrienteUa = corrienteUa,
                    estadoTermicoAndroid = estadoTermico,
                    tempCarcasaC = "", // manual, ver README.md
                    respuestaGenerada = resultado.respuesta,
                    groundTruth = prompt.groundTruth,
                    esWarmup = esWarmup,
                    timestampExportacion = System.currentTimeMillis(),
                    nThreads = hilosMotor,
                    llamaSystemInfo = systemInfoMotor,
                    semilla = semilla
                )
            )

            onLog(
                "[$repeticion] ${prompt.id} turno $turnoNumero -> TTFT=${resultado.ttftMs}ms, " +
                    "tok/s≈${String.format(Locale.US, "%.1f", resultado.tokensPorSegundo)}, ram_pico=${ramPicoMb}MB, " +
                    "termico=$estadoTermico"
            )

            // --- Paso 7: enfriamiento (se resuelve casi inmediatamente si el
            // estado térmico ya está en NONE, que será el caso normal para
            // prompts cortos) ---
            ThermalReader.esperarEnfriamiento(context) { onLog(it) }
        }
        return prompt.turnos.size
    }

    /** Fila especial para dejar constancia de un fallo (preflight, carga o generación) sin perder la sesión completa. */
    private fun registrarFallo(categoria: String, promptId: String, nivel: Int, turno: Int, detalle: String) {
        csvWriter.append(
            RunRecord(
                runId = UUID.randomUUID().toString(),
                deviceId = deviceId,
                modalidad = BenchmarkConfig.MODALIDAD,
                gama = BenchmarkConfig.GAMA,
                chipset = BenchmarkConfig.CHIPSET_REFERENCIA,
                ramTotalMb = ramTotalMb,
                soVersion = soVersion,
                modelo = BenchmarkConfig.MODELO_NOMBRE,
                parametros = BenchmarkConfig.MODELO_PARAMETROS,
                cuantizacion = BenchmarkConfig.MODELO_CUANTIZACION,
                categoriaPrompt = categoria,
                nivelDificultad = nivel,
                promptId = promptId,
                versionPrompt = PromptBank.VERSION_PROMPT,
                turnoNumero = turno,
                timestampInicio = System.currentTimeMillis(),
                timestampPrimerToken = null,
                timestampFin = System.currentTimeMillis(),
                ttftMs = null,
                tokensGenerados = 0,
                tokensPorSegundo = 0.0,
                ramPicoMb = 0,
                bateriaPctInicio = BatteryReader.nivelPct(context),
                bateriaPctFin = BatteryReader.nivelPct(context),
                bateriaCorrienteUa = null,
                estadoTermicoAndroid = ThermalReader.estadoActual(context),
                tempCarcasaC = "",
                respuestaGenerada = "[FALLO] $detalle",
                groundTruth = "",
                esWarmup = false,
                timestampExportacion = System.currentTimeMillis(),
                nThreads = hilosMotor,
                llamaSystemInfo = systemInfoMotor
            )
        )
    }

    private fun crearArchivoCsv(): File {
        val dir = File(context.getExternalFilesDir(null), "exports")
        if (!dir.exists()) dir.mkdirs()
        val timestamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        return File(dir, "llmbench_${timestamp}.csv")
    }
}

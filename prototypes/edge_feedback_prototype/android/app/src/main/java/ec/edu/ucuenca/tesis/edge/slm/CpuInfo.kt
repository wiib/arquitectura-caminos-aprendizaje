package ec.edu.ucuenca.tesis.edge.slm

import java.io.File

/**
 * Lo que hay que saber de la CPU antes de cargar un GGUF con llama.cpp (FINDINGS.md, F5, F7 y F13).
 * Idéntico en el prototipo y en LLMBenchCollector; solo cambia el paquete.
 *
 *  - Producto punto int8: la biblioteca nativa se compila para armv8.2-a+dotprod (app/src/main/cpp/CMakeLists.txt).
 *    Una CPU ARMv8.0 sin dotprod (p. ej. Snapdragon 680: Cortex-A73 + A53) cerraría la app con SIGILL, que no se
 *    puede capturar; por eso se revisa ANTES de tocar LlamaCpp (su init carga la biblioteca).
 *  - Hilos: uno por núcleo de rendimiento. En un big.LITTLE 4+4 con 8 hilos la generación cae de 3.91 a 0.14 t/s:
 *    cada token espera al hilo que corre en el núcleo pequeño más lento.
 */
object CpuInfo {

    /** true si todos los núcleos anuncian asimddp, false si alguno no, null si no se puede leer /proc/cpuinfo. */
    fun hasDotProd(): Boolean? = runCatching { File("/proc/cpuinfo").readText() }.getOrNull()?.let(::parseDotProd)

    /**
     * Motivo por el que este equipo no puede correr un GGUF con la biblioteca de la app; null si puede.
     * [requiresDotProd] = false en la compilación `-PedgeCpu=armv80`, cuyos kernels no usan dotprod.
     */
    fun ggufUnsupportedReason(requiresDotProd: Boolean = true): String? =
        if (requiresDotProd && hasDotProd() == false) {
            "Hardware insuficiente: la CPU no tiene producto punto int8 (asimddp, ARMv8.2 o superior), que exige " +
                "la compilación de llama.cpp de esta app; cargar el modelo la cerraría"
        } else null

    /**
     * Núcleos de rendimiento: los que no pertenecen al grupo de menor frecuencia máxima (los de eficiencia).
     * Si todos tienen la misma frecuencia, todos cuentan. Si no se pueden leer las frecuencias, la mitad.
     */
    fun performanceCores(): Int {
        val available = Runtime.getRuntime().availableProcessors()
        val freqs = maxFreqsKhz().values.toList()
        val cores = if (freqs.isEmpty()) available / 2 else performanceCores(freqs)
        return cores.coerceIn(1, available)
    }

    /** Núcleos (ids de CPU) agrupados por frecuencia máxima, del grupo más rápido al más lento; vacío si no se leen. */
    fun clusters(): List<List<Int>> = clusters(maxFreqsKhz())

    /** Frecuencia máxima de cada núcleo en kHz; omite los que no la exponen (p. ej. apagados). */
    private fun maxFreqsKhz(): Map<Int, Long> =
        File("/sys/devices/system/cpu").listFiles { f -> CPU_DIR.matches(f.name) }.orEmpty().mapNotNull { cpu ->
            FREQ_FILES.asSequence()
                .mapNotNull { runCatching { File(cpu, it).readText().trim().toLong() }.getOrNull() }
                .firstOrNull()
                ?.let { cpu.name.removePrefix("cpu").toInt() to it }
        }.toMap()

    internal fun parseDotProd(cpuinfo: String): Boolean? {
        val features = cpuinfo.lineSequence()
            .filter { it.substringBefore(':').trim().equals("Features", ignoreCase = true) }
            .map { it.substringAfter(':').trim().split(Regex("\\s+")) }
            .toList()
        return if (features.isEmpty()) null else features.all { "asimddp" in it }
    }

    internal fun performanceCores(maxFreqsKhz: List<Long>): Int {
        val slowest = maxFreqsKhz.minOrNull() ?: return 1
        val fast = maxFreqsKhz.count { it > slowest }
        return if (fast == 0) maxFreqsKhz.size else fast
    }

    internal fun clusters(maxFreqKhzByCpu: Map<Int, Long>): List<List<Int>> =
        maxFreqKhzByCpu.entries.groupBy({ it.value }, { it.key })
            .toSortedMap(compareByDescending { it })
            .values.map { it.sorted() }

    private val CPU_DIR = Regex("cpu\\d+")
    private val FREQ_FILES = listOf("cpufreq/cpuinfo_max_freq", "cpufreq/scaling_max_freq")
}

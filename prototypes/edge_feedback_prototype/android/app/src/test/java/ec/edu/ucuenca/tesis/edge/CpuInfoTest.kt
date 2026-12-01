package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.slm.CpuInfo
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** Detección de dotprod y elección de hilos para llama.cpp (FINDINGS.md F5, F7 y F13). Ejecutar: ./gradlew test */
class CpuInfoTest {

    private fun cpuinfo(vararg features: String) = features.mapIndexed { i, f ->
        "processor\t: $i\nBogoMIPS\t: 38.40\nFeatures\t: $f\nCPU implementer\t: 0x41\n"
    }.joinToString("\n")

    private val armv8_0 = "fp asimd evtstrm aes pmull sha1 sha2 crc32 cpuid"
    private val armv8_2 = "fp asimd evtstrm aes pmull sha1 sha2 crc32 atomics fphp asimdhp cpuid asimdrdm lrcpc dcpop asimddp"

    @Test fun snapdragon680WithoutDotProdIsRejected() {
        // HONOR CLK-LX3 (SM6225): Features de F5, iguales en los 8 núcleos.
        assertEquals(false, CpuInfo.parseDotProd(cpuinfo(*Array(8) { armv8_0 })))
    }

    @Test fun dotProdInEveryCoreIsAccepted() {
        assertEquals(true, CpuInfo.parseDotProd(cpuinfo(*Array(8) { armv8_2 })))
    }

    @Test fun oneCoreWithoutDotProdIsEnoughToReject() {
        // Los hilos pueden caer en cualquier núcleo: basta uno sin la instrucción para un SIGILL.
        assertEquals(false, CpuInfo.parseDotProd(cpuinfo(armv8_2, armv8_2, armv8_0, armv8_2)))
    }

    @Test fun unreadableCpuinfoIsUnknown() {
        assertNull(CpuInfo.parseDotProd("Hardware\t: Qualcomm\n"))
    }

    @Test fun bigLittleUsesOnlyTheBigCores() {
        // SM6225: 4×A53 a 1.9 GHz + 4×A73 a 2.4 GHz → 4 hilos (F7: 3.91 t/s frente a 0.14 con 8).
        assertEquals(4, CpuInfo.performanceCores(List(4) { 1_900_800L } + List(4) { 2_400_000L }))
    }

    @Test fun threeClustersDropOnlyTheEfficiencyCores() {
        // Dimensity 8400: 1×3.25 + 3×3.0 + 4×2.1 GHz → 4.
        assertEquals(4, CpuInfo.performanceCores(listOf(3_250_000L) + List(3) { 3_000_000L } + List(4) { 2_100_000L }))
    }

    @Test fun twoBigSixLittleUsesTwo() {
        // Helio G99: 2×A76 a 2.2 GHz + 6×A55 a 2.0 GHz. La fórmula anterior (núcleos − 2, máx. 4) daba 4.
        assertEquals(2, CpuInfo.performanceCores(List(2) { 2_200_000L } + List(6) { 2_000_000L }))
    }

    @Test fun homogeneousCpuUsesEveryCore() {
        assertEquals(4, CpuInfo.performanceCores(List(4) { 2_000_000L }))
    }

    @Test fun clustersGoFromFastestToSlowest() {
        // Dimensity 8400: cpu7 = 3.25 GHz, cpu4-6 = 3.0 GHz, cpu0-3 = 2.1 GHz.
        val freqs = (0..3).associateWith { 2_100_000L } + (4..6).associateWith { 3_000_000L } + (7 to 3_250_000L)
        assertEquals(listOf(listOf(7), listOf(4, 5, 6), listOf(0, 1, 2, 3)), CpuInfo.clusters(freqs))
    }

    @Test fun unreadableFrequenciesGiveNoClusters() {
        assertEquals(emptyList<List<Int>>(), CpuInfo.clusters(emptyMap()))
    }
}

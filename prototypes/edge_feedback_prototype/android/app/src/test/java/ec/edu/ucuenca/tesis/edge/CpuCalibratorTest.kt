package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.PromptItem
import ec.edu.ucuenca.tesis.edge.slm.CpuCalibrator
import ec.edu.ucuenca.tesis.edge.slm.CpuConfig
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Configuraciones candidatas y criterios de la calibración (CpuCalibrator). Ejecutar: ./gradlew test */
class CpuCalibratorTest {

    private val little = listOf(0, 1, 2, 3)
    private val big = listOf(4, 5, 6, 7)

    @Test fun maskAndLabelDescribeTheCores() {
        val c = CpuConfig(threads = 4, threadsBatch = 6, cores = big, coresBatch = emptyList(), poll = 0)
        assertEquals(0xF0L, c.mask)
        assertEquals(0L, c.maskBatch)
        assertEquals("tg 4h@4-7 p0 · pp 6h@todos", c.label)
        assertEquals("0-3,6", CpuConfig.ranges(listOf(6, 3, 2, 1, 0)))
    }

    @Test fun bigLittleTriesTheBigClusterPinnedAndAThreadSweep() {
        // SM6225 (HONOR CLK-LX3): 4×A53 + 4×A73.
        val c = CpuCalibrator.candidates(listOf(big, little), available = 8)
        assertEquals(CpuConfig.both(4), c.first()) // referencia: la heurística sin calibrar
        assertTrue(CpuConfig.both(4, big) in c)
        assertTrue(CpuConfig.both(3, big) in c)    // deja un núcleo grande para el SO y la UI
        assertTrue(CpuConfig.both(8) in c)          // el caso patológico de F7 también se mide (y se corta por tiempo)
        assertEquals(c.size, c.distinct().size)
    }

    @Test fun threeClustersAlsoTryThePrimeCoreAlone() {
        // Dimensity 8400: 1×3.25 + 3×3.0 + 4×2.1 GHz.
        val c = CpuCalibrator.candidates(listOf(listOf(7), listOf(4, 5, 6), little), available = 8)
        assertTrue(CpuConfig.both(1, listOf(7)) in c)
        assertTrue(CpuConfig.both(4, listOf(4, 5, 6, 7)) in c)
        assertTrue(CpuConfig.both(3, listOf(4, 5, 6, 7)) in c)
    }

    @Test fun twoBigSixLittleStartsWithTwoThreads() {
        // Helio G99 / Dimensity 6100+ (gama de entrada de Realme): 2×A76 + 6×A55.
        val c = CpuCalibrator.candidates(listOf(listOf(6, 7), (0..5).toList()), available = 8)
        assertEquals(CpuConfig.both(2), c.first())
        assertTrue(CpuConfig.both(2, listOf(6, 7)) in c)
        assertTrue(listOf(4, 6, 8).all { CpuConfig.both(it) in c })
    }

    @Test fun unreadableTopologyOnlySweepsThreads() {
        val c = CpuCalibrator.candidates(emptyList(), available = 8)
        assertTrue(c.all { it.cores.isEmpty() })
        assertEquals(listOf(8, 2, 4, 6), c.map { it.threads })
    }

    @Test fun testTurnIsTheMedianLengthTurn() {
        val items = listOf(
            PromptItem("a", "corta", 1, turnos = listOf("x".repeat(10)), groundTruth = "", estructuras = listOf("pasos:1")),
            PromptItem("b", "media", 2, turnos = listOf("x".repeat(30), "x".repeat(20)), groundTruth = "", estructuras = listOf("pasos:3", "pasos:2")),
        )
        assertEquals("x".repeat(20) to "pasos:2", CpuCalibrator.testTurn(items))
    }

    @Test fun turnEstimateAddsPrefillAndTypicalOutput() {
        // 80 tokens a 8 t/s = 10 s; 300 tokens (salida típica v6) a 5 t/s = 60 s.
        assertEquals(70_000L, CpuCalibrator.estimateTurnMs(80, 8.0, 5.0))
    }
}

package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.slm.GgufSampling
import ec.edu.ucuenca.tesis.edge.slm.Sampling
import org.junit.Assert.assertEquals
import org.junit.Test

/** Muestreo por defecto de cada GGUF (protocolo del teléfono v0.15, §2.4). Ejecutar: ./gradlew test */
class GgufSamplingTest {

    @Test
    fun qwen3UsaElMuestreoSinRazonamientoDeSuFicha() {
        val s = GgufSampling.forModel("Qwen3-1.7B-Q4_0.gguf")
        assertEquals(Sampling(temperature = 0.7, topK = 20, topP = 0.8), s)
        assertEquals("t0.7 k20 p0.8", s.label)
    }

    @Test
    fun elNombreNoDistingueMayusculas() {
        assertEquals(GgufSampling.QWEN3, GgufSampling.forModel("qwen3-0.6b-q4_0.gguf"))
        assertEquals(GgufSampling.QWEN3, GgufSampling.forModel("  QWEN3-1.7B.gguf"))
    }

    @Test
    fun bonsaiConservaSuMuestreo() {
        val esperado = Sampling(temperature = 0.4, topK = 20, topP = 0.8)
        assertEquals(esperado, GgufSampling.forModel("Ternary-Bonsai-2-2B-Q2_0.gguf"))
        assertEquals(esperado, GgufSampling.forModel("Ternary-Bonsai-2-4B-PQ2_0.gguf"))
    }

    @Test
    fun otroModeloQueMencionaQwenNoEsQwen3() {
        // Solo el prefijo cuenta: un archivo que nombra Qwen en medio (p. ej. una plantilla Qwen3.5 de Bonsai) sigue con Bonsai.
        assertEquals(GgufSampling.BONSAI, GgufSampling.forModel("Bonsai-qwen3.5-template.gguf"))
    }
}

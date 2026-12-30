package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.ArtifactPayload
import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.EducationalArtifact
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * Contrato `rich_content` (RF-28/RNF-17) en el espejo Kotlin del bundle: la deserialización conserva
 * todos los campos de la visualización y los artefactos sin visualización siguen cargando como antes.
 */
class BundleModelsRichContentTest {

    private val richPayload = """
        {
          "text_content": "Una recta se describe con su pendiente y su intersección.",
          "rich_content": {
            "kind": "CARTESIAN_PLOT",
            "spec_version": 1,
            "x_min": -10,
            "x_max": 10,
            "y_min": -5,
            "y_max": 5,
            "x_label": "x",
            "y_label": "y",
            "series": [
              {"label": "recta base", "slope": 2.0, "intercept": 1.0},
              {"label": "recta opuesta", "slope": -1.5, "intercept": 3.0}
            ],
            "interactive": true,
            "accessibility": {
              "alt_text": "Gráfica de dos rectas sobre los ejes x e y.",
              "long_description": "La primera recta sube con pendiente 2 y la segunda baja con pendiente -1.5."
            }
          }
        }
    """.trimIndent()

    @Test
    fun payloadWithRichContentMapsEveryField() {
        val payload = BundleJson.decodeFromString(ArtifactPayload.serializer(), richPayload)
        val rich = requireNotNull(payload.richContent) { "rich_content no se deserializó" }

        assertEquals("Una recta se describe con su pendiente y su intersección.", payload.textContent)
        assertEquals("CARTESIAN_PLOT", rich.kind)
        assertEquals(1, rich.specVersion)
        assertEquals(-10.0, rich.xMin, 0.0)
        assertEquals(10.0, rich.xMax, 0.0)
        assertEquals(-5.0, rich.yMin, 0.0)
        assertEquals(5.0, rich.yMax, 0.0)
        assertEquals("x", rich.xLabel)
        assertEquals("y", rich.yLabel)
        assertEquals(2, rich.series.size)
        assertEquals("recta base", rich.series[0].label)
        assertEquals(2.0, rich.series[0].slope, 0.0)
        assertEquals(1.0, rich.series[0].intercept, 0.0)
        assertEquals("recta opuesta", rich.series[1].label)
        assertEquals(-1.5, rich.series[1].slope, 0.0)
        assertEquals(3.0, rich.series[1].intercept, 0.0)
        assertTrue(rich.interactive)
        assertEquals("Gráfica de dos rectas sobre los ejes x e y.", rich.accessibility.altText)
        assertEquals(
            "La primera recta sube con pendiente 2 y la segunda baja con pendiente -1.5.",
            rich.accessibility.longDescription,
        )
    }

    @Test
    fun artifactWithoutRichContentDeserializesAsNull() {
        val json = """
            {
              "artifact_id": "art_sin_grafica",
              "artifact_type": "THEORETICAL_EXPLANATION",
              "origin": "AI_GENERATED",
              "content_payload": {"text_content": "Solo texto, sin visualización."}
            }
        """.trimIndent()

        val artifact = BundleJson.decodeFromString(EducationalArtifact.serializer(), json)

        assertEquals("Solo texto, sin visualización.", artifact.payload.textContent)
        assertNull(artifact.payload.richContent)
    }

    @Test
    fun sampleBundleKeepsTheRichContentFixture() {
        val bundle = BundleJson.decodeFromString(
            LearningPathBundle.serializer(),
            File("src/main/assets/bundle_ecuaciones_9no.json").readText(),
        )
        val artifact = bundle.node("node_01_concept").artifacts.first { it.artifactId == "art_01_intro" }
        val rich = requireNotNull(artifact.payload.richContent) { "art_01_intro debe traer rich_content" }

        assertEquals("CARTESIAN_PLOT", rich.kind)
        assertEquals(1, rich.specVersion)
        assertEquals("recta base", rich.series.single().label)
        assertEquals(2.0, rich.series.single().slope, 0.0)
        assertEquals(1.0, rich.series.single().intercept, 0.0)
    }
}

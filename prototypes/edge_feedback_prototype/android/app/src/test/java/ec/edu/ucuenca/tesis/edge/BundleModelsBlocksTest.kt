package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.data.ArtifactPayload
import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.LearningPathBundle
import ec.edu.ucuenca.tesis.edge.data.MediaBlock
import ec.edu.ucuenca.tesis.edge.data.BlockDiagramSpec
import ec.edu.ucuenca.tesis.edge.data.NumberLineSpec
import ec.edu.ucuenca.tesis.edge.data.QuestionBlock
import ec.edu.ucuenca.tesis.edge.data.RichContent
import ec.edu.ucuenca.tesis.edge.data.SimulationSpec
import ec.edu.ucuenca.tesis.edge.data.StepsBlock
import ec.edu.ucuenca.tesis.edge.data.TextBlock
import ec.edu.ucuenca.tesis.edge.data.UnknownBlock
import ec.edu.ucuenca.tesis.edge.data.VisualBlock
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * Cuerpo por bloques (ADR-014) en el espejo Kotlin del bundle: cada clase de bloque conserva sus campos,
 * un `kind` desconocido no rompe la carga y un artefacto sin `blocks` sigue cargando como antes.
 */
class BundleModelsBlocksTest {

    private val payloadJson = """
        {
          "text_content": "Texto derivado por el servidor a partir de los bloques.",
          "blocks": [
            {"kind": "TEXT", "block_id": "art_b01", "role": "PROBLEM", "text": "Resuelve 2x + 3 = 11."},
            {"kind": "STEPS", "block_id": "art_b02",
             "steps": [
               {"label": "Restar 3", "text": "Se resta 3 en ambos lados.", "expression": "2x = 8"},
               {"label": "Dividir", "text": "Se divide entre 2."}
             ],
             "final_answer": "x = 4"},
            {"kind": "VISUAL", "block_id": "art_b03",
             "spec": {"kind": "CARTESIAN_PLOT", "spec_version": 1, "x_min": -5, "x_max": 5, "y_min": -5, "y_max": 5,
                      "x_label": "x", "y_label": "y",
                      "series": [{"label": "recta", "slope": 2.0, "intercept": 3.0}],
                      "accessibility": {"alt_text": "Una recta.", "long_description": "Sube con pendiente 2."}}},
            {"kind": "MEDIA", "block_id": "art_b04", "media_kind": "IMAGE",
             "request": {"description": "Balanza en equilibrio", "purpose": "Ilustrar la igualdad"},
             "accessibility": {"alt_text": "Una balanza.", "long_description": "Dos platos al mismo nivel."}},
            {"kind": "TEXT", "block_id": "art_b05", "role": "COMMON_MISTAKE", "text": "Restar 3 solo de un lado."},
            {"kind": "QUESTION", "block_id": "art_b06",
             "rubric": {"question_prompt": "¿Cuánto vale x?",
                        "options": [{"option_id": "A", "text": "4", "is_correct": true, "pedagogical_explanation": "Correcto."}]}}
          ]
        }
    """.trimIndent()

    @Test
    fun everyBlockKindMapsItsFields() {
        val blocks = requireNotNull(BundleJson.decodeFromString(ArtifactPayload.serializer(), payloadJson).blocks)

        assertEquals(6, blocks.size)
        val problem = blocks[0] as TextBlock
        assertEquals("art_b01", problem.blockId)
        assertEquals("PROBLEM", problem.role)
        val steps = blocks[1] as StepsBlock
        assertEquals(2, steps.steps.size)
        assertEquals("2x = 8", steps.steps[0].expression)
        assertNull(steps.steps[1].expression)
        assertEquals("x = 4", steps.finalAnswer)
        val visual = blocks[2] as VisualBlock
        assertEquals(2.0, (visual.spec as RichContent).series.single().slope, 0.0)
        val media = blocks[3] as MediaBlock
        assertEquals("IMAGE", media.mediaKind)
        assertEquals("Balanza en equilibrio", media.request.description)
        assertNull(media.asset)
        assertEquals("Una balanza.", media.accessibility.altText)
        assertEquals("COMMON_MISTAKE", (blocks[4] as TextBlock).role)
        assertEquals("¿Cuánto vale x?", (blocks[5] as QuestionBlock).rubric.questionPrompt)
    }

    @Test
    fun bodyBlocksLeaveOutTheQuestionAndKeepTheOrder() {
        val payload = BundleJson.decodeFromString(ArtifactPayload.serializer(), payloadJson)

        assertEquals(listOf("art_b01", "art_b02", "art_b03", "art_b04", "art_b05"), payload.bodyBlocks.map { it.blockId })
    }

    @Test
    fun newVisualKindsMapTheirFields() {
        val json = """
            {
              "text_content": "Texto de respaldo suficiente.",
              "blocks": [
                {"kind": "VISUAL", "block_id": "a_b01",
                 "spec": {"kind": "NUMBER_LINE", "spec_version": 1, "x_min": -5, "x_max": 5, "tick_step": 1,
                          "points": [{"value": 3, "label": "B", "filled": false}],
                          "intervals": [{"start": 0, "end": 4, "start_open": true, "label": "(0, 4]"}],
                          "jumps": [{"start": -2, "end": 1, "label": "+3"}],
                          "accessibility": {"alt_text": "Recta numérica.", "long_description": "Recta con un punto."}}},
                {"kind": "VISUAL", "block_id": "a_b02",
                 "spec": {"kind": "SIMULATION", "spec_version": 1, "template": "NEWTON_SECOND_LAW",
                          "parameters": [{"name": "mass_kg", "value": 2.0}, {"name": "force_n", "value": 10.0, "adjustable": false}],
                          "accessibility": {"alt_text": "Carrito.", "long_description": "Un carrito empujado."}}},
                {"kind": "VISUAL", "block_id": "a_b03",
                 "spec": {"kind": "BLOCK_DIAGRAM", "spec_version": 1, "layout": "CHAIN",
                          "nodes": [{"key": "a", "label": "Leer", "shape": "START"}, {"key": "b", "label": "Resolver", "shape": "END"}],
                          "edges": [{"source": "a", "target": "b", "label": "luego"}],
                          "accessibility": {"alt_text": "Diagrama.", "long_description": "Dos pasos."}}}
              ]
            }
        """.trimIndent()

        val blocks = requireNotNull(BundleJson.decodeFromString(ArtifactPayload.serializer(), json).blocks)

        val line = (blocks[0] as VisualBlock).spec as NumberLineSpec
        assertEquals(1.0, line.tickStep, 0.0)
        assertEquals(false, line.points.single().filled)
        assertEquals(true, line.intervals.single().startOpen)
        // Bundle anterior a B-D16: sin los campos nuevos, ambos lados quedan acotados.
        assertEquals(false, line.intervals.single().unboundedStart)
        assertEquals(false, line.intervals.single().unboundedEnd)
        assertEquals("+3", line.jumps.single().label)
        val sim = (blocks[1] as VisualBlock).spec as SimulationSpec
        assertEquals("NEWTON_SECOND_LAW", sim.template)
        assertEquals(false, sim.parameters[1].adjustable)
        assertEquals(true, sim.parameters[0].adjustable)
        val diagram = (blocks[2] as VisualBlock).spec as BlockDiagramSpec
        assertEquals("CHAIN", diagram.layout)
        assertEquals("luego", diagram.edges.single().label)
    }

    @Test
    fun unboundedIntervalSidesAreDecoded() {
        val json = """
            {"text_content": "Texto de respaldo suficiente.",
             "blocks": [{"block_id": "art_b01", "kind": "VISUAL",
                         "spec": {"kind": "NUMBER_LINE", "spec_version": 1, "x_min": -5, "x_max": 5, "tick_step": 1,
                                  "intervals": [{"start": 1, "end": 5, "start_open": true, "unbounded_end": true, "label": "x > 1"},
                                                {"start": -5, "end": 2, "unbounded_start": true}],
                                  "accessibility": {"alt_text": "Recta con dos intervalos.", "long_description": "Dos intervalos sin cota."}}}]}
        """.trimIndent()

        val blocks = requireNotNull(BundleJson.decodeFromString(ArtifactPayload.serializer(), json).blocks)

        val intervals = ((blocks[0] as VisualBlock).spec as NumberLineSpec).intervals
        assertEquals(listOf(true, false), intervals.map { it.unboundedEnd })
        assertEquals(listOf(false, true), intervals.map { it.unboundedStart })
    }

    @Test
    fun unknownKindAndForeignVisualClassBecomeUnknownBlocks() {
        val json = """
            {
              "text_content": "Texto de respaldo suficiente.",
              "blocks": [
                {"kind": "TEXT", "block_id": "a_b01", "role": "INTRO", "text": "Hola."},
                {"kind": "SIMULATION", "block_id": "a_b02", "spec": {"anything": 1}},
                {"kind": "VISUAL", "block_id": "a_b03", "spec": {"kind": "GEOMETRY", "shapes": []}}
              ]
            }
        """.trimIndent()

        val blocks = requireNotNull(BundleJson.decodeFromString(ArtifactPayload.serializer(), json).blocks)

        assertTrue(blocks[0] is TextBlock)
        assertEquals("SIMULATION", (blocks[1] as UnknownBlock).kind)
        assertEquals("a_b03", (blocks[2] as UnknownBlock).blockId)
    }

    @Test
    fun payloadWithoutBlocksKeepsTheTextFallback() {
        val payload = BundleJson.decodeFromString(
            ArtifactPayload.serializer(),
            """{"text_content": "Solo texto, sin bloques."}""",
        )

        assertNull(payload.blocks)
        assertTrue(payload.bodyBlocks.isEmpty())
        assertEquals("Solo texto, sin bloques.", payload.textContent)
    }

    @Test
    fun sampleBundleStillLoadsWithoutBlocks() {
        val bundle = BundleJson.decodeFromString(
            LearningPathBundle.serializer(),
            File("src/main/assets/bundle_ecuaciones_9no.json").readText(),
        )

        assertTrue(bundle.nodes.flatMap { it.artifacts }.all { it.payload.blocks == null })
    }
}

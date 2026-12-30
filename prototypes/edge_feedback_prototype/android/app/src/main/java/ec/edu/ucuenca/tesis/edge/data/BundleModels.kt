package ec.edu.ucuenca.tesis.edge.data

import kotlinx.serialization.DeserializationStrategy
import kotlinx.serialization.SerialName
import kotlinx.serialization.SerializationException
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonContentPolymorphicSerializer
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

/**
 * Espejo Kotlin de src/shared/schemas/learning_path_bundle.json (JSON Schema 2020-12).
 *
 * Extensiones opcionales usadas por este prototipo (el esquema no declara additionalProperties=false):
 *  - content_payload.feedback_variables: valores de {rule}, {guiding_question}, {concept} aprobados por el docente.
 *  - options[].error_summary: frase corta que describe el error, usada como {student_error}.
 */
@Serializable
data class LearningPathBundle(
    @SerialName("bundle_id") val bundleId: String,
    val version: Int,
    @SerialName("curriculum_metadata") val metadata: CurriculumMetadata,
    val nodes: List<LearningNode>,
    val edges: List<LearningEdge> = emptyList(),
) {
    fun node(id: String): LearningNode = nodes.first { it.nodeId == id }
}

@Serializable
data class CurriculumMetadata(
    val title: String,
    val subject: String,
    @SerialName("target_level") val targetLevel: String,
    @SerialName("learning_objective") val learningObjective: String,
    @SerialName("bloom_target") val bloomTarget: String,
)

@Serializable
data class LearningNode(
    @SerialName("node_id") val nodeId: String,
    val title: String,
    @SerialName("node_type") val nodeType: String,
    @SerialName("bloom_level") val bloomLevel: String,
    @SerialName("concept_key") val conceptKey: String,
    @SerialName("mastery_threshold") val masteryThreshold: Double = 0.7,
    val artifacts: List<EducationalArtifact>,
) {
    val assessment: EducationalArtifact? get() = artifacts.firstOrNull { it.payload.rubric != null }
    val readings: List<EducationalArtifact> get() = artifacts.filter { it.payload.rubric == null }
}

@Serializable
data class LearningEdge(
    @SerialName("source_node_id") val source: String,
    @SerialName("target_node_id") val target: String,
    @SerialName("edge_type") val edgeType: String,
    @SerialName("trigger_condition") val trigger: TriggerCondition? = null,
)

@Serializable
data class TriggerCondition(
    val operator: String,
    @SerialName("mastery_value") val masteryValue: Double,
) {
    fun matches(mastery: Double): Boolean = when (operator) {
        "LT" -> mastery < masteryValue
        "LTE" -> mastery <= masteryValue
        "GT" -> mastery > masteryValue
        "GTE" -> mastery >= masteryValue
        "EQ" -> mastery == masteryValue
        else -> false
    }
}

@Serializable
data class EducationalArtifact(
    @SerialName("artifact_id") val artifactId: String,
    @SerialName("artifact_type") val artifactType: String,
    val origin: String? = null,
    @SerialName("content_payload") val payload: ArtifactPayload,
)

@Serializable
data class ArtifactPayload(
    @SerialName("text_content") val textContent: String,
    val hints: List<String> = emptyList(),
    @SerialName("assessment_rubric") val rubric: AssessmentRubric? = null,
    @SerialName("static_templates") val templates: List<StaticFeedbackTemplate> = emptyList(),
    // El servidor (ADR-018) escribe null en las claves que el artefacto no usa, y el objeto entero puede ser null.
    @SerialName("feedback_variables") val rawFeedbackVariables: Map<String, String?>? = null,
    @SerialName("rich_content") val richContent: RichContent? = null,
    val blocks: List<ArtifactBlock>? = null,
) {
    /** Valores de los marcadores de las plantillas que sí vienen con texto (sin nulos ni vacíos). */
    val feedbackVariables: Map<String, String>
        get() = rawFeedbackVariables.orEmpty().mapNotNull { (k, v) -> v?.takeIf { it.isNotBlank() }?.let { k to it } }.toMap()

    /** Bloques del cuerpo sin la pregunta: la pantalla dibuja la pregunta aparte, con su lógica de respuesta. */
    val bodyBlocks: List<ArtifactBlock> get() = blocks.orEmpty().filter { it !is QuestionBlock }
}

/**
 * Espejo del cuerpo por bloques (ADR-014). `text_content` y `assessment_rubric` los deriva el servidor
 * de los bloques; cuando `blocks` falta, la app sigue mostrando `text_content` y `rich_content`.
 * Un `kind` que esta versión no conoce llega como [UnknownBlock] y se omite sin romper el bundle.
 */
@Serializable(with = ArtifactBlockSerializer::class)
sealed interface ArtifactBlock {
    val blockId: String?
}

@Serializable
data class TextBlock(
    @SerialName("block_id") override val blockId: String? = null,
    val role: String,
    val text: String,
) : ArtifactBlock

@Serializable
data class Step(
    val label: String,
    val text: String,
    val expression: String? = null,
)

@Serializable
data class StepsBlock(
    @SerialName("block_id") override val blockId: String? = null,
    val steps: List<Step>,
    @SerialName("final_answer") val finalAnswer: String? = null,
) : ArtifactBlock

@Serializable
data class VisualBlock(
    @SerialName("block_id") override val blockId: String? = null,
    val spec: VisualSpec,
) : ArtifactBlock

/**
 * Especificación de un bloque `VISUAL` (ADR-014 §6). [RichContent] es la gráfica cartesiana: una
 * especificación sin `kind` también lo es (ADR-011). Solo transportan datos; las ecuaciones de las
 * simulaciones viven en [ec.edu.ucuenca.tesis.edge.ui.VisualMath].
 */
@Serializable(with = VisualSpecSerializer::class)
sealed interface VisualSpec {
    val accessibility: RichContentAccessibility
}

@Serializable
data class NumberLinePoint(val value: Double, val label: String, val filled: Boolean = true)

@Serializable
data class NumberLineInterval(
    val start: Double,
    val end: Double,
    @SerialName("start_open") val startOpen: Boolean = false,
    @SerialName("end_open") val endOpen: Boolean = false,
    /** El intervalo sigue a la izquierda más allá de la recta; [start] es `x_min` (B-D16). */
    @SerialName("unbounded_start") val unboundedStart: Boolean = false,
    /** El intervalo sigue a la derecha más allá de la recta; [end] es `x_max` (B-D16). */
    @SerialName("unbounded_end") val unboundedEnd: Boolean = false,
    val label: String? = null,
)

@Serializable
data class NumberLineJump(val start: Double, val end: Double, val label: String)

@Serializable
data class NumberLineSpec(
    @SerialName("x_min") val xMin: Double,
    @SerialName("x_max") val xMax: Double,
    @SerialName("tick_step") val tickStep: Double,
    val points: List<NumberLinePoint> = emptyList(),
    val intervals: List<NumberLineInterval> = emptyList(),
    val jumps: List<NumberLineJump> = emptyList(),
    override val accessibility: RichContentAccessibility,
) : VisualSpec

@Serializable
data class SimulationParameter(val name: String, val value: Double, val adjustable: Boolean = true)

@Serializable
data class SimulationSpec(
    val template: String,
    val parameters: List<SimulationParameter>,
    override val accessibility: RichContentAccessibility,
) : VisualSpec

@Serializable
data class DiagramNode(val key: String, val label: String, val shape: String)

@Serializable
data class DiagramEdge(val source: String, val target: String, val label: String? = null)

@Serializable
data class BlockDiagramSpec(
    val layout: String,
    val nodes: List<DiagramNode>,
    val edges: List<DiagramEdge>,
    override val accessibility: RichContentAccessibility,
) : VisualSpec

/** Clases de visualización que esta versión de la app dibuja; el resto se omite como un bloque desconocido. */
val KNOWN_VISUAL_KINDS = setOf("CARTESIAN_PLOT", "NUMBER_LINE", "SIMULATION", "BLOCK_DIAGRAM")

object VisualSpecSerializer : JsonContentPolymorphicSerializer<VisualSpec>(VisualSpec::class) {
    override fun selectDeserializer(element: JsonElement): DeserializationStrategy<VisualSpec> =
        when (element.jsonObject["kind"]?.jsonPrimitive?.contentOrNull) {
            null, "CARTESIAN_PLOT" -> RichContent.serializer()
            "NUMBER_LINE" -> NumberLineSpec.serializer()
            "SIMULATION" -> SimulationSpec.serializer()
            "BLOCK_DIAGRAM" -> BlockDiagramSpec.serializer()
            else -> throw SerializationException("Visualización desconocida: ${element.jsonObject["kind"]}")
        }
}

@Serializable
data class MediaRequest(
    val description: String,
    val purpose: String,
)

@Serializable
data class MediaAssetRef(
    @SerialName("asset_id") val assetId: String,
)

/** Espacio de imagen o video. El archivo (`asset`) lo agrega el servidor cuando el docente lo acepta. */
@Serializable
data class MediaBlock(
    @SerialName("block_id") override val blockId: String? = null,
    @SerialName("media_kind") val mediaKind: String,
    val request: MediaRequest,
    val accessibility: RichContentAccessibility,
    val asset: MediaAssetRef? = null,
) : ArtifactBlock

@Serializable
data class QuestionBlock(
    @SerialName("block_id") override val blockId: String? = null,
    val rubric: AssessmentRubric,
) : ArtifactBlock

@Serializable
data class UnknownBlock(
    @SerialName("block_id") override val blockId: String? = null,
    val kind: String = "",
) : ArtifactBlock

object ArtifactBlockSerializer : JsonContentPolymorphicSerializer<ArtifactBlock>(ArtifactBlock::class) {
    override fun selectDeserializer(element: JsonElement): DeserializationStrategy<ArtifactBlock> {
        val obj = element.jsonObject
        return when (obj["kind"]?.jsonPrimitive?.contentOrNull) {
            "TEXT" -> TextBlock.serializer()
            "STEPS" -> StepsBlock.serializer()
            // Una visualización de otra clase (después del congelamiento) no se interpreta: se omite.
            "VISUAL" -> {
                val specKind = obj["spec"]?.jsonObject?.get("kind")?.jsonPrimitive?.contentOrNull
                if (specKind == null || specKind in KNOWN_VISUAL_KINDS) VisualBlock.serializer() else UnknownBlock.serializer()
            }
            "MEDIA" -> MediaBlock.serializer()
            "QUESTION" -> QuestionBlock.serializer()
            else -> UnknownBlock.serializer()
        }
    }
}

/**
 * Espejo del contrato declarativo `rich_content` del backend (ADR-011).
 *
 * Solo transporta datos: la app interpreta la especificación con [ec.edu.ucuenca.tesis.edge.ui.CartesianPlot]
 * y nunca ejecuta HTML ni JavaScript generado por el modelo. `text_content` sigue siendo obligatorio.
 */
@Serializable
data class RichContent(
    @SerialName("kind") val kind: String = "CARTESIAN_PLOT",
    @SerialName("spec_version") val specVersion: Int = 1,
    @SerialName("x_min") val xMin: Double,
    @SerialName("x_max") val xMax: Double,
    @SerialName("y_min") val yMin: Double,
    @SerialName("y_max") val yMax: Double,
    @SerialName("x_label") val xLabel: String,
    @SerialName("y_label") val yLabel: String,
    val series: List<LinearSeries>,
    val interactive: Boolean = true,
    override val accessibility: RichContentAccessibility,
) : VisualSpec

/** Serie lineal `y = slope · x + intercept`. */
@Serializable
data class LinearSeries(
    val label: String,
    val slope: Double,
    val intercept: Double,
)

/** Texto accesible que acompaña a la visualización. */
@Serializable
data class RichContentAccessibility(
    @SerialName("alt_text") val altText: String,
    @SerialName("long_description") val longDescription: String,
)

@Serializable
data class AssessmentRubric(
    @SerialName("question_prompt") val questionPrompt: String,
    val options: List<AssessmentOption>,
)

@Serializable
data class AssessmentOption(
    @SerialName("option_id") val optionId: String,
    val text: String,
    @SerialName("is_correct") val isCorrect: Boolean,
    @SerialName("pedagogical_explanation") val explanation: String,
    @SerialName("misconception_type") val misconceptionType: String? = null,
    @SerialName("error_summary") val errorSummary: String? = null,
)

@Serializable
enum class FeedbackCategory {
    CORRECT_REINFORCEMENT,
    MISCONCEPTION_REMEDIATION,
    SOCRATIC_HINT,
    GENERAL_ENCOURAGEMENT,
}

@Serializable
data class StaticFeedbackTemplate(
    @SerialName("template_id") val templateId: String,
    @SerialName("feedback_category") val category: FeedbackCategory,
    @SerialName("raw_template_text") val rawText: String,
    val variables: List<String> = emptyList(),
)

val BundleJson = Json { ignoreUnknownKeys = true }

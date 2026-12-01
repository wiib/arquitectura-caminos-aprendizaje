package ec.edu.ucuenca.tesis.edge.tts

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.security.MessageDigest

/**
 * Corpus congelado de la evaluación de síntesis de voz (AUDIO_SYNTHESIS_PROTOCOL.md §2.4; `AR2`), copiado al
 * teléfono con `adb push`. La medición de `D0` solo usa el texto verbalizado que reciben todas las condiciones
 * (`AU-D4`) y comprueba su SHA-256 antes de sintetizar.
 */
@Serializable
data class TtsCorpus(
    @SerialName("rules_version") val rulesVersion: String,
    val items: List<TtsCorpusItem>,
)

@Serializable
data class TtsCorpusItem(
    @SerialName("item_id") val itemId: String,
    val category: String,
    val verbalized: String,
    @SerialName("verbalized_sha256") val verbalizedSha256: String,
)

object TtsCorpusReader {
    /** Categorías de la latencia (§2.5): los ítems largos y cortos, sin los de notación. */
    val LATENCY_CATEGORIES = setOf("L1", "L2", "C")

    private val json = Json { ignoreUnknownKeys = true }

    fun parse(text: String): TtsCorpus = json.decodeFromString(TtsCorpus.serializer(), text)

    /** Errores de integridad: identificadores repetidos o un texto verbalizado que no coincide con su SHA-256. */
    fun problems(corpus: TtsCorpus): List<String> {
        val problems = mutableListOf<String>()
        val repeated = corpus.items.groupingBy { it.itemId }.eachCount().filterValues { it > 1 }.keys
        if (repeated.isNotEmpty()) problems += "Identificadores repetidos: ${repeated.sorted().joinToString()}"
        corpus.items.filter { sha256Hex(it.verbalized.toByteArray(Charsets.UTF_8)) != it.verbalizedSha256 }
            .forEach { problems += "${it.itemId}: el texto verbalizado no coincide con su SHA-256" }
        if (corpus.items.isEmpty()) problems += "El corpus no tiene ítems"
        return problems
    }
}

fun sha256Hex(bytes: ByteArray): String =
    MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

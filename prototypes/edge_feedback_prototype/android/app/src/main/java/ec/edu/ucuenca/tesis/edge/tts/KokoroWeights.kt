package ec.edu.ucuenca.tesis.edge.tts

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.File
import java.security.MessageDigest

/**
 * `pesos.json`, escrito en el PC por `tools/preparar_kokoro.py` junto a los archivos de Kokoro que se copian al
 * teléfono (decisión 2 de PLAN-audio-kokoro-android.md). La app verifica el SHA-256 de cada archivo antes de cargar
 * (protocolo §2.6, punto 2).
 */
@Serializable
data class KokoroWeights(
    val paquete: String,
    @SerialName("paquete_sha256") val packageSha256: String,
    val archivos: Map<String, String>,
)

object KokoroWeightsReader {
    const val MODEL = "model.onnx"
    const val VOICES = "voices.bin"
    const val TOKENS = "tokens.txt"
    const val ESPEAK = "espeak-ng-data"
    private val json = Json { ignoreUnknownKeys = true }

    fun parse(text: String): KokoroWeights = json.decodeFromString(KokoroWeights.serializer(), text)

    /** Archivos que faltan en `pesos.json` o cuyo SHA-256 no coincide, según `hashOf` (null si el archivo no existe). */
    fun problems(weights: KokoroWeights, hashOf: (String) -> String?): List<String> {
        val problems = mutableListOf<String>()
        listOf(MODEL, VOICES, TOKENS).filter { it !in weights.archivos }.forEach { problems += "pesos.json no lista $it" }
        if (weights.archivos.keys.none { it.startsWith("$ESPEAK/") }) problems += "pesos.json no lista $ESPEAK/"
        for ((path, expected) in weights.archivos.toSortedMap()) {
            when (val actual = hashOf(path)) {
                null -> problems += "Falta $path"
                expected -> Unit
                else -> problems += "$path no coincide con su SHA-256"
            }
        }
        return problems
    }

    fun fileSha256(file: File): String? {
        if (!file.isFile) return null
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(1 shl 16)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                digest.update(buffer, 0, read)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}

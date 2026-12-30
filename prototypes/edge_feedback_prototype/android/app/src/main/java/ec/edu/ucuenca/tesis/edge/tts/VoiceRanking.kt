package ec.edu.ucuenca.tesis.edge.tts

/**
 * Voz del motor TTS reducida a lo que decide `AU-D3` y registra el Anexo A. Se construye desde
 * `android.speech.tts.Voice` en [TtsMeasurement]; aquí no hay llamadas a Android para poder probarla en la JVM.
 */
data class VoiceInfo(
    val name: String,
    val localeTag: String,
    val networkRequired: Boolean,
    val notInstalled: Boolean,
    val quality: Int,
    val latency: Int,
    val features: List<String> = emptyList(),
)

/**
 * Regla de `AU-D3` (protocolo v0.8): una voz en español sin red del motor por defecto, de preferencia `es-EC`; si no
 * hay, `es-ES`; luego `es-US` o `es-419`; en último caso, cualquier otra `es-*`. Android no informa el género de la
 * voz: el operador escucha a las candidatas de la mejor variante y elige una femenina (decisión 3 de
 * PLAN-audio-d0-measurement.md).
 */
object VoiceRanking {
    val LANGUAGE_TAGS = listOf("es-EC", "es-US", "es-419", "es-ES")

    /** Nivel de preferencia de la variante (0 es el mejor) o null si no es español. */
    fun tier(localeTag: String): Int? {
        val tag = localeTag.replace('_', '-')
        val parts = tag.split('-')
        if (!parts[0].equals("es", ignoreCase = true)) return null
        val region = parts.getOrNull(1)?.uppercase().orEmpty()
        return when (region) {
            "EC" -> 0
            "ES" -> 1
            "US", "419" -> 2
            else -> 3
        }
    }

    fun isUsable(voice: VoiceInfo): Boolean = !voice.networkRequired && !voice.notInstalled && tier(voice.localeTag) != null

    /** Voces utilizables en el orden de `AU-D3` y, dentro de la variante, por la calidad declarada. */
    fun rank(voices: List<VoiceInfo>): List<VoiceInfo> =
        voices.filter(::isUsable).sortedWith(
            compareBy<VoiceInfo>({ tier(it.localeTag) }, { -it.quality }, { it.name })
        )

    /** Candidatas que el operador escucha: las de la mejor variante disponible. */
    fun candidates(voices: List<VoiceInfo>): List<VoiceInfo> {
        val ranked = rank(voices)
        val best = ranked.firstOrNull()?.let { tier(it.localeTag) } ?: return emptyList()
        return ranked.filter { tier(it.localeTag) == best }
    }

    /** Motivo que guarda la ficha, en palabras del protocolo. */
    fun reason(chosen: VoiceInfo, voices: List<VoiceInfo>): String {
        val variant = when (tier(chosen.localeTag)) {
            0 -> "variante es-EC, la preferida por AU-D3"
            1 -> "sin voz es-EC sin red; variante es-ES, la siguiente en AU-D3 (v0.8)"
            2 -> "sin voz es-EC ni es-ES sin red; variante ${chosen.localeTag}"
            else -> "sin voz es-EC, es-ES, es-US ni es-419 sin red; variante ${chosen.localeTag}"
        }
        val count = candidates(voices).size
        return "$variant; elegida por el operador entre $count candidata(s) de la variante al escuchar la frase de prueba (voz femenina, AU-D2)"
    }
}

package ec.edu.ucuenca.tesis.edge.data

import android.content.Context

/** Carga el bundle de ejemplo desde assets. En la app final provendrá de Room tras la sincronización (RF-13/RF-14). */
object BundleRepository {
    const val SAMPLE_ASSET = "bundle_ecuaciones_9no.json"

    fun loadSample(context: Context): LearningPathBundle {
        val text = context.assets.open(SAMPLE_ASSET).bufferedReader(Charsets.UTF_8).use { it.readText() }
        return BundleJson.decodeFromString(LearningPathBundle.serializer(), text)
    }
}

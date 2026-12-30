package ec.edu.ucuenca.tesis.edge.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import java.io.File
import java.security.MessageDigest
import java.util.zip.ZipFile

/**
 * Lectura y verificación del `.bundle` que arma el servidor al aprobar un borrador (`BundlePackager`, ADR-002).
 *
 * El paquete es un ZIP con `graph.json` (nodos con `artifact_ids` y aristas), `artifacts/<artifact_id>.json`,
 * `media/`, `manifest.json` y `checksums.sha256`. [open] verifica cada archivo que lista `manifest.json` →
 * `file_checksums` y reconstruye el [LearningPathBundle]. Cualquier falla rechaza el paquete entero: la app nunca
 * muestra un camino a medias (PLAN-consumo-material.md, CM-D2).
 */
object BundleArchive {
    const val MANIFEST = "manifest.json"
    const val GRAPH = "graph.json"

    /** Tope para los JSON que se leen enteros a memoria; el material del docente en `media/` no se lee aquí. */
    const val MAX_JSON_BYTES = 8L * 1024 * 1024

    sealed interface Result {
        data class Ok(val bundle: LearningPathBundle, val manifest: BundleManifest) : Result
        data class Rejected(val reason: String) : Result
    }

    fun open(file: File): Result = try {
        ZipFile(file).use { zip -> read(zip) }
    } catch (e: java.util.zip.ZipException) {
        Result.Rejected("El archivo no es un paquete válido: ${e.message}")
    } catch (e: java.io.IOException) {
        Result.Rejected("No se pudo leer el paquete: ${e.message}")
    }

    private fun read(zip: ZipFile): Result {
        val manifestText = readText(zip, MANIFEST) ?: return Result.Rejected("El paquete no tiene $MANIFEST.")
        val manifest = runCatching { BundleJson.decodeFromString(BundleManifest.serializer(), manifestText) }
            .getOrElse { return Result.Rejected("$MANIFEST no se pudo leer: ${it.message}") }

        for ((path, expected) in manifest.fileChecksums) {
            if (path == MANIFEST) continue
            if (!isSafePath(path)) return Result.Rejected("Ruta no permitida en el paquete: $path")
            val entry = zip.getEntry(path) ?: return Result.Rejected("Falta $path en el paquete.")
            val actual = zip.getInputStream(entry).use { sha256(it) }
            if (!actual.equals(expected, ignoreCase = true)) return Result.Rejected("La suma SHA-256 de $path no coincide.")
        }
        if (GRAPH !in manifest.fileChecksums) return Result.Rejected("El manifiesto no protege $GRAPH.")

        val graph = runCatching { BundleJson.decodeFromString(BundleGraph.serializer(), readText(zip, GRAPH)!!) }
            .getOrElse { return Result.Rejected("$GRAPH no se pudo leer: ${it.message}") }
        if (graph.bundleId != manifest.bundleId || graph.version != manifest.version) {
            return Result.Rejected("$GRAPH y $MANIFEST no describen el mismo camino.")
        }
        if (graph.nodes.isEmpty()) return Result.Rejected("El camino no tiene nodos.")

        val nodes = graph.nodes.map { node ->
            if (node.artifactIds.isEmpty()) return Result.Rejected("El nodo ${node.nodeId} no tiene artefactos.")
            val artifacts = node.artifactIds.map { id ->
                val path = "artifacts/$id.json"
                if (path !in manifest.fileChecksums) return Result.Rejected("El manifiesto no protege $path.")
                val text = readText(zip, path) ?: return Result.Rejected("Falta $path en el paquete.")
                runCatching { BundleJson.decodeFromString(EducationalArtifact.serializer(), text) }
                    .getOrElse { return Result.Rejected("$path no se pudo leer: ${it.message}") }
            }
            LearningNode(
                nodeId = node.nodeId,
                title = node.title,
                nodeType = node.nodeType,
                bloomLevel = node.bloomLevel,
                conceptKey = node.conceptKey,
                masteryThreshold = node.masteryThreshold,
                artifacts = artifacts,
            )
        }
        val bundle = LearningPathBundle(graph.bundleId, graph.version, graph.metadata, nodes, graph.edges)
        return Result.Ok(bundle, manifest)
    }

    private fun readText(zip: ZipFile, path: String): String? {
        val entry = zip.getEntry(path) ?: return null
        if (entry.size > MAX_JSON_BYTES) return null
        return zip.getInputStream(entry).use { input ->
            // El tamaño declarado en el ZIP puede mentir: se corta la lectura en el tope (readNBytes exige API 33).
            val out = java.io.ByteArrayOutputStream()
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                out.write(buffer, 0, read)
                if (out.size() > MAX_JSON_BYTES) return null
            }
            out.toByteArray().toString(Charsets.UTF_8)
        }
    }

    /** Rutas relativas sin `..`, sin raíz y sin barra invertida, como las que escribe el empaquetador. */
    fun isSafePath(path: String): Boolean =
        path.isNotBlank() && !path.startsWith("/") && '\\' !in path && path.split('/').none { it == ".." || it.isEmpty() }

    fun sha256(input: java.io.InputStream): String {
        val digest = MessageDigest.getInstance("SHA-256")
        val buffer = ByteArray(64 * 1024)
        while (true) {
            val read = input.read(buffer)
            if (read < 0) break
            digest.update(buffer, 0, read)
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }

    fun sha256(file: File): String = file.inputStream().use { sha256(it) }
}

/** Campos de `manifest.json` que usa la app; los demás se ignoran. */
@Serializable
data class BundleManifest(
    @SerialName("bundle_id") val bundleId: String,
    val version: Int,
    @SerialName("curriculum_unit") val curriculumUnit: String = "",
    val subject: String = "",
    @SerialName("grade_level") val gradeLevel: String = "",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("file_checksums") val fileChecksums: Map<String, String>,
)

/** `graph.json`: el camino sin los artefactos, que van en archivos aparte. */
@Serializable
private data class BundleGraph(
    @SerialName("bundle_id") val bundleId: String,
    val version: Int,
    @SerialName("curriculum_metadata") val metadata: CurriculumMetadata,
    val nodes: List<GraphNode>,
    val edges: List<LearningEdge> = emptyList(),
)

@Serializable
private data class GraphNode(
    @SerialName("node_id") val nodeId: String,
    val title: String,
    @SerialName("node_type") val nodeType: String,
    @SerialName("bloom_level") val bloomLevel: String,
    @SerialName("concept_key") val conceptKey: String,
    @SerialName("mastery_threshold") val masteryThreshold: Double = 0.7,
    @SerialName("artifact_ids") val artifactIds: List<String>,
)

package ec.edu.ucuenca.tesis.edge.data

import android.content.Context
import java.io.File
import java.io.InputStream
import java.nio.file.AtomicMoveNotSupportedException
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.util.UUID

/**
 * Caminos instalados en el teléfono (RF-13 en lo que toca al contenido; ADR-002).
 *
 * Cada `.bundle` se guarda tal como llegó en [dir] (CM-D1) y [index] registra qué versión de cada camino está
 * instalada (CM-D4: tabla `installed_bundle` de la base SQLite local). La instalación es atómica (CM-D3): el paquete
 * se copia a un temporal, se verifica con [BundleArchive] y solo entonces reemplaza a la versión anterior. Un paquete
 * corrupto, una suma distinta a la esperada o una versión igual o menor a la instalada se rechazan y la versión
 * anterior queda intacta.
 *
 * Orden de escritura: primero el archivo nuevo, después la fila del índice y al final el borrado del archivo viejo.
 * Si la app se cierra entre medio, el índice sigue apuntando a un archivo completo y verificado.
 */
class BundleStore(
    val dir: File,
    private val index: InstalledBundleIndex,
    private val clock: () -> Long = System::currentTimeMillis,
) {
    sealed interface InstallResult {
        /** [previousVersion] es la versión que se reemplazó, o null si el camino es nuevo. */
        data class Installed(val entry: InstalledBundle, val previousVersion: Int?) : InstallResult
        data class Rejected(val reason: String) : InstallResult
    }

    fun installed(): List<InstalledBundle> = index.all().sortedBy { it.title.lowercase() }

    fun find(bundleId: String): InstalledBundle? = index.get(bundleId)

    fun fileOf(entry: InstalledBundle): File = File(dir, entry.file)

    /** Abre y verifica de nuevo un camino instalado: si alguien alteró el archivo en el teléfono, se rechaza. */
    fun open(bundleId: String): BundleArchive.Result {
        val entry = find(bundleId) ?: return BundleArchive.Result.Rejected("El camino $bundleId no está instalado.")
        return BundleArchive.open(fileOf(entry))
    }

    /** Imágenes del camino instalado (ADR-015), leídas del `.bundle` sin extraerlo. */
    fun media(bundleId: String): BundleMedia =
        find(bundleId)?.let { runCatching { BundleMedia.fromZip(fileOf(it)) }.getOrNull() } ?: BundleMedia.EMPTY

    /**
     * Lo que el servidor anunció de un paquete antes de descargarlo (`sync/downstream`): si el archivo no es ese camino
     * en esa versión con esa suma, se rechaza aunque esté íntegro.
     */
    data class Expected(val sha256: String? = null, val bundleId: String? = null, val version: Int? = null)

    /** Instala desde un flujo (descarga o selector de archivos). */
    fun install(input: InputStream, expected: Expected = Expected()): InstallResult {
        dir.mkdirs()
        val temp = File(dir, ".tmp-${UUID.randomUUID()}.bundle")
        return try {
            temp.outputStream().use { input.copyTo(it) }
            installVerified(temp, expected)
        } finally {
            temp.delete()
        }
    }

    fun install(input: InputStream, expectedSha256: String?): InstallResult = install(input, Expected(sha256 = expectedSha256))

    fun install(source: File, expectedSha256: String? = null): InstallResult = source.inputStream().use { install(it, expectedSha256) }

    @Synchronized
    private fun installVerified(temp: File, expected: Expected): InstallResult {
        val actual = BundleArchive.sha256(temp)
        if (expected.sha256 != null && !actual.equals(expected.sha256, ignoreCase = true)) {
            return InstallResult.Rejected("La suma SHA-256 del paquete no coincide con la que anunció el servidor.")
        }
        val manifest = when (val check = BundleArchive.open(temp)) {
            is BundleArchive.Result.Rejected -> return InstallResult.Rejected(check.reason)
            is BundleArchive.Result.Ok -> check.manifest
        }
        if (expected.bundleId != null && expected.bundleId != manifest.bundleId ||
            expected.version != null && expected.version != manifest.version
        ) {
            return InstallResult.Rejected(
                "El paquete es ${manifest.bundleId} v${manifest.version}, pero el servidor anunció ${expected.bundleId} v${expected.version}.",
            )
        }
        if (!BundleArchive.isSafePath(manifest.bundleId) || '/' in manifest.bundleId) {
            return InstallResult.Rejected("El identificador del camino no es válido: ${manifest.bundleId}")
        }
        val previous = index.get(manifest.bundleId)
        if (previous != null && previous.version >= manifest.version) {
            return InstallResult.Rejected(
                "Ya está instalada la versión ${previous.version} de este camino; el paquete trae la ${manifest.version}.",
            )
        }
        val fileName = "learning_path_${manifest.bundleId}_v${manifest.version}.bundle"
        move(temp, File(dir, fileName))
        val entry = InstalledBundle(
            bundleId = manifest.bundleId,
            version = manifest.version,
            sha256 = actual,
            title = manifest.curriculumUnit.ifBlank { manifest.bundleId },
            subject = manifest.subject,
            gradeLevel = manifest.gradeLevel,
            file = fileName,
            installedAtMs = clock(),
        )
        index.upsert(entry)
        if (previous != null && previous.file != fileName) File(dir, previous.file).delete()
        return InstallResult.Installed(entry, previous?.version)
    }

    private fun move(from: File, to: File) {
        try {
            Files.move(from.toPath(), to.toPath(), StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE)
        } catch (e: AtomicMoveNotSupportedException) {
            Files.move(from.toPath(), to.toPath(), StandardCopyOption.REPLACE_EXISTING)
        }
    }

    companion object {
        /** Caminos en `filesDir/bundles/` con el índice en la base SQLite local de la app. */
        fun forApp(context: Context) =
            BundleStore(File(context.filesDir, "bundles"), SqliteInstalledBundleIndex(context.applicationContext))
    }
}

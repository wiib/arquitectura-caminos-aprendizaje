package ec.edu.ucuenca.tesis.edge.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import java.time.Instant

/** Un camino instalado en el teléfono: qué versión hay y en qué archivo de `filesDir/bundles/` está. */
data class InstalledBundle(
    val bundleId: String,
    val version: Int,
    val sha256: String,
    val title: String,
    val subject: String = "",
    val gradeLevel: String = "",
    val file: String,
    val installedAtMs: Long,
)

/**
 * Registro de los caminos instalados (RF-13; PLAN-consumo-material.md, CM-D4). La app usa [SqliteInstalledBundleIndex];
 * las pruebas JVM usan [InMemoryInstalledBundleIndex], que cumple el mismo contrato sin Android.
 */
interface InstalledBundleIndex {
    fun all(): List<InstalledBundle>
    fun get(bundleId: String): InstalledBundle?

    /** Inserta o reemplaza la fila del camino, en una sola operación. */
    fun upsert(entry: InstalledBundle)
}

class InMemoryInstalledBundleIndex : InstalledBundleIndex {
    private val rows = linkedMapOf<String, InstalledBundle>()

    @Synchronized override fun all() = rows.values.toList()
    @Synchronized override fun get(bundleId: String) = rows[bundleId]
    @Synchronized override fun upsert(entry: InstalledBundle) { rows[entry.bundleId] = entry }
}

/**
 * Tabla `installed_bundle` de la base local `edge_local.db` (vista de despliegue: base embebida en el teléfono), con las
 * columnas de `docs/03_data_model/03_offline_sync_model.md` §4.1 (`bundle_id`, `version`, `payload_sha256`, `file_path`,
 * `installed_at` en ISO 8601) más `title`, `subject` y `grade_level` para listar los caminos sin abrir cada paquete. La
 * misma base recibirá después el perfil y la bandeja de salida (`sync_outbox`), cada uno con su tabla.
 */
class SqliteInstalledBundleIndex(context: Context, name: String? = DATABASE) :
    SQLiteOpenHelper(context, name, null, VERSION), InstalledBundleIndex {

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL(
            """
            CREATE TABLE $TABLE (
                bundle_id TEXT PRIMARY KEY NOT NULL,
                version INTEGER NOT NULL CHECK (version >= 1),
                payload_sha256 TEXT NOT NULL,
                title TEXT NOT NULL,
                subject TEXT NOT NULL DEFAULT '',
                grade_level TEXT NOT NULL DEFAULT '',
                file_path TEXT NOT NULL,
                installed_at TEXT NOT NULL
            )
            """.trimIndent(),
        )
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        // Versión 1: todavía no hay migraciones. Cada versión nueva de la base agrega aquí su paso.
    }

    override fun all(): List<InstalledBundle> = query(null, null)

    override fun get(bundleId: String): InstalledBundle? = query("bundle_id = ?", arrayOf(bundleId)).firstOrNull()

    override fun upsert(entry: InstalledBundle) {
        val values = ContentValues().apply {
            put("bundle_id", entry.bundleId)
            put("version", entry.version)
            put("payload_sha256", entry.sha256)
            put("title", entry.title)
            put("subject", entry.subject)
            put("grade_level", entry.gradeLevel)
            put("file_path", entry.file)
            put("installed_at", Instant.ofEpochMilli(entry.installedAtMs).toString())
        }
        writableDatabase.insertWithOnConflict(TABLE, null, values, SQLiteDatabase.CONFLICT_REPLACE)
    }

    private fun query(selection: String?, args: Array<String>?): List<InstalledBundle> =
        readableDatabase.query(TABLE, null, selection, args, null, null, "title COLLATE NOCASE").use { c ->
            buildList {
                while (c.moveToNext()) {
                    add(
                        InstalledBundle(
                            bundleId = c.getString(c.getColumnIndexOrThrow("bundle_id")),
                            version = c.getInt(c.getColumnIndexOrThrow("version")),
                            sha256 = c.getString(c.getColumnIndexOrThrow("payload_sha256")),
                            title = c.getString(c.getColumnIndexOrThrow("title")),
                            subject = c.getString(c.getColumnIndexOrThrow("subject")),
                            gradeLevel = c.getString(c.getColumnIndexOrThrow("grade_level")),
                            file = c.getString(c.getColumnIndexOrThrow("file_path")),
                            installedAtMs = Instant.parse(c.getString(c.getColumnIndexOrThrow("installed_at"))).toEpochMilli(),
                        ),
                    )
                }
            }
        }

    companion object {
        const val DATABASE = "edge_local.db"
        const val TABLE = "installed_bundle"
        const val VERSION = 1
    }
}

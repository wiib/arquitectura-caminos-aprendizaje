package ec.edu.ucuenca.tesis.edge.sync

import ec.edu.ucuenca.tesis.edge.data.BundleJson
import ec.edu.ucuenca.tesis.edge.data.BundleStore
import ec.edu.ucuenca.tesis.edge.data.InstalledBundle
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.HttpUrl
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import java.io.IOException
import java.util.concurrent.TimeUnit

/**
 * Sincronización descendente de la app (RF-14 (b), ADR-002; PLAN-consumo-material.md, F3).
 *
 * Valida el código de clase (`GET /api/v1/sync/classes/{code}`), envía los caminos instalados
 * (`POST /api/v1/sync/downstream` con `class_code`) y, por cada pendiente, descarga el `.bundle` y lo instala con
 * [BundleStore], que comprueba la suma anunciada, el camino, la versión y cada archivo. Un paquete rechazado no
 * reemplaza a la versión instalada; un corte de red detiene el ciclo y deja lo ya instalado, y lo que faltó queda
 * pendiente para el siguiente intento. Las funciones bloquean: la app las llama fuera del hilo principal.
 */
class DownstreamSync(
    private val baseUrl: HttpUrl,
    private val store: BundleStore,
    private val http: OkHttpClient = defaultClient(),
) {
    sealed interface LinkResult {
        data class Linked(val classCode: String, val courseName: String, val assignedBundles: Int) : LinkResult
        /** El servidor no conoce el código (404) o lo considera mal escrito (422); [message] es para el estudiante. */
        data class Rejected(val message: String) : LinkResult
        /** No se pudo hablar con el servidor: el código se guarda y se valida en la próxima sincronización (E-01). */
        data class Offline(val message: String) : LinkResult
    }

    data class Rejection(val bundleId: String, val version: Int, val reason: String)

    data class Report(
        val installed: List<InstalledBundle> = emptyList(),
        val rejected: List<Rejection> = emptyList(),
        /** Motivo por el que el ciclo se detuvo (sin conexión, código inválido, error del servidor), o null si terminó. */
        val error: String? = null,
    ) {
        val completed: Boolean get() = error == null
    }

    fun validate(classCode: String): LinkResult {
        val url = baseUrl.newBuilder().addPathSegments("api/v1/sync/classes").addPathSegment(classCode.trim()).build()
        return try {
            http.newCall(Request.Builder().url(url).get().build()).execute().use { r ->
                when {
                    r.isSuccessful -> {
                        val link = BundleJson.decodeFromString(ClassLinkDto.serializer(), r.body!!.string())
                        LinkResult.Linked(link.classCode, link.courseName, link.assignedBundles)
                    }
                    r.code == 404 || r.code == 422 -> LinkResult.Rejected(detail(r) ?: "El código de clase no es válido.")
                    else -> LinkResult.Offline("El servidor respondió ${r.code}; se intentará de nuevo al sincronizar.")
                }
            }
        } catch (e: IOException) {
            LinkResult.Offline("Sin conexión con el servidor.")
        }
    }

    fun sync(clientId: String, classCode: String?): Report {
        val request = DownstreamRequestDto(
            clientId = clientId,
            installedBundles = store.installed().map { InstalledRefDto(it.bundleId, it.version) },
            classCode = classCode?.trim()?.takeIf { it.isNotEmpty() },
        )
        val pending = try {
            val body = BundleJson.encodeToString(DownstreamRequestDto.serializer(), request).toRequestBody(JSON)
            val url = baseUrl.newBuilder().addPathSegments("api/v1/sync/downstream").build()
            http.newCall(Request.Builder().url(url).post(body).build()).execute().use { r ->
                if (!r.isSuccessful) return Report(error = detail(r) ?: "El servidor respondió ${r.code}.")
                BundleJson.decodeFromString(DownstreamResponseDto.serializer(), r.body!!.string()).pendingBundles
            }
        } catch (e: IOException) {
            return Report(error = "Sin conexión con el servidor.")
        }

        val installed = mutableListOf<InstalledBundle>()
        val rejected = mutableListOf<Rejection>()
        for (p in pending) {
            val url = baseUrl.resolve(p.downloadUrl)
            if (url == null) {
                rejected += Rejection(p.bundleId, p.version, "La dirección de descarga no es válida.")
                continue
            }
            try {
                http.newCall(Request.Builder().url(url).get().build()).execute().use { r ->
                    if (!r.isSuccessful) {
                        rejected += Rejection(p.bundleId, p.version, detail(r) ?: "La descarga respondió ${r.code}.")
                        return@use
                    }
                    val expected = BundleStore.Expected(sha256 = p.payloadSha256, bundleId = p.bundleId, version = p.version)
                    when (val result = r.body!!.byteStream().use { store.install(it, expected) }) {
                        is BundleStore.InstallResult.Installed -> installed += result.entry
                        is BundleStore.InstallResult.Rejected -> rejected += Rejection(p.bundleId, p.version, result.reason)
                    }
                }
            } catch (e: IOException) {
                return Report(installed, rejected, "Se perdió la conexión durante la descarga; lo que faltó se descargará la próxima vez.")
            }
        }
        return Report(installed, rejected)
    }

    private fun detail(r: Response): String? = runCatching {
        BundleJson.parseToJsonElement(r.body!!.string()).jsonObject["detail"]?.jsonPrimitive?.content
    }.getOrNull()

    companion object {
        private val JSON = "application/json; charset=utf-8".toMediaType()

        /** URL por defecto: el computador anfitrión visto desde el emulador de Android (CM-D6). */
        const val DEFAULT_SERVER_URL = "http://10.0.2.2:8000"

        fun defaultClient(): OkHttpClient = OkHttpClient.Builder()
            .connectTimeout(10, TimeUnit.SECONDS)
            .readTimeout(60, TimeUnit.SECONDS)
            .build()

        /** La URL que escribe el estudiante o el docente en Ajustes; null si no es http(s). */
        fun parseServerUrl(text: String): HttpUrl? = text.trim().trimEnd('/').toHttpUrlOrNull()
    }
}

@Serializable
private data class ClassLinkDto(
    @SerialName("class_code") val classCode: String,
    @SerialName("course_name") val courseName: String,
    @SerialName("assigned_bundles") val assignedBundles: Int,
)

@Serializable
private data class InstalledRefDto(@SerialName("bundle_id") val bundleId: String, val version: Int)

@Serializable
private data class DownstreamRequestDto(
    @SerialName("client_id") val clientId: String,
    @SerialName("installed_bundles") val installedBundles: List<InstalledRefDto>,
    @SerialName("class_code") val classCode: String? = null,
)

@Serializable
private data class PendingBundleDto(
    @SerialName("bundle_id") val bundleId: String,
    val version: Int,
    @SerialName("payload_sha256") val payloadSha256: String,
    @SerialName("curriculum_unit") val curriculumUnit: String = "",
    @SerialName("download_url") val downloadUrl: String,
)

@Serializable
private data class DownstreamResponseDto(
    @SerialName("pending_bundles") val pendingBundles: List<PendingBundleDto> = emptyList(),
)

package com.example.llmbenchcollector

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.os.Binder
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.example.llmbenchcollector.collection.BenchmarkRunner
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import java.io.File

/**
 * Corre BenchmarkRunner dentro de un Service en primer plano en vez de
 * atado al ciclo de vida de la Activity (lifecycleScope). Esto importa
 * específicamente para la pregunta de "qué pasa si el sistema mata el
 * proceso": una Activity en segundo plano (por ejemplo, si la pantalla se
 * apaga durante una corrida nocturna desatendida) tiene prioridad baja
 * para el Low Memory Killer de Android; un Service en primer plano con
 * notificación persistente tiene prioridad mucho más alta
 * (IMPORTANCE_FOREGROUND) y es mucho menos probable que el sistema lo mate
 * primero cuando necesita liberar memoria.
 *
 * IMPORTANTE: esto reduce la probabilidad, no la elimina. Si el propio
 * intento de cargar el modelo agota la RAM del dispositivo, el kernel
 * puede seguir matando el proceso igual (o el propio motor de inferencia
 * puede crashear nativamente) — ver RamPreflightChecker e
 * IncrementalCsvWriter para las defensas reales contra ESE escenario.
 */
class CollectionService : Service() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private val binder = LocalBinder()

    var onLog: ((String) -> Unit)? = null
    var onProgress: ((actual: Int, total: Int) -> Unit)? = null
    var onFinished: ((File?) -> Unit)? = null

    private var ultimoProgresoActual = 0
    private var ultimoProgresoTotal = 100

    inner class LocalBinder : Binder() {
        fun getService(): CollectionService = this@CollectionService
    }

    override fun onBind(intent: Intent?): IBinder = binder

    override fun onCreate() {
        super.onCreate()
        crearCanalNotificacion()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val modelPath = intent?.getStringExtra(EXTRA_MODEL_PATH)
        if (modelPath == null) {
            stopSelf()
            return START_NOT_STICKY
        }

        startForeground(NOTIF_ID, construirNotificacion("Iniciando recolección...", 0, 100))

        val runner = BenchmarkRunner(
            context = applicationContext,
            modelFile = File(modelPath),
            onLog = { linea -> onLog?.invoke(linea) },
            onProgress = { actual, total ->
                ultimoProgresoActual = actual
                ultimoProgresoTotal = total
                onProgress?.invoke(actual, total)
                actualizarNotificacion(actual, total)
            }
        )

        scope.launch {
            val resultado = runner.ejecutar(this)
            onFinished?.invoke(resultado)
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
        }

        // START_NOT_STICKY a propósito: si el sistema mata el proceso de
        // todas formas, NO queremos que Android reintente reiniciar el
        // Service solo (podría reintentar la carga del modelo en un bucle
        // si la causa fue justamente falta de RAM). El investigador debe
        // decidir manualmente si reintentar, revisando primero el log de
        // crash y el CSV parcial.
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }

    private fun crearCanalNotificacion() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val canal = NotificationChannel(
                CHANNEL_ID,
                "Recolección de benchmark",
                NotificationManager.IMPORTANCE_LOW
            )
            getSystemService(NotificationManager::class.java).createNotificationChannel(canal)
        }
    }

    private fun construirNotificacion(texto: String, progreso: Int, total: Int): Notification {
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("LLM Bench Collector")
            .setContentText(texto)
            .setSmallIcon(android.R.drawable.ic_menu_info_details)
            .setProgress(if (total > 0) total else 100, progreso, total <= 0)
            .setOngoing(true)
            .build()
    }

    private fun actualizarNotificacion(actual: Int, total: Int) {
        val notif = construirNotificacion("Corrida $actual de $total", actual, total)
        getSystemService(NotificationManager::class.java).notify(NOTIF_ID, notif)
    }

    companion object {
        const val EXTRA_MODEL_PATH = "model_path"
        private const val CHANNEL_ID = "benchmark_collection"
        private const val NOTIF_ID = 1
    }
}

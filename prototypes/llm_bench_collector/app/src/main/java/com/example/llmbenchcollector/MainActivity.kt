package com.example.llmbenchcollector

import android.Manifest
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.IBinder
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.example.llmbenchcollector.collection.PreconditionChecker
import com.example.llmbenchcollector.data.Exporter
import com.example.llmbenchcollector.databinding.ActivityMainBinding
import java.io.File

/**
 * La recolección corre dentro de CollectionService (un Service en primer
 * plano), NO atada a lifecycleScope de esta Activity. Motivo: si la
 * pantalla se apaga o el usuario cambia de app durante una corrida de
 * horas desatendida, una Activity en segundo plano es de las primeras
 * candidatas del Low Memory Killer de Android; un Service en primer plano
 * con notificación persistente tiene prioridad mucho más alta. Esta
 * Activity solo se conecta (bind) al servicio para mostrar su progreso; si
 * la Activity se destruye y se recrea (rotación, o el usuario la reabre
 * más tarde), simplemente se vuelve a conectar al servicio que sigue
 * corriendo.
 */
class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private var archivoExportado: File? = null
    private var servicio: CollectionService? = null
    private var conectado = false

    private val permisoNotificaciones =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { _ ->
            // Se solicita "best-effort": aunque se deniegue, el Service en
            // primer plano igual arranca (solo no se vería la notificación).
            arrancarServicio()
        }

    private val conexionServicio = object : ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, binder: IBinder?) {
            val local = binder as CollectionService.LocalBinder
            servicio = local.getService()
            conectado = true
            servicio?.onLog = { linea -> runOnUiThread { binding.textLog.append(linea + "\n") } }
            servicio?.onProgress = { actual, total ->
                runOnUiThread {
                    binding.progressBar.max = total
                    binding.progressBar.progress = actual
                }
            }
            servicio?.onFinished = { resultado ->
                runOnUiThread {
                    archivoExportado = resultado
                    binding.buttonShare.isEnabled = resultado != null
                    binding.buttonCheckPreconditions.isEnabled = true
                    binding.buttonStart.isEnabled = true
                    if (resultado == null) {
                        binding.textLog.append("\nLa recolección se detuvo antes de tiempo. Revisa el log arriba.\n")
                    }
                }
            }
        }

        override fun onServiceDisconnected(name: ComponentName?) {
            servicio = null
            conectado = false
        }
    }

    /**
     * Carpeta de almacenamiento específico de la app (no requiere permisos
     * de almacenamiento desde API 19+). Aquí debe colocarse el archivo
     * .litertlm antes de iniciar la recolección — ver README.md, sección
     * "Cómo obtener y colocar el modelo".
     */
    private fun modelsDir(): File {
        val dir = File(getExternalFilesDir(null), "models")
        if (!dir.exists()) dir.mkdirs()
        return dir
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        binding.textConfigSummary.text =
            "gama=${BenchmarkConfig.GAMA}  modalidad=${BenchmarkConfig.MODALIDAD}\n" +
                "modelo=${BenchmarkConfig.MODELO_NOMBRE} (${BenchmarkConfig.MODELO_PARAMETROS})\n" +
                "cuantización=${BenchmarkConfig.MODELO_CUANTIZACION}\n" +
                "repeticiones=${BenchmarkConfig.N_REPETICIONES}\n" +
                "modelo esperado en: ${File(modelsDir(), BenchmarkConfig.MODEL_FILE_NAME).absolutePath}"

        binding.buttonCheckPreconditions.setOnClickListener { verificarPrecondiciones() }
        binding.buttonStart.setOnClickListener { iniciarRecoleccion() }
        binding.buttonShare.setOnClickListener {
            archivoExportado?.let { Exporter.share(this, it) }
        }

        verificarPrecondiciones()
    }

    override fun onStart() {
        super.onStart()
        // Si el servicio ya estaba corriendo (por ejemplo, reabriste la app
        // después de que la Activity fue destruida), esto lo reconecta sin
        // reiniciar la recolección.
        bindService(Intent(this, CollectionService::class.java), conexionServicio, Context.BIND_AUTO_CREATE)
    }

    override fun onStop() {
        super.onStop()
        if (conectado) {
            unbindService(conexionServicio)
            conectado = false
        }
    }

    private fun verificarPrecondiciones() {
        val resultado = PreconditionChecker.check(this)
        val modelFile = File(modelsDir(), BenchmarkConfig.MODEL_FILE_NAME)
        val modeloPresente = modelFile.exists()

        val mensajes = mutableListOf<String>()
        if (!resultado.passed) mensajes.addAll(resultado.reasons)
        if (!modeloPresente) mensajes.add("No se encontró el archivo de modelo en ${modelFile.absolutePath}")

        binding.textPreconditions.text = if (mensajes.isEmpty()) {
            "Precondiciones OK. Listo para iniciar."
        } else {
            "Precondiciones NO cumplidas:\n- " + mensajes.joinToString("\n- ")
        }
        binding.buttonStart.isEnabled = mensajes.isEmpty()
    }

    private fun iniciarRecoleccion() {
        binding.buttonStart.isEnabled = false
        binding.buttonCheckPreconditions.isEnabled = false
        binding.textLog.text = ""

        // En Android 13+ (API 33) la notificación del Service requiere
        // permiso explícito en tiempo de ejecución. El Service igual corre
        // en primer plano sin ese permiso, solo no se ve la notificación,
        // así que no bloqueamos el inicio por esto.
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            permisoNotificaciones.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else {
            arrancarServicio()
        }
    }

    private fun arrancarServicio() {
        val modelFile = File(modelsDir(), BenchmarkConfig.MODEL_FILE_NAME)
        val intent = Intent(this, CollectionService::class.java)
            .putExtra(CollectionService.EXTRA_MODEL_PATH, modelFile.absolutePath)
        ContextCompat.startForegroundService(this, intent)
        // Re-bind para engancharnos a la instancia recién arrancada (además
        // del bind de onStart, que puede haber ocurrido antes de que el
        // servicio existiera).
        bindService(intent, conexionServicio, Context.BIND_AUTO_CREATE)
    }
}

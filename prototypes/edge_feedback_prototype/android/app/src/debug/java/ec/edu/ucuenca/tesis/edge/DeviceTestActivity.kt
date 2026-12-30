package ec.edu.ucuenca.tesis.edge

import android.app.Activity
import android.os.Bundle
import android.view.WindowManager
import android.widget.TextView

/**
 * Pantalla visible mientras corre OnDeviceInferenceTest (solo en debug). Sin una actividad en primer plano, ColorOS
 * pasa el proceso de la instrumentación a segundo plano a los ~20 s y lo cierra por uso alto de CPU (Realme 7,
 * 2026-10-25); con la pantalla bloqueada, además, congela la app (FINDINGS.md F21). Mantiene la pantalla encendida.
 */
class DeviceTestActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        setContentView(TextView(this).apply {
            text = "Prueba en el dispositivo en curso. No cierres esta pantalla."
            textSize = 20f
            setPadding(48, 48, 48, 48)
        })
    }
}

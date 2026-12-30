package ec.edu.ucuenca.tesis.edge

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import ec.edu.ucuenca.tesis.edge.ui.AppRoot
import ec.edu.ucuenca.tesis.edge.ui.EdgeTheme

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { EdgeTheme { AppRoot(vm) } }
    }

    // Sincronización automática solo con la app a la vista (PLAN-consumo-material.md, CM-D11).
    override fun onStart() {
        super.onStart()
        vm.onAppForeground()
    }

    override fun onStop() {
        vm.onAppBackground()
        super.onStop()
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        vm.onTrimMemory(level)
    }
}

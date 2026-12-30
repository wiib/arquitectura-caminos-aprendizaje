package ec.edu.ucuenca.tesis.edge.sync

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/**
 * Hay internet cuando la red por defecto tiene `INTERNET` y el sistema la validó (`VALIDATED`): una red Wi-Fi sin
 * salida o con portal cautivo no cuenta (RS-D2 de PLAN-retroalimentacion-servidor.md). Se observa en vivo para
 * habilitar o deshabilitar «Pedir ayuda al modelo».
 */
class ConnectivityMonitor(context: Context) {
    private val manager = context.getSystemService(ConnectivityManager::class.java)
    private val _online = MutableStateFlow(currentlyOnline())
    val online: StateFlow<Boolean> = _online

    private val callback = object : ConnectivityManager.NetworkCallback() {
        override fun onCapabilitiesChanged(network: Network, caps: NetworkCapabilities) {
            _online.value = isOnline(caps)
        }

        // Se perdió la red por defecto. No se vuelve a consultar `activeNetwork`: justo en este aviso puede seguir
        // devolviendo la red perdida (visto en un Realme 7 al activar el modo avión). Si hay otra red, el sistema la
        // anuncia luego con onCapabilitiesChanged.
        override fun onLost(network: Network) {
            _online.value = false
        }
    }

    init {
        runCatching { manager?.registerDefaultNetworkCallback(callback) }
    }

    fun close() {
        runCatching { manager?.unregisterNetworkCallback(callback) }
    }

    private fun currentlyOnline(): Boolean =
        manager?.getNetworkCapabilities(manager.activeNetwork)?.let(::isOnline) ?: false

    private fun isOnline(caps: NetworkCapabilities): Boolean =
        caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) &&
            caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
}

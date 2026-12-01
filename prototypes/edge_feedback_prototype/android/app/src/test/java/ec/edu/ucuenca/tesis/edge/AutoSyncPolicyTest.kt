package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.sync.AutoSyncPolicy
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Sincronización automática (PLAN-consumo-material.md, CM-D11): cuándo la app sincroniza sin el botón. */
class AutoSyncPolicyTest {

    private val now = 10_000_000L

    private fun should(
        foreground: Boolean = true,
        online: Boolean = true,
        classCode: String = "E5ZYD8",
        syncing: Boolean = false,
        lastAttemptMs: Long? = null,
        force: Boolean = false,
    ) = AutoSyncPolicy.shouldSync(foreground, online, classCode, syncing, lastAttemptMs, now, force)

    @Test
    fun `con la app abierta, internet y codigo sincroniza la primera vez`() {
        assertTrue(should())
    }

    @Test
    fun `sin internet, en segundo plano o sin codigo no sincroniza`() {
        assertFalse(should(online = false))
        assertFalse(should(foreground = false))
        assertFalse(should(classCode = ""))
        assertFalse(should(classCode = "   "))
    }

    @Test
    fun `no empieza otra mientras una sincronizacion sigue en curso, ni forzada`() {
        assertFalse(should(syncing = true))
        assertFalse(should(syncing = true, force = true))
    }

    @Test
    fun `un intento reciente evita repetir hasta que pasa la separacion minima`() {
        assertFalse(should(lastAttemptMs = now - AutoSyncPolicy.MIN_GAP_MS + 1))
        assertTrue(should(lastAttemptMs = now - AutoSyncPolicy.MIN_GAP_MS))
        assertTrue(should(lastAttemptMs = now - AutoSyncPolicy.PERIOD_MS))
    }

    @Test
    fun `al cambiar el codigo o el servidor se sincroniza aunque haya un intento reciente`() {
        assertTrue(should(lastAttemptMs = now - 1, force = true))
        assertFalse(should(lastAttemptMs = now - 1, force = true, online = false))
    }
}

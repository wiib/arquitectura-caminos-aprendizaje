package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.metrics.InteractionLogPolicy
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** ADR-022, punto 3 (CB-D5): los registros CSV del uso normal solo existen en la compilación de depuración. */
class InteractionLogPolicyTest {
    @Test fun releaseBuildDoesNotWriteStudentInteractionLogs() {
        assertFalse(InteractionLogPolicy.enabled(debugBuild = false))
    }

    @Test fun debugBuildKeepsTheLogsForResearch() {
        assertTrue(InteractionLogPolicy.enabled(debugBuild = true))
    }

    @Test fun defaultFollowsTheBuildType() {
        assertEquals(BuildConfig.DEBUG, InteractionLogPolicy.enabled())
    }
}

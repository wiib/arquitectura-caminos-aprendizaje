package ec.edu.ucuenca.tesis.edge

import ec.edu.ucuenca.tesis.edge.slm.HardwareProfiler
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Puerta de hardware de RF-19 (ADR-003, CB-D2): cuándo exige `asimddp` para llama.cpp. */
class HardwareGateTest {
    @Test fun releaseBuildAlwaysRequiresDotProdForGguf() {
        assertTrue(HardwareProfiler.dotProdRequired(isGgufModel = true, debugBuild = false, buildRequiresDotProd = false))
        assertTrue(HardwareProfiler.dotProdRequired(isGgufModel = true, debugBuild = false, buildRequiresDotProd = true))
    }

    @Test fun debugArmv80BuildSkipsTheRequirementForTesting() {
        assertFalse(HardwareProfiler.dotProdRequired(isGgufModel = true, debugBuild = true, buildRequiresDotProd = false))
    }

    @Test fun debugArmv82BuildStillRequiresDotProd() {
        assertTrue(HardwareProfiler.dotProdRequired(isGgufModel = true, debugBuild = true, buildRequiresDotProd = true))
    }

    @Test fun liteRtModelsNeverRequireDotProd() {
        assertFalse(HardwareProfiler.dotProdRequired(isGgufModel = false, debugBuild = false, buildRequiresDotProd = true))
        assertFalse(HardwareProfiler.dotProdRequired(isGgufModel = false, debugBuild = true, buildRequiresDotProd = true))
    }
}

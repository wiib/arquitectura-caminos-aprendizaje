package ec.edu.ucuenca.tesis.edge.data

/**
 * Curso que ve el estudiante (E-02; PLAN-consumo-material.md, F4).
 *
 * Primero los caminos aprobados por el docente e instalados en el teléfono; después las unidades de ejercicios del
 * catálogo. El camino de ejemplo de `assets` solo aparece si [showSample] es true (compilación de depuración o
 * Diagnóstico, CM-D8): el estudiante solo ve material aprobado (RNF-15).
 */
object CourseComposer {
    fun compose(catalog: Course, installed: List<LearningPathBundle>, showSample: Boolean): Course {
        val teacherUnits = installed.map { CourseCatalog.fromInstalled(it) }
        val catalogUnits = catalog.units.filter { showSample || it.source != UnitSource.SAMPLE }
        return catalog.copy(units = teacherUnits + catalogUnits)
    }
}

/** Avance del estudiante en un camino: el nodo en que está y los que completó. */
data class PathProgress(val currentNodeId: String, val completed: Set<String> = emptySet()) {
    /**
     * El mismo avance sobre otra versión del camino (CM-D11): conserva los nodos que siguen existiendo y, si el nodo
     * actual ya no está, vuelve a [entryNodeId] en lugar de abrir un nodo inexistente.
     */
    fun alignedTo(bundle: LearningPathBundle, entryNodeId: String): PathProgress {
        val ids = bundle.nodes.mapTo(HashSet()) { it.nodeId }
        return PathProgress(currentNodeId.takeIf { it in ids } ?: entryNodeId, completed.filterTo(HashSet()) { it in ids })
    }
}

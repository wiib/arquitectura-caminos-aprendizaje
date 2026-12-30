package ec.edu.ucuenca.tesis.edge.data

import android.content.Context
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/**
 * Cursos y unidades del estudiante (pantallas Cursos → Unidades → grafo → Artefacto). Cada unidad es un camino de
 * aprendizaje dibujado como grafo: la unidad "camino" es el bundle de ejemplo (nodos con lección, refuerzo y desafío);
 * las demás agrupan los ejercicios de prueba por tema, con prerrequisitos propuestos para el prototipo
 * (assets/unidades_matematica.json, a validar por un docente).
 */
enum class NodeKind { STANDARD, REMEDIATION, ACCELERATION, CHECKPOINT }

/** Origen de una unidad: ejercicios de prueba, el camino de ejemplo o un camino aprobado por el docente. */
enum class UnitSource { EXERCISES, SAMPLE, INSTALLED }

enum class EdgeKind { PREREQUISITE, REMEDIATION, ACCELERATION }

/** Estado de un nodo para el estudiante (01_student_mobile_app_ui.md §3 E-03). */
enum class NodeState { DONE, CURRENT, AVAILABLE, LOCKED, OPTIONAL }

data class UnitNode(
    val id: String,
    val title: String,
    val kind: NodeKind,
    val conceptKey: String,
    /** Nivel de Bloom (camino) o nivel del ítem del banco (ejercicios). */
    val subtitle: String,
)

data class UnitEdge(val source: String, val target: String, val kind: EdgeKind)

data class LearningUnit(
    val id: String,
    val title: String,
    val description: String,
    val nodes: List<UnitNode>,
    val edges: List<UnitEdge>,
    /** true = nodos de un camino (navegación adaptativa); false = ejercicios de prueba. */
    val isBundle: Boolean,
    /** De dónde viene el camino: el ejemplo de `assets` o un camino aprobado e instalado (PLAN-consumo-material.md). */
    val source: UnitSource = if (isBundle) UnitSource.SAMPLE else UnitSource.EXERCISES,
    /** `bundle_id` del camino instalado; null en las demás unidades. */
    val bundleId: String? = null,
) {
    fun node(id: String) = nodes.first { it.id == id }
    fun prerequisitesOf(id: String) = edges.filter { it.target == id && it.kind == EdgeKind.PREREQUISITE }.map { it.source }
}

data class Course(val id: String, val title: String, val level: String, val description: String, val units: List<LearningUnit>) {
    fun unit(id: String) = units.first { it.id == id }
}

@Serializable
private data class CatalogFile(val curso: CourseEntry, val unidades: List<UnitEntry>)

@Serializable
private data class CourseEntry(val id: String, val titulo: String, val nivel: String, val descripcion: String)

@Serializable
private data class UnitEntry(
    val id: String,
    val titulo: String = "",
    val descripcion: String = "",
    /** "bundle" = la unidad es el camino de ejemplo. */
    val camino: String? = null,
    val nodos: List<String> = emptyList(),
    val prerrequisitos: List<List<String>> = emptyList(),
)

object CourseCatalog {
    const val ASSET = "unidades_matematica.json"

    fun parse(json: String, bundle: LearningPathBundle, exercises: List<TestExercise>): Course {
        val file = BundleJson.decodeFromString(CatalogFile.serializer(), json)
        val byId = exercises.associateBy { it.id }
        val units = file.unidades.map { u ->
            if (u.camino == "bundle") {
                fromBundle(u.id, bundle)
            } else {
                val nodes = u.nodos.map { id ->
                    val ex = requireNotNull(byId[id]) { "La unidad ${u.id} usa el ejercicio $id, que no existe en ${ExerciseBank.ASSET}" }
                    UnitNode(ex.id, ex.title, NodeKind.STANDARD, ex.conceptKey, ex.source.nivelEtiqueta)
                }
                val edges = u.prerrequisitos.map { (from, to) ->
                    require(from in u.nodos && to in u.nodos) { "Prerrequisito fuera de la unidad ${u.id}: $from → $to" }
                    UnitEdge(from, to, EdgeKind.PREREQUISITE)
                }
                LearningUnit(u.id, u.titulo, u.descripcion, nodes, edges, isBundle = false)
            }
        }
        return Course(file.curso.id, file.curso.titulo, file.curso.nivel, file.curso.descripcion, units)
    }

    fun load(context: Context, bundle: LearningPathBundle, exercises: List<TestExercise>): Course =
        parse(readAsset(context, ASSET), bundle, exercises)

    /** Unidad de un camino aprobado e instalado; su id lleva el prefijo `inst:` para no chocar con las del catálogo. */
    fun fromInstalled(b: LearningPathBundle) = fromBundle(INSTALLED_PREFIX + b.bundleId, b).copy(
        title = b.metadata.title,
        source = UnitSource.INSTALLED,
        bundleId = b.bundleId,
    )

    const val INSTALLED_PREFIX = "inst:"

    private fun fromBundle(id: String, b: LearningPathBundle) = LearningUnit(
        id = id,
        title = b.metadata.title.substringBefore(" con una incógnita").ifBlank { b.metadata.title },
        description = b.metadata.learningObjective,
        nodes = b.nodes.map { n ->
            val kind = when (n.nodeType) {
                "REMEDIATION" -> NodeKind.REMEDIATION
                "ACCELERATION" -> NodeKind.ACCELERATION
                "CHECKPOINT" -> NodeKind.CHECKPOINT
                else -> NodeKind.STANDARD
            }
            // "Refuerzo: operaciones inversas" → "Operaciones inversas": la etiqueta del grafo ya dice Refuerzo o Desafío.
            UnitNode(n.nodeId, n.title.substringAfter(": ").replaceFirstChar { it.uppercase() }, kind, n.conceptKey, bloomEs(n.bloomLevel))
        },
        edges = b.edges.map { e ->
            val kind = when (e.edgeType) {
                "REMEDIATION_BRANCH" -> EdgeKind.REMEDIATION
                "ACCELERATION_SHORTCUT" -> EdgeKind.ACCELERATION
                else -> EdgeKind.PREREQUISITE
            }
            UnitEdge(e.source, e.target, kind)
        },
        isBundle = true,
    )
}

/**
 * Estado de cada nodo de una unidad.
 *  - Ejercicios: hecho si se resolvió bien; disponible si sus prerrequisitos están hechos; el primero disponible es el actual.
 *  - Camino (bundle): el motor de adaptación decide el nodo actual; refuerzo y desafío son opcionales hasta que el
 *    motor los active.
 * [unlockAll] (Configuración → modo de prueba) deja abrir cualquier nodo.
 */
object UnitProgress {
    fun states(
        unit: LearningUnit,
        completedExercises: Set<String>,
        completedPath: Set<String>,
        currentPathNode: String,
        unlockAll: Boolean,
    ): Map<String, NodeState> {
        val raw: Map<String, NodeState> = if (unit.isBundle) {
            unit.nodes.associate { n ->
                n.id to when {
                    n.id == currentPathNode -> NodeState.CURRENT
                    n.id in completedPath -> NodeState.DONE
                    n.kind == NodeKind.REMEDIATION || n.kind == NodeKind.ACCELERATION -> NodeState.OPTIONAL
                    else -> NodeState.LOCKED
                }
            }
        } else {
            var currentAssigned = false
            unit.nodes.associate { n ->
                val state = when {
                    n.id in completedExercises -> NodeState.DONE
                    unit.prerequisitesOf(n.id).all { it in completedExercises } ->
                        if (!currentAssigned) NodeState.CURRENT.also { currentAssigned = true } else NodeState.AVAILABLE
                    else -> NodeState.LOCKED
                }
                n.id to state
            }
        }
        return if (unlockAll) raw.mapValues { (_, s) -> if (s == NodeState.LOCKED || s == NodeState.OPTIONAL) NodeState.AVAILABLE else s } else raw
    }

    fun canOpen(state: NodeState) = state == NodeState.CURRENT || state == NodeState.AVAILABLE || state == NodeState.DONE

    /** Nodos del recorrido principal hechos / total (refuerzo y desafío no cuentan). */
    fun progress(unit: LearningUnit, states: Map<String, NodeState>): Pair<Int, Int> {
        val main = unit.nodes.filter { it.kind == NodeKind.STANDARD || it.kind == NodeKind.CHECKPOINT }
        return main.count { states[it.id] == NodeState.DONE } to main.size
    }
}

fun bloomEs(level: String) = when (level) {
    "REMEMBER" -> "Recordar"; "UNDERSTAND" -> "Comprender"; "APPLY" -> "Aplicar"
    "ANALYZE" -> "Analizar"; "EVALUATE" -> "Evaluar"; "CREATE" -> "Crear"; else -> level
}

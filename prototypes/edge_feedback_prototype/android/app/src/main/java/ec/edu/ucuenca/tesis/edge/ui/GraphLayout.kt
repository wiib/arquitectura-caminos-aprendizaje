package ec.edu.ucuenca.tesis.edge.ui

import ec.edu.ucuenca.tesis.edge.data.EdgeKind
import ec.edu.ucuenca.tesis.edge.data.LearningUnit
import ec.edu.ucuenca.tesis.edge.data.NodeKind

/** Posición de un nodo en el grafo: fila (de arriba abajo) y columna dentro de la fila. */
data class NodeSlot(val level: Int, val index: Int, val count: Int) {
    /** Centro horizontal como fracción del ancho (0–1). */
    val x: Float get() = (index + 0.5f) / count
}

/**
 * Disposición por capas del camino (de arriba abajo, como un sendero): cada nodo va una fila debajo del más bajo de
 * sus predecesores. Las aristas que salen de un refuerzo vuelven al nodo que lo originó, así que no cuentan para las
 * filas (si no, el grafo tendría un ciclo). Dentro de una fila, cada nodo queda bajo sus predecesores; a igual
 * posición, el refuerzo a la izquierda y el desafío a la derecha.
 */
object GraphLayout {
    fun layout(unit: LearningUnit): Map<String, NodeSlot> {
        val kinds = unit.nodes.associate { it.id to it.kind }
        val forward = unit.edges.filter { kinds[it.source] != NodeKind.REMEDIATION || it.kind != EdgeKind.PREREQUISITE }
        val level = mutableMapOf<String, Int>()
        val incoming = unit.nodes.associate { n -> n.id to forward.count { it.target == n.id } }.toMutableMap()
        val queue = ArrayDeque(unit.nodes.filter { incoming[it.id] == 0 }.map { it.id })
        queue.forEach { level[it] = 0 }
        while (queue.isNotEmpty()) {
            val id = queue.removeFirst()
            forward.filter { it.source == id }.forEach { e ->
                level[e.target] = maxOf(level[e.target] ?: 0, level.getValue(id) + 1)
                incoming[e.target] = incoming.getValue(e.target) - 1
                if (incoming[e.target] == 0) queue.addLast(e.target)
            }
        }
        // Nodos en un ciclo (no debería haberlos): al final, en el orden del archivo.
        var next = (level.values.maxOrNull() ?: -1) + 1
        unit.nodes.filter { it.id !in level }.forEach { level[it.id] = next++ }

        val slots = mutableMapOf<String, NodeSlot>()
        level.entries.groupBy({ it.value }, { it.key }).toSortedMap().forEach { (lv, ids) ->
            val ordered = ids.sortedWith(
                compareBy<String>({ id ->
                    val parents = forward.filter { it.target == id }.mapNotNull { slots[it.source]?.x }
                    if (parents.isEmpty()) unit.nodes.indexOfFirst { it.id == id }.toFloat() else parents.average().toFloat()
                }, { id ->
                    when (kinds[id]) { NodeKind.REMEDIATION -> 0; NodeKind.ACCELERATION -> 2; else -> 1 }
                }),
            )
            ordered.forEachIndexed { i, id -> slots[id] = NodeSlot(lv, i, ordered.size) }
        }
        return slots
    }
}

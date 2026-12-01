import type { LearningEdge, LearningNode } from '../api/types'
import { OPERATOR_LABELS } from '../domain/catalog'

export interface Point {
  x: number
  y: number
}

export interface LayoutOptions {
  layerGap?: number
  nodeGap?: number
}

/**
 * Separación entre capas y entre nodos de una misma capa. Debe superar el alto y el ancho de
 * `.flow-card` (screens.css); si no, las tarjetas se superponen y tapan las conexiones.
 */
export const DRAFT_SPACING = { layerGap: 150, nodeGap: 210 }
export const PLAN_SPACING = { layerGap: 170, nodeGap: 226 }

/** Alto del lienzo para leer las tarjetas casi a tamaño real; si excede el máximo, se reduce el zoom. */
export function graphHeight(positions: Record<string, Point>, layerGap: number): number {
  const lastLayer = Math.max(0, ...Object.values(positions).map((point) => point.y))
  return Math.min(920, Math.max(360, Math.round((lastLayer + layerGap) * 0.92 + 56)))
}

/** Etiqueta legible de la condición de una arista adaptativa (p. ej. "si dominio < 70%"). */
export function edgeConditionLabel(edge: LearningEdge): string {
  if (!edge.trigger_condition) return ''
  const { operator, mastery_value } = edge.trigger_condition
  return `si dominio ${OPERATOR_LABELS[operator]} ${Math.round(mastery_value * 100)}%`
}

/**
 * Asigna rangos (capas) a los nodos del DAG por camino más largo desde las raíces.
 * Los ciclos no deberían existir en un camino validado; si aparecen, los nodos restantes
 * se colocan en la última capa para no romper la vista.
 */
export function rankNodes(nodes: LearningNode[], edges: LearningEdge[]): Map<string, number> {
  const ids = nodes.map((node) => node.node_id)
  const rank = new Map<string, number>(ids.map((id) => [id, 0]))
  const indegree = new Map<string, number>(ids.map((id) => [id, 0]))

  for (const edge of edges) {
    if (indegree.has(edge.target_node_id)) {
      indegree.set(edge.target_node_id, (indegree.get(edge.target_node_id) ?? 0) + 1)
    }
  }

  const queue = ids.filter((id) => (indegree.get(id) ?? 0) === 0)
  const pending = new Map(indegree)
  const visited = new Set<string>()

  while (queue.length > 0) {
    const current = queue.shift() as string
    visited.add(current)
    for (const edge of edges) {
      if (edge.source_node_id !== current) continue
      const target = edge.target_node_id
      if (!rank.has(target)) continue
      rank.set(target, Math.max(rank.get(target) ?? 0, (rank.get(current) ?? 0) + 1))
      pending.set(target, (pending.get(target) ?? 0) - 1)
      if ((pending.get(target) ?? 0) === 0 && !visited.has(target)) queue.push(target)
    }
  }

  const maxRank = Math.max(0, ...Array.from(rank.values()))
  for (const id of ids) {
    if (!visited.has(id)) rank.set(id, maxRank + 1)
  }

  return rank
}

/**
 * Orden de lectura del camino para «Anterior» y «Siguiente»: por capa (entrada primero) y, dentro de una capa, en
 * el orden en que vienen los nodos.
 */
export function readingOrder(nodes: LearningNode[], edges: LearningEdge[]): string[] {
  const rank = rankNodes(nodes, edges)
  return nodes
    .map((node, index) => ({ id: node.node_id, rank: rank.get(node.node_id) ?? 0, index }))
    .sort((a, b) => a.rank - b.rank || a.index - b.index)
    .map((entry) => entry.id)
}

/** Posiciones de los nodos en capas verticales (entrada arriba → salida abajo). */
export function layoutGraph(
  nodes: LearningNode[],
  edges: LearningEdge[],
  options: LayoutOptions = {},
): Record<string, Point> {
  const layerGap = options.layerGap ?? DRAFT_SPACING.layerGap
  const nodeGap = options.nodeGap ?? DRAFT_SPACING.nodeGap
  const rank = rankNodes(nodes, edges)
  const byRank = new Map<number, string[]>()
  for (const node of nodes) {
    const value = rank.get(node.node_id) ?? 0
    const group = byRank.get(value) ?? []
    group.push(node.node_id)
    byRank.set(value, group)
  }

  const positions: Record<string, Point> = {}
  for (const [value, group] of byRank.entries()) {
    group.forEach((id, index) => {
      positions[id] = {
        x: (index - (group.length - 1) / 2) * nodeGap,
        y: value * layerGap,
      }
    })
  }
  return positions
}

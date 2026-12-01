import { describe, expect, it } from 'vitest'

import { DRAFT_SPACING, PLAN_SPACING, edgeConditionLabel, graphHeight, layoutGraph, rankNodes } from './graph'
import { makeBundle, makeNode } from '../test/factories'

describe('layoutGraph', () => {
  const bundle = makeBundle()

  it('coloca el nodo estándar en la primera capa y las ramas en la segunda', () => {
    const rank = rankNodes(bundle.nodes, bundle.edges)
    expect(rank.get('node_standard')).toBe(0)
    expect(rank.get('node_remediation')).toBe(1)
    expect(rank.get('node_acceleration')).toBe(1)
  })

  it('separa las ramas en el mismo nivel sin superponerlas', () => {
    const positions = layoutGraph(bundle.nodes, bundle.edges)
    expect(positions.node_standard.y).toBeLessThan(positions.node_remediation.y)
    expect(positions.node_remediation.y).toBe(positions.node_acceleration.y)
    expect(positions.node_remediation.x).not.toBe(positions.node_acceleration.x)
  })

  it('deja espacio para el ancho completo de las tarjetas en cada modo', () => {
    const draft = layoutGraph(bundle.nodes, bundle.edges)
    expect(Math.abs(draft.node_remediation.x - draft.node_acceleration.x)).toBeGreaterThan(190)

    const plan = layoutGraph(bundle.nodes, bundle.edges, PLAN_SPACING)
    expect(Math.abs(plan.node_remediation.x - plan.node_acceleration.x)).toBeGreaterThan(208)
  })

  it('ajusta el alto del lienzo al camino dentro de sus límites', () => {
    const point = (y: number) => ({ x: 0, y })
    expect(graphHeight({ a: point(0) }, DRAFT_SPACING.layerGap)).toBe(360)
    expect(graphHeight({ a: point(450) }, DRAFT_SPACING.layerGap)).toBe(608)
    expect(graphHeight({ a: point(3000) }, DRAFT_SPACING.layerGap)).toBe(920)
  })

  it('trata un nodo aislado como raíz del camino', () => {
    const nodes = [...bundle.nodes, makeNode({ node_id: 'node_orphan', title: 'Nodo suelto' })]
    const rank = rankNodes(nodes, bundle.edges)
    expect(rank.get('node_orphan')).toBe(0)
  })

  it('ubica en la última capa los nodos de un ciclo no alcanzable', () => {
    const nodes = [makeNode({ node_id: 'node_a' }), makeNode({ node_id: 'node_b' })]
    const edges = [
      { source_node_id: 'node_a', target_node_id: 'node_b', edge_type: 'PREREQUISITE' as const },
      { source_node_id: 'node_b', target_node_id: 'node_a', edge_type: 'PREREQUISITE' as const },
    ]
    const rank = rankNodes(nodes, edges)
    expect(rank.get('node_a')).toBe(1)
    expect(rank.get('node_b')).toBe(1)
  })

  it('etiqueta las condiciones adaptativas en lenguaje docente', () => {
    expect(edgeConditionLabel(bundle.edges[0])).toBe('si dominio < 70%')
    expect(edgeConditionLabel(bundle.edges[1])).toBe('si dominio ≥ 90%')
    expect(edgeConditionLabel({ source_node_id: 'a', target_node_id: 'b', edge_type: 'PREREQUISITE' })).toBe('')
  })
})

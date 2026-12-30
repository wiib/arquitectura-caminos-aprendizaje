import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { makeBundle, makePlanSkeleton, makeSkeletonNode } from '../test/factories'
import { planToBundle } from '../utils/planGraph'
import { PathGraph, buildEdges } from './PathGraph'

describe('PathGraph', () => {
  it('expone puntos de anclaje en cada nodo para que React Flow pueda trazar las aristas', () => {
    const bundle = makeBundle()
    const { container } = render(
      <PathGraph bundle={bundle} selectedNodeId="node_standard" onSelectNode={vi.fn()} />,
    )

    // Sin `Handle` en los nodos propios, React Flow no tiene dónde anclar las conexiones
    // y el grafo se ve como tarjetas sueltas. jsdom no calcula medidas, así que las
    // aristas solo se dibujan en el navegador; aquí se comprueban los anclajes y el mapeo.
    expect(container.querySelectorAll('.react-flow__node').length).toBe(bundle.nodes.length)
    expect(container.querySelectorAll('.react-flow__handle').length).toBe(bundle.nodes.length * 2)
  })

  it('mapea cada arista del camino a sus nodos de origen y destino', () => {
    const bundle = makeBundle()
    const edges = buildEdges(bundle.edges)
    const nodeIds = new Set(bundle.nodes.map((node) => node.node_id))

    expect(edges).toHaveLength(bundle.edges.length)
    edges.forEach((edge, index) => {
      expect(edge.source).toBe(bundle.edges[index].source_node_id)
      expect(edge.target).toBe(bundle.edges[index].target_node_id)
      expect(nodeIds.has(edge.source)).toBe(true)
      expect(nodeIds.has(edge.target)).toBe(true)
    })
  })

  it('no rotula las conexiones secuenciales, que explica la leyenda', () => {
    const [prerequisite] = buildEdges([
      { source_node_id: 'a', target_node_id: 'b', edge_type: 'PREREQUISITE' },
    ])
    expect(prerequisite.label).toBeUndefined()
  })

  it('etiqueta las aristas adaptativas como conexiones no secuenciales', () => {
    const bundle = makeBundle()
    const [remediation, acceleration] = buildEdges(bundle.edges)

    expect(remediation.label).toBe('si dominio < 70%')
    expect(remediation.animated).toBe(true)
    expect(acceleration.label).toBe('si dominio ≥ 90%')
    expect(acceleration.style?.strokeDasharray).toBe('6 4')
  })
})

describe('PathGraph en modo planificación', () => {
  it('no muestra avisos de contenido ni de video para la estructura planificada', () => {
    const plan = makePlanSkeleton({
      nodes: [
        makeSkeletonNode({
          planned_artifacts: [
            {
              artifact_id: 'art_01_01',
              artifact_type: 'VIDEO_LESSON',
              purpose: 'Planificar un video breve sobre la igualdad.',
            },
          ],
        }),
      ],
      edges: [],
    })

    const { container, queryByText } = render(
      <PathGraph bundle={planToBundle(plan)} selectedNodeId="node_01" onSelectNode={vi.fn()} mode="plan" />,
    )

    expect(container.querySelectorAll('.react-flow__node').length).toBe(1)
    expect(queryByText(/video pendiente/i)).toBeNull()
    expect(queryByText(/editado/i)).toBeNull()
  })

  it('cada nodo es un botón que se elige con el teclado (FR-D1)', () => {
    const bundle = makeBundle()
    const onSelect = vi.fn()
    const { container } = render(
      <PathGraph bundle={bundle} selectedNodeId={bundle.nodes[0].node_id} onSelectNode={onSelect} />,
    )

    expect(screen.getByRole('group', { name: /Elija un nodo para ver su detalle/ })).toBeInTheDocument()
    // jsdom no mide los nodos y React Flow los deja ocultos hasta medirlos, sin nombre accesible: se buscan por su
    // etiqueta. En el navegador son botones con nombre.
    const card = (title: string) => container.querySelector(`[role="button"][aria-label="${title}: ver detalle"]`)
    const target = bundle.nodes[1]
    const button = card(target.title) as HTMLElement
    expect(button).toHaveAttribute('tabindex', '0')
    expect(button).toHaveAttribute('aria-pressed', 'false')
    expect(card(bundle.nodes[0].title)).toHaveAttribute('aria-pressed', 'true')

    fireEvent.keyDown(button, { key: 'Enter' })
    fireEvent.keyDown(button, { key: ' ' })
    expect(onSelect).toHaveBeenNthCalledWith(1, target.node_id)
    expect(onSelect).toHaveBeenNthCalledWith(2, target.node_id)
  })
})

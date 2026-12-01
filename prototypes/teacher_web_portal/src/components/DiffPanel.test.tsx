import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { BundleDiff, DraftVersionDiff } from '../api/types'
import { describeChanges } from './DiffPanel'

vi.mock('../api/client', () => ({
  api: { getDraftDiff: vi.fn() },
  ApiError: class ApiError extends Error {},
}))

import { api } from '../api/client'
import { DiffPanel } from './DiffPanel'

const NODES = [
  { node_id: 'node_01_concept', title: 'Balanza e Igualdad' },
  { node_id: 'node_02_practice', title: 'Despeje de Ecuaciones Lineales' },
]

function emptyDiff(overrides: Partial<BundleDiff> = {}): BundleDiff {
  return {
    is_empty: true,
    nodes_added: [],
    nodes_removed: [],
    nodes_modified: [],
    artifacts_added: [],
    artifacts_removed: [],
    artifacts_modified: [],
    edges_added: [],
    edges_removed: [],
    ...overrides,
  }
}

function diffResponse(changes: BundleDiff, isInitial = false): DraftVersionDiff {
  return {
    from: isInitial
      ? null
      : { revision: 1, bundle_version: 1, status: 'PENDING_REVIEW', reason: 'creación', saved_at: '2026-02-01T10:00:00Z' },
    to: { revision: 2, bundle_version: 2, status: 'PENDING_REVIEW', reason: 'versión vigente', saved_at: '2026-02-01T11:00:00Z' },
    changes,
    is_initial: isInitial,
  }
}

describe('describeChanges', () => {
  it('no describe nada cuando el camino no cambió', () => {
    expect(describeChanges(emptyDiff(), new Map())).toEqual([])
  })

  it('redacta cambios de nodos, recursos y conexiones sin jerga técnica', () => {
    const titles = new Map(NODES.map((node) => [node.node_id, node.title]))
    const lines = describeChanges(
      emptyDiff({
        is_empty: false,
        nodes_added: [{ node_id: 'node_03_new', title: 'Repaso de fracciones' }],
        nodes_removed: [{ node_id: 'node_09_old', title: 'Contenido retirado' }],
        nodes_modified: [{ node_id: 'node_01_concept', title: 'Balanza e Igualdad', fields: ['title', 'mastery_threshold'] }],
        artifacts_modified: [
          {
            artifact_id: 'art_02_quiz',
            node_id: 'node_02_practice',
            artifact_type: 'FORMATIVE_ASSESSMENT',
            fields: ['text_content', 'hints'],
          },
        ],
        artifacts_added: [{ artifact_id: 'art_nuevo', node_id: 'node_02_practice', artifact_type: 'WORKED_EXAMPLE' }],
        artifacts_removed: [{ artifact_id: 'art_viejo', node_id: 'node_01_concept', artifact_type: 'CONTEXTUAL_ANALOGY' }],
        edges_removed: [{ source_node_id: 'node_01_concept', target_node_id: 'node_02_practice', edge_type: 'PREREQUISITE' }],
      }),
      titles,
    )

    expect(lines).toEqual([
      'Se añadió el paso «Repaso de fracciones».',
      'Se quitó el paso «Contenido retirado».',
      'En el paso «Balanza e Igualdad» cambió el título y la nota mínima para avanzar.',
      'Se añadió «Ejemplo resuelto» en el paso «Despeje de Ecuaciones Lineales».',
      'Se quitó «Analogía» del paso «Balanza e Igualdad».',
      'En «Evaluación» del paso «Despeje de Ecuaciones Lineales» cambió el texto y las pistas.',
      'Se quitó una conexión de «Balanza e Igualdad» hacia «Despeje de Ecuaciones Lineales».',
    ])
  })
})

describe('DiffPanel', () => {
  beforeEach(() => {
    vi.mocked(api.getDraftDiff).mockResolvedValue(diffResponse(emptyDiff()))
  })

  afterEach(() => vi.clearAllMocks())

  it('muestra los cambios de la versión vigente', async () => {
    vi.mocked(api.getDraftDiff).mockResolvedValue(
      diffResponse(
        emptyDiff({
          is_empty: false,
          nodes_modified: [{ node_id: 'node_02_practice', title: 'Despeje de Ecuaciones Lineales', fields: ['title'] }],
        }),
      ),
    )

    render(<DiffPanel draftId="draft-1" revision={2} nodes={NODES} />)

    expect(await screen.findByRole('heading', { name: 'Cambios de esta versión' })).toBeInTheDocument()
    expect(
      screen.getByText('En el paso «Despeje de Ecuaciones Lineales» cambió el título.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Respecto de la versión 1')).toBeInTheDocument()
  })

  it('avisa cuando el camino todavía no cambió', async () => {
    render(<DiffPanel draftId="draft-1" revision={1} nodes={NODES} />)

    expect(await screen.findByText(/El camino sigue igual que en la versión anterior/)).toBeInTheDocument()
  })

  it('avisa cuando no se pueden cargar los cambios', async () => {
    vi.mocked(api.getDraftDiff).mockRejectedValue(new Error('sin red'))

    render(<DiffPanel draftId="draft-1" revision={2} nodes={NODES} />)

    expect(await screen.findByText('No se pudieron cargar los cambios de esta versión.')).toBeInTheDocument()
  })

  it('nombra las partes que cambiaron en un recurso por bloques', () => {
    const changes = emptyDiff()
    changes.is_empty = false
    changes.artifacts_modified = [
      {
        artifact_id: 'art_worked',
        node_id: 'node_standard',
        artifact_type: 'WORKED_EXAMPLE',
        fields: ['text_content', 'hints', 'blocks'],
        blocks: { added: ['art_worked_b05'], removed: ['art_worked_b04'], modified: ['art_worked_b01'], reordered: false },
      },
    ]
    const labels = new Map([
      ['art_worked_b01', 'Enunciado del problema'],
      ['art_worked_b05', 'Resumen'],
    ])

    expect(describeChanges(changes, new Map([['node_standard', 'Ecuaciones']]), labels)).toEqual([
      'En «Ejemplo resuelto» del paso «Ecuaciones»: cambió «Enunciado del problema»; se añadió «Resumen»; se quitó una parte. También cambió las pistas.',
    ])
  })
})

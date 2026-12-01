import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { BundleDiff, PathUpdateNotice } from '../api/types'
import { makeDraftSummary } from '../test/factories'
import { renderRoutes } from '../test/render'
import { PathUpdates, describeChanges } from './PathUpdates'

vi.mock('../api/client', () => ({
  api: {
    listPathUpdates: vi.fn(),
    acceptPathUpdate: vi.fn(),
    rejectPathUpdate: vi.fn(),
  },
  ApiClient: class {},
  ApiError: class ApiError extends Error {
    status = 500
    reasons: string[] = []
  },
}))

import { api } from '../api/client'

const EMPTY: BundleDiff = {
  is_empty: true, nodes_added: [], nodes_removed: [], nodes_modified: [], artifacts_added: [], artifacts_removed: [],
  artifacts_modified: [], edges_added: [], edges_removed: [],
}

function notice(overrides: Partial<PathUpdateNotice> = {}): PathUpdateNotice {
  return {
    kind: 'PATH_UPDATE',
    bundle_id: 'b1',
    title: 'Ecuaciones en Q',
    current_version: 1,
    new_version: 2,
    courses: [{ course_id: 'c1', name: '9no A' }],
    changes: { ...EMPTY, is_empty: false, nodes_modified: [{ node_id: 'n1', title: 'Propiedades de la igualdad' }] },
    published_at: '2026-11-17T10:00:00Z',
    ...overrides,
  }
}

function renderUpdates() {
  return renderRoutes(
    [
      <Route key="p" path="/" element={<PathUpdates />} />,
      <Route key="b" path="/borradores/:draftId" element={<p>copia abierta</p>} />,
    ],
    '/',
  )
}

describe('PathUpdates', () => {
  afterEach(() => vi.restoreAllMocks())

  it('no muestra nada sin avisos', async () => {
    vi.mocked(api.listPathUpdates).mockResolvedValue([])
    renderUpdates()
    await waitFor(() => expect(api.listPathUpdates).toHaveBeenCalled())
    expect(screen.queryByText('Actualizaciones de caminos que usa')).not.toBeInTheDocument()
  })

  it('describe la versión nueva y acepta la actualización', async () => {
    const user = userEvent.setup()
    vi.mocked(api.listPathUpdates).mockResolvedValueOnce([notice()]).mockResolvedValueOnce([])
    vi.mocked(api.acceptPathUpdate).mockResolvedValue([])
    renderUpdates()

    const card = await screen.findByRole('article', { name: 'Ecuaciones en Q' })
    expect(within(card).getByText(/publicó la versión 2\. Sus cursos usan la versión 1: 9no A/)).toBeInTheDocument()
    expect(within(card).getByText('1 paso modificado: Propiedades de la igualdad')).toBeInTheDocument()
    await user.click(within(card).getByRole('button', { name: 'Aceptar actualización' }))

    await waitFor(() => expect(api.acceptPathUpdate).toHaveBeenCalledWith('b1'))
    await waitFor(() => expect(screen.queryByRole('article', { name: 'Ecuaciones en Q' })).not.toBeInTheDocument())
  })

  it('mantener mi versión crea la copia y la abre', async () => {
    const user = userEvent.setup()
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    vi.mocked(api.listPathUpdates).mockResolvedValue([notice()])
    vi.mocked(api.rejectPathUpdate).mockResolvedValue(makeDraftSummary({ draft_id: 'copia' }))
    renderUpdates()

    const card = await screen.findByRole('article', { name: 'Ecuaciones en Q' })
    await user.click(within(card).getByRole('button', { name: 'Mantener mi versión' }))

    await waitFor(() => expect(api.rejectPathUpdate).toHaveBeenCalledWith('b1'))
    expect(await screen.findByText('copia abierta')).toBeInTheDocument()
  })
})

describe('describeChanges', () => {
  it('avisa cuando el contenido no cambió', () => {
    expect(describeChanges(EMPTY)).toEqual(['El contenido no cambió; el autor solo volvió a publicarlo.'])
  })

  it('resume pasos, recursos y conexiones en palabras', () => {
    const lines = describeChanges({
      ...EMPTY,
      is_empty: false,
      nodes_added: [{ node_id: 'n9', title: 'Refuerzo' }],
      artifacts_modified: [
        { artifact_id: 'a1', node_id: 'n1', node_title: 'Paso 1', artifact_type: 'WORKED_EXAMPLE', fields: ['content_payload'] },
      ] as never,
      edges_removed: [{ source_node_id: 'n1', target_node_id: 'n2', edge_type: 'PREREQUISITE' }],
    })
    expect(lines).toEqual([
      '1 paso nuevo: Refuerzo',
      '1 recurso con cambios',
      'Cambió el orden o las conexiones entre los pasos',
    ])
  })
})

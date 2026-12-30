import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { makeDraftSummary } from '../test/factories'
import { renderRoutes } from '../test/render'
import { InboxScreen } from './InboxScreen'

vi.mock('../api/client', () => ({
  api: {
    listSkills: vi.fn(),
    getSkill: vi.fn(),
    generateLearningPath: vi.fn(),
    listDrafts: vi.fn(),
    getDraft: vi.fn(),
    reviewDraft: vi.fn(),
    updateBundle: vi.fn(),
    regenerateDraft: vi.fn(),
    uploadMaterial: vi.fn(),
    listMaterials: vi.fn(),
    attachMaterial: vi.fn(),
    createVideoLesson: vi.fn(),
    fetchVideoBriefMarkdown: vi.fn(),
    bundleDownloadUrl: vi.fn(() => '/descarga'),
  },
  ApiClient: class {},
  ApiError: class ApiError extends Error {
    status: number
    reasons: string[]
    constructor(status: number, message: string, reasons: string[] = []) {
      super(message)
      this.status = status
      this.reasons = reasons
    }
  },
}))

import { api } from '../api/client'

function renderInbox() {
  return renderRoutes(<Route path="/borradores" element={<InboxScreen />} />, '/borradores')
}

describe('InboxScreen (D-06: bandeja de borradores)', () => {
  beforeEach(() => {
    vi.mocked(api.listDrafts).mockResolvedValue([
      makeDraftSummary({ draft_id: 'draft-1', title: 'Ecuaciones de primer grado', status: 'PENDING_REVIEW' }),
      makeDraftSummary({
        draft_id: 'draft-2',
        title: 'Sistemas de ecuaciones lineales',
        status: 'CHANGES_REQUESTED',
        subject: 'PHYSICS',
      }),
    ])
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('lista todos los borradores con enlace a su revisión', async () => {
    renderInbox()

    expect(await screen.findByRole('link', { name: 'Ecuaciones de primer grado' })).toHaveAttribute(
      'href',
      '/borradores/draft-1',
    )
    expect(screen.getByRole('link', { name: 'Sistemas de ecuaciones lineales' })).toHaveAttribute(
      'href',
      '/borradores/draft-2',
    )
    expect(screen.getAllByText('Pendiente de revisión').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Cambios solicitados').length).toBeGreaterThan(0)
  })

  it('filtra por texto de búsqueda en el título', async () => {
    const user = userEvent.setup()
    renderInbox()
    await screen.findByRole('link', { name: 'Ecuaciones de primer grado' })

    await user.type(screen.getByLabelText('Buscar'), 'sistemas')

    await waitFor(() =>
      expect(screen.queryByRole('link', { name: 'Ecuaciones de primer grado' })).not.toBeInTheDocument(),
    )
    expect(screen.getByRole('link', { name: 'Sistemas de ecuaciones lineales' })).toBeInTheDocument()
  })

  it('filtra por área', async () => {
    const user = userEvent.setup()
    renderInbox()
    await screen.findByRole('link', { name: 'Ecuaciones de primer grado' })

    await user.selectOptions(screen.getByLabelText('Área'), 'PHYSICS')

    await waitFor(() =>
      expect(screen.queryByRole('link', { name: 'Ecuaciones de primer grado' })).not.toBeInTheDocument(),
    )
    expect(screen.getByRole('link', { name: 'Sistemas de ecuaciones lineales' })).toBeInTheDocument()
  })

  it('avisa cuando ningún borrador coincide con los filtros', async () => {
    const user = userEvent.setup()
    renderInbox()
    await screen.findByRole('link', { name: 'Ecuaciones de primer grado' })

    await user.selectOptions(screen.getByLabelText('Estado'), 'REJECTED')

    expect(await screen.findByText('No hay borradores con estos filtros')).toBeInTheDocument()
    expect(screen.getByText('Ajuste los filtros de búsqueda.')).toBeInTheDocument()
  })

  it('invita a generar el primer camino cuando la bandeja está vacía', async () => {
    vi.mocked(api.listDrafts).mockResolvedValue([])
    renderInbox()

    expect(await screen.findByText('No hay borradores con estos filtros')).toBeInTheDocument()
    expect(screen.getByText('Genere su primer camino de aprendizaje para verlo aquí.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Crear camino de aprendizaje' })).toHaveAttribute('href', '/generar')
  })
})

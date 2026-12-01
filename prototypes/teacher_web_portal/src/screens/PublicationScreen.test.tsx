import { screen } from '@testing-library/react'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { makeDraftSummary } from '../test/factories'
import { renderRoutes } from '../test/render'
import { PublicationScreen } from './PublicationScreen'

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
    bundleDownloadUrl: vi.fn((bundleId: string, version: number) => `/api/v1/curriculum/bundles/${bundleId}/download?version=${version}`),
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

function renderPublication() {
  return renderRoutes(<Route path="/publicacion" element={<PublicationScreen />} />, '/publicacion')
}

describe('PublicationScreen (D-11: publicación)', () => {
  beforeEach(() => {
    vi.mocked(api.listDrafts).mockResolvedValue([
      makeDraftSummary({
        draft_id: 'draft-aprobado',
        status: 'APPROVED',
        title: 'Ecuaciones de primer grado',
        version: 2,
        published_sha256: 'c'.repeat(64),
        last_decision: {
          reviewer_id: 'docente.demo',
          action: 'APPROVE',
          comment: null,
          target_node_id: null,
          target_artifact_id: null,
          decided_at: '2026-02-02T10:00:00Z',
        },
      }),
      makeDraftSummary({
        draft_id: 'draft-pendiente',
        status: 'PENDING_REVIEW',
        title: 'Sistemas de ecuaciones',
      }),
    ])
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('publica los caminos aprobados con su huella y su enlace de descarga', async () => {
    renderPublication()

    expect(await screen.findByRole('heading', { level: 2, name: 'Ecuaciones de primer grado' })).toBeInTheDocument()
    expect(screen.getByText(/c{20}…/)).toBeInTheDocument()
    expect(screen.getByText(/docente\.demo · Aprobado/)).toBeInTheDocument()

    const download = screen.getByRole('link', { name: 'Descargar paquete offline' })
    expect(download).toHaveAttribute(
      'href',
      '/api/v1/curriculum/bundles/bundle-1111-2222-3333-444455556666/download?version=2',
    )
  })

  it('avisa de los caminos que todavía no están publicados', async () => {
    renderPublication()

    expect(await screen.findByText(/1 camino\(s\) aún no publicado\(s\)/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Sistemas de ecuaciones' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { level: 2, name: 'Sistemas de ecuaciones' })).not.toBeInTheDocument()
  })

  it('explica cómo se distribuye el paquete y su verificación de integridad', async () => {
    renderPublication()
    await screen.findByRole('heading', { level: 2, name: 'Cómo se distribuye' })
    expect(screen.getByText(/sincronización descendente/i)).toBeInTheDocument()
    expect(screen.getAllByText(/no fue alterado/i).length).toBeGreaterThan(0)
  })

  it('invita a revisar los borradores cuando no hay caminos publicados', async () => {
    vi.mocked(api.listDrafts).mockResolvedValue([
      makeDraftSummary({ draft_id: 'draft-pendiente', status: 'PENDING_REVIEW', title: 'Sistemas de ecuaciones' }),
    ])

    renderPublication()

    expect(await screen.findByText('Todavía no hay caminos publicados')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ver mis borradores' })).toHaveAttribute('href', '/borradores')
  })
})

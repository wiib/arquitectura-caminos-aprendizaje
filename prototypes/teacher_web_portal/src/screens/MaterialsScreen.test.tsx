import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { makeDraft, makeDraftSummary, makeMaterial } from '../test/factories'
import { renderRoutes } from '../test/render'
import { MaterialsScreen } from './MaterialsScreen'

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

function renderMaterials() {
  return renderRoutes(<Route path="/materiales" element={<MaterialsScreen />} />, '/materiales')
}

describe('MaterialsScreen (D-10: biblioteca de material)', () => {
  beforeEach(() => {
    vi.mocked(api.listMaterials).mockResolvedValue([])
    vi.mocked(api.listDrafts).mockResolvedValue([
      makeDraftSummary({ title: 'Ecuaciones de primer grado' }),
    ])
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft())
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('sube material de referencia y lo muestra en la biblioteca', async () => {
    const user = userEvent.setup()
    vi.mocked(api.uploadMaterial).mockResolvedValue(makeMaterial({ filename: 'guia-docente.pdf' }))

    renderMaterials()
    await screen.findByText('Subir material')

    await user.upload(
      screen.getByLabelText('Seleccionar archivo'),
      new File(['contenido'], 'guia-docente.pdf', { type: 'application/pdf' }),
    )

    await waitFor(() => expect(api.uploadMaterial).toHaveBeenCalledTimes(1))
    const payload = vi.mocked(api.uploadMaterial).mock.calls[0][0]
    expect(payload.role).toBe('REFERENCE')
    expect(payload.file.name).toBe('guia-docente.pdf')
    expect(payload.draft_id).toBeUndefined()

    await waitFor(() => expect(screen.getAllByText('guia-docente.pdf').length).toBeGreaterThan(0))
    expect(api.listMaterials).toHaveBeenCalledWith({ role: 'REFERENCE' })
  })

  it('lista el material ya subido con su tipo, tamaño y huella', async () => {
    vi.mocked(api.listMaterials).mockResolvedValue([
      makeMaterial({ filename: 'texto-ministerio.pdf', description: 'Capítulo 3', size_bytes: 2048 }),
    ])

    renderMaterials()

    expect(await screen.findByText('texto-ministerio.pdf')).toBeInTheDocument()
    expect(screen.getByText('Capítulo 3')).toBeInTheDocument()
    expect(screen.getByText('2.0 KB')).toBeInTheDocument()
    expect(screen.getByText('No adjuntado')).toBeInTheDocument()
  })

  it('exige elegir camino y recurso antes de subir material definitivo', async () => {
    const user = userEvent.setup()
    renderMaterials()
    await screen.findByText('Subir material')

    await user.click(screen.getByRole('button', { name: 'Material definitivo' }))
    await user.upload(
      screen.getByLabelText('Seleccionar archivo'),
      new File(['video'], 'clase.mp4', { type: 'video/mp4' }),
    )

    expect(await screen.findByText('Falta elegir el destino')).toBeInTheDocument()
    expect(api.uploadMaterial).not.toHaveBeenCalled()
  })

  it('ofrece los recursos del camino elegido y adjunta el material definitivo', async () => {
    const user = userEvent.setup()
    vi.mocked(api.uploadMaterial).mockResolvedValue(
      makeMaterial({ role: 'FINAL', kind: 'VIDEO', filename: 'clase.mp4', draft_id: 'draft-1' }),
    )

    renderMaterials()
    await screen.findByText('Subir material')

    await user.click(screen.getByRole('button', { name: 'Material definitivo' }))
    await user.selectOptions(screen.getByLabelText('Camino de destino'), 'draft-1')

    // Los recursos del camino se cargan al elegirlo.
    expect(await screen.findByRole('option', { name: /Ecuaciones de primer grado · Explicación/ })).toBeInTheDocument()

    await user.selectOptions(screen.getByLabelText('Recurso a reemplazar'), 'art_explain')
    await user.upload(
      screen.getByLabelText('Seleccionar archivo'),
      new File(['video'], 'clase.mp4', { type: 'video/mp4' }),
    )

    await waitFor(() => expect(api.uploadMaterial).toHaveBeenCalledTimes(1))
    const payload = vi.mocked(api.uploadMaterial).mock.calls[0][0]
    expect(payload.role).toBe('FINAL')
    expect(payload.draft_id).toBe('draft-1')
    expect(payload.target_artifact_id).toBe('art_explain')
    expect(payload.target_node_id).toBe('node_standard')
  })

  it('avisa cuando el archivo supera el tamaño máximo permitido', async () => {
    const user = userEvent.setup()
    renderMaterials()
    await screen.findByText('Subir material')

    const huge = new File(['x'], 'enorme.pdf', { type: 'application/pdf' })
    Object.defineProperty(huge, 'size', { value: 200 * 1024 * 1024 })

    await user.upload(screen.getByLabelText('Seleccionar archivo'), huge)

    expect(await screen.findByText('El archivo es demasiado grande')).toBeInTheDocument()
    expect(api.uploadMaterial).not.toHaveBeenCalled()
  })
})

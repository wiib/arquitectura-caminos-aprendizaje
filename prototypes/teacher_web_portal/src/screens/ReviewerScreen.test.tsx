import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  makeBlockArtifact,
  makeBundle,
  makeDraft,
  makeDraftSummary,
  makeImageSlotArtifact,
  makeMediaItem,
  makeNode,
  makeVideoArtifact,
} from '../test/factories'
import { signIn, signOut } from '../state/session'
import { renderRoutes } from '../test/render'
import { ReviewerScreen } from './ReviewerScreen'

vi.mock('../api/client', () => ({
  api: {
    listSkills: vi.fn(),
    getSkill: vi.fn(),
    generateLearningPath: vi.fn(),
    listDrafts: vi.fn(),
    getDraft: vi.fn(),
    listDraftVersions: vi.fn(),
    getDraftVersion: vi.fn(),
    getDraftDiff: vi.fn(),
    reviewDraft: vi.fn(),
    updateBundle: vi.fn(),
    regenerateDraft: vi.fn(),
    uploadMaterial: vi.fn(),
    listMaterials: vi.fn(),
    attachMaterial: vi.fn(),
    createVideoLesson: vi.fn(),
    fetchVideoBriefMarkdown: vi.fn(),
    bundleDownloadUrl: vi.fn(() => '/descarga'),
    listDraftMedia: vi.fn(),
    fetchMediaFile: vi.fn(),
    fetchMaterialFile: vi.fn(),
    generateImage: vi.fn(),
    createNewVersion: vi.fn(),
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

// El grafo usa React Flow; para las pruebas de interacción se sustituye por un marcador.
vi.mock('../components/PathGraph', () => ({ PathGraph: () => null }))

import { api, ApiError } from '../api/client'

function renderReviewer() {
  return renderRoutes(<Route path="/borradores/:draftId" element={<ReviewerScreen />} />, '/borradores/draft-1')
}

describe('ReviewerScreen', () => {
  beforeEach(() => {
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft())
    vi.mocked(api.listMaterials).mockResolvedValue([])
    vi.mocked(api.listDraftMedia).mockResolvedValue([])
    vi.mocked(api.fetchMaterialFile).mockResolvedValue(new Blob(['mp4'], { type: 'video/mp4' }))
    vi.mocked(api.getDraftDiff).mockResolvedValue({
      from: null,
      to: { revision: 1, bundle_version: 1, status: 'PENDING_REVIEW', reason: 'versión vigente', saved_at: '2026-02-01T10:00:00Z' },
      changes: {
        is_empty: true,
        nodes_added: [],
        nodes_removed: [],
        nodes_modified: [],
        artifacts_added: [],
        artifacts_removed: [],
        artifacts_modified: [],
        edges_added: [],
        edges_removed: [],
      },
      is_initial: true,
    })
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('muestra los espacios de imagen del recurso, la imagen por revisar y las imágenes sin espacio', async () => {
    const user = userEvent.setup()
    const draft = makeDraft({
      bundle: makeBundle({
        nodes: [makeNode({ node_id: 'node_a', title: 'Igualdad', artifacts: [makeImageSlotArtifact({ asset_id: 'img_0001' })] })],
        edges: [],
      }),
    })
    vi.mocked(api.getDraft).mockResolvedValue(draft)
    vi.mocked(api.listDraftMedia).mockResolvedValue([
      makeMediaItem(),
      makeMediaItem({ asset_id: 'img_9', status: 'ACCEPTED', origin: 'TEACHER_MANUAL', placed_block_id: null, unplaced: true }),
    ])
    vi.mocked(api.fetchMediaFile).mockResolvedValue(new Blob(['png'], { type: 'image/png' }))
    vi.mocked(api.generateImage).mockResolvedValue(makeMediaItem({ asset_id: 'img_0002' }))
    renderReviewer()

    const slots = await screen.findByRole('region', { name: 'Imágenes del recurso' })
    expect(await within(slots).findByText('Por revisar')).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Imágenes sin espacio' })).toBeInTheDocument()
    expect(screen.getByRole('figure', { name: 'Balanza en equilibrio' })).toHaveTextContent('Imagen por revisar')
    expect(api.fetchMediaFile).toHaveBeenCalledWith('draft-1', 'img_0001')

    await user.click(within(slots).getByRole('button', { name: 'Generar otra' }))
    expect(api.generateImage).toHaveBeenCalledWith('draft-1', 'art_analogy_b02')
    await waitFor(() => expect(api.getDraft).toHaveBeenCalledTimes(2))
  })

  it('el autor crea una versión nueva de un camino aprobado (ADR-019)', async () => {
    const user = userEvent.setup()
    signIn('docente.demo', 'DOCENTE')
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft({ status: 'APPROVED' }))
    vi.mocked(api.createNewVersion).mockResolvedValue(makeDraftSummary({ draft_id: 'draft-2', version: 2 }))
    try {
      renderReviewer()
      // Está en la cabecera y en «Siguientes pasos» (FR-D4): cualquiera de los dos crea la versión.
      await user.click((await screen.findAllByRole('button', { name: 'Crear nueva versión' }))[0])
      await waitFor(() => expect(api.createNewVersion).toHaveBeenCalledWith('draft-1'))
      expect(await screen.findByText('Versión 2 en borrador')).toBeInTheDocument()
    } finally {
      signOut()
    }
  })

  it('solo el autor ve «Crear nueva versión»', async () => {
    signIn('otro.docente', 'DOCENTE')
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft({ status: 'APPROVED' }))
    try {
      renderReviewer()
      expect((await screen.findAllByText('Descargar paquete offline')).length).toBeGreaterThan(0)
      expect(screen.queryByRole('button', { name: 'Crear nueva versión' })).not.toBeInTheDocument()
    } finally {
      signOut()
    }
  })

  it('rehace la guía de una lección de video con 30 segundos sin añadir otro video (ADR-021)', async () => {
    const user = userEvent.setup()
    const draft = makeDraft({
      bundle: makeBundle({ nodes: [makeNode({ node_id: 'node_v', title: 'Potencias', artifacts: [makeVideoArtifact()] })], edges: [] }),
    })
    vi.mocked(api.getDraft).mockResolvedValue(draft)
    vi.mocked(api.createVideoLesson).mockResolvedValue(draft)
    renderReviewer()

    await user.click(await screen.findByRole('button', { name: 'Rehacer guía' }))
    const dialog = await screen.findByRole('dialog', { name: 'Rehacer guía de video' })
    const duration = within(dialog).getByLabelText('Duración máxima (segundos)')
    expect(duration).toHaveAttribute('min', '30')
    await user.clear(duration)
    await user.type(duration, '30')
    await user.click(within(dialog).getByRole('button', { name: 'Rehacer guía' }))

    await waitFor(() =>
      expect(api.createVideoLesson).toHaveBeenCalledWith('draft-1', 'node_v', {
        instructions: '',
        max_duration_seconds: 30,
        artifact_id: 'art_video',
      }),
    )
  })

  it('no ofrece rehacer la guía cuando ya se subió el video final', async () => {
    const video = makeVideoArtifact()
    video.content_payload.media_material_id = 'mat_1'
    vi.mocked(api.getDraft).mockResolvedValue(
      makeDraft({ bundle: makeBundle({ nodes: [makeNode({ node_id: 'node_v', title: 'Potencias', artifacts: [video] })], edges: [] }) }),
    )
    renderReviewer()

    expect(await screen.findByRole('button', { name: 'Reemplazar video final' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Rehacer guía' })).not.toBeInTheDocument()
  })

  it('muestra el camino, sus recursos y la vista del estudiante', async () => {
    renderReviewer()

    expect(await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })).toBeInTheDocument()
    expect(screen.getAllByText('Explicación').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Evaluación').length).toBeGreaterThan(0)
    expect(screen.getByText('Vista del estudiante')).toBeInTheDocument()
    expect(screen.getByText('Grafo del camino')).toBeInTheDocument()
    // El grafo es el esqueleto; el contenido de cada nodo se ve en la vista del estudiante.
    expect(screen.getByText(/Muestra el esqueleto del camino/)).toHaveTextContent(
      /selecciónelo y revíselo en «Vista del estudiante»/,
    )
    expect(screen.getAllByText('Pendiente de revisión').length).toBeGreaterThan(0)
  })

  it('ejecuta la regeneración en dos pasos: solicitud e instrucciones', async () => {
    const user = userEvent.setup()
    vi.mocked(api.reviewDraft).mockResolvedValue(makeDraft({ status: 'REGENERATION_REQUESTED' }))
    vi.mocked(api.regenerateDraft).mockResolvedValue(
      makeDraft({ status: 'PENDING_REVIEW', regeneration_count: 1, bundle: makeBundle({ version: 2 }) }),
    )

    renderReviewer()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })

    await user.click(screen.getByRole('button', { name: 'Regenerar con instrucciones' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(
      within(dialog).getByLabelText('Instrucciones para la nueva generación'),
      'Incluya ejemplos con precios del mercado.',
    )
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    await waitFor(() =>
      expect(api.reviewDraft).toHaveBeenCalledWith('draft-1', {
        action: 'REQUEST_REGENERATION',
        comment: 'Incluya ejemplos con precios del mercado.',
        scope_mode: 'NODES',
        target_node_ids: ['node_standard'],
      }),
    )
    await waitFor(() => expect(api.regenerateDraft).toHaveBeenCalledWith('draft-1'))
    expect(await screen.findByText('Nueva versión lista')).toBeInTheDocument()
  })

  it('rehace solo una parte del recurso desde la vista del estudiante', async () => {
    const user = userEvent.setup()
    const bundle = makeBundle({ nodes: [makeNode({ artifacts: [makeBlockArtifact()] })], edges: [] })
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft({ bundle }))
    vi.mocked(api.reviewDraft).mockResolvedValue(makeDraft({ bundle, status: 'REGENERATION_REQUESTED' }))
    vi.mocked(api.regenerateDraft).mockResolvedValue(
      makeDraft({ bundle: { ...bundle, version: 2 }, generation_metrics: { unchanged: true } }),
    )

    renderReviewer()
    const actions = await screen.findAllByRole('button', { name: 'Rehacer esta parte' })
    await user.click(actions[2])

    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByRole('radio', { name: /Solo esta parte: Pasos de la solución/ })).toBeChecked()
    await user.type(within(dialog).getByLabelText('Instrucciones para la nueva generación'), 'Explique cada paso.')
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    await waitFor(() =>
      expect(api.reviewDraft).toHaveBeenCalledWith('draft-1', {
        action: 'REQUEST_REGENERATION',
        comment: 'Explique cada paso.',
        scope_mode: 'NODES',
        target_block_ids: ['art_worked_b03'],
      }),
    )
    await waitFor(() => expect(api.regenerateDraft).toHaveBeenCalledWith('draft-1'))
    expect(await screen.findByText('La nueva versión quedó igual')).toBeInTheDocument()
  })

  it('no ofrece rehacer partes cuando el camino ya está aprobado', async () => {
    const bundle = makeBundle({ nodes: [makeNode({ artifacts: [makeBlockArtifact()] })], edges: [] })
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft({ bundle, status: 'APPROVED' }))

    renderReviewer()
    await screen.findByText('Resuelve 3x + 5 = 20.')
    expect(screen.queryByRole('button', { name: 'Rehacer esta parte' })).not.toBeInTheDocument()
  })

  it('muestra qué cambió después de regenerar', async () => {
    const user = userEvent.setup()
    vi.mocked(api.reviewDraft).mockResolvedValue(makeDraft({ status: 'REGENERATION_REQUESTED' }))
    vi.mocked(api.regenerateDraft).mockResolvedValue(
      makeDraft({ status: 'PENDING_REVIEW', regeneration_count: 1, revision: 2, bundle: makeBundle({ version: 2 }) }),
    )
    vi.mocked(api.getDraftDiff).mockResolvedValue({
      from: { revision: 1, bundle_version: 1, status: 'PENDING_REVIEW', reason: 'creación', saved_at: '2026-02-01T10:00:00Z' },
      to: { revision: 2, bundle_version: 2, status: 'PENDING_REVIEW', reason: 'versión vigente', saved_at: '2026-02-01T11:00:00Z' },
      changes: {
        is_empty: false,
        nodes_added: [],
        nodes_removed: [],
        nodes_modified: [],
        artifacts_added: [],
        artifacts_removed: [],
        artifacts_modified: [
          {
            artifact_id: 'art_standard',
            node_id: 'node_standard',
            artifact_type: 'THEORETICAL_EXPLANATION',
            fields: ['text_content'],
          },
        ],
        edges_added: [],
        edges_removed: [],
      },
      is_initial: false,
    })

    renderReviewer()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })

    await user.click(screen.getByRole('button', { name: 'Regenerar con instrucciones' }))
    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('Instrucciones para la nueva generación'), 'Use un caso del mercado.')
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    expect(await screen.findByText('Cambios de esta versión')).toBeInTheDocument()
    expect(
      await screen.findByText('En «Explicación» del paso «Ecuaciones de primer grado» cambió el texto.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Respecto de la versión 1')).toBeInTheDocument()
  })

  it('mantiene visible el motivo cuando la aprobación queda bloqueada', async () => {
    const user = userEvent.setup()
    vi.mocked(api.reviewDraft).mockRejectedValue(
      new ApiError(409, 'Aprobación bloqueada.', ['El nodo «Avance» tiene un video sin archivo final.']),
    )

    renderReviewer()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })

    await user.click(screen.getByRole('button', { name: 'Aprobar y publicar' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Aprobar y publicar' }))

    const reasons = await screen.findAllByText('El nodo «Avance» tiene un video sin archivo final.')
    expect(reasons.length).toBeGreaterThan(0)
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(api.regenerateDraft).not.toHaveBeenCalled()
  })

  it('ofrece la descarga del paquete solo cuando el camino está aprobado', async () => {
    vi.mocked(api.getDraft).mockResolvedValue(
      makeDraft({ status: 'APPROVED', published_sha256: 'b'.repeat(64) }),
    )

    renderReviewer()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })

    const downloads = screen.getAllByRole('link', { name: 'Descargar paquete offline' })
    expect(downloads).toHaveLength(2) // cabecera y «Siguientes pasos»
    downloads.forEach((link) => expect(link).toHaveAttribute('href', '/descarga'))
    expect(screen.getByRole('button', { name: 'Aprobar y publicar' })).toBeDisabled()
  })

  it('al aprobar, «Siguientes pasos» queda abajo y la página baja a ese panel (FR-D4)', async () => {
    const user = userEvent.setup()
    const scrolled: Element[] = []
    const original = Element.prototype.scrollIntoView
    Element.prototype.scrollIntoView = function (this: Element) {
      scrolled.push(this)
    }
    try {
      vi.mocked(api.reviewDraft).mockResolvedValue(makeDraft({ status: 'APPROVED', published_sha256: 'c'.repeat(64) }))
      renderReviewer()
      await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })
      expect(screen.queryByRole('region', { name: 'Siguientes pasos' })).not.toBeInTheDocument()

      await user.click(screen.getByRole('button', { name: 'Aprobar y publicar' }))
      await user.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Aprobar y publicar' }))

      const next = await screen.findByRole('region', { name: 'Siguientes pasos' })
      expect(within(next).getByRole('link', { name: 'Asignar a un curso' })).toHaveAttribute('href', '/cursos')
      expect(within(next).getByRole('link', { name: 'Descargar paquete offline' })).toBeInTheDocument()
      await waitFor(() => expect(scrolled).toContain(next))
    } finally {
      Element.prototype.scrollIntoView = original
    }
  })

  it('recorre los nodos del camino con Anterior y Siguiente (FR-D1)', async () => {
    const user = userEvent.setup()
    renderReviewer()
    const panel = await screen.findByRole('region', { name: 'Nodo seleccionado' })
    const bundle = makeBundle()
    expect(within(panel).getByText(`Nodo 1 de ${bundle.nodes.length}`)).toBeInTheDocument()

    await user.click(within(panel).getByRole('button', { name: 'Nodo siguiente' }))
    expect(within(panel).getByText(`Nodo 2 de ${bundle.nodes.length}`)).toBeInTheDocument()
  })

  it('el video pendiente ofrece «Generar guion» y aclara que no se genera el video (FR-D3)', async () => {
    const user = userEvent.setup()
    const pending = makeVideoArtifact({
      artifact_id: 'art_video_plan',
      content_payload: { ...makeVideoArtifact().content_payload, video_brief: null },
    })
    const bundle = makeBundle()
    bundle.nodes[0] = { ...bundle.nodes[0], artifacts: [...bundle.nodes[0].artifacts, pending] }
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft({ bundle }))

    renderReviewer()
    expect(await screen.findByText(/Guion pendiente: genérelo con sus indicaciones/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Generar guion' }))

    const dialog = await screen.findByRole('dialog', { name: 'Generar guion y prompts del video' })
    expect(within(dialog).getByText('No se genera el video.')).toBeInTheDocument()
    const field = within(dialog).getByLabelText('Indicaciones adicionales para el guion (opcional)')
    await user.type(field, 'Use un personaje de 9.º.')
    vi.mocked(api.createVideoLesson).mockResolvedValue(makeDraft({ bundle }))
    await user.click(within(dialog).getByRole('button', { name: 'Generar guion' }))
    await waitFor(() =>
      expect(api.createVideoLesson).toHaveBeenCalledWith('draft-1', bundle.nodes[0].node_id, {
        instructions: 'Use un personaje de 9.º.',
        max_duration_seconds: 240,
      }),
    )
  })
})

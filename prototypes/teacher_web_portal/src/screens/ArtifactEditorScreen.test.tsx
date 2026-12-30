import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ArtifactBlock, CurriculumSkill, LearningPathBundle } from '../api/types'
import {
  makeArtifact,
  makeBlockArtifact,
  makeBundle,
  makeDraft,
  makeNode,
  makePayload,
  makeRichContent,
} from '../test/factories'
import { renderRoutes } from '../test/render'
import { ArtifactEditorScreen } from './ArtifactEditorScreen'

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

import { api, ApiError } from '../api/client'

const SKILL: CurriculumSkill = {
  fragment_id: 'MINEDUC-M.4.1.20',
  curriculum_standard_code: 'M.4.1.20',
  topic: 'Ecuaciones de primer grado con una incógnita',
  subject: 'MATHEMATICS',
  grade_level: 'EGB_SUPERIOR_9NO',
  official_source: 'Currículo Nacional MINEDUC',
  content_text: 'Resolver ecuaciones de primer grado con una incógnita en Q.',
  key_concepts: ['ecuación'],
  documented_misconceptions: [{ type: 'orden_de_operaciones', description: 'Divide antes de restar.' }],
}

function renderEditor(artifactId = 'art_explain') {
  return renderRoutes(
    <Route path="/borradores/:draftId/artefactos/:artifactId/editar" element={<ArtifactEditorScreen />} />,
    `/borradores/draft-1/artefactos/${artifactId}/editar`,
  )
}

describe('ArtifactEditorScreen (D-08: edición manual)', () => {
  beforeEach(() => {
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft())
    vi.mocked(api.getSkill).mockResolvedValue(SKILL)
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('guarda el texto editado y marca el artefacto como editado por el docente', async () => {
    const user = userEvent.setup()
    const edited =
      'Una ecuación de primer grado se resuelve manteniendo el equilibrio entre los dos lados de la igualdad, aplicando la misma operación a ambos lados hasta despejar la incógnita.'
    vi.mocked(api.updateBundle).mockResolvedValue(makeDraft())

    renderEditor()
    expect(await screen.findByRole('heading', { level: 1, name: 'Editar Explicación' })).toBeInTheDocument()

    const textarea = screen.getByLabelText('Contenido del recurso')
    await user.clear(textarea)
    await user.type(textarea, edited)
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() => expect(api.updateBundle).toHaveBeenCalledTimes(1))
    const [draftId, bundle] = vi.mocked(api.updateBundle).mock.calls[0]
    expect(draftId).toBe('draft-1')
    const artifact = bundle.nodes[0].artifacts.find((item) => item.artifact_id === 'art_explain')
    expect(artifact?.content_payload.text_content).toBe(edited)
    expect(artifact?.origin).toBe('TEACHER_EDITED')

    expect(await screen.findByText('Cambios guardados')).toBeInTheDocument()
  })

  it('bloquea el guardado cuando una plantilla no cumple las reglas del móvil', async () => {
    const user = userEvent.setup()
    renderEditor()
    await screen.findByRole('heading', { level: 1, name: 'Editar Explicación' })

    await user.click(screen.getByRole('button', { name: 'Retroalimentación' }))
    const template = screen.getByLabelText('Plantilla 1')
    await user.clear(template)
    await user.type(template, 'Muy bien.')

    expect(screen.getByText('Revise los siguientes puntos antes de guardar')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Guardar cambios' })).toBeDisabled()
    expect(api.updateBundle).not.toHaveBeenCalled()
  })

  it('exige al menos dos opciones cuando se escribe una pregunta de evaluación', async () => {
    const user = userEvent.setup()
    renderEditor()
    await screen.findByRole('heading', { level: 1, name: 'Editar Explicación' })

    await user.click(screen.getByRole('button', { name: 'Evaluación' }))
    await user.type(screen.getByLabelText('Pregunta o desafío'), '¿Cuánto vale x en 3x + 5 = 20?')

    expect(screen.getByText('La evaluación necesita al menos 2 opciones.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Guardar cambios' })).toBeDisabled()
  })

  it('deja el recurso en solo lectura cuando el camino ya está aprobado', async () => {
    vi.mocked(api.getDraft).mockResolvedValue(makeDraft({ status: 'APPROVED' }))
    renderEditor()
    await screen.findByRole('heading', { level: 1, name: 'Editar Explicación' })

    expect(screen.getByText(/ya no admite ediciones/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Guardar cambios' })).toBeDisabled()
  })

  it('muestra la visualización como vista previa y conserva su contenido al guardar', async () => {
    const user = userEvent.setup()
    const richContent = makeRichContent()
    const richArtifact = makeArtifact({
      content_payload: makePayload({ rich_content: richContent }),
    })
    const draft = makeDraft({
      bundle: makeBundle({ nodes: [makeNode({ artifacts: [richArtifact] })] }),
    })
    vi.mocked(api.getDraft).mockResolvedValue(draft)
    vi.mocked(api.updateBundle).mockResolvedValue(draft)

    renderEditor()
    await screen.findByRole('heading', { level: 1, name: 'Editar Explicación' })

    expect(screen.getByRole('heading', { name: 'Visualización interactiva' })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: richContent.accessibility.alt_text })).toBeInTheDocument()
    expect(
      screen.getByText(
        'La visualización se revisa aquí; para cambiarla, edita el texto o solicita una regeneración.',
      ),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() => expect(api.updateBundle).toHaveBeenCalledTimes(1))
    const bundle = vi.mocked(api.updateBundle).mock.calls[0][1]
    const saved = bundle.nodes[0].artifacts.find((item) => item.artifact_id === 'art_explain')
    expect(saved?.content_payload.rich_content).toEqual(richContent)
  })

  it('explica que el borrador no está asignado a la cuenta cuando el servidor responde 403', async () => {
    vi.mocked(api.getDraft).mockRejectedValue(new ApiError(403, 'No tiene acceso a este borrador.'))
    renderEditor()

    expect(await screen.findByText('Este borrador no está asignado a su cuenta')).toBeInTheDocument()
  })

  it('permite volver al revisor y conserva el resto del camino intacto', async () => {
    const user = userEvent.setup()
    const draft = makeDraft({
      bundle: makeBundle({
        nodes: [makeNode(), makeNode({ node_id: 'node_extra', title: 'Nodo extra' })],
      }),
    })
    vi.mocked(api.getDraft).mockResolvedValue(draft)
    vi.mocked(api.updateBundle).mockResolvedValue(draft)

    renderEditor()
    await screen.findByRole('heading', { level: 1, name: 'Editar Explicación' })
    expect(screen.getByRole('link', { name: 'Volver al revisor' })).toHaveAttribute(
      'href',
      '/borradores/draft-1',
    )

    const textarea = screen.getByLabelText('Contenido del recurso')
    await user.clear(textarea)
    await user.type(textarea, 'Texto ajustado por el docente con sus propias palabras.')
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() => expect(api.updateBundle).toHaveBeenCalledTimes(1))
    const bundle = vi.mocked(api.updateBundle).mock.calls[0][1]
    expect(bundle.nodes).toHaveLength(2)
    expect(bundle.nodes[1].title).toBe('Nodo extra')
    expect(bundle.nodes[1].artifacts[0].origin).toBe('AI_GENERATED')
  })
})

describe('ArtifactEditorScreen (ADR-014: edición por partes)', () => {
  function draftWith(...artifacts: ReturnType<typeof makeArtifact>[]) {
    return makeDraft({ bundle: makeBundle({ nodes: [makeNode({ artifacts })], edges: [] }) })
  }

  function savedBlocks(artifactId = 'art_worked'): ArtifactBlock[] {
    const bundle = vi.mocked(api.updateBundle).mock.calls[0][1] as LearningPathBundle
    return bundle.nodes[0].artifacts.find((item) => item.artifact_id === artifactId)!.content_payload.blocks!
  }

  beforeEach(() => {
    vi.mocked(api.getDraft).mockResolvedValue(draftWith(makeBlockArtifact()))
    vi.mocked(api.getSkill).mockResolvedValue(SKILL)
    vi.mocked(api.updateBundle).mockResolvedValue(draftWith(makeBlockArtifact()))
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('edita el texto y un paso, conserva la identidad de las partes y marca el recurso como editado', async () => {
    const user = userEvent.setup()
    renderEditor('art_worked')
    await screen.findByRole('heading', { name: 'Partes del recurso' })
    expect(screen.queryByLabelText('Contenido del recurso')).not.toBeInTheDocument()

    const problem = screen.getByLabelText('Texto de la parte 1')
    await user.clear(problem)
    await user.type(problem, 'En la feria, 3 canastas y 5 mazorcas sueltas suman 20. ¿Cuántas hay por canasta?')
    const label = screen.getByLabelText('Paso 1: título')
    await user.clear(label)
    await user.type(label, 'Quitar las mazorcas sueltas')
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() => expect(api.updateBundle).toHaveBeenCalledTimes(1))
    const blocks = savedBlocks()
    expect(blocks.map((block) => block.block_id)).toEqual(['art_worked_b01', 'art_worked_b02', 'art_worked_b03', 'art_worked_b04'])
    expect(blocks[0]).toMatchObject({ kind: 'TEXT', text: expect.stringContaining('En la feria') })
    expect(blocks[2]).toMatchObject({ kind: 'STEPS', steps: [expect.objectContaining({ label: 'Quitar las mazorcas sueltas' }), expect.anything()] })
    const bundle = vi.mocked(api.updateBundle).mock.calls[0][1] as LearningPathBundle
    expect(bundle.nodes[0].artifacts[0].origin).toBe('TEACHER_EDITED')
  })

  it('avisa en lenguaje docente si el orden de las partes no es válido y no deja guardar', async () => {
    const user = userEvent.setup()
    renderEditor('art_worked')
    await screen.findByRole('heading', { name: 'Partes del recurso' })

    await user.click(screen.getByRole('button', { name: 'Subir la parte 3' }))
    await user.click(screen.getByRole('button', { name: 'Subir la parte 2' }))

    expect(screen.getByText(/El orden de las partes no es válido\. Este recurso lleva el enunciado del problema/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Guardar cambios' })).toBeDisabled()
  })

  it('agrega un texto nuevo con identificador provisional', async () => {
    const user = userEvent.setup()
    const artifact = makeBlockArtifact()
    artifact.content_payload.blocks = artifact.content_payload.blocks!.slice(0, 3)
    vi.mocked(api.getDraft).mockResolvedValue(draftWith(artifact))
    renderEditor('art_worked')
    await screen.findByRole('heading', { name: 'Partes del recurso' })

    await user.click(screen.getByRole('button', { name: 'Agregar texto' }))
    expect(screen.getByLabelText('Función de la parte 4')).toHaveValue('COMMON_MISTAKE')
    await user.type(screen.getByLabelText('Texto de la parte 4'), 'Muchos dividen antes de restar.')
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() => expect(api.updateBundle).toHaveBeenCalledTimes(1))
    const added = savedBlocks()[3]
    expect(added).toMatchObject({ kind: 'TEXT', role: 'COMMON_MISTAKE', text: 'Muchos dividen antes de restar.' })
    expect(added.block_id).toMatch(/^tmp_/)
  })

  it('guarda la pendiente editada de la gráfica', async () => {
    const user = userEvent.setup()
    renderEditor('art_worked')
    await screen.findByRole('heading', { name: 'Partes del recurso' })

    const slope = screen.getByLabelText('Pendiente de «recta base»')
    await user.clear(slope)
    await user.type(slope, '3')
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() => expect(api.updateBundle).toHaveBeenCalledTimes(1))
    expect(savedBlocks()[1]).toMatchObject({ kind: 'VISUAL', spec: { series: [{ slope: 3, intercept: 1 }] } })
  })

  it('guarda la pregunta editada dentro de su parte', async () => {
    const user = userEvent.setup()
    const quiz = makeNode().artifacts[1]
    const rubric = quiz.content_payload.assessment_rubric!
    const assessment = makeArtifact({
      artifact_id: 'art_quiz',
      artifact_type: 'FORMATIVE_ASSESSMENT',
      content_payload: makePayload({
        assessment_rubric: rubric,
        blocks: [
          { kind: 'TEXT', block_id: 'art_quiz_b01', role: 'PROBLEM', text: 'Lee la ecuación con calma.' },
          { kind: 'QUESTION', block_id: 'art_quiz_b02', rubric },
        ],
      }),
    })
    vi.mocked(api.getDraft).mockResolvedValue(draftWith(assessment))
    renderEditor('art_quiz')
    await screen.findByRole('heading', { name: 'Partes del recurso' })
    expect(screen.getByText('La pregunta y sus opciones se editan en la pestaña «Evaluación».')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Evaluación' }))
    const first = screen.getByLabelText('Opción 1')
    await user.clear(first)
    await user.type(first, 'x = 5, porque 3 · 5 + 5 = 20')
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() => expect(api.updateBundle).toHaveBeenCalledTimes(1))
    const blocks = savedBlocks('art_quiz')
    expect(blocks[1]).toMatchObject({ kind: 'QUESTION', rubric: { options: [expect.objectContaining({ text: 'x = 5, porque 3 · 5 + 5 = 20' }), expect.anything()] } })
  })

  it('no deja quitar una parte que ya tiene imagen', async () => {
    const analogy = makeArtifact({
      artifact_id: 'art_analogy',
      artifact_type: 'CONTEXTUAL_ANALOGY',
      content_payload: makePayload({
        blocks: [
          { kind: 'TEXT', block_id: 'art_analogy_b01', role: 'CONTEXT', text: 'En el mercado se usa una balanza.' },
          {
            kind: 'MEDIA',
            block_id: 'art_analogy_b02',
            media_kind: 'IMAGE',
            request: { description: 'Una balanza en equilibrio.', purpose: 'Mostrar la igualdad.' },
            accessibility: { alt_text: 'Balanza en equilibrio', long_description: 'Dos platos a la misma altura.' },
            asset: { asset_id: 'img_0001' },
          },
          { kind: 'TEXT', block_id: 'art_analogy_b03', role: 'EXPLANATION', text: 'Lo mismo pasa en una ecuación.' },
        ],
      }),
    })
    vi.mocked(api.getDraft).mockResolvedValue(draftWith(analogy))
    renderEditor('art_analogy')
    await screen.findByRole('heading', { name: 'Partes del recurso' })

    const image = screen.getByRole('region', { name: 'Parte 2: Imagen' })
    expect(within(image).getByRole('button', { name: 'Quitar la parte 2' })).toBeDisabled()
    expect(within(image).getByText(/La imagen se genera, se sube o se quita desde la revisión del camino/)).toBeInTheDocument()
  })
})

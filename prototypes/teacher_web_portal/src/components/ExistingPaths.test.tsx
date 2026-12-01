import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Course, CurriculumSkill, SharedPathSummary } from '../api/types'
import { makeBundle, makeDraftSummary } from '../test/factories'
import { renderRoutes } from '../test/render'
import { ExistingPaths } from './ExistingPaths'

vi.mock('../api/client', () => ({
  api: {
    listSharedPaths: vi.fn(),
    getSharedPath: vi.fn(),
    forkSharedPath: vi.fn(),
    listCourses: vi.fn(),
    assignBundle: vi.fn(),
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

const SKILL: CurriculumSkill = {
  fragment_id: 'MINEDUC-M.4.1.20',
  curriculum_standard_code: 'M.4.1.20',
  topic: 'Ecuaciones de primer grado',
  subject: 'MATHEMATICS',
  grade_level: 'EGB_SUPERIOR_9NO',
  official_source: 'MINEDUC',
  content_text: 'Resolver ecuaciones de primer grado en Q.',
  key_concepts: [],
  documented_misconceptions: [],
}

function shared(overrides: Partial<SharedPathSummary> = {}): SharedPathSummary {
  return {
    bundle_id: 'b-aprobado',
    title: 'Ecuaciones en Q',
    learning_objective: 'Resolver ecuaciones de primer grado.',
    subject: 'MATHEMATICS',
    grade_level: 'EGB_SUPERIOR_9NO',
    bloom_target: 'APPLY',
    status: 'APPROVED',
    has_approved_version: true,
    version: 1,
    node_count: 3,
    artifact_count: 6,
    curriculum_standard_code: 'M.4.1.20',
    match: 'SKILL',
    updated_at: '2026-11-17T10:00:00Z',
    ...overrides,
  }
}

function DraftProbe() {
  return <p>borrador abierto</p>
}

function renderPanel() {
  return renderRoutes(
    [
      <Route key="g" path="/generar" element={<ExistingPaths skill={SKILL} gradeLevel="EGB_SUPERIOR_9NO" />} />,
      <Route key="b" path="/borradores/:draftId" element={<DraftProbe />} />,
    ],
    '/generar',
  )
}

describe('ExistingPaths', () => {
  beforeEach(() => {
    vi.mocked(api.listSharedPaths).mockResolvedValue([
      shared(),
      shared({ bundle_id: 'b-revision', title: 'Ecuaciones (en revisión)', status: 'IN_REVIEW', has_approved_version: false }),
      shared({ bundle_id: 'b-relacionado', title: 'Camino anterior', match: 'RELATED', curriculum_standard_code: null }),
    ])
  })

  afterEach(() => vi.clearAllMocks())

  it('muestra los caminos de la destreza, separa los relacionados y no identifica al autor', async () => {
    renderPanel()

    expect(await screen.findByRole('heading', { name: 'Ya existen 2 caminos para esta destreza' })).toBeInTheDocument()
    expect(api.listSharedPaths).toHaveBeenCalledWith({
      skill_code: 'M.4.1.20', status: undefined, grade_level: 'EGB_SUPERIOR_9NO',
    })
    const related = screen.getByRole('article', { name: 'Camino anterior' })
    expect(within(related).getByText('Relacionado')).toBeInTheDocument()
    const inReview = screen.getByRole('article', { name: 'Ecuaciones (en revisión)' })
    expect(within(inReview).getByRole('button', { name: 'Usar tal como está' })).toBeDisabled()
    expect(within(inReview).getByRole('button', { name: 'Crear mi versión' })).toBeEnabled()
  })

  it('filtra por estado y grado', async () => {
    const user = userEvent.setup()
    renderPanel()
    await screen.findByRole('heading', { name: /Ya existen/ })

    await user.selectOptions(screen.getByLabelText('Estado'), 'APPROVED')
    await user.selectOptions(screen.getByLabelText('Grado'), 'ALL')

    await waitFor(() =>
      expect(api.listSharedPaths).toHaveBeenLastCalledWith({ skill_code: 'M.4.1.20', status: 'APPROVED', grade_level: undefined }),
    )
  })

  it('muestra la vista previa del camino', async () => {
    const user = userEvent.setup()
    const bundle = makeBundle()
    vi.mocked(api.getSharedPath).mockResolvedValue({ ...shared(), bundle })
    renderPanel()

    const card = await screen.findByRole('article', { name: 'Ecuaciones en Q' })
    await user.click(within(card).getByRole('button', { name: 'Ver camino' }))

    const dialog = await screen.findByRole('dialog', { name: 'Ecuaciones en Q' })
    expect(within(dialog).getByText(bundle.nodes[0].title)).toBeInTheDocument()
    expect(within(dialog).getByText(/Versión aprobada 1/)).toBeInTheDocument()
  })

  it('usa el camino tal como está en los cursos elegidos', async () => {
    const user = userEvent.setup()
    const courses: Course[] = [
      { course_id: 'c1', name: '9no A', class_code: 'AAAAAA', bundle_ids: [] },
      { course_id: 'c2', name: '9no B', class_code: 'BBBBBB', bundle_ids: ['b-aprobado'] },
    ]
    vi.mocked(api.listCourses).mockResolvedValue(courses)
    vi.mocked(api.assignBundle).mockResolvedValue({ ...courses[0], bundle_ids: ['b-aprobado'] })
    renderPanel()

    const card = await screen.findByRole('article', { name: 'Ecuaciones en Q' })
    await user.click(within(card).getByRole('button', { name: 'Usar tal como está' }))
    const dialog = await screen.findByRole('dialog', { name: 'Usar tal como está' })
    expect(within(dialog).getByRole('checkbox', { name: /9no B/ })).toBeDisabled() // ya asignado
    await user.click(within(dialog).getByRole('checkbox', { name: /9no A/ }))
    await user.click(within(dialog).getByRole('button', { name: 'Asignar a mis cursos' }))

    await waitFor(() => expect(api.assignBundle).toHaveBeenCalledWith('c1', 'b-aprobado'))
    expect(api.assignBundle).toHaveBeenCalledTimes(1)
    expect(await screen.findByText('Camino asignado')).toBeInTheDocument()
  })

  it('crea mi versión y abre el borrador nuevo', async () => {
    const user = userEvent.setup()
    vi.mocked(api.forkSharedPath).mockResolvedValue(makeDraftSummary({ draft_id: 'mi-copia' }))
    renderPanel()

    const card = await screen.findByRole('article', { name: 'Ecuaciones (en revisión)' })
    await user.click(within(card).getByRole('button', { name: 'Crear mi versión' }))

    await waitFor(() => expect(api.forkSharedPath).toHaveBeenCalledWith('b-revision'))
    expect(await screen.findByText('borrador abierto')).toBeInTheDocument()
  })

  it('sin caminos invita a generar uno nuevo', async () => {
    vi.mocked(api.listSharedPaths).mockResolvedValue([])
    renderPanel()
    expect(
      await screen.findByRole('heading', { name: 'Todavía no hay caminos de otros docentes para esta destreza' }),
    ).toBeInTheDocument()
  })
})

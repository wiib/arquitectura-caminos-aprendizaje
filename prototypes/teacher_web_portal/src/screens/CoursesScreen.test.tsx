import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Course } from '../api/types'
import { makeDraftSummary } from '../test/factories'
import { renderRoutes } from '../test/render'
import { CoursesScreen } from './CoursesScreen'

vi.mock('../api/client', () => ({
  api: {
    listDrafts: vi.fn(),
    listCourses: vi.fn(),
    createCourse: vi.fn(),
    regenerateClassCode: vi.fn(),
    assignBundle: vi.fn(),
    unassignBundle: vi.fn(),
    listSharedPaths: vi.fn(),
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

import { ApiError, api } from '../api/client'

const course: Course = { course_id: 'c1', name: '9no A – Matemática', class_code: 'K7MP2Q', bundle_ids: [] }

function renderCourses() {
  return renderRoutes(<Route path="/cursos" element={<CoursesScreen />} />, '/cursos')
}

describe('CoursesScreen (D-03: cursos y código de clase)', () => {
  beforeEach(() => {
    vi.mocked(api.listCourses).mockResolvedValue([course])
    vi.mocked(api.listSharedPaths).mockResolvedValue([])
    vi.mocked(api.listDrafts).mockResolvedValue([
      makeDraftSummary({ draft_id: 'd1', bundle_id: 'b-ecuaciones', status: 'APPROVED', title: 'Ecuaciones', version: 1 }),
      makeDraftSummary({ draft_id: 'd2', bundle_id: 'b-ecuaciones', status: 'APPROVED', title: 'Ecuaciones', version: 2 }),
      makeDraftSummary({ draft_id: 'd3', bundle_id: 'b-sistemas', status: 'PENDING_REVIEW', title: 'Sistemas' }),
    ])
  })

  afterEach(() => {
    vi.clearAllMocks()
    vi.restoreAllMocks()
  })

  it('muestra el código de clase y solo los caminos publicados, una vez cada uno', async () => {
    renderCourses()

    expect(await screen.findByRole('heading', { level: 2, name: '9no A – Matemática' })).toBeInTheDocument()
    expect(screen.getByLabelText('Código de clase K7MP2Q')).toHaveTextContent('K7MP2Q')
    const options = screen.getAllByRole('checkbox')
    expect(options).toHaveLength(1)
    expect(screen.getByText(/v2/)).toBeInTheDocument()
    expect(screen.queryByText('Sistemas')).not.toBeInTheDocument()
  })

  it('muestra los caminos de otros docentes que usa tal como están y permite quitarlos (ADR-019)', async () => {
    const user = userEvent.setup()
    const reusing: Course = { ...course, bundle_ids: ['b-ajeno'], reused_versions: { 'b-ajeno': 3 } }
    vi.mocked(api.listCourses).mockResolvedValue([reusing])
    vi.mocked(api.listSharedPaths).mockResolvedValue([
      {
        bundle_id: 'b-ajeno', title: 'Fracciones de otro docente', learning_objective: 'Operar con fracciones.',
        subject: 'MATHEMATICS', grade_level: 'EGB_SUPERIOR_8VO', bloom_target: 'APPLY', status: 'APPROVED',
        has_approved_version: true, version: 4, node_count: 3, artifact_count: 5, updated_at: '2026-11-17T10:00:00Z',
      },
    ])
    vi.mocked(api.unassignBundle).mockResolvedValue({ ...course, bundle_ids: [], reused_versions: {} })
    renderCourses()

    const reused = await screen.findByRole('checkbox', { name: /Fracciones de otro docente/ })
    expect(reused).toBeChecked()
    expect(screen.getByText(/versión 3/)).toBeInTheDocument() // la versión que aceptó, no la última del autor
    await user.click(reused)
    expect(api.unassignBundle).toHaveBeenCalledWith('c1', 'b-ajeno')
    await waitFor(() => expect(screen.queryByText(/Fracciones de otro docente/)).not.toBeInTheDocument())
  })

  it('asigna y quita un camino del curso', async () => {
    const user = userEvent.setup()
    vi.mocked(api.assignBundle).mockResolvedValue({ ...course, bundle_ids: ['b-ecuaciones'] })
    vi.mocked(api.unassignBundle).mockResolvedValue(course)
    renderCourses()

    const option = await screen.findByRole('checkbox', { name: /Ecuaciones/ })
    await user.click(option)
    expect(api.assignBundle).toHaveBeenCalledWith('c1', 'b-ecuaciones')
    await waitFor(() => expect(option).toBeChecked())
    expect(screen.getByText('1 camino(s) asignado(s)')).toBeInTheDocument()

    await user.click(option)
    expect(api.unassignBundle).toHaveBeenCalledWith('c1', 'b-ecuaciones')
    await waitFor(() => expect(option).not.toBeChecked())
  })

  it('crea un curso y muestra su código', async () => {
    const user = userEvent.setup()
    vi.mocked(api.createCourse).mockResolvedValue({ course_id: 'c2', name: '10mo B', class_code: 'ZX9KP3', bundle_ids: [] })
    renderCourses()

    await user.type(await screen.findByLabelText('Nombre del curso'), '  10mo B ')
    await user.click(screen.getByRole('button', { name: 'Crear curso' }))

    expect(api.createCourse).toHaveBeenCalledWith('10mo B')
    expect(await screen.findByRole('heading', { level: 2, name: '10mo B' })).toBeInTheDocument()
    expect(screen.getByLabelText('Código de clase ZX9KP3')).toBeInTheDocument()
  })

  it('pide confirmación antes de cambiar el código', async () => {
    const user = userEvent.setup()
    const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true)
    vi.mocked(api.regenerateClassCode).mockResolvedValue({ ...course, class_code: 'NEW234' })
    renderCourses()

    const button = await screen.findByRole('button', { name: 'Generar otro código' })
    await user.click(button)
    expect(api.regenerateClassCode).not.toHaveBeenCalled()

    await user.click(button)
    expect(confirm).toHaveBeenCalledTimes(2)
    expect(await screen.findByLabelText('Código de clase NEW234')).toBeInTheDocument()
  })

  it('explica por qué no se pudo asignar', async () => {
    const user = userEvent.setup()
    vi.mocked(api.assignBundle).mockRejectedValue(new ApiError(403, 'No tiene acceso a este camino.'))
    renderCourses()

    await user.click(await screen.findByRole('checkbox', { name: /Ecuaciones/ }))
    expect(await screen.findByText('No tiene acceso a este camino.')).toBeInTheDocument()
    expect(screen.getByRole('checkbox', { name: /Ecuaciones/ })).not.toBeChecked()
  })

  it('muestra el estado vacío sin cursos', async () => {
    vi.mocked(api.listCourses).mockResolvedValue([])
    renderCourses()
    expect(await screen.findByText('Todavía no tiene cursos')).toBeInTheDocument()
  })
})

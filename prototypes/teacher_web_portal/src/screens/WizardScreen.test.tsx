import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, useParams } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { CurriculumSkill, GenerationResponse } from '../api/types'
import { makeBundle } from '../test/factories'
import { renderRoutes } from '../test/render'
import { WizardScreen } from './WizardScreen'

// La suite clásica debe ser independiente de la bandera local del portal.
vi.mock('../config/features', () => ({ FEATURES: { skeletonFirst: false } }))

vi.mock('../api/client', () => ({
  api: {
    listSkills: vi.fn(),
    listSharedPaths: vi.fn(),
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

const SKILL: CurriculumSkill = {
  fragment_id: 'MINEDUC-M.4.1.20',
  curriculum_standard_code: 'M.4.1.20',
  topic: 'Ecuaciones de primer grado con una incógnita',
  subject: 'MATHEMATICS',
  grade_level: 'EGB_SUPERIOR_9NO',
  official_source: 'Currículo Nacional MINEDUC',
  content_text:
    'Destreza con criterio de desempeño: resolver ecuaciones de primer grado con una incógnita en Q aplicando las propiedades de la igualdad.',
  key_concepts: ['ecuación', 'incógnita'],
  documented_misconceptions: [{ type: 'orden_de_operaciones', description: 'Divide antes de restar a ambos lados.' }],
}

function DraftProbe() {
  const { draftId } = useParams<{ draftId: string }>()
  return <p>revisor {draftId}</p>
}

function renderWizard() {
  return renderRoutes(
    <>
      <Route path="/generar" element={<WizardScreen />} />
      <Route path="/borradores/:draftId" element={<DraftProbe />} />
    </>,
    '/generar',
  )
}

describe('WizardScreen', () => {
  beforeEach(() => {
    vi.mocked(api.listSkills).mockResolvedValue([SKILL])
    vi.mocked(api.listSharedPaths).mockResolvedValue([])
  })

  afterEach(() => {
    vi.clearAllMocks()
    sessionStorage.clear()
  })

  it('genera el camino con la destreza, los tipos de recurso y los revisores elegidos', async () => {
    const user = userEvent.setup()
    const generation: GenerationResponse = {
      draft_id: 'draft-9',
      bundle_id: 'bundle-9',
      version: 1,
      status: 'PENDING_REVIEW',
      validation_passed: true,
      generation_metrics: { tier_used: 'BACK' },
      bundle_payload: makeBundle(),
      next_step: 'Revisar el borrador',
    }
    vi.mocked(api.generateLearningPath).mockResolvedValue(generation)

    renderWizard()

    await user.click(await screen.findByRole('button', { name: /M\.4\.1\.20/ }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))

    const objective = screen.getByLabelText('Objetivo de aprendizaje') as HTMLTextAreaElement
    expect(objective.value).toContain('Destreza con criterio de desempeño')

    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))

    await user.type(screen.getByLabelText('Revisores adicionales (opcional)'), 'coordinador.mate, evaluador')
    await user.click(screen.getByRole('button', { name: 'Generar camino de aprendizaje' }))

    await waitFor(() => expect(api.generateLearningPath).toHaveBeenCalledTimes(1))
    const payload = vi.mocked(api.generateLearningPath).mock.calls[0][0]
    expect(payload.subject).toBe('MATHEMATICS')
    expect(payload.grade_level).toBe('EGB_SUPERIOR_9NO')
    expect(payload.learning_objective).toContain('Destreza con criterio de desempeño')
    expect(payload.bloom_target).toBe('APPLY')
    expect(payload.reference_material_ids).toEqual([])
    expect(payload.reviewer_ids).toEqual(['coordinador.mate', 'evaluador'])
    expect(payload.requested_artifact_types).toContain('THEORETICAL_EXPLANATION')
    expect(payload.curriculum_standard_code).toBe('M.4.1.20') // ADR-019: la destreza viaja con la petición

    expect(await screen.findByText(/revisor draft-9/)).toBeInTheDocument()
  })

  it('no deja continuar sin un objetivo de al menos 10 caracteres', async () => {
    const user = userEvent.setup()
    renderWizard()

    await user.click(await screen.findByRole('button', { name: /M\.4\.1\.20/ }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))

    const objective = screen.getByLabelText('Objetivo de aprendizaje')
    await user.clear(objective)
    expect(screen.getByRole('button', { name: 'Continuar' })).toBeDisabled()

    await user.type(objective, 'Resolver ecuaciones')
    expect(screen.getByRole('button', { name: 'Continuar' })).toBeEnabled()
  })

  it('advierte cuando se avanza sin destreza seleccionada', async () => {
    renderWizard()

    await screen.findByRole('button', { name: /M\.4\.1\.20/ })
    expect(screen.getByText(/se recomienda seleccionarla/i)).toBeInTheDocument()
    expect(api.listSharedPaths).not.toHaveBeenCalled()
  })

  it('al elegir la destreza muestra los caminos de otros docentes para ella (ADR-019)', async () => {
    const user = userEvent.setup()
    renderWizard()

    await user.click(await screen.findByRole('button', { name: /M\.4\.1\.20/ }))

    expect(
      await screen.findByRole('heading', { name: 'Todavía no hay caminos de otros docentes para esta destreza' }),
    ).toBeInTheDocument()
    expect(api.listSharedPaths).toHaveBeenCalledWith(expect.objectContaining({ skill_code: 'M.4.1.20' }))
  })

  it('sin destreza seleccionada envía el código vacío (ADR-019)', async () => {
    const user = userEvent.setup()
    vi.mocked(api.generateLearningPath).mockResolvedValue({
      draft_id: 'draft-10',
      bundle_id: 'bundle-10',
      version: 1,
      status: 'PENDING_REVIEW',
      validation_passed: true,
      generation_metrics: {},
      bundle_payload: makeBundle(),
      next_step: 'Revisar el borrador',
    })
    renderWizard()

    await screen.findByRole('button', { name: /M\.4\.1\.20/ })
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.type(screen.getByLabelText('Objetivo de aprendizaje'), 'Resolver ecuaciones de primer grado en Q')
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Generar camino de aprendizaje' }))

    await waitFor(() => expect(api.generateLearningPath).toHaveBeenCalledTimes(1))
    expect(vi.mocked(api.generateLearningPath).mock.calls[0][0].curriculum_standard_code).toBeNull()
  })
})

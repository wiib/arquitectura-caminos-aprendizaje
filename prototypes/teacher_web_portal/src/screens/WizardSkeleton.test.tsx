import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, useParams } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { CurriculumSkill } from '../api/types'
import { makePlanSkeleton } from '../test/factories'
import { renderRoutes } from '../test/render'
import { WizardScreen } from './WizardScreen'

vi.mock('../config/features', () => ({ FEATURES: { skeletonFirst: true } }))

vi.mock('../api/client', () => ({
  api: {
    listSkills: vi.fn(),
    listSharedPaths: vi.fn(),
    createPlan: vi.fn(),
    generateLearningPath: vi.fn(),
    uploadMaterial: vi.fn(),
  },
  ApiClient: class {},
  ApiError: class ApiError extends Error {},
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
  documented_misconceptions: [],
}

function PlanProbe() {
  const { planId } = useParams<{ planId: string }>()
  return <p>estructura {planId}</p>
}

describe('WizardScreen con esqueleto-primero activo', () => {
  beforeEach(() => {
    vi.mocked(api.listSkills).mockResolvedValue([SKILL])
    vi.mocked(api.listSharedPaths).mockResolvedValue([])
  })

  afterEach(() => {
    vi.clearAllMocks()
    sessionStorage.clear()
  })

  it('crea un plan estructural en vez de un borrador y navega a su revisión', async () => {
    const user = userEvent.setup()
    vi.mocked(api.createPlan).mockResolvedValue({
      plan_id: 'plan-9',
      status: 'PENDING_PLAN_REVIEW',
      plan: makePlanSkeleton(),
      generation_metrics: {},
      validation_warnings: [],
      next_step: 'Revisar la estructura',
    })

    renderRoutes(
      <>
        <Route path="/generar" element={<WizardScreen />} />
        <Route path="/planes/:planId" element={<PlanProbe />} />
      </>,
      '/generar',
    )

    expect(await screen.findByRole('heading', { name: 'Crear estructura del camino' })).toBeInTheDocument()

    await user.click(await screen.findByRole('button', { name: /M\.4\.1\.20/ }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Crear estructura del camino' }))

    await waitFor(() => expect(api.createPlan).toHaveBeenCalledTimes(1))
    expect(api.generateLearningPath).not.toHaveBeenCalled()
    expect(vi.mocked(api.createPlan).mock.calls[0][0]).toMatchObject({
      subject: 'MATHEMATICS',
      grade_level: 'EGB_SUPERIOR_9NO',
      bloom_target: 'APPLY',
      curriculum_standard_code: 'M.4.1.20',
    })
    expect(await screen.findByText(/estructura plan-9/)).toBeInTheDocument()
  })

  it('avanza las etapas y el porcentaje estimado mientras espera la respuesta del servicio', async () => {
    const user = userEvent.setup()
    window.localStorage.removeItem('portal.duracion.esqueleto') // duración típica por defecto: 45 s
    vi.mocked(api.createPlan).mockReturnValue(new Promise(() => {}))

    const { container } = renderRoutes(<Route path="/generar" element={<WizardScreen />} />, '/generar')
    await user.click(await screen.findByRole('button', { name: /M\.4\.1\.20/ }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))
    await user.click(screen.getByRole('button', { name: 'Continuar' }))

    vi.useFakeTimers()
    try {
      act(() => screen.getByRole('button', { name: 'Crear estructura del camino' }).click())
      expect(container.querySelectorAll('.stage--done')).toHaveLength(0)

      // 13 s de 45 s: aprox. 26 %, segunda etapa (FR-D5).
      act(() => vi.advanceTimersByTime(13_000))
      expect(container.querySelectorAll('.stage--done')).toHaveLength(1)
      expect(screen.getByRole('progressbar', { name: 'Avance estimado' })).toHaveAttribute('aria-valuenow', '26')
      expect(screen.getByText(/Aprox\. 26 % · quedan unos 35 s/)).toBeInTheDocument()

      // Pasada la duración típica, el porcentaje no llega a 100 mientras el servidor no responda.
      act(() => vi.advanceTimersByTime(120_000))
      const value = Number(screen.getByRole('progressbar', { name: 'Avance estimado' }).getAttribute('aria-valuenow'))
      expect(value).toBeGreaterThan(90)
      expect(value).toBeLessThanOrEqual(95)
      expect(screen.getByText(/está tardando más de lo habitual/)).toBeInTheDocument()
    } finally {
      vi.useRealTimers()
    }
  })
})

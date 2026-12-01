import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { makePlanSummary } from '../test/factories'
import { renderRoutes } from '../test/render'
import { PlansScreen } from './PlansScreen'

vi.mock('../api/client', () => ({
  api: {
    listPlans: vi.fn(),
  },
  ApiClient: class {},
  ApiError: class ApiError extends Error {},
}))

import { api } from '../api/client'

function renderPlans() {
  return renderRoutes(<Route path="/planes" element={<PlansScreen />} />, '/planes')
}

describe('PlansScreen (Fase 3)', () => {
  beforeEach(() => {
    vi.mocked(api.listPlans).mockResolvedValue([
      makePlanSummary({ plan_id: 'plan-1', title: 'Ecuaciones de primer grado' }),
      makePlanSummary({
        plan_id: 'plan-2',
        title: 'Sistemas de ecuaciones',
        status: 'PLAN_APPROVED',
        subject: 'PHYSICS',
      }),
    ])
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('lista los planes con enlace a su revisión', async () => {
    renderPlans()

    expect(await screen.findByRole('link', { name: 'Ecuaciones de primer grado' })).toHaveAttribute(
      'href',
      '/planes/plan-1',
    )
    expect(screen.getByRole('link', { name: 'Sistemas de ecuaciones' })).toHaveAttribute(
      'href',
      '/planes/plan-2',
    )
    expect(screen.getAllByText('Estructura pendiente de revisión').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Estructura aprobada').length).toBeGreaterThan(0)
  })

  it('filtra por estado y por texto', async () => {
    const user = userEvent.setup()
    renderPlans()
    await screen.findByRole('link', { name: 'Ecuaciones de primer grado' })

    await user.selectOptions(screen.getByLabelText('Estado'), 'PLAN_APPROVED')
    await waitFor(() =>
      expect(screen.queryByRole('link', { name: 'Ecuaciones de primer grado' })).not.toBeInTheDocument(),
    )
    expect(screen.getByRole('link', { name: 'Sistemas de ecuaciones' })).toBeInTheDocument()

    await user.selectOptions(screen.getByLabelText('Estado'), 'ALL')
    await user.type(screen.getByLabelText('Buscar'), 'primer')
    await waitFor(() =>
      expect(screen.queryByRole('link', { name: 'Sistemas de ecuaciones' })).not.toBeInTheDocument(),
    )
  })
})

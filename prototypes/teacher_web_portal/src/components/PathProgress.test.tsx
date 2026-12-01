import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { PATH_STEPS, PathProgress, draftPathStep, planPathStep } from './PathProgress'

describe('PathProgress', () => {
  it('ubica cada estado de la estructura en su etapa', () => {
    expect(planPathStep('PENDING_PLAN_REVIEW')).toBe(1)
    expect(planPathStep('CHANGES_REQUESTED')).toBe(1)
    expect(planPathStep('PLAN_APPROVED')).toBe(2)
    expect(planPathStep('MATERIALIZING')).toBe(2)
    expect(planPathStep('MATERIALIZATION_FAILED')).toBe(2)
    expect(planPathStep('MATERIALIZED')).toBe(3)
    expect(planPathStep('REJECTED')).toBeNull()
  })

  it('ubica cada estado del borrador en su etapa', () => {
    expect(draftPathStep('PENDING_REVIEW')).toBe(3)
    expect(draftPathStep('CHANGES_REQUESTED')).toBe(3)
    expect(draftPathStep('REGENERATION_REQUESTED')).toBe(3)
    expect(draftPathStep('APPROVED')).toBe(PATH_STEPS.length)
    expect(draftPathStep('REJECTED')).toBeNull()
  })

  it('marca la etapa en curso y las anteriores como completas', () => {
    const { container } = render(<PathProgress step={2} />)

    expect(screen.getByRole('list', { name: 'Etapas del camino de aprendizaje' })).toBeInTheDocument()
    expect(container.querySelectorAll('.stepper__item--done')).toHaveLength(2)
    expect(container.querySelector('.stepper__item--active')).toHaveTextContent('Generar el contenido')
  })

  it('no se muestra si el camino fue rechazado', () => {
    const { container } = render(<PathProgress step={null} />)
    expect(container).toBeEmptyDOMElement()
  })
})

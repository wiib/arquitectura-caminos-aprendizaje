import { Tooltip } from './Tooltip'

export interface StepWizardProps {
  steps: string[]
  current: number
  ariaLabel?: string
  /** Ayuda de cada paso, en el mismo orden (tooltip sobre su nombre). */
  hints?: readonly string[]
}

/** Pasos numerados, sin jerga técnica: asistente de generación (D-04) y etapas del camino. */
export function StepWizard({ steps, current, ariaLabel = 'Pasos del asistente', hints }: StepWizardProps) {
  return (
    <ol className="stepper" aria-label={ariaLabel}>
      {steps.map((step, index) => {
        const state = index < current ? 'done' : index === current ? 'active' : 'todo'
        return (
          <li key={step} className={`stepper__item stepper__item--${state}`} aria-current={state === 'active'}>
            <span className="stepper__marker" aria-hidden>
              {state === 'done' ? '✓' : index + 1}
            </span>
            <Tooltip content={hints?.[index]} placement="bottom" align={index === 0 ? 'start' : index === steps.length - 1 ? 'end' : 'center'}>
              <span className="stepper__label">{step}</span>
            </Tooltip>
          </li>
        )
      })}
    </ol>
  )
}

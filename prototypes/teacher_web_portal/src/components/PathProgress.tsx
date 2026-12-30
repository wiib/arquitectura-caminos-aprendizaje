import type { PlanStatus, ReviewStatus } from '../api/types'
import { PATH_STEP_HELP } from '../domain/help'
import { StepWizard } from './StepWizard'

export const PATH_STEPS = [
  'Definir el objetivo',
  'Revisar la estructura',
  'Generar el contenido',
  'Revisar el contenido',
  'Publicar',
]

/** Con este valor todas las etapas aparecen completas. */
const ALL_DONE = PATH_STEPS.length

/** Etapa en curso de una estructura; `null` si el camino se abandonó. */
export function planPathStep(status: PlanStatus): number | null {
  switch (status) {
    case 'PENDING_PLAN_REVIEW':
    case 'CHANGES_REQUESTED':
      return 1
    case 'PLAN_APPROVED':
    case 'MATERIALIZING':
    case 'MATERIALIZATION_FAILED':
      return 2
    case 'MATERIALIZED':
      return 3
    case 'REJECTED':
      return null
  }
}

/** Etapa en curso de un borrador; `null` si el camino se abandonó. */
export function draftPathStep(status: ReviewStatus): number | null {
  switch (status) {
    case 'PENDING_REVIEW':
    case 'CHANGES_REQUESTED':
    case 'REGENERATION_REQUESTED':
      return 3
    case 'APPROVED':
      return ALL_DONE
    case 'REJECTED':
      return null
  }
}

/** Indica en qué punto del flujo esqueleto-primero está el camino y qué falta. */
export function PathProgress({ step }: { step: number | null }) {
  if (step === null) return null
  return <StepWizard steps={PATH_STEPS} current={step} ariaLabel="Etapas del camino de aprendizaje" hints={PATH_STEP_HELP} />
}

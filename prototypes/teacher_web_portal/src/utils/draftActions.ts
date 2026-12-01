/**
 * Reglas de la máquina de estados de revisión (espejo de `governance/review_service.py`).
 * La interfaz las usa para habilitar o deshabilitar las acciones de la barra de decisión.
 */

import type { ReviewAction, ReviewStatus } from '../api/types'

export const REVIEWABLE_STATUSES: ReviewStatus[] = [
  'PENDING_REVIEW',
  'CHANGES_REQUESTED',
  'REGENERATION_REQUESTED',
]

export const EDITABLE_STATUSES: ReviewStatus[] = ['PENDING_REVIEW', 'CHANGES_REQUESTED']

const COMMENT_REQUIRED_ACTIONS: ReviewAction[] = ['REQUEST_CHANGES', 'REQUEST_REGENERATION', 'REJECT']

export function isReviewable(status: ReviewStatus): boolean {
  return REVIEWABLE_STATUSES.includes(status)
}

export function isEditable(status: ReviewStatus): boolean {
  return EDITABLE_STATUSES.includes(status)
}

export function isTerminal(status: ReviewStatus): boolean {
  return status === 'APPROVED' || status === 'REJECTED'
}

export function commentRequired(action: ReviewAction): boolean {
  return COMMENT_REQUIRED_ACTIONS.includes(action)
}

export function allowedActions(status: ReviewStatus): ReviewAction[] {
  switch (status) {
    case 'PENDING_REVIEW':
      return ['APPROVE', 'REQUEST_CHANGES', 'REQUEST_REGENERATION', 'REJECT']
    case 'CHANGES_REQUESTED':
      return ['REQUEST_REGENERATION', 'REJECT']
    case 'REGENERATION_REQUESTED':
      return ['REJECT']
    default:
      return []
  }
}

export function canPerform(status: ReviewStatus, action: ReviewAction): boolean {
  return allowedActions(status).includes(action)
}

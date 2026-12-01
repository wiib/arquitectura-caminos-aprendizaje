import { describe, expect, it } from 'vitest'

import { allowedActions, canPerform, commentRequired, isEditable, isReviewable, isTerminal } from './draftActions'

describe('reglas de revisión (espejo del backend)', () => {
  it('solo permite aprobar desde PENDING_REVIEW', () => {
    expect(canPerform('PENDING_REVIEW', 'APPROVE')).toBe(true)
    expect(canPerform('CHANGES_REQUESTED', 'APPROVE')).toBe(false)
    expect(canPerform('REGENERATION_REQUESTED', 'APPROVE')).toBe(false)
    expect(canPerform('APPROVED', 'APPROVE')).toBe(false)
  })

  it('no permite pedir cambios cuando ya hay cambios solicitados', () => {
    expect(canPerform('PENDING_REVIEW', 'REQUEST_CHANGES')).toBe(true)
    expect(canPerform('CHANGES_REQUESTED', 'REQUEST_CHANGES')).toBe(false)
  })

  it('permite regenerar desde PENDING_REVIEW y CHANGES_REQUESTED, pero no repetidamente', () => {
    expect(canPerform('PENDING_REVIEW', 'REQUEST_REGENERATION')).toBe(true)
    expect(canPerform('CHANGES_REQUESTED', 'REQUEST_REGENERATION')).toBe(true)
    expect(canPerform('REGENERATION_REQUESTED', 'REQUEST_REGENERATION')).toBe(false)
  })

  it('permite rechazar mientras el camino siga siendo revisable', () => {
    expect(canPerform('PENDING_REVIEW', 'REJECT')).toBe(true)
    expect(canPerform('REGENERATION_REQUESTED', 'REJECT')).toBe(true)
    expect(canPerform('APPROVED', 'REJECT')).toBe(false)
    expect(canPerform('REJECTED', 'REJECT')).toBe(false)
  })

  it('exige comentario salvo al aprobar', () => {
    expect(commentRequired('REQUEST_CHANGES')).toBe(true)
    expect(commentRequired('REQUEST_REGENERATION')).toBe(true)
    expect(commentRequired('REJECT')).toBe(true)
    expect(commentRequired('APPROVE')).toBe(false)
  })

  it('los estados terminales no admiten acciones ni edición', () => {
    expect(allowedActions('APPROVED')).toEqual([])
    expect(allowedActions('REJECTED')).toEqual([])
    expect(isTerminal('APPROVED')).toBe(true)
    expect(isTerminal('REJECTED')).toBe(true)
    expect(isReviewable('PENDING_REVIEW')).toBe(true)
    expect(isReviewable('APPROVED')).toBe(false)
  })

  it('solo se edita antes de aprobar o rechazar', () => {
    expect(isEditable('PENDING_REVIEW')).toBe(true)
    expect(isEditable('CHANGES_REQUESTED')).toBe(true)
    expect(isEditable('REGENERATION_REQUESTED')).toBe(false)
    expect(isEditable('APPROVED')).toBe(false)
  })
})

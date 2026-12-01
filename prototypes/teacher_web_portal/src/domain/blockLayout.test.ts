import { describe, expect, it } from 'vitest'

import type { ArtifactBlock, ArtifactType, TextBlockRole } from '../api/types'
import { makeRichContent } from '../test/factories'
import { layoutError } from './blockLayout'

const text = (role: TextBlockRole): ArtifactBlock => ({ kind: 'TEXT', role, text: 'Texto.' })
const steps: ArtifactBlock = { kind: 'STEPS', steps: [{ label: 'Paso', text: 'Hacer algo.' }], final_answer: 'x = 5' }
const visual: ArtifactBlock = { kind: 'VISUAL', spec: makeRichContent() }
const media = (media_kind: 'IMAGE' | 'VIDEO'): ArtifactBlock => ({
  kind: 'MEDIA',
  media_kind,
  request: { description: 'Una balanza.', purpose: 'Mostrar la igualdad.' },
  accessibility: { alt_text: 'Balanza', long_description: 'Dos platos a la misma altura.' },
})
const question: ArtifactBlock = { kind: 'QUESTION', rubric: { question_prompt: '¿x?', options: [] } }

// Mismos casos que el servidor (`block_rules._LAYOUT_RULES`): si cambia una regla allí, cambia aquí.
const CASES: [ArtifactType, ArtifactBlock[], boolean][] = [
  ['THEORETICAL_EXPLANATION', [text('INTRO'), text('DEFINITION'), media('IMAGE'), text('SUMMARY')], true],
  ['THEORETICAL_EXPLANATION', [text('SUMMARY'), text('DEFINITION')], false],
  ['CONTEXTUAL_ANALOGY', [text('CONTEXT'), visual, text('EXPLANATION')], true],
  ['CONTEXTUAL_ANALOGY', [text('EXPLANATION'), text('CONTEXT')], false],
  ['WORKED_EXAMPLE', [text('PROBLEM'), visual, steps, text('COMMON_MISTAKE'), text('SUMMARY')], true],
  ['WORKED_EXAMPLE', [steps, text('PROBLEM')], false],
  ['PRACTICE_EXERCISE', [text('PROBLEM'), question], true],
  ['PRACTICE_EXERCISE', [text('PROBLEM'), question, text('SUMMARY')], false],
  ['FORMATIVE_ASSESSMENT', [text('CONTEXT'), visual, question], true],
  ['FORMATIVE_ASSESSMENT', [question, question], false],
  ['VIDEO_LESSON', [text('INTRO'), media('VIDEO')], true],
  ['VIDEO_LESSON', [text('INTRO'), media('IMAGE')], false],
]

describe('layoutError (orden de las partes, ADR-014)', () => {
  it.each(CASES)('%s: %j → válido=%s', (type, blocks, valid) => {
    expect(layoutError(type, blocks) === null).toBe(valid)
  })

  it('explica el orden esperado en lenguaje docente', () => {
    expect(layoutError('WORKED_EXAMPLE', [steps, text('PROBLEM')])).toBe(
      'El orden de las partes no es válido. Este recurso lleva el enunciado del problema, una gráfica opcional, los pasos de la solución y, al final, un error frecuente y un resumen opcionales.',
    )
  })

  it('exige una definición o explicación en una explicación teórica', () => {
    expect(layoutError('THEORETICAL_EXPLANATION', [visual])).toBe(
      'Una explicación necesita al menos una parte de definición o de explicación.',
    )
  })
})

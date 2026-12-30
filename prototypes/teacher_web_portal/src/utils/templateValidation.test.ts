import { describe, expect, it } from 'vitest'

import { countWords, extractVariables, validateTemplate } from './templateValidation'

const VALID_TEMPLATE =
  'Parece que cometiste este error: {student_error}. Recuerda que {rule}. Intenta responder de nuevo pensando en: {guiding_question}.'

describe('validateTemplate (reglas R-GD del cliente móvil)', () => {
  it('acepta una plantilla de longitud correcta con marcadores conocidos', () => {
    const result = validateTemplate(VALID_TEMPLATE)
    expect(result.valid).toBe(true)
    expect(result.errors).toEqual([])
    expect(result.wordCount).toBeGreaterThanOrEqual(15)
    expect(result.wordCount).toBeLessThanOrEqual(60)
    expect(result.variables).toEqual(['student_error', 'rule', 'guiding_question'])
    expect(result.unknownVariables).toEqual([])
  })

  it('rechaza plantillas demasiado cortas', () => {
    const result = validateTemplate('Muy bien, inténtalo otra vez.')
    expect(result.valid).toBe(false)
    expect(result.errors[0]).toContain('al menos 15')
  })

  it('rechaza plantillas demasiado largas', () => {
    const result = validateTemplate(Array.from({ length: 70 }, (_, index) => `palabra${index}`).join(' '))
    expect(result.valid).toBe(false)
    expect(result.errors.some((error) => error.includes('máximo es 60'))).toBe(true)
  })

  it('rechaza marcadores desconocidos', () => {
    const result = validateTemplate(
      'Su error fue {error_desconocido}; recuerde revisar cada paso con calma antes de intentar responder de nuevo la pregunta propuesta.',
    )
    expect(result.valid).toBe(false)
    expect(result.errors.some((error) => error.includes('error_desconocido'))).toBe(true)
    expect(result.unknownVariables).toEqual(['error_desconocido'])
  })

  it('rechaza términos prohibidos', () => {
    const result = validateTemplate(
      'Como modelo de lenguaje, no puedo ayudarte a resolver esta ecuación porque no tengo acceso a tu libro de texto ni a los datos del problema.',
    )
    expect(result.valid).toBe(false)
    expect(result.errors.some((error) => error.includes('modelo'))).toBe(true)
  })

  it('rechaza plantillas vacías', () => {
    const result = validateTemplate('   ')
    expect(result.valid).toBe(false)
    expect(result.errors).toContain('La plantilla no puede estar vacía.')
  })

  it('advierte cuando falta el signo de puntuación final, sin invalidar', () => {
    const result = validateTemplate(
      'Su respuesta está muy cerca, revise cada paso del despeje y vuelva a intentarlo con tranquilidad',
    )
    expect(result.valid).toBe(true)
    expect(result.warnings.length).toBeGreaterThan(0)
  })

  it('extrae marcadores repetidos una sola vez y cuenta palabras correctamente', () => {
    expect(extractVariables('{concept} y {concept} y {rule}')).toEqual(['concept', 'rule'])
    expect(countWords('  una   frase  con   espacios ')).toBe(4)
  })
})

import { TEMPLATE_RULES, TEMPLATE_VARIABLES } from '../domain/catalog'

export interface TemplateValidation {
  valid: boolean
  errors: string[]
  warnings: string[]
  wordCount: number
  variables: string[]
  unknownVariables: string[]
}

const ALLOWED_VARIABLES: Set<string> = new Set(TEMPLATE_VARIABLES.map((variable) => variable.name))

export function extractVariables(text: string): string[] {
  const found = new Set<string>()
  const regex = /\{(\w+)\}/g
  let match: RegExpExecArray | null
  while ((match = regex.exec(text)) !== null) {
    found.add(match[1])
  }
  return Array.from(found)
}

export function countWords(text: string): number {
  return text
    .trim()
    .split(/\s+/)
    .filter(Boolean).length
}

/**
 * Validación en vivo de una plantilla de retroalimentación (D-08), con las reglas R-GD01/R-GD03
 * del cliente móvil: longitud 15–60 palabras, marcadores conocidos y términos prohibidos.
 */
export function validateTemplate(rawTemplate: string): TemplateValidation {
  const text = rawTemplate.trim()
  const wordCount = countWords(text)
  const variables = extractVariables(text)
  const unknownVariables = variables.filter((name) => !ALLOWED_VARIABLES.has(name))
  const errors: string[] = []
  const warnings: string[] = []

  if (text.length === 0) {
    errors.push('La plantilla no puede estar vacía.')
  } else {
    if (wordCount < TEMPLATE_RULES.minWords) {
      errors.push(`Tiene ${wordCount} palabras; se requieren al menos ${TEMPLATE_RULES.minWords}.`)
    }
    if (wordCount > TEMPLATE_RULES.maxWords) {
      errors.push(`Tiene ${wordCount} palabras; el máximo es ${TEMPLATE_RULES.maxWords}.`)
    }
    for (const rule of TEMPLATE_RULES.forbiddenPatterns) {
      if (rule.pattern.test(text)) errors.push(rule.message)
    }
    if (unknownVariables.length > 0) {
      errors.push(`Marcadores desconocidos: ${unknownVariables.map((name) => `{${name}}`).join(', ')}.`)
    }
    if (!/[.!?¡¿]$/.test(text)) {
      warnings.push('Se recomienda terminar la plantilla con un signo de puntuación.')
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    warnings,
    wordCount,
    variables,
    unknownVariables,
  }
}

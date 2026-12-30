/**
 * Orden admitido de las partes (bloques) de cada tipo de recurso, ADR-014 decisión 4.
 *
 * Copia de las reglas del servidor (`validation/block_rules.py`, `_LAYOUT_RULES`): el servidor sigue
 * siendo quien decide y responde 422 si el orden no se cumple. Aquí solo se avisa antes de guardar, en
 * lenguaje docente. Si cambia una regla en el servidor, se cambia también aquí y en sus pruebas.
 */

import type { ArtifactBlock, ArtifactType } from '../api/types'

interface LayoutRule {
  pattern: RegExp
  /** Orden esperado, explicado al docente. */
  description: string
}

const RULES: Record<ArtifactType, LayoutRule> = {
  THEORETICAL_EXPLANATION: {
    pattern: /^(TEXT:INTRO )?((TEXT:DEFINITION|TEXT:EXPLANATION|VISUAL|MEDIA:IMAGE) )+(TEXT:SUMMARY )?$/,
    description:
      'una introducción opcional; luego definiciones, explicaciones, gráficas o imágenes; y un resumen opcional al final',
  },
  CONTEXTUAL_ANALOGY: {
    pattern: /^TEXT:CONTEXT ((VISUAL|MEDIA:IMAGE) )?TEXT:EXPLANATION $/,
    description: 'la situación cotidiana, una gráfica o imagen opcional y la explicación al final',
  },
  WORKED_EXAMPLE: {
    pattern: /^TEXT:PROBLEM (VISUAL )?STEPS (TEXT:COMMON_MISTAKE )?(TEXT:SUMMARY )?$/,
    description:
      'el enunciado del problema, una gráfica opcional, los pasos de la solución y, al final, un error frecuente y un resumen opcionales',
  },
  PRACTICE_EXERCISE: {
    pattern: /^TEXT:PROBLEM (VISUAL )?QUESTION $/,
    description: 'el enunciado del problema, una gráfica opcional y la pregunta al final',
  },
  FORMATIVE_ASSESSMENT: {
    pattern: /^((TEXT:[A-Z_]+|VISUAL) )*QUESTION $/,
    description: 'textos o gráficas y la pregunta al final',
  },
  VIDEO_LESSON: {
    pattern: /^TEXT:[A-Z_]+ MEDIA:VIDEO $/,
    description: 'un texto y después el video',
  },
}

/** Clase de una parte tal como la usan las reglas: `TEXT:<rol>`, `MEDIA:<tipo>` o la clase. */
export function blockToken(block: ArtifactBlock): string {
  if (block.kind === 'TEXT') return `TEXT:${block.role}`
  if (block.kind === 'MEDIA') return `MEDIA:${block.media_kind}`
  return block.kind
}

/** Mensaje para el docente si el orden de las partes no es válido; `null` si lo es. */
export function layoutError(type: ArtifactType, blocks: ArtifactBlock[]): string | null {
  const rule = RULES[type]
  if (!rule) return null
  const tokens = blocks.map(blockToken)
  if (!rule.pattern.test(tokens.map((token) => `${token} `).join(''))) {
    return `El orden de las partes no es válido. Este recurso lleva ${rule.description}.`
  }
  if (type === 'THEORETICAL_EXPLANATION' && !tokens.some((t) => t === 'TEXT:DEFINITION' || t === 'TEXT:EXPLANATION')) {
    return 'Una explicación necesita al menos una parte de definición o de explicación.'
  }
  return null
}

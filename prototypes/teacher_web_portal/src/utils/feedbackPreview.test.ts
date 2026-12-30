import { describe, expect, it } from 'vitest'

import { feedbackPreview, findTemplate, interpolateTemplate } from './feedbackPreview'
import { makeNode } from '../test/factories'

describe('vista previa de retroalimentación', () => {
  const node = makeNode()
  const artifact = node.artifacts[1]

  it('interpola los marcadores con los valores disponibles', () => {
    const template = findTemplate(node.artifacts[0], 'CORRECT_REINFORCEMENT')
    expect(template).toBeDefined()
    const text = interpolateTemplate(template!, { rule: 'la propiedad de la igualdad', concept: 'ecuaciones' })
    expect(text).toContain('la propiedad de la igualdad')
    expect(text).not.toContain('{rule}')
  })

  it('conserva el marcador cuando no hay valor para reemplazarlo', () => {
    const template = findTemplate(node.artifacts[0], 'CORRECT_REINFORCEMENT')!
    expect(interpolateTemplate(template, {})).toContain('{rule}')
  })

  it('usa la plantilla de acierto cuando la opción es correcta', () => {
    const option = artifact.content_payload.assessment_rubric!.options[0]
    const text = feedbackPreview(artifact, node, option)
    expect(text).toContain('aplicaste')
    expect(text).not.toContain('{')
  })

  it('usa la plantilla de remediación cuando la opción es un distractor', () => {
    const option = artifact.content_payload.assessment_rubric!.options[1]
    const text = feedbackPreview(artifact, node, option)
    expect(text).toContain('cometiste este error')
    expect(text).not.toContain('{')
  })

  it('ofrece un mensaje por defecto si el artefacto no trae plantillas', () => {
    const bare = {
      ...artifact,
      content_payload: { ...artifact.content_payload, static_templates: [] },
    }
    const option = bare.content_payload.assessment_rubric!.options[1]
    expect(feedbackPreview(bare, node, option)).toContain('Revisemos')
  })
})

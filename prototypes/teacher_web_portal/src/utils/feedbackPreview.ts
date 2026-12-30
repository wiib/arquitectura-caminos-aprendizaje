import type { AssessmentOption, EducationalArtifact, LearningNode, StaticFeedbackTemplate } from '../api/types'

/**
 * Simulación de la retroalimentación que verá el estudiante al elegir una opción (vista previa D-07).
 * Reproduce la interpolación de plantillas del motor de adaptación con datos de ejemplo.
 */
export function interpolateTemplate(template: StaticFeedbackTemplate, values: Record<string, string>): string {
  return template.raw_template_text.replace(/\{(\w+)\}/g, (match, name: string) => values[name] ?? match)
}

export function findTemplate(
  artifact: EducationalArtifact,
  category: StaticFeedbackTemplate['feedback_category'],
): StaticFeedbackTemplate | undefined {
  return artifact.content_payload.static_templates.find((template) => template.feedback_category === category)
}

export function feedbackPreview(
  artifact: EducationalArtifact,
  node: LearningNode,
  option: AssessmentOption,
): string {
  const values: Record<string, string> = {
    student_error: option.pedagogical_explanation,
    rule: node.concept_key.replace(/_/g, ' '),
    guiding_question: artifact.content_payload.hints[0] ?? '¿qué paso aplicarías ahora?',
    concept: node.title,
  }

  const preferred = option.is_correct ? 'CORRECT_REINFORCEMENT' : 'MISCONCEPTION_REMEDIATION'
  const template = findTemplate(artifact, preferred) ?? artifact.content_payload.static_templates[0]

  if (template) return interpolateTemplate(template, values)

  return option.is_correct
    ? `¡Bien hecho! ${option.pedagogical_explanation}`
    : `Revisemos: ${option.pedagogical_explanation}`
}

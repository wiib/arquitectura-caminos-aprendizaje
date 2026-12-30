/**
 * Catálogo de opciones y etiquetas en lenguaje docente (D-04, D-06, D-07, D-08).
 * El portal nunca muestra jerga técnica (RF-05): aquí viven los textos que sí ve el docente.
 */

import type {
  ArtifactBlock,
  ArtifactType,
  BloomLevel,
  ComparisonOperator,
  ContentOrigin,
  EdgeType,
  FeedbackCategory,
  MaterialRole,
  NodeType,
  PlanReviewAction,
  PlanStatus,
  ReviewAction,
  ReviewStatus,
  SubjectArea,
  TargetGradeLevel,
  TextBlockRole,
} from '../api/types'

export interface Option<T extends string> {
  value: T
  label: string
  hint?: string
}

export const SUBJECT_OPTIONS: Option<SubjectArea>[] = [
  { value: 'MATHEMATICS', label: 'Matemática' },
  { value: 'PHYSICS', label: 'Física' },
  { value: 'CHEMISTRY', label: 'Química' },
  { value: 'NATURAL_SCIENCES', label: 'Ciencias Naturales' },
  { value: 'TECHNOLOGY', label: 'Tecnología' },
]

export const GRADE_OPTIONS: Option<TargetGradeLevel>[] = [
  { value: 'EGB_SUPERIOR_8VO', label: '8vo de básica' },
  { value: 'EGB_SUPERIOR_9NO', label: '9no de básica' },
  { value: 'EGB_SUPERIOR_10MO', label: '10mo de básica' },
]

/** Taxonomía de Bloom explicada con verbos y ejemplos para docentes (D-04 paso 2). */
export const BLOOM_OPTIONS: Option<BloomLevel>[] = [
  { value: 'REMEMBER', label: 'Recordar', hint: 'Repetir o reconocer definiciones, fórmulas y datos básicos.' },
  { value: 'UNDERSTAND', label: 'Comprender', hint: 'Explicar con sus palabras qué significa un concepto.' },
  { value: 'APPLY', label: 'Aplicar', hint: 'Resolver un problema nuevo con lo que ya aprendió.' },
  { value: 'ANALYZE', label: 'Analizar', hint: 'Descomponer un problema y encontrar la relación entre sus partes.' },
  { value: 'EVALUATE', label: 'Evaluar', hint: 'Justificar por qué una solución es mejor que otra.' },
  { value: 'CREATE', label: 'Crear', hint: 'Diseñar o plantear un problema o modelo propio.' },
]

export const ARTIFACT_TYPE_OPTIONS: Option<ArtifactType>[] = [
  { value: 'THEORETICAL_EXPLANATION', label: 'Explicación', hint: 'Desarrollo teórico del concepto.' },
  { value: 'CONTEXTUAL_ANALOGY', label: 'Analogía', hint: 'Comparación con situaciones cotidianas.' },
  { value: 'WORKED_EXAMPLE', label: 'Ejemplo resuelto', hint: 'Problema resuelto paso a paso.' },
  { value: 'PRACTICE_EXERCISE', label: 'Ejercicio', hint: 'Práctica guiada con pistas.' },
  { value: 'FORMATIVE_ASSESSMENT', label: 'Evaluación', hint: 'Pregunta con opciones y retroalimentación.' },
  { value: 'VIDEO_LESSON', label: 'Video', hint: 'Clase en video (usted la produce con una guía).' },
]

export type Tone = 'neutral' | 'info' | 'ok' | 'warn' | 'danger' | 'violet'

export interface Meta<T extends string> {
  value: T
  label: string
  tone: Tone
}

export const STATUS_META: Record<ReviewStatus, Meta<ReviewStatus>> = {
  PENDING_REVIEW: { value: 'PENDING_REVIEW', label: 'Pendiente de revisión', tone: 'warn' },
  CHANGES_REQUESTED: { value: 'CHANGES_REQUESTED', label: 'Cambios solicitados', tone: 'info' },
  REGENERATION_REQUESTED: { value: 'REGENERATION_REQUESTED', label: 'Regeneración solicitada', tone: 'violet' },
  APPROVED: { value: 'APPROVED', label: 'Aprobado', tone: 'ok' },
  REJECTED: { value: 'REJECTED', label: 'Rechazado', tone: 'neutral' },
}

export const STATUS_ORDER: ReviewStatus[] = [
  'PENDING_REVIEW',
  'CHANGES_REQUESTED',
  'REGENERATION_REQUESTED',
  'APPROVED',
  'REJECTED',
]

/** Estados del plan estructural (Fase 3), en lenguaje docente. */
export const PLAN_STATUS_META: Record<PlanStatus, Meta<PlanStatus>> = {
  PENDING_PLAN_REVIEW: { value: 'PENDING_PLAN_REVIEW', label: 'Estructura pendiente de revisión', tone: 'warn' },
  CHANGES_REQUESTED: { value: 'CHANGES_REQUESTED', label: 'Cambios solicitados', tone: 'info' },
  PLAN_APPROVED: { value: 'PLAN_APPROVED', label: 'Estructura aprobada', tone: 'ok' },
  MATERIALIZING: { value: 'MATERIALIZING', label: 'Generando contenido', tone: 'violet' },
  MATERIALIZED: { value: 'MATERIALIZED', label: 'Contenido generado', tone: 'ok' },
  MATERIALIZATION_FAILED: { value: 'MATERIALIZATION_FAILED', label: 'Generación interrumpida', tone: 'danger' },
  REJECTED: { value: 'REJECTED', label: 'Estructura rechazada', tone: 'neutral' },
}

export const PLAN_STATUS_ORDER: PlanStatus[] = [
  'PENDING_PLAN_REVIEW',
  'CHANGES_REQUESTED',
  'PLAN_APPROVED',
  'MATERIALIZING',
  'MATERIALIZED',
  'MATERIALIZATION_FAILED',
  'REJECTED',
]

export const PLAN_ACTION_LABELS: Record<PlanReviewAction, string> = {
  APPROVE: 'Aprobar estructura',
  REQUEST_CHANGES: 'Pedir ajustes',
  REJECT: 'Rechazar estructura',
}

export const ORIGIN_META: Record<ContentOrigin, Meta<ContentOrigin>> = {
  AI_GENERATED: { value: 'AI_GENERATED', label: 'Generado por IA', tone: 'info' },
  TEACHER_EDITED: { value: 'TEACHER_EDITED', label: 'Editado por docente', tone: 'violet' },
  TEACHER_MANUAL: { value: 'TEACHER_MANUAL', label: 'Material propio', tone: 'ok' },
}

export const ACTION_LABELS: Record<ReviewAction, string> = {
  APPROVE: 'Aprobar y publicar',
  REQUEST_CHANGES: 'Solicitar cambios',
  REQUEST_REGENERATION: 'Regenerar con instrucciones',
  REJECT: 'Rechazar',
}

/** Mismos hechos, en pasado, para el historial y las fichas publicadas. */
export const ACTION_PAST_LABELS: Record<ReviewAction, string> = {
  APPROVE: 'Aprobado',
  REQUEST_CHANGES: 'Cambios solicitados',
  REQUEST_REGENERATION: 'Regeneración solicitada',
  REJECT: 'Rechazado',
}

export const NODE_TYPE_META: Record<NodeType, { label: string; tone: Tone; hint: string }> = {
  STANDARD: { label: 'Nodo estándar', tone: 'info', hint: 'Contenido principal del camino.' },
  REMEDIATION: { label: 'Refuerzo', tone: 'warn', hint: 'Se activa si el estudiante no domina el concepto.' },
  ACCELERATION: { label: 'Avance', tone: 'ok', hint: 'Se activa si el estudiante demuestra dominio previo.' },
  CHECKPOINT: { label: 'Punto de control', tone: 'violet', hint: 'Verificación intermedia de dominio.' },
}

export const EDGE_TYPE_META: Record<EdgeType, { label: string; dashed: boolean }> = {
  PREREQUISITE: { label: 'Prerrequisito', dashed: false },
  REMEDIATION_BRANCH: { label: 'Refuerzo', dashed: true },
  ACCELERATION_SHORTCUT: { label: 'Atajo de avance', dashed: true },
}

export const OPERATOR_LABELS: Record<ComparisonOperator, string> = {
  LT: '<',
  LTE: '≤',
  GT: '>',
  GTE: '≥',
  EQ: '=',
}

export const MATERIAL_ROLE_META: Record<MaterialRole, { label: string; hint: string }> = {
  REFERENCE: { label: 'Material de referencia', hint: 'Orienta la generación; el currículo oficial prevalece.' },
  FINAL: { label: 'Material definitivo', hint: 'Reemplaza el contenido generado de un recurso.' },
}

export const FEEDBACK_CATEGORY_OPTIONS: Option<FeedbackCategory>[] = [
  { value: 'CORRECT_REINFORCEMENT', label: 'Refuerzo de acierto', hint: 'Cuando el estudiante responde correctamente.' },
  { value: 'MISCONCEPTION_REMEDIATION', label: 'Remediación de error', hint: 'Cuando falla por un error conceptual conocido.' },
  { value: 'SOCRATIC_HINT', label: 'Pista socrática', hint: 'Cuando necesita una guía para seguir pensando.' },
  { value: 'GENERAL_ENCOURAGEMENT', label: 'Ánimo general', hint: 'Para acompañar el esfuerzo del estudiante.' },
]

/** Variables disponibles en las plantillas de retroalimentación (D-08). */
export const TEMPLATE_VARIABLES = [
  { name: 'student_error', description: 'Descripción del error del estudiante.' },
  { name: 'rule', description: 'Regla o propiedad matemática aplicable.' },
  { name: 'guiding_question', description: 'Pregunta que guía el razonamiento.' },
  { name: 'concept', description: 'Concepto o destreza en juego.' },
] as const

/**
 * Reglas de validación de plantillas (espejo de R-GD01/R-GD03 del cliente móvil).
 * La interfaz usa 15–60 palabras (más estricto que los guardrails 12–65 del backend),
 * de modo que toda plantilla validada aquí sigue siendo un respaldo válido en el móvil.
 */
export const TEMPLATE_RULES = {
  minWords: 15,
  maxWords: 60,
  forbiddenPatterns: [
    { pattern: /como modelo de lenguaje/i, message: 'No puede mencionar que proviene de un modelo.' },
    { pattern: /as an ai/i, message: 'No puede mencionar que proviene de un modelo.' },
    { pattern: /\b(tonto|inutil|inútil|torpe|burro|fracaso)\b/i, message: 'No puede usar calificativos negativos.' },
    { pattern: /```/, message: 'No puede contener bloques de código.' },
  ],
}

export function labelOf<T extends string>(options: Option<T>[], value: T | null | undefined): string {
  if (!value) return '—'
  return options.find((option) => option.value === value)?.label ?? value
}

export function bloomLabel(value: BloomLevel): string {
  return labelOf(BLOOM_OPTIONS, value)
}

export function artifactTypeLabel(value: ArtifactType): string {
  return labelOf(ARTIFACT_TYPE_OPTIONS, value)
}

export const TEXT_ROLE_LABELS: Record<TextBlockRole, string> = {
  INTRO: 'Introducción',
  CONTEXT: 'Situación cotidiana',
  DEFINITION: 'Definición',
  EXPLANATION: 'Explicación',
  PROBLEM: 'Enunciado del problema',
  COMMON_MISTAKE: 'Error frecuente',
  SUMMARY: 'Resumen',
}

const VISUAL_LABELS: Record<string, string> = {
  CARTESIAN_PLOT: 'Gráfica',
  NUMBER_LINE: 'Recta numérica',
  SIMULATION: 'Simulación',
  BLOCK_DIAGRAM: 'Diagrama de bloques',
}

/** Nombre docente de una parte del recurso (bloque, ADR-014); nunca muestra la clase técnica. */
export function blockLabel(block: ArtifactBlock): string {
  switch (block.kind) {
    case 'TEXT':
      return TEXT_ROLE_LABELS[block.role] ?? 'Texto'
    case 'STEPS':
      return 'Pasos de la solución'
    case 'VISUAL':
      return VISUAL_LABELS[block.spec?.kind] ?? 'Gráfica'
    case 'MEDIA':
      return block.media_kind === 'VIDEO' ? 'Video' : 'Imagen'
    case 'QUESTION':
      return 'Pregunta'
    default:
      return 'Parte del recurso'
  }
}

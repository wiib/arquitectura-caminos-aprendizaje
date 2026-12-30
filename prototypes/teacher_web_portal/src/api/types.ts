/**
 * Espejos TypeScript de los contratos Pydantic del backend
 * (src/shared/models y src/cloud_generation_service). No incluir lógica de negocio aquí.
 */

export type ReviewStatus =
  | 'PENDING_REVIEW'
  | 'APPROVED'
  | 'CHANGES_REQUESTED'
  | 'REGENERATION_REQUESTED'
  | 'REJECTED'

export type ReviewAction = 'APPROVE' | 'REQUEST_CHANGES' | 'REQUEST_REGENERATION' | 'REJECT'

export type ReviewScopeMode = 'FULL_PATH' | 'NODES'

export type ContentOrigin = 'AI_GENERATED' | 'TEACHER_EDITED' | 'TEACHER_MANUAL'

export type ArtifactType =
  | 'THEORETICAL_EXPLANATION'
  | 'CONTEXTUAL_ANALOGY'
  | 'WORKED_EXAMPLE'
  | 'PRACTICE_EXERCISE'
  | 'FORMATIVE_ASSESSMENT'
  | 'VIDEO_LESSON'

export type FeedbackCategory =
  | 'CORRECT_REINFORCEMENT'
  | 'MISCONCEPTION_REMEDIATION'
  | 'SOCRATIC_HINT'
  | 'GENERAL_ENCOURAGEMENT'

export type BloomLevel =
  | 'REMEMBER'
  | 'UNDERSTAND'
  | 'APPLY'
  | 'ANALYZE'
  | 'EVALUATE'
  | 'CREATE'

export type NodeType = 'STANDARD' | 'REMEDIATION' | 'ACCELERATION' | 'CHECKPOINT'

export type EdgeType = 'PREREQUISITE' | 'REMEDIATION_BRANCH' | 'ACCELERATION_SHORTCUT'

export type ComparisonOperator = 'LT' | 'LTE' | 'GT' | 'GTE' | 'EQ'

export type SubjectArea =
  | 'MATHEMATICS'
  | 'PHYSICS'
  | 'CHEMISTRY'
  | 'NATURAL_SCIENCES'
  | 'TECHNOLOGY'

export type TargetGradeLevel = 'EGB_SUPERIOR_8VO' | 'EGB_SUPERIOR_9NO' | 'EGB_SUPERIOR_10MO'

export type MaterialRole = 'REFERENCE' | 'FINAL'

export type MaterialKind = 'PDF' | 'IMAGE' | 'VIDEO' | 'TEXT' | 'OTHER'

// --------------------------------------------------------------------------- grafo
export interface TriggerCondition {
  operator: ComparisonOperator
  mastery_value: number
}

export interface LearningEdge {
  source_node_id: string
  target_node_id: string
  edge_type: EdgeType
  trigger_condition?: TriggerCondition | null
}

export interface StaticFeedbackTemplate {
  template_id: string
  feedback_category: FeedbackCategory
  raw_template_text: string
  variables: string[]
}

export interface AssessmentOption {
  option_id: string
  text: string
  is_correct: boolean
  pedagogical_explanation: string
  misconception_type?: string | null
}

export interface AssessmentRubric {
  question_prompt: string
  options: AssessmentOption[]
}

export interface VideoScene {
  scene_number: number
  duration_seconds: number
  narration: string
  visual_description: string
  generation_prompt: string
  on_screen_text?: string | null
}

export interface VideoProductionBrief {
  title: string
  learning_objective: string
  target_audience: string
  recommended_tool: string
  total_duration_seconds: number
  script_summary: string
  scenes: VideoScene[]
  production_steps: string[]
  technical_recommendations: string[]
  review_checklist: string[]
  upload_instructions: string
}

export interface LinearSeries {
  label: string
  slope: number
  intercept: number
}

export interface RichContentAccessibility {
  alt_text: string
  long_description: string
}

export interface CartesianPlotContent {
  kind: 'CARTESIAN_PLOT'
  spec_version: number
  x_min: number
  x_max: number
  y_min: number
  y_max: number
  x_label: string
  y_label: string
  series: LinearSeries[]
  interactive: boolean
  accessibility: RichContentAccessibility
}

// Visualizaciones declarativas de ADR-014 §6. El servidor valida los rangos; el portal solo dibuja.
export interface NumberLinePoint {
  value: number
  label: string
  filled?: boolean
}

export interface NumberLineInterval {
  start: number
  end: number
  start_open?: boolean
  end_open?: boolean
  /** El intervalo sigue a la izquierda más allá de la recta; `start` es `x_min` (B-D16). */
  unbounded_start?: boolean
  /** El intervalo sigue a la derecha más allá de la recta; `end` es `x_max` (B-D16). */
  unbounded_end?: boolean
  label?: string | null
}

export interface NumberLineJump {
  start: number
  end: number
  label: string
}

export interface NumberLineContent {
  kind: 'NUMBER_LINE'
  spec_version: number
  x_min: number
  x_max: number
  tick_step: number
  points?: NumberLinePoint[]
  intervals?: NumberLineInterval[]
  jumps?: NumberLineJump[]
  accessibility: RichContentAccessibility
}

export type SimulationTemplate = 'NEWTON_SECOND_LAW' | 'DENSITY_FLOAT_SINK'
export type SimulationParameterName =
  | 'mass_kg'
  | 'force_n'
  | 'object_density_g_cm3'
  | 'fluid_density_g_cm3'

export interface SimulationParameter {
  name: SimulationParameterName
  value: number
  adjustable?: boolean
}

export interface SimulationContent {
  kind: 'SIMULATION'
  spec_version: number
  template: SimulationTemplate
  parameters: SimulationParameter[]
  accessibility: RichContentAccessibility
}

export type DiagramShape = 'START' | 'STEP' | 'DECISION' | 'END'
export type DiagramLayoutKind = 'CHAIN' | 'CYCLE' | 'BRANCH'

export interface DiagramNode {
  key: string
  label: string
  shape: DiagramShape
}

export interface DiagramEdge {
  source: string
  target: string
  label?: string | null
}

export interface BlockDiagramContent {
  kind: 'BLOCK_DIAGRAM'
  spec_version: number
  layout: DiagramLayoutKind
  nodes: DiagramNode[]
  edges: DiagramEdge[]
  accessibility: RichContentAccessibility
}

export type VisualSpec = CartesianPlotContent | NumberLineContent | SimulationContent | BlockDiagramContent

// Cuerpo por bloques (ADR-014). El servidor asigna `block_id` y deriva `text_content` y
// `assessment_rubric` de los bloques; un artefacto sin bloques usa `text_content` como antes.
export type TextBlockRole =
  | 'INTRO'
  | 'CONTEXT'
  | 'DEFINITION'
  | 'EXPLANATION'
  | 'PROBLEM'
  | 'COMMON_MISTAKE'
  | 'SUMMARY'

export interface TextBlock {
  kind: 'TEXT'
  block_id?: string | null
  role: TextBlockRole
  text: string
}

export interface StepItem {
  label: string
  text: string
  expression?: string | null
}

export interface StepsBlock {
  kind: 'STEPS'
  block_id?: string | null
  steps: StepItem[]
  final_answer?: string | null
}

export interface VisualBlock {
  kind: 'VISUAL'
  block_id?: string | null
  spec: VisualSpec
}

export type MediaSlotKind = 'IMAGE' | 'VIDEO'

export interface MediaBlock {
  kind: 'MEDIA'
  block_id?: string | null
  media_kind: MediaSlotKind
  request: { description: string; purpose: string }
  accessibility: RichContentAccessibility
  asset?: { asset_id: string } | null
}

// Imágenes de los espacios MEDIA (ADR-015, RF-29). Solo la API del borrador las describe; el bundle lleva
// únicamente `asset.asset_id`.
export type MediaAssetStatus = 'PENDING_REVIEW' | 'ACCEPTED' | 'REJECTED' | 'REMOVED'

export interface MediaAsset {
  asset_id: string
  draft_id: string
  artifact_id: string
  block_id: string
  media_kind: string
  mime_type: string
  filename: string
  sha256: string
  size_bytes: number
  width: number
  height: number
  origin: ContentOrigin
  status: MediaAssetStatus
  created_by: string
  created_at: string
  decided_by?: string | null
  decided_at?: string | null
}

/** Elemento de `GET /drafts/{id}/media`: el archivo, el espacio que ocupa y si quedó sin espacio. */
export interface DraftMediaItem extends MediaAsset {
  placed_block_id: string | null
  unplaced: boolean
}

export type MediaEventAction = 'GENERATED' | 'UPLOADED' | 'ACCEPTED' | 'REJECTED' | 'REMOVED' | 'PLACED' | 'DISCARDED'

export interface MediaEvent {
  event_id: string
  at: string
  actor_id: string
  action: MediaEventAction
  asset_id: string
  block_id?: string | null
  detail?: string | null
}

export interface QuestionBlock {
  kind: 'QUESTION'
  block_id?: string | null
  rubric: AssessmentRubric
}

export type ArtifactBlock = TextBlock | StepsBlock | VisualBlock | MediaBlock | QuestionBlock

export interface ArtifactPayload {
  text_content: string
  hints: string[]
  assessment_rubric?: AssessmentRubric | null
  static_templates: StaticFeedbackTemplate[]
  video_brief?: VideoProductionBrief | null
  media_material_id?: string | null
  rich_content?: CartesianPlotContent | null
  blocks?: ArtifactBlock[] | null
  speech_text?: string | null
}

export interface EducationalArtifact {
  artifact_id: string
  artifact_type: ArtifactType
  content_payload: ArtifactPayload
  origin: ContentOrigin
}

export interface LearningNode {
  node_id: string
  title: string
  node_type: NodeType
  bloom_level: BloomLevel
  concept_key: string
  mastery_threshold: number
  artifacts: EducationalArtifact[]
}

export interface CurriculumMetadata {
  title: string
  subject: SubjectArea
  target_level: TargetGradeLevel
  learning_objective: string
  bloom_target: BloomLevel
  rag_source_references: string[]
}

export interface LearningPathBundle {
  bundle_id: string
  version: number
  curriculum_metadata: CurriculumMetadata
  nodes: LearningNode[]
  edges: LearningEdge[]
}

// --------------------------------------------------------------------------- gobernanza
export interface ReviewRecord {
  review_id: string
  reviewer_id: string
  action: ReviewAction
  comment?: string | null
  target_node_id?: string | null
  target_artifact_id?: string | null
  scope_mode: ReviewScopeMode
  target_node_ids: string[]
  target_artifact_ids: string[]
  /** Bloques de un único artefacto cuando la regeneración es por partes (B-D12). */
  target_block_ids?: string[]
  decided_at: string
}

export interface ReviewableDraft {
  draft_id: string
  owner_id: string
  assigned_reviewer_ids: string[]
  status: ReviewStatus
  bundle: LearningPathBundle
  generation_request: Record<string, unknown>
  generation_metrics: Record<string, unknown>
  reference_material_ids: string[]
  review_history: ReviewRecord[]
  /** Historial de las imágenes de los espacios MEDIA (ADR-015 §5). */
  media_events?: MediaEvent[]
  regeneration_count: number
  revision: number
  published_sha256?: string | null
  created_at: string
  updated_at: string
}

export interface DraftVersionInfo {
  revision: number
  bundle_version: number
  status: ReviewStatus
  reason: string
  saved_at: string
}

export interface DraftVersion extends DraftVersionInfo {
  bundle: LearningPathBundle
}

export interface ChangedNode {
  node_id: string
  title: string
  fields?: string[]
}

export interface BlockChanges {
  added: string[]
  removed: string[]
  modified: string[]
  reordered: boolean
}

export interface ChangedArtifact {
  artifact_id: string
  node_id: string
  artifact_type: ArtifactType
  fields?: string[]
  /** Cambios por parte cuando el recurso tiene cuerpo por bloques (ADR-014). */
  blocks?: BlockChanges | null
}

export interface ChangedEdge {
  source_node_id: string
  target_node_id: string
  edge_type: EdgeType
}

/** Resultado de comparar dos revisiones (GET /drafts/{id}/diff). */
export interface BundleDiff {
  is_empty: boolean
  nodes_added: ChangedNode[]
  nodes_removed: ChangedNode[]
  nodes_modified: ChangedNode[]
  artifacts_added: ChangedArtifact[]
  artifacts_removed: ChangedArtifact[]
  artifacts_modified: ChangedArtifact[]
  edges_added: ChangedEdge[]
  edges_removed: ChangedEdge[]
}

export interface DraftVersionDiff {
  from: DraftVersionInfo | null
  to: DraftVersionInfo
  changes: BundleDiff
  is_initial: boolean
}

export interface ReferenceMaterial {
  material_id: string
  role: MaterialRole
  kind: MaterialKind
  filename: string
  description?: string | null
  sha256: string
  size_bytes: number
  uploaded_by: string
  draft_id?: string | null
  target_node_id?: string | null
  target_artifact_id?: string | null
  extracted_text?: string | null
  uploaded_at: string
}

export interface DraftSummary {
  draft_id: string
  bundle_id: string
  status: ReviewStatus
  title: string
  subject: SubjectArea
  grade_level: TargetGradeLevel
  bloom_target: BloomLevel
  rag_source_references: string[]
  /** Destreza elegida en el asistente (ADR-019); null en los borradores anteriores. */
  curriculum_standard_code?: string | null
  version: number
  revision: number
  node_count: number
  artifact_count: number
  reference_material_count: number
  regeneration_count: number
  owner_id: string
  assigned_reviewer_ids: string[]
  last_decision: {
    action: ReviewAction
    reviewer_id: string
    comment?: string | null
    target_node_id?: string | null
    target_artifact_id?: string | null
    scope_mode?: ReviewScopeMode
    target_node_ids?: string[]
    target_artifact_ids?: string[]
    target_block_ids?: string[]
    decided_at: string
  } | null
  published_sha256?: string | null
  created_at: string
  updated_at: string
}

export interface DocumentedMisconception {
  type: string
  description: string
}

export interface CurriculumSkill {
  fragment_id: string
  curriculum_standard_code: string
  topic: string
  subject?: SubjectArea | null
  grade_level?: TargetGradeLevel | null
  official_source: string
  content_text: string
  key_concepts: string[]
  documented_misconceptions: DocumentedMisconception[]
}

// --------------------------------------------------------------------------- peticiones
export interface GenerateLearningPathRequest {
  subject: SubjectArea
  grade_level: TargetGradeLevel
  learning_objective: string
  bloom_target: BloomLevel
  reference_material_ids: string[]
  reviewer_ids: string[]
  requested_artifact_types: ArtifactType[]
  /** Código de la destreza elegida (p. ej. M.4.1.20); opcional (ADR-019). */
  curriculum_standard_code?: string | null
}

export interface GenerationResponse {
  draft_id: string
  bundle_id: string
  version: number
  status: ReviewStatus
  validation_passed: boolean
  generation_metrics: Record<string, unknown>
  bundle_payload: LearningPathBundle
  next_step: string
}

export interface ReviewDecisionRequest {
  action: ReviewAction
  comment?: string
  target_node_id?: string
  target_artifact_id?: string
  scope_mode?: ReviewScopeMode
  target_node_ids?: string[]
  target_artifact_ids?: string[]
  target_block_ids?: string[]
}

export interface MaterialUploadRequest {
  file: File
  role: MaterialRole
  description?: string
  draft_id?: string
  target_node_id?: string
  target_artifact_id?: string
}

// --------------------------------------------------------------------------- plan estructural (Fase 3)
export type PlanStatus =
  | 'PENDING_PLAN_REVIEW'
  | 'CHANGES_REQUESTED'
  | 'PLAN_APPROVED'
  | 'MATERIALIZING'
  | 'MATERIALIZED'
  | 'MATERIALIZATION_FAILED'
  | 'REJECTED'

export type PlanReviewAction = 'APPROVE' | 'REQUEST_CHANGES' | 'REJECT'

export interface PlannedArtifact {
  artifact_id: string
  artifact_type: ArtifactType
  purpose: string
}

export interface SkeletonNode {
  node_id: string
  title: string
  node_type: NodeType
  bloom_level: BloomLevel
  concept_key: string
  mastery_threshold: number
  rationale: string
  planned_artifacts: PlannedArtifact[]
}

export interface PathSkeleton {
  plan_id: string
  version: number
  curriculum_metadata: CurriculumMetadata
  nodes: SkeletonNode[]
  edges: LearningEdge[]
}

export interface PlanDraft {
  plan_id: string
  owner_id: string
  assigned_reviewer_ids: string[]
  status: PlanStatus
  plan: PathSkeleton
  generation_request: Record<string, unknown>
  generation_metrics: Record<string, unknown>
  reference_material_ids: string[]
  review_history: ReviewRecord[]
  revision: number
  materialization_job_id?: string | null
  materialized_draft_id?: string | null
  created_at: string
  updated_at: string
}

export interface PlanLastDecision {
  action: ReviewAction
  reviewer_id: string
  comment?: string | null
  decided_at: string
}

export interface PlanSummary {
  plan_id: string
  status: PlanStatus
  title: string
  subject: SubjectArea
  grade_level: TargetGradeLevel
  bloom_target: BloomLevel
  node_count: number
  artifact_count: number
  owner_id: string
  assigned_reviewer_ids: string[]
  revision: number
  last_decision: PlanLastDecision | null
  created_at: string
  updated_at: string
}

export interface CreatePlanRequest {
  subject: SubjectArea
  grade_level: TargetGradeLevel
  learning_objective: string
  bloom_target: BloomLevel
  model_preference?: string | null
  reference_material_ids: string[]
  reviewer_ids: string[]
  requested_artifact_types: ArtifactType[]
  /** Código de la destreza elegida (p. ej. M.4.1.20); opcional (ADR-019). */
  curriculum_standard_code?: string | null
}

export interface PlanResponse {
  plan_id: string
  status: PlanStatus
  plan: PathSkeleton
  generation_metrics: Record<string, unknown>
  validation_warnings: string[]
  next_step: string
}

export interface PlanReviewRequest {
  action: PlanReviewAction
  comment?: string
}

export type MaterializationJobStatus = 'QUEUED' | 'RUNNING' | 'PARTIAL' | 'COMPLETED' | 'FAILED'
export type NodeJobStatus = 'PENDING' | 'RUNNING' | 'SUCCEEDED' | 'FAILED'

export interface NodeJobState {
  node_id: string
  status: NodeJobStatus
  attempts: number
  metrics: Record<string, unknown>
  error?: string | null
  artifacts: EducationalArtifact[]
  started_at?: string | null
  finished_at?: string | null
}

export interface MaterializationTotals {
  nodes_completed: number
  nodes_pending: number
  nodes_failed: number
  attempts: number
  prompt_tokens: number
  completion_tokens: number
  reasoning_tokens: number
  text_completion_tokens: number
  total_tokens: number
  total_generation_time_ms: number
  estimated_cost_usd: number
  cache_hit_tokens: number
  cache_miss_tokens: number
}

export interface MaterializationJob {
  job_id: string
  plan_id: string
  plan_version: number
  status: MaterializationJobStatus
  nodes: Record<string, NodeJobState>
  order: string[]
  totals: MaterializationTotals
  bundle_id?: string | null
  draft_id?: string | null
  error?: string | null
  model_preference?: string | null
  max_parallel_nodes: number
  created_at: string
  updated_at: string
}

// ---------------------------------------------------------------------------------------------- cursos (D-03)
/** Curso del docente con su código de clase y los caminos asignados (`bundle_id`); la app se vincula con el código. */
export interface Course {
  course_id: string
  name: string
  class_code: string
  bundle_ids: string[]
  /** Caminos de otros docentes usados tal como están: bundle_id → versión aceptada (ADR-019). */
  reused_versions?: Record<string, number>
}

// --------------------------------------------------------------------------- reutilización de caminos (ADR-019)
export type SharedPathStatus = 'APPROVED' | 'IN_REVIEW'
export type SkillMatch = 'SKILL' | 'RELATED'

/** Camino de otro docente, sin datos que lo identifiquen (GET /shared-paths). */
export interface SharedPathSummary {
  bundle_id: string
  title: string
  learning_objective: string
  subject: SubjectArea
  grade_level: TargetGradeLevel
  bloom_target: BloomLevel
  status: SharedPathStatus
  has_approved_version: boolean
  version: number
  node_count: number
  artifact_count: number
  curriculum_standard_code?: string | null
  match?: SkillMatch | null
  updated_at: string
}

export interface SharedPathPreview extends SharedPathSummary {
  bundle: LearningPathBundle
}

export interface SharedPathQuery {
  skill_code?: string
  status?: SharedPathStatus
  subject?: SubjectArea
  grade_level?: TargetGradeLevel
}

/** Versión nueva de un camino que el docente usa tal como está (GET /notifications). */
export interface PathUpdateNotice {
  kind: 'PATH_UPDATE'
  bundle_id: string
  title: string
  current_version: number
  new_version: number
  courses: { course_id: string; name: string }[]
  changes: BundleDiff
  published_at: string
}

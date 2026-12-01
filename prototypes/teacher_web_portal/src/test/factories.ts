import type {
  ArtifactPayload,
  CartesianPlotContent,
  DraftMediaItem,
  DraftSummary,
  EducationalArtifact,
  LearningNode,
  LearningPathBundle,
  MaterializationJob,
  PathSkeleton,
  PlanDraft,
  PlanSummary,
  ReferenceMaterial,
  SkeletonNode,
  ReviewableDraft,
  VideoProductionBrief,
} from '../api/types'

export function makePayload(overrides: Partial<ArtifactPayload> = {}): ArtifactPayload {
  return {
    text_content: 'Una ecuación de primer grado con una incógnita se resuelve despejando la variable.',
    hints: ['Identifica los términos semejantes.', 'Aplica la operación inversa a ambos lados.'],
    assessment_rubric: null,
    static_templates: [
      {
        template_id: 'tpl_ok',
        feedback_category: 'CORRECT_REINFORCEMENT',
        raw_template_text:
          'Muy bien: aplicaste {rule} correctamente para resolver el ejercicio propuesto sobre {concept}. Sigue practicando con casos parecidos y revisa cada paso antes de responder.',
        variables: ['rule', 'concept'],
      },
      {
        template_id: 'tpl_error',
        feedback_category: 'MISCONCEPTION_REMEDIATION',
        raw_template_text:
          'Parece que cometiste este error: {student_error}. Recuerda que {rule}. Intenta responder de nuevo pensando en: {guiding_question}.',
        variables: ['student_error', 'rule', 'guiding_question'],
      },
    ],
    video_brief: null,
    media_material_id: null,
    ...overrides,
  }
}

export function makeRichContent(
  overrides: Partial<CartesianPlotContent> = {},
): CartesianPlotContent {
  return {
    kind: 'CARTESIAN_PLOT',
    spec_version: 1,
    x_min: -10,
    x_max: 10,
    y_min: -10,
    y_max: 10,
    x_label: 'x',
    y_label: 'y',
    series: [{ label: 'recta base', slope: 2, intercept: 1 }],
    interactive: true,
    accessibility: {
      alt_text: 'Gráfica de la recta y = 2x + 1 en el plano cartesiano.',
      long_description:
        'La recta sube dos unidades por cada unidad que avanza a la derecha y corta el eje vertical en uno.',
    },
    ...overrides,
  }
}

export function makeArtifact(overrides: Partial<EducationalArtifact> = {}): EducationalArtifact {
  return {
    artifact_id: 'art_explain',
    artifact_type: 'THEORETICAL_EXPLANATION',
    origin: 'AI_GENERATED',
    content_payload: makePayload(),
    ...overrides,
  }
}

/** Ejemplo resuelto con cuerpo por bloques (ADR-014): enunciado, gráfica, pasos y error frecuente. */
export function makeBlockArtifact(overrides: Partial<EducationalArtifact> = {}): EducationalArtifact {
  return makeArtifact({
    artifact_id: 'art_worked',
    artifact_type: 'WORKED_EXAMPLE',
    content_payload: makePayload({
      text_content: 'Resuelve 3x + 5 = 20.\n\nRestar 5: Restamos 5 en ambos miembros.\n\nResultado: x = 5',
      blocks: [
        { kind: 'TEXT', block_id: 'art_worked_b01', role: 'PROBLEM', text: 'Resuelve 3x + 5 = 20.' },
        { kind: 'VISUAL', block_id: 'art_worked_b02', spec: makeRichContent() },
        {
          kind: 'STEPS',
          block_id: 'art_worked_b03',
          steps: [
            { label: 'Restar 5', text: 'Restamos 5 en ambos miembros.', expression: '3x = 15' },
            { label: 'Dividir para 3', text: 'Dividimos ambos miembros para 3.', expression: 'x = 5' },
          ],
          final_answer: 'x = 5',
        },
        { kind: 'TEXT', block_id: 'art_worked_b04', role: 'COMMON_MISTAKE', text: 'Dividir antes de restar da x = 15.' },
      ],
    }),
    ...overrides,
  })
}

/** Analogía con un espacio de imagen (ADR-014/015) entre el contexto y la explicación. */
export function makeImageSlotArtifact(
  asset: { asset_id: string } | null = null,
  overrides: Partial<EducationalArtifact> = {},
): EducationalArtifact {
  return makeArtifact({
    artifact_id: 'art_analogy',
    artifact_type: 'CONTEXTUAL_ANALOGY',
    content_payload: makePayload({
      text_content: 'En el mercado se usa una balanza.\n\nLo mismo pasa en una ecuación.',
      blocks: [
        { kind: 'TEXT', block_id: 'art_analogy_b01', role: 'CONTEXT', text: 'En el mercado se usa una balanza.' },
        {
          kind: 'MEDIA',
          block_id: 'art_analogy_b02',
          media_kind: 'IMAGE',
          request: { description: 'Una balanza de mercado en equilibrio.', purpose: 'Mostrar la igualdad entre dos lados.' },
          accessibility: { alt_text: 'Balanza en equilibrio', long_description: 'Dos platos a la misma altura con frutas.' },
          asset,
        },
        { kind: 'TEXT', block_id: 'art_analogy_b03', role: 'EXPLANATION', text: 'Lo mismo pasa en una ecuación.' },
      ],
    }),
    ...overrides,
  })
}

/** Imagen de un espacio MEDIA tal como la lista `GET /drafts/{id}/media`. */
export function makeMediaItem(overrides: Partial<DraftMediaItem> = {}): DraftMediaItem {
  return {
    asset_id: 'img_0001',
    draft_id: 'draft-1',
    artifact_id: 'art_analogy',
    block_id: 'art_analogy_b02',
    media_kind: 'IMAGE',
    mime_type: 'image/png',
    filename: 'imagen.png',
    sha256: 'a'.repeat(64),
    size_bytes: 2048,
    width: 640,
    height: 480,
    origin: 'AI_GENERATED',
    status: 'PENDING_REVIEW',
    created_by: 'docente.demo',
    created_at: '2026-02-01T10:00:00Z',
    decided_by: null,
    decided_at: null,
    placed_block_id: 'art_analogy_b02',
    unplaced: false,
    ...overrides,
  }
}

export function makeNode(overrides: Partial<LearningNode> = {}): LearningNode {
  return {
    node_id: 'node_standard',
    title: 'Ecuaciones de primer grado',
    node_type: 'STANDARD',
    bloom_level: 'APPLY',
    concept_key: 'ecuaciones_primer_grado',
    mastery_threshold: 0.7,
    artifacts: [
      makeArtifact(),
      makeArtifact({
        artifact_id: 'art_quiz',
        artifact_type: 'FORMATIVE_ASSESSMENT',
        content_payload: makePayload({
          text_content: 'Comprueba lo que aprendiste sobre ecuaciones de primer grado.',
          assessment_rubric: {
            question_prompt: '¿Cuál es el valor de x en 3x + 5 = 20?',
            options: [
              {
                option_id: 'opt_1',
                text: 'x = 5',
                is_correct: true,
                pedagogical_explanation: 'Al restar 5 y dividir para 3 se obtiene x = 5.',
                misconception_type: null,
              },
              {
                option_id: 'opt_2',
                text: 'x = 15',
                is_correct: false,
                pedagogical_explanation: 'Se dividió antes de restar 5 a ambos lados.',
                misconception_type: 'orden_de_operaciones',
              },
            ],
          },
        }),
      }),
    ],
    ...overrides,
  }
}

export function makeBundle(overrides: Partial<LearningPathBundle> = {}): LearningPathBundle {
  return {
    bundle_id: 'bundle-1111-2222-3333-444455556666',
    version: 1,
    curriculum_metadata: {
      title: 'Ecuaciones de Primer Grado con una Incógnita en Q',
      subject: 'MATHEMATICS',
      target_level: 'EGB_SUPERIOR_9NO',
      learning_objective: 'Resolver ecuaciones de primer grado con una incógnita en Q.',
      bloom_target: 'APPLY',
      rag_source_references: ['MINEDUC-M.4.1.20'],
    },
    nodes: [
      makeNode(),
      makeNode({
        node_id: 'node_remediation',
        title: 'Refuerzo: despeje de variables',
        node_type: 'REMEDIATION',
        bloom_level: 'UNDERSTAND',
        concept_key: 'despeje_variables',
        artifacts: [makeArtifact({ artifact_id: 'art_remediation', artifact_type: 'WORKED_EXAMPLE' })],
      }),
      makeNode({
        node_id: 'node_acceleration',
        title: 'Avance: ecuaciones con dos incógnitas',
        node_type: 'ACCELERATION',
        bloom_level: 'ANALYZE',
        concept_key: 'sistemas_dos_incognitas',
        artifacts: [makeArtifact({ artifact_id: 'art_acceleration', artifact_type: 'PRACTICE_EXERCISE' })],
      }),
    ],
    edges: [
      { source_node_id: 'node_standard', target_node_id: 'node_remediation', edge_type: 'REMEDIATION_BRANCH', trigger_condition: { operator: 'LT', mastery_value: 0.7 } },
      { source_node_id: 'node_standard', target_node_id: 'node_acceleration', edge_type: 'ACCELERATION_SHORTCUT', trigger_condition: { operator: 'GTE', mastery_value: 0.9 } },
    ],
    ...overrides,
  }
}

export function makeDraft(overrides: Partial<ReviewableDraft> = {}): ReviewableDraft {
  return {
    draft_id: 'draft-1',
    owner_id: 'docente.demo',
    assigned_reviewer_ids: [],
    status: 'PENDING_REVIEW',
    bundle: makeBundle(),
    generation_request: { subject: 'MATHEMATICS', grade_level: 'EGB_SUPERIOR_9NO', bloom_target: 'APPLY' },
    generation_metrics: { tier_used: 'BACK', regeneration_attempts: 1 },
    reference_material_ids: [],
    review_history: [
      {
        review_id: 'review-1',
        reviewer_id: 'docente.demo',
        action: 'REQUEST_CHANGES',
        comment: 'Ajustar el ejemplo resuelto.',
        target_node_id: null,
        target_artifact_id: null,
        scope_mode: 'FULL_PATH',
        target_node_ids: [],
        target_artifact_ids: [],
        decided_at: '2026-02-01T10:00:00Z',
      },
    ],
    regeneration_count: 0,
    revision: 1,
    published_sha256: null,
    created_at: '2026-01-31T09:00:00Z',
    updated_at: '2026-02-01T10:00:00Z',
    ...overrides,
  }
}

export function makeVideoBrief(overrides: Partial<VideoProductionBrief> = {}): VideoProductionBrief {
  return {
    title: 'Video: cómo despejar la incógnita paso a paso',
    learning_objective: 'Resolver una ecuación de primer grado con una incógnita en Q.',
    target_audience: 'Estudiantes de 9no de EGB Superior',
    recommended_tool: 'Celular con grabadora de voz y editor de video sencillo',
    total_duration_seconds: 240,
    script_summary:
      'Se presenta una situación del mercado del barrio, se plantea la ecuación, se despeja la incógnita y se comprueba el resultado.',
    scenes: [
      {
        scene_number: 1,
        duration_seconds: 40,
        narration: 'Doña Rosa compró 3 cuadernos iguales y pagó 5 dólares de envío.',
        visual_description: 'Primer plano de cuadernos sobre una mesa con precios escritos.',
        generation_prompt: 'Fotografía cenital de tres cuadernos escolares sobre una mesa de madera, luz natural.',
        on_screen_text: '¿Cuánto costó cada cuaderno?',
      },
      {
        scene_number: 2,
        duration_seconds: 60,
        narration: 'Si en total pagó 20 dólares, entonces 3x + 5 = 20.',
        visual_description: 'Pizarra con la ecuación escrita paso a paso.',
        generation_prompt: 'Ilustración de pizarra blanca con la ecuación 3x + 5 = 20 escrita a mano.',
        on_screen_text: '3x + 5 = 20',
      },
    ],
    production_steps: ['Escriba el guion en una hoja', 'Grabe con luz natural', 'Añada subtítulos', 'Exporte en 720p'],
    technical_recommendations: ['Grabe en horizontal', 'Use audífonos para revisar el audio', 'No supere los 4 minutos'],
    review_checklist: ['¿Se entiende el despeje?', '¿El audio es claro?', '¿Los subtítulos coinciden?'],
    upload_instructions:
      'Suba el archivo de video final (MP4, hasta 100 MB) desde el botón «Subir video final» de este recurso.',
    ...overrides,
  }
}

export function makeVideoArtifact(overrides: Partial<EducationalArtifact> = {}): EducationalArtifact {
  return {
    artifact_id: 'art_video',
    artifact_type: 'VIDEO_LESSON',
    origin: 'AI_GENERATED',
    content_payload: makePayload({
      text_content: 'Video corto que muestra el despeje de la incógnita con un caso del mercado del barrio.',
      video_brief: makeVideoBrief(),
    }),
    ...overrides,
  }
}

export function makeDraftSummary(overrides: Partial<DraftSummary> = {}): DraftSummary {
  return {
    draft_id: 'draft-1',
    bundle_id: 'bundle-1111-2222-3333-444455556666',
    status: 'PENDING_REVIEW',
    title: 'Ecuaciones de Primer Grado con una Incógnita en Q',
    subject: 'MATHEMATICS',
    grade_level: 'EGB_SUPERIOR_9NO',
    bloom_target: 'APPLY',
    rag_source_references: ['MINEDUC-M.4.1.20'],
    version: 1,
    revision: 1,
    node_count: 3,
    artifact_count: 4,
    reference_material_count: 0,
    regeneration_count: 0,
    owner_id: 'docente.demo',
    assigned_reviewer_ids: [],
    last_decision: null,
    published_sha256: null,
    created_at: '2026-01-31T09:00:00Z',
    updated_at: '2026-02-01T10:00:00Z',
    ...overrides,
  }
}

export function makeMaterial(overrides: Partial<ReferenceMaterial> = {}): ReferenceMaterial {
  return {
    material_id: 'material-1',
    role: 'REFERENCE',
    kind: 'PDF',
    filename: 'texto-ministerio.pdf',
    description: null,
    sha256: 'a'.repeat(64),
    size_bytes: 2048,
    uploaded_by: 'docente.demo',
    draft_id: null,
    target_node_id: null,
    target_artifact_id: null,
    extracted_text: null,
    uploaded_at: '2026-01-30T08:00:00Z',
    ...overrides,
  }
}


// --------------------------------------------------------------------------- planes (Fase 3)

export function makeSkeletonNode(overrides: Partial<SkeletonNode> = {}): SkeletonNode {
  return {
    node_id: 'node_01',
    title: 'La igualdad como balanza',
    node_type: 'STANDARD',
    bloom_level: 'UNDERSTAND',
    concept_key: 'eq_linear_balance',
    mastery_threshold: 0.7,
    rationale: 'Introduce la igualdad y las propiedades que se conservan al operar en ambos lados.',
    planned_artifacts: [
      {
        artifact_id: 'art_01_01',
        artifact_type: 'CONTEXTUAL_ANALOGY',
        purpose: 'Dar sentido cotidiano a la igualdad mediante una balanza en equilibrio.',
      },
      {
        artifact_id: 'art_01_02',
        artifact_type: 'FORMATIVE_ASSESSMENT',
        purpose: 'Comprobar si el estudiante distingue una igualdad válida de una alterada.',
      },
    ],
    ...overrides,
  }
}

export function makePlanSkeleton(overrides: Partial<PathSkeleton> = {}): PathSkeleton {
  return {
    plan_id: 'plan-1111-2222-3333-444455556666',
    version: 1,
    curriculum_metadata: {
      title: 'Ecuaciones de Primer Grado con una Incógnita en Q',
      subject: 'MATHEMATICS',
      target_level: 'EGB_SUPERIOR_9NO',
      learning_objective: 'Resolver ecuaciones de primer grado con una incógnita en Q.',
      bloom_target: 'APPLY',
      rag_source_references: ['MINEDUC-M.4.1.20'],
    },
    nodes: [
      makeSkeletonNode(),
      makeSkeletonNode({
        node_id: 'node_02',
        title: 'Despeje con operaciones inversas',
        bloom_level: 'APPLY',
        concept_key: 'eq_linear_transposition',
        rationale: 'Aplica las propiedades de la igualdad para despejar la incógnita en problemas cotidianos.',
        planned_artifacts: [
          {
            artifact_id: 'art_02_01',
            artifact_type: 'WORKED_EXAMPLE',
            purpose: 'Modelar el despeje paso a paso con un ejemplo resuelto y verificable.',
          },
          {
            artifact_id: 'art_02_02',
            artifact_type: 'PRACTICE_EXERCISE',
            purpose: 'Practicar con ejercicios nuevos y retroalimentación inmediata.',
          },
        ],
      }),
      makeSkeletonNode({
        node_id: 'node_03',
        title: 'Punto de control: ecuaciones en contexto',
        node_type: 'CHECKPOINT',
        bloom_level: 'APPLY',
        concept_key: 'eq_linear_checkpoint',
        rationale: 'Comprueba la transferencia del despeje a un problema contextualizado antes de avanzar.',
        planned_artifacts: [
          {
            artifact_id: 'art_03_01',
            artifact_type: 'FORMATIVE_ASSESSMENT',
            purpose: 'Verificar la aplicación autónoma del despeje en un problema nuevo.',
          },
        ],
      }),
    ],
    edges: [
      { source_node_id: 'node_01', target_node_id: 'node_02', edge_type: 'PREREQUISITE' },
      { source_node_id: 'node_02', target_node_id: 'node_03', edge_type: 'PREREQUISITE' },
    ],
    ...overrides,
  }
}

export function makePlanDraft(overrides: Partial<PlanDraft> = {}): PlanDraft {
  return {
    plan_id: 'plan-1',
    owner_id: 'docente.demo',
    assigned_reviewer_ids: [],
    status: 'PENDING_PLAN_REVIEW',
    plan: makePlanSkeleton(),
    generation_request: {
      subject: 'MATHEMATICS',
      grade_level: 'EGB_SUPERIOR_9NO',
      bloom_target: 'APPLY',
      requested_artifact_types: [
        'CONTEXTUAL_ANALOGY',
        'FORMATIVE_ASSESSMENT',
        'WORKED_EXAMPLE',
        'PRACTICE_EXERCISE',
      ],
    },
    generation_metrics: { tier_used: 'CLOUD', regeneration_attempts: 1 },
    reference_material_ids: [],
    review_history: [],
    revision: 1,
    materialization_job_id: null,
    materialized_draft_id: null,
    created_at: '2026-02-01T10:00:00Z',
    updated_at: '2026-02-01T10:00:00Z',
    ...overrides,
  }
}

export function makePlanSummary(overrides: Partial<PlanSummary> = {}): PlanSummary {
  return {
    plan_id: 'plan-1',
    status: 'PENDING_PLAN_REVIEW',
    title: 'Ecuaciones de Primer Grado con una Incógnita en Q',
    subject: 'MATHEMATICS',
    grade_level: 'EGB_SUPERIOR_9NO',
    bloom_target: 'APPLY',
    node_count: 3,
    artifact_count: 5,
    owner_id: 'docente.demo',
    assigned_reviewer_ids: [],
    revision: 1,
    last_decision: null,
    created_at: '2026-02-01T10:00:00Z',
    updated_at: '2026-02-01T10:00:00Z',
    ...overrides,
  }
}

export function makeMaterializationJob(overrides: Partial<MaterializationJob> = {}): MaterializationJob {
  const plan = makePlanSkeleton()
  const nodes = Object.fromEntries(
    plan.nodes.map((node) => [
      node.node_id,
      {
        node_id: node.node_id,
        status: 'PENDING' as const,
        attempts: 0,
        metrics: {},
        error: null,
        artifacts: [],
        started_at: null,
        finished_at: null,
      },
    ]),
  )
  return {
    job_id: 'job-1',
    plan_id: 'plan-1',
    plan_version: 1,
    status: 'QUEUED',
    nodes,
    order: plan.nodes.map((node) => node.node_id),
    totals: {
      nodes_completed: 0,
      nodes_pending: plan.nodes.length,
      nodes_failed: 0,
      attempts: 0,
      prompt_tokens: 0,
      completion_tokens: 0,
      reasoning_tokens: 0,
      text_completion_tokens: 0,
      total_tokens: 0,
      total_generation_time_ms: 0,
      estimated_cost_usd: 0,
      cache_hit_tokens: 0,
      cache_miss_tokens: 0,
    },
    bundle_id: null,
    draft_id: null,
    error: null,
    model_preference: null,
    max_parallel_nodes: 1,
    created_at: '2026-02-01T10:00:00Z',
    updated_at: '2026-02-01T10:00:00Z',
    ...overrides,
  }
}

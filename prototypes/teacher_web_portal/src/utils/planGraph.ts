import type { ArtifactPayload, LearningPathBundle, PathSkeleton } from '../api/types'

const EMPTY_PAYLOAD: ArtifactPayload = {
  text_content: '',
  hints: [],
  assessment_rubric: null,
  static_templates: [],
  video_brief: null,
  media_material_id: null,
}

/**
 * Adapta un `PathSkeleton` a la forma que consume `PathGraph`.
 *
 * Los artefactos planificados se representan sin contenido: el grafo solo necesita el tipo y el
 * identificador para mostrar la estructura. No se crea ningún `LearningPathBundle` real ni se
 * envía este objeto al servidor.
 */
export function planToBundle(plan: PathSkeleton): LearningPathBundle {
  return {
    bundle_id: plan.plan_id,
    version: plan.version,
    curriculum_metadata: plan.curriculum_metadata,
    nodes: plan.nodes.map((node) => ({
      node_id: node.node_id,
      title: node.title,
      node_type: node.node_type,
      bloom_level: node.bloom_level,
      concept_key: node.concept_key,
      mastery_threshold: node.mastery_threshold,
      artifacts: node.planned_artifacts.map((artifact) => ({
        artifact_id: artifact.artifact_id,
        artifact_type: artifact.artifact_type,
        origin: 'AI_GENERATED',
        content_payload: { ...EMPTY_PAYLOAD },
      })),
    })),
    edges: plan.edges,
  }
}

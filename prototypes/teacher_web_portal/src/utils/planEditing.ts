import type { PlannedArtifact, SkeletonNode } from '../api/types'

function numericSuffix(value: string): number {
  const match = value.match(/(\d+)$/)
  return match ? Number(match[1]) : 0
}

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

/** Identificador local para un nodo nuevo; nunca reutiliza uno existente. */
export function nextNodeId(nodes: SkeletonNode[]): string {
  const used = new Set(nodes.map((node) => node.node_id))
  let next = Math.max(0, ...nodes.map((node) => numericSuffix(node.node_id))) + 1
  while (used.has(`node_${pad(next)}`)) next += 1
  return `node_${pad(next)}`
}

/** Identificador local para un recurso planificado, derivado del nodo. */
export function nextArtifactId(node: SkeletonNode): string {
  const used = new Set(node.planned_artifacts.map((artifact) => artifact.artifact_id))
  const nodeNumber = pad(numericSuffix(node.node_id) || 1)
  let next = Math.max(0, ...node.planned_artifacts.map((artifact) => numericSuffix(artifact.artifact_id))) + 1
  while (used.has(`art_${nodeNumber}_${pad(next)}`)) next += 1
  return `art_${nodeNumber}_${pad(next)}`
}

export function emptyArtifact(node: SkeletonNode): PlannedArtifact {
  return {
    artifact_id: nextArtifactId(node),
    artifact_type: 'FORMATIVE_ASSESSMENT',
    purpose: 'Comprobar el aprendizaje del nodo con retroalimentación inmediata.',
  }
}

export function emptyNode(nodes: SkeletonNode[]): SkeletonNode {
  const node_id = nextNodeId(nodes)
  return {
    node_id,
    title: 'Nuevo nodo',
    node_type: 'STANDARD',
    bloom_level: 'UNDERSTAND',
    concept_key: `nuevo_concepto_${numericSuffix(node_id) || 1}`,
    mastery_threshold: 0.7,
    rationale: 'Describa qué aprende el estudiante en este nodo y por qué va en este punto del camino.',
    planned_artifacts: [
      {
        artifact_id: `art_${pad(numericSuffix(node_id) || 1)}_01`,
        artifact_type: 'THEORETICAL_EXPLANATION',
        purpose: 'Explicar el concepto central de este nodo con un ejemplo cercano.',
      },
    ],
  }
}

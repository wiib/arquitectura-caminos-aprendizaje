import type { ArtifactType, BloomLevel, LearningEdge, PathSkeleton, SkeletonNode } from '../api/types'
import { ARTIFACT_TYPE_OPTIONS } from '../domain/catalog'

const NODE_ID_RE = /^[A-Za-z0-9_-]+$/
const CONCEPT_KEY_RE = /^[a-z][a-z0-9_]{2,63}$/
const BLOOM_ORDER: BloomLevel[] = ['REMEMBER', 'UNDERSTAND', 'APPLY', 'ANALYZE', 'EVALUATE', 'CREATE']
const BRANCH_EDGES = new Set(['REMEDIATION_BRANCH', 'ACCELERATION_SHORTCUT'])

export interface PlanValidationResult {
  errors: string[]
  warnings: string[]
}

export interface PlanValidationOptions {
  /** Tipos que el docente pidió al crear el plan; sirve para avisar si desaparecen. */
  requestedTypes?: ArtifactType[]
  bloomTarget?: BloomLevel
}

function cycleDetected(nodes: SkeletonNode[], edges: LearningEdge[]): boolean {
  const indegree = new Map<string, number>(nodes.map((node) => [node.node_id, 0]))
  const adjacency = new Map<string, string[]>(nodes.map((node) => [node.node_id, []]))
  for (const edge of edges) {
    if (!indegree.has(edge.source_node_id) || !indegree.has(edge.target_node_id)) continue
    adjacency.get(edge.source_node_id)?.push(edge.target_node_id)
    indegree.set(edge.target_node_id, (indegree.get(edge.target_node_id) ?? 0) + 1)
  }
  const queue = [...indegree.entries()].filter(([, value]) => value === 0).map(([id]) => id)
  let visited = 0
  while (queue.length > 0) {
    const current = queue.shift() as string
    visited += 1
    for (const next of adjacency.get(current) ?? []) {
      const remaining = (indegree.get(next) ?? 0) - 1
      indegree.set(next, remaining)
      if (remaining === 0) queue.push(next)
    }
  }
  return visited !== nodes.length
}

/**
 * Nodos estándar de nivel Aplicar o superior que no tienen refuerzo (RF-16).
 *
 * Misma regla que el validador del servicio y que el motor de adaptación: un nodo cuenta con refuerzo si de él sale
 * una conexión de refuerzo o si existe un nodo de refuerzo con su misma clave conceptual. Sin refuerzo, el estudiante
 * que no alcanza el dominio solo recibe pistas para reintentar.
 */
export function nodesWithoutReinforcement(plan: PathSkeleton): SkeletonNode[] {
  const branchSources = new Set(
    plan.edges.filter((edge) => edge.edge_type === 'REMEDIATION_BRANCH').map((edge) => edge.source_node_id),
  )
  const reinforcedConcepts = new Set(
    plan.nodes.filter((node) => node.node_type === 'REMEDIATION').map((node) => node.concept_key),
  )
  const applyIndex = BLOOM_ORDER.indexOf('APPLY')
  return plan.nodes.filter(
    (node) =>
      node.node_type === 'STANDARD' &&
      BLOOM_ORDER.indexOf(node.bloom_level) >= applyIndex &&
      !branchSources.has(node.node_id) &&
      !reinforcedConcepts.has(node.concept_key),
  )
}

/**
 * Validación de estructura del plan en el cliente.
 *
 * Reproduce las reglas que el servidor aplica con más detalle, para que el docente vea el problema
 * antes de guardar. El servidor sigue siendo la autoridad: un plan que aquí parece válido puede
 * recibir `422` y el mensaje se muestra tal cual.
 */
export function validatePlan(plan: PathSkeleton, options: PlanValidationOptions = {}): PlanValidationResult {
  const errors: string[] = []
  const warnings: string[] = []
  const nodeIds = new Set<string>()
  const artifactIds = new Set<string>()

  if (plan.nodes.length === 0) errors.push('El camino debe tener al menos un nodo.')
  if (plan.nodes.length > 8) errors.push('El camino no puede tener más de 8 nodos.')
  if (plan.nodes.length > 0 && plan.nodes.length < 3) {
    warnings.push('Un camino con menos de 3 nodos puede quedar demasiado corto para progresar.')
  }

  for (const node of plan.nodes) {
    if (!NODE_ID_RE.test(node.node_id)) errors.push(`El identificador del nodo "${node.node_id}" no es válido.`)
    if (nodeIds.has(node.node_id)) errors.push(`El nodo "${node.node_id}" está repetido.`)
    nodeIds.add(node.node_id)

    if (node.title.trim().length < 3) errors.push(`El título del nodo "${node.node_id}" es demasiado corto.`)
    if (!CONCEPT_KEY_RE.test(node.concept_key)) {
      errors.push(
        `La clave conceptual de "${node.title}" debe usar minúsculas, números y guion bajo (por ejemplo, eq_linear_balance).`,
      )
    }
    if (node.rationale.trim().length < 10) {
      errors.push(`Explique con al menos 10 caracteres por qué existe el nodo "${node.title}".`)
    }
    if (node.mastery_threshold < 0 || node.mastery_threshold > 1) {
      errors.push(`El umbral de dominio de "${node.title}" debe estar entre 0 y 1.`)
    }
    if (node.planned_artifacts.length === 0) {
      errors.push(`El nodo "${node.title}" necesita al menos un recurso planificado.`)
    }
    if (node.planned_artifacts.length > 4) {
      errors.push(`El nodo "${node.title}" no puede planificar más de 4 recursos.`)
    }
    for (const artifact of node.planned_artifacts) {
      if (artifactIds.has(artifact.artifact_id)) {
        errors.push(`El recurso "${artifact.artifact_id}" está repetido.`)
      }
      artifactIds.add(artifact.artifact_id)
      if (artifact.purpose.trim().length < 10) {
        errors.push(`Describa el propósito de "${artifact.artifact_id}" con al menos 10 caracteres.`)
      }
    }
  }

  const seenEdges = new Set<string>()
  for (const edge of plan.edges) {
    if (!nodeIds.has(edge.source_node_id) || !nodeIds.has(edge.target_node_id)) {
      errors.push('Hay una conexión que apunta a un nodo inexistente.')
      continue
    }
    if (edge.source_node_id === edge.target_node_id) {
      errors.push('Un nodo no puede ser prerrequisito de sí mismo.')
    }
    const key = `${edge.source_node_id}|${edge.target_node_id}|${edge.edge_type}`
    if (seenEdges.has(key)) errors.push('Hay una conexión repetida entre los mismos nodos.')
    seenEdges.add(key)
    if (BRANCH_EDGES.has(edge.edge_type) && !edge.trigger_condition) {
      errors.push('Las conexiones de refuerzo o avance necesitan una condición de activación.')
    }
  }
  if (cycleDetected(plan.nodes, plan.edges)) {
    errors.push('Las conexiones forman un ciclo: el camino debe avanzar sin volver a un nodo anterior.')
  }

  const bloomTarget = options.bloomTarget ?? plan.curriculum_metadata.bloom_target
  const targetIndex = BLOOM_ORDER.indexOf(bloomTarget)
  const above = plan.nodes.filter((node) => BLOOM_ORDER.indexOf(node.bloom_level) > targetIndex)
  if (above.length > 0) {
    errors.push(
      `Estos nodos superan el nivel cognitivo meta: ${above.map((node) => node.title).join(', ')}.`,
    )
  }
  if (!plan.nodes.some((node) => node.bloom_level === bloomTarget)) {
    warnings.push('Ningún nodo alcanza el nivel cognitivo meta; conviene incluir al menos uno.')
  }

  const allTypes = new Set(plan.nodes.flatMap((node) => node.planned_artifacts.map((artifact) => artifact.artifact_type)))
  if (!allTypes.has('FORMATIVE_ASSESSMENT')) {
    warnings.push('El camino no incluye una evaluación formativa; se recomienda al menos una.')
  }
  for (const type of options.requestedTypes ?? []) {
    if (!allTypes.has(type)) {
      const label = ARTIFACT_TYPE_OPTIONS.find((option) => option.value === type)?.label ?? type
      warnings.push(`Ya no hay ningún recurso del tipo solicitado: ${label}.`)
    }
  }

  for (const node of nodesWithoutReinforcement(plan)) {
    warnings.push(
      `El nodo "${node.title}" no tiene un nodo de refuerzo: si el estudiante no lo domina, solo recibirá pistas para reintentar.`,
    )
  }

  const conceptNodes = new Map<string, SkeletonNode[]>()
  for (const node of plan.nodes) {
    conceptNodes.set(node.concept_key, [...(conceptNodes.get(node.concept_key) ?? []), node])
  }
  for (const [concept, nodes] of conceptNodes) {
    if (nodes.length < 2) continue
    const hasStandard = nodes.some((node) => node.node_type === 'STANDARD')
    const hasSupport = nodes.some((node) => node.node_type === 'REMEDIATION' || node.node_type === 'ACCELERATION')
    if (!(hasStandard && hasSupport)) {
      warnings.push(`La clave conceptual "${concept}" se repite en nodos del mismo tipo; revise si es intencional.`)
    }
  }

  return { errors, warnings }
}

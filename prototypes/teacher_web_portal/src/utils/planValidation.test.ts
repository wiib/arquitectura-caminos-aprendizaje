import { describe, expect, it } from 'vitest'

import type { PathSkeleton, SkeletonNode } from '../api/types'
import { makePlanSkeleton } from '../test/factories'
import { nodesWithoutReinforcement, validatePlan } from './planValidation'

function remediationFor(source: SkeletonNode, nodeId = 'node_04'): SkeletonNode {
  return {
    ...source,
    node_id: nodeId,
    title: `Refuerzo de ${source.title}`,
    node_type: 'REMEDIATION',
    bloom_level: 'UNDERSTAND',
    mastery_threshold: 0.4,
    planned_artifacts: source.planned_artifacts.map((artifact) => ({
      ...artifact,
      artifact_id: `${artifact.artifact_id}_ref`,
    })),
  }
}

function withBranch(plan: PathSkeleton, sourceId: string): PathSkeleton {
  const source = plan.nodes.find((node) => node.node_id === sourceId) as SkeletonNode
  return {
    ...plan,
    nodes: [...plan.nodes, remediationFor(source)],
    edges: [
      ...plan.edges,
      {
        source_node_id: sourceId,
        target_node_id: 'node_04',
        edge_type: 'REMEDIATION_BRANCH',
        trigger_condition: { operator: 'LT', mastery_value: 0.5 },
      },
    ],
  }
}

describe('nodesWithoutReinforcement', () => {
  it('señala los nodos estándar de nivel Aplicar o superior sin refuerzo', () => {
    const plan = makePlanSkeleton()
    expect(nodesWithoutReinforcement(plan).map((node) => node.node_id)).toEqual(['node_02'])
  })

  it('no señala los nodos de comprensión ni los de control', () => {
    const plan = makePlanSkeleton()
    const flagged = nodesWithoutReinforcement(plan).map((node) => node.node_id)
    expect(flagged).not.toContain('node_01')
    expect(flagged).not.toContain('node_03')
  })

  it('acepta una conexión de refuerzo desde el nodo', () => {
    expect(nodesWithoutReinforcement(withBranch(makePlanSkeleton(), 'node_02'))).toEqual([])
  })

  it('acepta un nodo de refuerzo con la misma clave conceptual aunque no tenga conexión', () => {
    const plan = makePlanSkeleton()
    const source = plan.nodes.find((node) => node.node_id === 'node_02') as SkeletonNode
    expect(nodesWithoutReinforcement({ ...plan, nodes: [...plan.nodes, remediationFor(source)] })).toEqual([])
  })
})

describe('validatePlan', () => {
  it('incluye el aviso de refuerzo entre las sugerencias, no entre los errores', () => {
    const plan = makePlanSkeleton()
    const title = plan.nodes.find((node) => node.node_id === 'node_02')?.title
    const result = validatePlan(plan)
    expect(result.errors).toEqual([])
    expect(result.warnings).toContain(
      `El nodo "${title}" no tiene un nodo de refuerzo: si el estudiante no lo domina, solo recibirá pistas para reintentar.`,
    )
  })

  it('quita el aviso cuando el nodo recibe su refuerzo', () => {
    const result = validatePlan(withBranch(makePlanSkeleton(), 'node_02'))
    expect(result.warnings.some((warning) => warning.includes('no tiene un nodo de refuerzo'))).toBe(false)
  })
})

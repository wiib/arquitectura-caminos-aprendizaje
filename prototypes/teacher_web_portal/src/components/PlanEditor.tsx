import { useEffect, useMemo, useState } from 'react'

import type {
  ArtifactType,
  BloomLevel,
  ComparisonOperator,
  EdgeType,
  LearningEdge,
  NodeType,
  PathSkeleton,
  SkeletonNode,
} from '../api/types'
import {
  ARTIFACT_TYPE_OPTIONS,
  BLOOM_OPTIONS,
  EDGE_TYPE_META,
  NODE_TYPE_META,
  OPERATOR_LABELS,
} from '../domain/catalog'
import { emptyArtifact, emptyNode } from '../utils/planEditing'
import { validatePlan } from '../utils/planValidation'

const NODE_TYPES: NodeType[] = ['STANDARD', 'REMEDIATION', 'ACCELERATION', 'CHECKPOINT']
const EDGE_TYPES: EdgeType[] = ['PREREQUISITE', 'REMEDIATION_BRANCH', 'ACCELERATION_SHORTCUT']
const OPERATORS: ComparisonOperator[] = ['LT', 'LTE', 'GT', 'GTE', 'EQ']
const BRANCH_EDGES = new Set<EdgeType>(['REMEDIATION_BRANCH', 'ACCELERATION_SHORTCUT'])

export interface PlanEditorProps {
  plan: PathSkeleton
  requestedTypes?: ArtifactType[]
  busy?: boolean
  onSave: (plan: PathSkeleton) => Promise<boolean>
  onCancel: () => void
}

function clonePlan(plan: PathSkeleton): PathSkeleton {
  return JSON.parse(JSON.stringify(plan)) as PathSkeleton
}

function updateNode(nodes: SkeletonNode[], nodeId: string, changes: Partial<SkeletonNode>): SkeletonNode[] {
  return nodes.map((node) => (node.node_id === nodeId ? { ...node, ...changes } : node))
}

export function PlanEditor({ plan, requestedTypes, busy = false, onSave, onCancel }: PlanEditorProps) {
  const [draft, setDraft] = useState<PathSkeleton>(() => clonePlan(plan))
  const [newEdge, setNewEdge] = useState<LearningEdge>({
    source_node_id: plan.nodes[0]?.node_id ?? '',
    target_node_id: plan.nodes[1]?.node_id ?? plan.nodes[0]?.node_id ?? '',
    edge_type: 'PREREQUISITE',
  })

  useEffect(() => {
    setDraft(clonePlan(plan))
  }, [plan])

  const validation = useMemo(
    () =>
      validatePlan(draft, {
        requestedTypes,
        bloomTarget: draft.curriculum_metadata.bloom_target,
      }),
    [draft, requestedTypes],
  )

  const patchNode = (nodeId: string, changes: Partial<SkeletonNode>) =>
    setDraft((prev) => ({ ...prev, nodes: updateNode(prev.nodes, nodeId, changes) }))

  function patchArtifact(nodeId: string, artifactId: string, changes: Partial<SkeletonNode['planned_artifacts'][number]>) {
    setDraft((prev) => ({
      ...prev,
      nodes: prev.nodes.map((node) =>
        node.node_id === nodeId
          ? {
              ...node,
              planned_artifacts: node.planned_artifacts.map((artifact) =>
                artifact.artifact_id === artifactId ? { ...artifact, ...changes } : artifact,
              ),
            }
          : node,
      ),
    }))
  }

  function addArtifact(nodeId: string) {
    setDraft((prev) => ({
      ...prev,
      nodes: prev.nodes.map((node) =>
        node.node_id === nodeId
          ? { ...node, planned_artifacts: [...node.planned_artifacts, emptyArtifact(node)] }
          : node,
      ),
    }))
  }

  function removeArtifact(nodeId: string, artifactId: string) {
    setDraft((prev) => ({
      ...prev,
      nodes: prev.nodes.map((node) =>
        node.node_id === nodeId
          ? {
              ...node,
              planned_artifacts: node.planned_artifacts.filter((artifact) => artifact.artifact_id !== artifactId),
            }
          : node,
      ),
    }))
  }

  function addNode() {
    setDraft((prev) => ({ ...prev, nodes: [...prev.nodes, emptyNode(prev.nodes)] }))
  }

  function moveNode(index: number, direction: -1 | 1) {
    setDraft((prev) => {
      const target = index + direction
      if (target < 0 || target >= prev.nodes.length) return prev
      const nodes = [...prev.nodes]
      ;[nodes[index], nodes[target]] = [nodes[target], nodes[index]]
      return { ...prev, nodes }
    })
  }

  function removeNode(nodeId: string) {
    setDraft((prev) => ({
      ...prev,
      nodes: prev.nodes.filter((node) => node.node_id !== nodeId),
      edges: prev.edges.filter((edge) => edge.source_node_id !== nodeId && edge.target_node_id !== nodeId),
    }))
  }

  function addEdge() {
    if (!newEdge.source_node_id || !newEdge.target_node_id) return
    const edge: LearningEdge = {
      ...newEdge,
      trigger_condition: BRANCH_EDGES.has(newEdge.edge_type)
        ? newEdge.trigger_condition ?? { operator: 'LT', mastery_value: 0.5 }
        : null,
    }
    setDraft((prev) => ({ ...prev, edges: [...prev.edges, edge] }))
  }

  function patchEdge(index: number, changes: Partial<LearningEdge>) {
    setDraft((prev) => ({
      ...prev,
      edges: prev.edges.map((edge, current) => (current === index ? { ...edge, ...changes } : edge)),
    }))
  }

  function removeEdge(index: number) {
    setDraft((prev) => ({ ...prev, edges: prev.edges.filter((_, current) => current !== index) }))
  }

  async function handleSave() {
    if (validation.errors.length > 0) return
    await onSave(draft)
  }

  return (
    <div className="card plan-editor">
      <div className="card__body stack stack--lg">
        <div className="row row--top">
          <div className="field grow">
            <label htmlFor="plan-title">Título del camino</label>
            <input
              id="plan-title"
              className="input"
              value={draft.curriculum_metadata.title}
              onChange={(event) =>
                setDraft((prev) => ({
                  ...prev,
                  curriculum_metadata: { ...prev.curriculum_metadata, title: event.target.value },
                }))
              }
            />
          </div>
          <div className="plan-editor__counter">
            <strong>{draft.nodes.length}</strong>
            <span>nodos</span>
          </div>
        </div>

        <div className="stack stack--lg">
          {draft.nodes.map((node, nodeIndex) => (
            <section key={node.node_id} className="plan-editor__node" aria-label={`Nodo ${nodeIndex + 1}`}>
              <div className="row row--top">
                <span className="mono faint">{node.node_id}</span>
                <span className="grow" />
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={() => moveNode(nodeIndex, -1)}
                  disabled={nodeIndex === 0 || busy}
                  aria-label={`Subir ${node.title}`}
                >
                  Subir
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={() => moveNode(nodeIndex, 1)}
                  disabled={nodeIndex === draft.nodes.length - 1 || busy}
                  aria-label={`Bajar ${node.title}`}
                >
                  Bajar
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={() => removeNode(node.node_id)}
                  disabled={draft.nodes.length <= 1 || busy}
                >
                  Quitar nodo
                </button>
              </div>
              <div className="form-grid">
                <div className="field grow">
                  <label htmlFor={`${node.node_id}-title`}>Título</label>
                  <input
                    id={`${node.node_id}-title`}
                    className="input"
                    value={node.title}
                    onChange={(event) => patchNode(node.node_id, { title: event.target.value })}
                  />
                </div>
                <div className="field">
                  <label htmlFor={`${node.node_id}-type`}>Tipo</label>
                  <select
                    id={`${node.node_id}-type`}
                    className="select"
                    value={node.node_type}
                    onChange={(event) => patchNode(node.node_id, { node_type: event.target.value as NodeType })}
                  >
                    {NODE_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {NODE_TYPE_META[type].label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor={`${node.node_id}-bloom`}>Nivel cognitivo</label>
                  <select
                    id={`${node.node_id}-bloom`}
                    className="select"
                    value={node.bloom_level}
                    onChange={(event) => patchNode(node.node_id, { bloom_level: event.target.value as BloomLevel })}
                  >
                    {BLOOM_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor={`${node.node_id}-concept`}>Clave conceptual</label>
                  <input
                    id={`${node.node_id}-concept`}
                    className="input mono"
                    value={node.concept_key}
                    onChange={(event) => patchNode(node.node_id, { concept_key: event.target.value })}
                  />
                </div>
                <div className="field">
                  <label htmlFor={`${node.node_id}-threshold`}>Umbral de dominio</label>
                  <input
                    id={`${node.node_id}-threshold`}
                    className="input"
                    type="number"
                    min={0}
                    max={1}
                    step={0.05}
                    value={node.mastery_threshold}
                    onChange={(event) =>
                      patchNode(node.node_id, { mastery_threshold: Number(event.target.value) })
                    }
                  />
                </div>
              </div>

              <div className="field">
                <label htmlFor={`${node.node_id}-rationale`}>¿Por qué existe este nodo?</label>
                <textarea
                  id={`${node.node_id}-rationale`}
                  className="textarea"
                  rows={2}
                  value={node.rationale}
                  onChange={(event) => patchNode(node.node_id, { rationale: event.target.value })}
                />
              </div>

              <div className="stack">
                <div className="row">
                  <h4>Recursos planificados</h4>
                  <span className="grow" />
                  <button type="button" className="btn btn--ghost btn--sm" onClick={() => addArtifact(node.node_id)}>
                    Agregar recurso
                  </button>
                </div>
                {node.planned_artifacts.map((artifact) => (
                  <div key={artifact.artifact_id} className="plan-editor__artifact row row--top">
                    <span className="mono faint plan-editor__id">{artifact.artifact_id}</span>
                    <div className="field">
                      <label htmlFor={`${artifact.artifact_id}-type`}>Tipo</label>
                      <select
                        id={`${artifact.artifact_id}-type`}
                        className="select"
                        value={artifact.artifact_type}
                        onChange={(event) =>
                          patchArtifact(node.node_id, artifact.artifact_id, {
                            artifact_type: event.target.value as ArtifactType,
                          })
                        }
                      >
                        {ARTIFACT_TYPE_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>
                            {option.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="field grow">
                      <label htmlFor={`${artifact.artifact_id}-purpose`}>Propósito</label>
                      <input
                        id={`${artifact.artifact_id}-purpose`}
                        className="input"
                        value={artifact.purpose}
                        onChange={(event) =>
                          patchArtifact(node.node_id, artifact.artifact_id, { purpose: event.target.value })
                        }
                      />
                    </div>
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      onClick={() => removeArtifact(node.node_id, artifact.artifact_id)}
                      disabled={node.planned_artifacts.length <= 1}
                    >
                      Quitar
                    </button>
                  </div>
                ))}
              </div>
            </section>
          ))}
        </div>

        <button type="button" className="btn" onClick={addNode} disabled={draft.nodes.length >= 8}>
          Agregar nodo
        </button>

        <section className="stack">
          <h3>Conexiones</h3>
          <p className="muted">El camino avanza del nodo de origen al de destino. Las ramas necesitan una condición.</p>
          <div className="stack">
            {draft.edges.map((edge, index) => (
              <div key={`${edge.source_node_id}-${edge.target_node_id}-${index}`} className="plan-editor__edge row row--top">
                <div className="field">
                  <label htmlFor={`edge-${index}-source`}>Desde</label>
                  <select
                    id={`edge-${index}-source`}
                    className="select"
                    value={edge.source_node_id}
                    onChange={(event) => patchEdge(index, { source_node_id: event.target.value })}
                  >
                    {draft.nodes.map((node) => (
                      <option key={node.node_id} value={node.node_id}>
                        {node.title}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor={`edge-${index}-target`}>Hacia</label>
                  <select
                    id={`edge-${index}-target`}
                    className="select"
                    value={edge.target_node_id}
                    onChange={(event) => patchEdge(index, { target_node_id: event.target.value })}
                  >
                    {draft.nodes.map((node) => (
                      <option key={node.node_id} value={node.node_id}>
                        {node.title}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor={`edge-${index}-type`}>Tipo</label>
                  <select
                    id={`edge-${index}-type`}
                    className="select"
                    value={edge.edge_type}
                    onChange={(event) => {
                      const type = event.target.value as EdgeType
                      patchEdge(index, {
                        edge_type: type,
                        trigger_condition: BRANCH_EDGES.has(type)
                          ? edge.trigger_condition ?? { operator: 'LT', mastery_value: 0.5 }
                          : null,
                      })
                    }}
                  >
                    {EDGE_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {EDGE_TYPE_META[type].label}
                      </option>
                    ))}
                  </select>
                </div>
                {edge.trigger_condition ? (
                  <>
                    <div className="field">
                      <label htmlFor={`edge-${index}-operator`}>Condición</label>
                      <select
                        id={`edge-${index}-operator`}
                        className="select"
                        value={edge.trigger_condition.operator}
                        onChange={(event) =>
                          patchEdge(index, {
                            trigger_condition: {
                              ...edge.trigger_condition!,
                              operator: event.target.value as ComparisonOperator,
                            },
                          })
                        }
                      >
                        {OPERATORS.map((operator) => (
                          <option key={operator} value={operator}>
                            {OPERATOR_LABELS[operator]}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label htmlFor={`edge-${index}-value`}>Dominio</label>
                      <input
                        id={`edge-${index}-value`}
                        className="input"
                        type="number"
                        min={0}
                        max={1}
                        step={0.05}
                        value={edge.trigger_condition.mastery_value}
                        onChange={(event) =>
                          patchEdge(index, {
                            trigger_condition: {
                              ...edge.trigger_condition!,
                              mastery_value: Number(event.target.value),
                            },
                          })
                        }
                      />
                    </div>
                  </>
                ) : null}
                <button type="button" className="btn btn--ghost btn--sm" onClick={() => removeEdge(index)}>
                  Quitar
                </button>
              </div>
            ))}
          </div>

          <div className="plan-editor__edge row row--top">
            <div className="field">
              <label htmlFor="new-edge-source">Nueva conexión desde</label>
              <select
                id="new-edge-source"
                className="select"
                value={newEdge.source_node_id}
                onChange={(event) => setNewEdge((prev) => ({ ...prev, source_node_id: event.target.value }))}
              >
                {draft.nodes.map((node) => (
                  <option key={node.node_id} value={node.node_id}>
                    {node.title}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="new-edge-target">hacia</label>
              <select
                id="new-edge-target"
                className="select"
                value={newEdge.target_node_id}
                onChange={(event) => setNewEdge((prev) => ({ ...prev, target_node_id: event.target.value }))}
              >
                {draft.nodes.map((node) => (
                  <option key={node.node_id} value={node.node_id}>
                    {node.title}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="new-edge-type">tipo</label>
              <select
                id="new-edge-type"
                className="select"
                value={newEdge.edge_type}
                onChange={(event) => setNewEdge((prev) => ({ ...prev, edge_type: event.target.value as EdgeType }))}
              >
                {EDGE_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {EDGE_TYPE_META[type].label}
                  </option>
                ))}
              </select>
            </div>
            <button type="button" className="btn" onClick={addEdge}>
              Agregar conexión
            </button>
          </div>
        </section>

        {validation.errors.length > 0 ? (
          <div className="callout callout--danger" role="alert">
            <strong>Revise estos puntos antes de guardar:</strong>
            <ul style={{ paddingLeft: 18, marginTop: 4 }}>
              {validation.errors.map((error) => (
                <li key={error}>{error}</li>
              ))}
            </ul>
          </div>
        ) : null}
        {validation.warnings.length > 0 ? (
          <div className="callout callout--warn">
            <strong>Sugerencias (puede guardar igual):</strong>
            <ul style={{ paddingLeft: 18, marginTop: 4 }}>
              {validation.warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </div>
        ) : null}

        <div className="row">
          <button
            type="button"
            className="btn btn--primary"
            onClick={() => void handleSave()}
            disabled={busy || validation.errors.length > 0}
          >
            {busy ? <span className="spinner" aria-hidden /> : null}
            Guardar estructura
          </button>
          <button type="button" className="btn" onClick={onCancel} disabled={busy}>
            Cancelar
          </button>
        </div>
      </div>
    </div>
  )
}

import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { api, ApiError } from '../api/client'
import type {
  ArtifactType,
  PlanReviewAction,
  PathSkeleton,
  SkeletonNode,
} from '../api/types'
import { BloomPill, NodeTypeBadge, PlanStatusChip } from '../components/Chip'
import { ErrorNotice, LoadingBlock } from '../components/Feedback'
import { MaterializationPanel } from '../components/MaterializationPanel'
import { Modal } from '../components/Modal'
import { NodeStepper } from '../components/NodeStepper'
import { PathGraph } from '../components/PathGraph'
import { PathProgress, planPathStep } from '../components/PathProgress'
import { PlanEditor } from '../components/PlanEditor'
import { useToast } from '../components/Toast'
import {
  ACTION_PAST_LABELS,
  ARTIFACT_TYPE_OPTIONS,
  BLOOM_OPTIONS,
  GRADE_OPTIONS,
  PLAN_ACTION_LABELS,
  PLAN_STATUS_META,
  SUBJECT_OPTIONS,
} from '../domain/catalog'
import { useMaterialization } from '../hooks/useMaterialization'
import { usePlan } from '../hooks/usePlans'
import { formatDateTime } from '../utils/format'
import { readingOrder } from '../utils/graph'
import { HELP, PLAN_ACTION_HELP, PLAN_STATUS_HELP } from '../domain/help'
import { Tooltip } from '../components/Tooltip'
import { scrollIntoViewIfNarrow, scrollToSection } from '../utils/scroll'
import { planToBundle } from '../utils/planGraph'
import { nodesWithoutReinforcement } from '../utils/planValidation'

const TRACKED_STATUSES = new Set(['MATERIALIZING', 'MATERIALIZATION_FAILED', 'MATERIALIZED'])
const EDITABLE_STATUSES = new Set(['PENDING_PLAN_REVIEW', 'CHANGES_REQUESTED'])

function artifactLabel(type: string): string {
  return ARTIFACT_TYPE_OPTIONS.find((option) => option.value === type)?.label ?? type
}

export function PlanReviewScreen() {
  const { planId } = useParams<{ planId: string }>()
  const toast = useToast()
  const { plan, loading, error, setPlan, reload } = usePlan(planId)
  const tracking = Boolean(plan && TRACKED_STATUSES.has(plan.status))
  const materialization = useMaterialization(planId, tracking)

  const [editing, setEditing] = useState(false)
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null)
  const [pendingAction, setPendingAction] = useState<PlanReviewAction | null>(null)
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  const [blockers, setBlockers] = useState<string[]>([])
  /** Tras aprobar, la página baja al panel de generación en vez de obligar a subir (FR-D4). */
  const [scrollToGeneration, setScrollToGeneration] = useState(false)
  const detailRef = useRef<HTMLElement | null>(null)
  const generationRef = useRef<HTMLDivElement | null>(null)

  const planBundle = useMemo(() => (plan ? planToBundle(plan.plan) : null), [plan])
  const nodeOrder = useMemo(() => (planBundle ? readingOrder(planBundle.nodes, planBundle.edges) : []), [planBundle])

  useEffect(() => {
    if (scrollToGeneration && plan?.status === 'PLAN_APPROVED') {
      scrollToSection(generationRef.current)
      setScrollToGeneration(false)
    }
  }, [scrollToGeneration, plan?.status])

  /** Elegir un nodo desde el grafo o con Anterior/Siguiente; en pantallas angostas, el detalle queda debajo. */
  function selectNode(nodeId: string) {
    setSelectedNodeId(nodeId)
    scrollIntoViewIfNarrow(detailRef.current)
  }

  useEffect(() => {
    if (!plan) return
    if (!selectedNodeId || !plan.plan.nodes.some((node) => node.node_id === selectedNodeId)) {
      setSelectedNodeId(plan.plan.nodes[0]?.node_id ?? null)
    }
  }, [plan, selectedNodeId])

  useEffect(() => {
    if (materialization.job?.status === 'COMPLETED') void reload()
  }, [materialization.job?.status, reload])

  const selectedNode: SkeletonNode | null = useMemo(() => {
    if (!plan) return null
    return plan.plan.nodes.find((node) => node.node_id === selectedNodeId) ?? plan.plan.nodes[0] ?? null
  }, [plan, selectedNodeId])

  if (loading) return <LoadingBlock message="Cargando la estructura del camino…" />
  if (error) {
    const apiError = error as ApiError
    if (apiError.status === 403) {
      return (
        <div className="stack stack--lg">
          <ErrorNotice
            title="Esta estructura no está asignada a su cuenta"
            message="Pida al coordinador que le asigne la revisión o vuelva a sus estructuras."
          />
          <div>
            <Link to="/planes" className="btn btn--primary">
              Volver a las estructuras
            </Link>
          </div>
        </div>
      )
    }
    if (apiError.status === 404) {
      return <ErrorNotice title="Esa estructura ya no existe" message="Puede que haya sido eliminada o que el enlace no sea válido." />
    }
    return <ErrorNotice message={error.message} />
  }
  if (!plan) return <ErrorNotice title="Estructura no encontrada" />

  const canEdit = EDITABLE_STATUSES.has(plan.status)
  const artifactCount = plan.plan.nodes.reduce((total, node) => total + node.planned_artifacts.length, 0)
  const needsComment = pendingAction === 'REQUEST_CHANGES' || pendingAction === 'REJECT'
  const canConfirm = pendingAction !== null && (!needsComment || comment.trim().length > 0)
  const metadata = plan.plan.curriculum_metadata
  const requestedTypes = Array.isArray(plan.generation_request.requested_artifact_types)
    ? (plan.generation_request.requested_artifact_types as ArtifactType[])
    : []
  const unreinforced = nodesWithoutReinforcement(plan.plan)

  async function applyDecision() {
    if (!plan || !pendingAction) return
    setBusy(true)
    setBlockers([])
    try {
      const updated = await api.reviewPlan(plan.plan_id, {
        action: pendingAction,
        comment: needsComment ? comment.trim() : undefined,
      })
      setPlan(updated)
      setPendingAction(null)
      setComment('')
      if (pendingAction === 'APPROVE') {
        setScrollToGeneration(true)
        toast.ok('Estructura aprobada', 'Más abajo puede generar el contenido de cada nodo.')
      } else if (pendingAction === 'REQUEST_CHANGES') {
        toast.info('Ajustes solicitados', 'Edite la estructura y vuelva a enviarla a revisión.')
      } else {
        toast.warn('Estructura rechazada', 'No se generará contenido para este camino.')
      }
    } catch (caught) {
      const apiError = caught as ApiError
      if (apiError.status === 409) setBlockers(apiError.reasons)
      toast.error('No se pudo aplicar la decisión', apiError.message, apiError.reasons)
    } finally {
      setBusy(false)
    }
  }

  async function saveStructure(updated: PathSkeleton): Promise<boolean> {
    if (!plan) return false
    setBusy(true)
    try {
      const saved = await api.updatePlan(plan.plan_id, updated)
      setPlan(saved)
      setEditing(false)
      setBlockers([])
      toast.ok('Estructura actualizada', 'Quedó pendiente de revisión con los cambios aplicados.')
      return true
    } catch (caught) {
      const apiError = caught as ApiError
      setBlockers(apiError.reasons)
      toast.error('No se pudo guardar la estructura', apiError.message, apiError.reasons)
      return false
    } finally {
      setBusy(false)
    }
  }

  async function startMaterialization() {
    if (!plan) return
    setBusy(true)
    setBlockers([])
    try {
      await materialization.start()
      const refreshed = await api.getPlan(plan.plan_id)
      setPlan(refreshed)
      toast.info('Generación iniciada', 'Puede seguir el avance en esta pantalla.')
    } catch (caught) {
      const apiError = caught as ApiError
      toast.error('No se pudo iniciar la generación', apiError.message, apiError.reasons)
    } finally {
      setBusy(false)
    }
  }

  async function retryMaterialization() {
    if (!plan) return
    setBusy(true)
    try {
      await materialization.retry()
      const refreshed = await api.getPlan(plan.plan_id)
      setPlan(refreshed)
      toast.info('Generación reanudada', 'Se conservarán los nodos que ya estaban listos.')
    } catch (caught) {
      const apiError = caught as ApiError
      toast.error('No se pudo reanudar', apiError.message, apiError.reasons)
    } finally {
      setBusy(false)
    }
  }

  function openDecision(action: PlanReviewAction) {
    setComment('')
    setBlockers([])
    setPendingAction(action)
  }

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <div className="row">
            <h1>{metadata.title}</h1>
            <PlanStatusChip status={plan.status} />
          </div>
          <p>{metadata.learning_objective}</p>
          <div className="row plan-meta">
            <span>{SUBJECT_OPTIONS.find((option) => option.value === metadata.subject)?.label}</span>
            <span>·</span>
            <span>{GRADE_OPTIONS.find((option) => option.value === metadata.target_level)?.label}</span>
            <span>·</span>
            <span>Meta: {BLOOM_OPTIONS.find((option) => option.value === metadata.bloom_target)?.label}</span>
            <span>·</span>
            <span>
              {plan.plan.nodes.length} nodos · {artifactCount} recursos
            </span>
          </div>
        </div>
        <Link to="/planes" className="btn btn--ghost">
          Volver a las estructuras
        </Link>
      </div>

      <PathProgress step={planPathStep(plan.status)} />

      {blockers.length > 0 ? (
        <div className="callout callout--danger" role="alert">
          <strong>No se pudo completar la acción:</strong>
          <ul style={{ paddingLeft: 18, marginTop: 4 }}>
            {blockers.map((blocker) => (
              <li key={blocker}>{blocker}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {editing ? (
        <PlanEditor
          plan={plan.plan}
          requestedTypes={requestedTypes}
          busy={busy}
          onSave={saveStructure}
          onCancel={() => setEditing(false)}
        />
      ) : (
        <>
          {unreinforced.length > 0 ? (
            <div className="callout callout--warn" role="status" aria-label="Nodos sin refuerzo">
              <strong>
                {unreinforced.length === 1
                  ? 'Un nodo no tiene refuerzo'
                  : `${unreinforced.length} nodos no tienen refuerzo`}
              </strong>
              <p style={{ margin: '4px 0' }}>
                Si un estudiante no alcanza el dominio en estos nodos, solo recibirá pistas para volver a intentarlo, sin
                una explicación alternativa.
              </p>
              <ul style={{ paddingLeft: 18, marginTop: 4 }}>
                {unreinforced.map((node) => (
                  <li key={node.node_id}>{node.title}</li>
                ))}
              </ul>
              {canEdit ? (
                <p style={{ margin: '4px 0 0' }}>
                  Para agregar un refuerzo, use «Editar estructura»: cree un nodo de tipo «Refuerzo» y conéctelo con una
                  conexión de refuerzo desde el nodo correspondiente.
                </p>
              ) : null}
            </div>
          ) : null}

          <div className="plan-layout">
            <section className="card">
              <div className="card__header">
                <h2>Estructura del camino</h2>
                <span className="graph-hint">
                  Haga clic en un nodo para ver su detalle · {plan.plan.edges.length} conexiones
                </span>
              </div>
              <div className="card__body">
                <PathGraph
                  bundle={planBundle ?? planToBundle(plan.plan)}
                  selectedNodeId={selectedNodeId}
                  onSelectNode={selectNode}
                  mode="plan"
                />
              </div>
            </section>

            <aside className="card plan-layout__detail" ref={detailRef} aria-label="Detalle del nodo">
              <div className="card__header">
                <h2>Detalle del nodo</h2>
              </div>
              <div className="card__body stack">
                <NodeStepper order={nodeOrder} selectedId={selectedNode?.node_id ?? null} onSelect={selectNode} />
                {selectedNode ? (
                  <>
                    <div className="row row--top">
                      <h3 className="grow">{selectedNode.title}</h3>
                    </div>
                    <div className="row">
                      <NodeTypeBadge nodeType={selectedNode.node_type} />
                      <BloomPill level={selectedNode.bloom_level} />
                      <span className="tag">Dominio {Math.round(selectedNode.mastery_threshold * 100)}%</span>
                    </div>
                    <p>{selectedNode.rationale}</p>
                    <div>
                      <h4>Recursos planificados</h4>
                      <ul className="plan-artifacts">
                        {selectedNode.planned_artifacts.map((artifact) => (
                          <li key={artifact.artifact_id}>
                            <span className="tag">{artifactLabel(artifact.artifact_type)}</span>
                            <p className="muted">{artifact.purpose}</p>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </>
                ) : (
                  <p className="muted">Seleccione un nodo del grafo para ver su detalle.</p>
                )}
                {plan.plan.curriculum_metadata.rag_source_references.length > 0 ? (
                  <div>
                    <h4>Anclaje curricular</h4>
                    <div className="row">
                      {plan.plan.curriculum_metadata.rag_source_references.map((reference) => (
                        <span key={reference} className="tag">
                          {reference}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : null}
              </div>
            </aside>
          </div>

          {/* Debajo de la estructura: la siguiente acción queda hacia abajo, no arriba (FR-D4). */}
          <div ref={generationRef}>
            <MaterializationPanel
              planStatus={plan.status}
              job={materialization.job}
              error={materialization.error}
              busy={busy}
              nodeTitles={Object.fromEntries(plan.plan.nodes.map((node) => [node.node_id, node.title]))}
              draftId={plan.status === 'MATERIALIZED' ? plan.materialized_draft_id : null}
              onStart={startMaterialization}
              onRetry={retryMaterialization}
            />
          </div>
        </>
      )}

      {plan.review_history.length > 0 ? (
        <section className="card">
          <div className="card__header">
            <h2>Historial de decisiones</h2>
          </div>
          <div className="card__body">
            <ol className="timeline">
              {[...plan.review_history].reverse().map((record) => (
                <li key={record.review_id} className="timeline__item">
                  <span className={`timeline__dot timeline__dot--${record.action.toLowerCase()}`} aria-hidden />
                  <div className="grow">
                    <div className="row row--between">
                      <strong>{ACTION_PAST_LABELS[record.action]}</strong>
                      <span className="faint" style={{ fontSize: 12.5 }}>
                        {formatDateTime(record.decided_at)}
                      </span>
                    </div>
                    <div className="muted" style={{ fontSize: 12.5 }}>
                      {record.reviewer_id}
                    </div>
                    {record.comment ? <p className="history__comment">“{record.comment}”</p> : null}
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>
      ) : null}

      {!editing && plan.status !== 'MATERIALIZING' && plan.status !== 'MATERIALIZED' ? (
        // Solo se fija mientras decidir es la tarea en curso; después manda el panel de generación.
        <div className={`decision-bar${canEdit ? '' : ' decision-bar--static'}`}>
          <div className="decision-bar__state">
            <Tooltip content={PLAN_STATUS_HELP[plan.status]} align="start">
              <strong>{PLAN_STATUS_META[plan.status].label}</strong>
            </Tooltip>
            <span className="decision-bar__hint">
              {plan.status === 'PENDING_PLAN_REVIEW'
                ? 'Revise los nodos, los recursos y las conexiones. El contenido se redactará solo después de su aprobación.'
                : plan.status === 'CHANGES_REQUESTED'
                  ? 'Aplique los ajustes solicitados y vuelva a enviar la estructura a revisión.'
                  : plan.status === 'PLAN_APPROVED'
                    ? 'La estructura está aprobada y lista para generar el contenido.'
                    : plan.status === 'REJECTED'
                      ? 'Esta estructura fue rechazada; no se generará contenido.'
                      : 'Puede reintentar la generación o pedir ajustes a la estructura.'}
            </span>
          </div>
          <div className="decision-bar__actions">
            {plan.status === 'PENDING_PLAN_REVIEW' ? (
              <>
                <Tooltip content={PLAN_ACTION_HELP.REJECT}>
                  <button type="button" className="btn btn--danger" onClick={() => openDecision('REJECT')} disabled={busy}>
                    {PLAN_ACTION_LABELS.REJECT}
                  </button>
                </Tooltip>
                <Tooltip content={PLAN_ACTION_HELP.REQUEST_CHANGES}>
                  <button type="button" className="btn" onClick={() => openDecision('REQUEST_CHANGES')} disabled={busy}>
                    {PLAN_ACTION_LABELS.REQUEST_CHANGES}
                  </button>
                </Tooltip>
                {canEdit ? (
                  <Tooltip content={HELP.editStructure}>
                    <button type="button" className="btn" onClick={() => setEditing(true)} disabled={busy}>
                      Editar estructura
                    </button>
                  </Tooltip>
                ) : null}
                <Tooltip content={PLAN_ACTION_HELP.APPROVE} align="end">
                  <button type="button" className="btn btn--primary" onClick={() => openDecision('APPROVE')} disabled={busy}>
                    {PLAN_ACTION_LABELS.APPROVE}
                  </button>
                </Tooltip>
              </>
            ) : null}
            {plan.status === 'CHANGES_REQUESTED' ? (
              <>
                <Tooltip content={PLAN_ACTION_HELP.REJECT}>
                  <button type="button" className="btn btn--danger" onClick={() => openDecision('REJECT')} disabled={busy}>
                    {PLAN_ACTION_LABELS.REJECT}
                  </button>
                </Tooltip>
                <Tooltip content={HELP.editStructure} align="end">
                  <button type="button" className="btn btn--primary" onClick={() => setEditing(true)} disabled={busy}>
                    Editar estructura
                  </button>
                </Tooltip>
              </>
            ) : null}
            {plan.status === 'PLAN_APPROVED' || plan.status === 'MATERIALIZATION_FAILED' ? (
              <Tooltip content={PLAN_ACTION_HELP.REQUEST_CHANGES} align="end">
                <button type="button" className="btn" onClick={() => openDecision('REQUEST_CHANGES')} disabled={busy}>
                  {PLAN_ACTION_LABELS.REQUEST_CHANGES}
                </button>
              </Tooltip>
            ) : null}
          </div>
        </div>
      ) : null}

      <Modal
        open={pendingAction !== null}
        title={pendingAction ? PLAN_ACTION_LABELS[pendingAction] : ''}
        onClose={() => setPendingAction(null)}
        size="sm"
        footer={
          <>
            <button type="button" className="btn" onClick={() => setPendingAction(null)} disabled={busy}>
              Cancelar
            </button>
            <button
              type="button"
              className={pendingAction === 'REJECT' ? 'btn btn--danger' : 'btn btn--primary'}
              onClick={() => void applyDecision()}
              disabled={busy || !canConfirm}
            >
              {busy ? <span className="spinner" aria-hidden /> : null}
              Confirmar
            </button>
          </>
        }
      >
        {pendingAction === 'APPROVE' ? (
          <div className="stack">
            <p>
              Al aprobar la estructura, se habilitará la generación del contenido. Los estudiantes no
              verán nada hasta que usted apruebe también el contenido.
            </p>
            <ul className="checklist">
              <li>Los nodos siguen una progresión clara.</li>
              <li>Cada nodo tiene al menos un recurso planificado.</li>
              <li>Las conexiones no forman ciclos.</li>
            </ul>
          </div>
        ) : (
          <div className="field">
            <label htmlFor="plan-comment">
              {pendingAction === 'REJECT' ? 'Motivo del rechazo' : '¿Qué desea ajustar?'}
            </label>
            <textarea
              id="plan-comment"
              className="textarea"
              rows={4}
              value={comment}
              onChange={(event) => setComment(event.target.value)}
            />
          </div>
        )}
      </Modal>
    </div>
  )
}

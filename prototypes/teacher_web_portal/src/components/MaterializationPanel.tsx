import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import type { MaterializationJob, PlanStatus } from '../api/types'
import { estimateJob, remainingLabel } from '../utils/progressEstimate'
import { ErrorNotice } from './Feedback'
import { HELP } from '../domain/help'
import { Tooltip } from './Tooltip'

const NODE_LABELS: Record<string, string> = {
  PENDING: 'En espera',
  RUNNING: 'Redactando…',
  SUCCEEDED: 'Listo',
  FAILED: 'Con error',
}

const JOB_TITLES: Record<MaterializationJob['status'], string> = {
  QUEUED: 'Preparando la generación',
  RUNNING: 'Generando el contenido del camino',
  PARTIAL: 'La generación se detuvo',
  COMPLETED: 'Contenido listo para revisar',
  FAILED: 'No se pudo completar la generación',
}

export interface MaterializationPanelProps {
  planStatus: PlanStatus
  job: MaterializationJob | null
  error: Error | null
  busy: boolean
  nodeTitles?: Record<string, string>
  /** Borrador ya generado: permite llegar a él aunque el avance por nodo no esté disponible. */
  draftId?: string | null
  onStart: () => Promise<void>
  onRetry: () => Promise<void>
}

/**
 * Panel de progreso de la materialización (D-07). Muestra solo estados comprensibles para el
 * docente: nunca tokens, modelos ni trazas técnicas.
 */
export function MaterializationPanel({
  planStatus,
  job,
  error,
  busy,
  nodeTitles = {},
  draftId = null,
  onStart,
  onRetry,
}: MaterializationPanelProps) {
  const canStart = planStatus === 'PLAN_APPROVED' && !job
  const canRetry = planStatus === 'MATERIALIZATION_FAILED' || job?.status === 'FAILED' || job?.status === 'PARTIAL'
  const reviewDraftId = (job?.status === 'COMPLETED' ? job.draft_id : null) ?? draftId
  const inProgress = job?.status === 'QUEUED' || job?.status === 'RUNNING'
  const nodeEntries = job ? job.order.map((nodeId) => [nodeId, job.nodes[nodeId]] as const) : []
  const completedNodes = nodeEntries.filter(([, state]) => state?.status === 'SUCCEEDED').length

  // Reloj para el avance estimado de los nodos en curso (FR-D6); solo corre mientras se genera.
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (!inProgress) return
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [inProgress])
  const estimate = job ? estimateJob(job, now) : null

  if (!canStart && !job && !canRetry && !reviewDraftId) return null

  return (
    <section className="card" aria-label="Generación de contenido">
      <div className="card__header">
        <h2>{job ? JOB_TITLES[job.status] : reviewDraftId ? JOB_TITLES.COMPLETED : 'Generar el contenido del camino'}</h2>
        {inProgress ? <span className="spinner" aria-hidden /> : null}
      </div>
      <div className="card__body stack">
        {error ? <ErrorNotice message={error.message} /> : null}

        {canStart ? (
          <>
            <p>
              La estructura está aprobada. Ahora redactaremos los recursos de cada nodo respetando el
              orden y las conexiones del camino.
            </p>
            <div className="callout callout--info">
              Este paso puede tardar un poco. Puede seguir trabajando; el avance queda guardado y se
              reanuda si algo se interrumpe.
            </div>
            <div>
              <Tooltip content={HELP.generateContent} align="start">
                <button type="button" className="btn btn--primary" onClick={() => void onStart()} disabled={busy}>
                  {busy ? <span className="spinner" aria-hidden /> : null}
                  Generar contenido
                </button>
              </Tooltip>
            </div>
          </>
        ) : null}

        {job ? (
          <>
            <p className="muted">
              {completedNodes} de {nodeEntries.length} nodos completados
              {inProgress && estimate
                ? ` · aprox. ${Math.round(estimate.percent)} %${
                    estimate.remainingMs !== null ? ` · ${remainingLabel(estimate.remainingMs)}` : ''
                  }`
                : '.'}
            </p>
            <div
              className="materialization-progress"
              role="progressbar"
              aria-label="Avance de la generación"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(estimate?.percent ?? 0)}
            >
              <span style={{ width: `${estimate?.percent ?? 0}%` }} />
            </div>
            {inProgress ? (
              <p className="faint" style={{ fontSize: 12.5 }}>
                El porcentaje es un estimado: usa lo que tardaron los nodos ya listos.
              </p>
            ) : null}
            {job.status === 'COMPLETED' ? null : (
            <ol className="materialization-nodes">
              {nodeEntries.map(([nodeId, state]) => (
                <li key={nodeId} className={`materialization-node materialization-node--${state?.status.toLowerCase() ?? 'pending'}`}>
                  <span className="materialization-node__name">
                    {state?.status === 'SUCCEEDED' ? '✓' : state?.status === 'FAILED' ? '!' : '•'}{' '}
                    {nodeTitles[nodeId] ?? 'Nodo del camino'}
                  </span>
                  <span className="materialization-node__state">
                    {NODE_LABELS[state?.status ?? 'PENDING']}
                    {state?.status === 'RUNNING' && estimate?.nodePercent[nodeId] !== undefined
                      ? ` aprox. ${Math.round(estimate.nodePercent[nodeId])} %`
                      : ''}
                    {state && state.attempts > 1 ? ` · intento ${state.attempts}` : ''}
                  </span>
                </li>
              ))}
            </ol>
            )}
            {job.error ? (
              <p className="callout callout--danger">
                La generación se detuvo en uno de los nodos. El avance ya está guardado: puede
                reintentar solo los pendientes.
              </p>
            ) : null}
          </>
        ) : null}

        {reviewDraftId ? (
          <div className="row">
            <Tooltip content={HELP.reviewContent} align="start">
              <Link to={`/borradores/${reviewDraftId}`} className="btn btn--primary">
                Revisar el contenido
              </Link>
            </Tooltip>
          </div>
        ) : null}

        {canRetry ? (
          <div className="row">
            <Tooltip content={HELP.retryNodes} align="start">
              <button type="button" className="btn btn--primary" onClick={() => void onRetry()} disabled={busy}>
                {busy ? <span className="spinner" aria-hidden /> : null}
                Reintentar los nodos pendientes
              </button>
            </Tooltip>
          </div>
        ) : null}
      </div>
    </section>
  )
}

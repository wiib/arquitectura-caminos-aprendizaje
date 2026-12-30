import type { MediaEventAction, ReviewableDraft } from '../api/types'
import { ACTION_PAST_LABELS, STATUS_META, artifactTypeLabel } from '../domain/catalog'
import { formatDateTime } from '../utils/format'

const TIER_LABELS: Record<string, string> = {
  EDGE: 'Dispositivo del estudiante',
  BACK: 'Servidor propio',
  CLOUD: 'Servicio en la nube',
}

function metricLabel(value: unknown, fallback = '—'): string {
  if (value === undefined || value === null || value === '') return fallback
  return String(value)
}

/** Nombra el destino de una decisión con el título del nodo y el tipo de recurso, nunca con su identificador. */
function targetLabel(draft: ReviewableDraft, nodeId?: string | null, artifactId?: string | null): string {
  const nodes = draft.bundle.nodes
  const node = nodes.find((item) => item.node_id === nodeId)
  const artifact = nodes.flatMap((item) => item.artifacts).find((item) => item.artifact_id === artifactId)
  return `${node ? ` · ${node.title}` : ''}${artifact ? ` · ${artifactTypeLabel(artifact.artifact_type)}` : ''}`
}

/** Bitácora inmutable de decisiones y resumen de generación (D-07 pestaña Historial). */
export function HistoryPanel({ draft }: { draft: ReviewableDraft }) {
  const metrics = draft.generation_metrics as Record<string, unknown>
  const tier = metricLabel(metrics.tier_used, '')
  const history = [...draft.review_history].reverse()
  const mediaEvents = [...(draft.media_events ?? [])].reverse()

  return (
    <div className="history">
      <section className="card">
        <div className="card__header">
          <h2>Resumen del camino</h2>
        </div>
        <div className="card__body summary-grid">
          <div>
            <h4>Estado</h4>
            <p>{STATUS_META[draft.status].label}</p>
          </div>
          <div>
            <h4>Versión</h4>
            <p>v{draft.bundle.version}</p>
          </div>
          <div>
            <h4>Regeneraciones</h4>
            <p>{draft.regeneration_count}</p>
          </div>
          <div>
            <h4>Nivel de cómputo</h4>
            <p>{tier ? TIER_LABELS[tier] ?? tier : '—'}</p>
          </div>
          <div>
            <h4>Material de referencia</h4>
            <p>{draft.reference_material_ids.length} archivo(s)</p>
          </div>
          <div>
            <h4>Creado</h4>
            <p>{formatDateTime(draft.created_at)}</p>
          </div>
          <div>
            <h4>Última actualización</h4>
            <p>{formatDateTime(draft.updated_at)}</p>
          </div>
          <div>
            <h4>Recursos</h4>
            <p>
              {draft.bundle.nodes.length} nodos ·{' '}
              {draft.bundle.nodes.reduce((total, node) => total + node.artifacts.length, 0)} recursos
            </p>
          </div>
        </div>
      </section>

      <section className="card">
        <div className="card__header">
          <h2>Historial de decisiones</h2>
          <span className="faint" style={{ fontSize: 12.5 }}>
            Registro inmutable (auditoría)
          </span>
        </div>
        <div className="card__body" style={{ padding: 0 }}>
          {history.length === 0 ? (
            <p className="empty muted">Todavía no hay decisiones registradas.</p>
          ) : (
            <ol className="timeline">
              {history.map((record) => (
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
                      {targetLabel(draft, record.target_node_id, record.target_artifact_id)}
                    </div>
                    {record.comment ? <p className="history__comment">“{record.comment}”</p> : null}
                  </div>
                </li>
              ))}
            </ol>
          )}
        </div>
      </section>

      {mediaEvents.length > 0 ? (
        <section className="card">
          <div className="card__header">
            <h2>Imágenes de los recursos</h2>
            <span className="faint" style={{ fontSize: 12.5 }}>
              Quién generó, subió, aceptó o quitó cada imagen
            </span>
          </div>
          <div className="card__body" style={{ padding: 0 }}>
            <ol className="timeline">
              {mediaEvents.map((event) => (
                <li key={event.event_id} className="timeline__item">
                  <span className="timeline__dot" aria-hidden />
                  <div className="grow">
                    <div className="row row--between">
                      <strong>{MEDIA_ACTION_LABELS[event.action] ?? event.action}</strong>
                      <span className="faint" style={{ fontSize: 12.5 }}>
                        {formatDateTime(event.at)}
                      </span>
                    </div>
                    <div className="muted" style={{ fontSize: 12.5 }}>
                      {event.actor_id === 'system' ? 'Automático al rehacer el recurso' : event.actor_id}
                      {event.detail ? ` · ${event.detail}` : ''}
                    </div>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>
      ) : null}
    </div>
  )
}

const MEDIA_ACTION_LABELS: Record<MediaEventAction, string> = {
  GENERATED: 'Imagen generada',
  UPLOADED: 'Imagen subida',
  ACCEPTED: 'Imagen aceptada',
  REJECTED: 'Imagen descartada al pedir otra',
  REMOVED: 'Imagen quitada',
  PLACED: 'Imagen colocada en un espacio',
  DISCARDED: 'Imagen retirada al rehacer el recurso',
}

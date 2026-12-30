import { Link } from 'react-router-dom'

import { Chip, StatusChip } from '../components/Chip'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import { PathUpdates } from '../components/PathUpdates'
import { useDraftList } from '../hooks/useDrafts'
import { labelOf, GRADE_OPTIONS, SUBJECT_OPTIONS } from '../domain/catalog'
import { formatAge } from '../utils/format'

export function DashboardScreen() {
  const { drafts, loading, error, reload } = useDraftList()

  const pending = drafts.filter((draft) => draft.status === 'PENDING_REVIEW')
  const inProgress = drafts.filter(
    (draft) => draft.status === 'CHANGES_REQUESTED' || draft.status === 'REGENERATION_REQUESTED',
  )
  const published = drafts.filter((draft) => draft.status === 'APPROVED')
  const rejected = drafts.filter((draft) => draft.status === 'REJECTED')

  if (loading) return <LoadingBlock message="Cargando su panel…" />
  if (error) return <ErrorNotice message={error.message} />

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <h1>Panel</h1>
          <p>Revise lo pendiente y cree nuevos caminos de aprendizaje para sus cursos.</p>
        </div>
        <Link to="/generar" className="btn btn--primary">
          Crear camino de aprendizaje
        </Link>
      </div>

      <div className="stat-grid">
        <StatCard label="Pendientes de revisión" value={pending.length} tone="warn" />
        <StatCard label="Cambios o regeneración" value={inProgress.length} tone="info" />
        <StatCard label="Publicados" value={published.length} tone="ok" />
        <StatCard label="Rechazados" value={rejected.length} tone="neutral" />
      </div>

      <PathUpdates />

      <div className="card">
        <div className="card__header">
          <h2>Pendientes de revisión</h2>
          <Link to="/borradores" className="btn btn--ghost btn--sm">
            Ver todos los borradores
          </Link>
        </div>
        <div className="card__body" style={{ padding: 0 }}>
          {pending.length === 0 ? (
            <EmptyState
              title="No tiene material pendiente de revisión"
              message="Cuando genere un camino de aprendizaje aparecerá aquí para que lo revise y apruebe."
              action={
                <Link to="/generar" className="btn btn--primary">
                  Crear camino de aprendizaje
                </Link>
              }
            />
          ) : (
            <ul className="list">
              {pending.map((draft) => (
                <li key={draft.draft_id} className="list__item">
                  <div className="grow">
                    <Link to={`/borradores/${draft.draft_id}`} className="list__title">
                      {draft.title}
                    </Link>
                    <div className="row muted" style={{ fontSize: 12.5, gap: 'var(--space-2)' }}>
                      <span>{labelOf(SUBJECT_OPTIONS, draft.subject)}</span>
                      <span aria-hidden>·</span>
                      <span>{labelOf(GRADE_OPTIONS, draft.grade_level)}</span>
                      <span aria-hidden>·</span>
                      <span>
                        {draft.node_count} nodos, {draft.artifact_count} recursos
                      </span>
                    </div>
                  </div>
                  <div className="row" style={{ gap: 'var(--space-2)' }}>
                    <StatusChip status={draft.status} />
                    <span className="faint" style={{ fontSize: 12.5 }}>
                      {formatAge(draft.updated_at)}
                    </span>
                    <Link to={`/borradores/${draft.draft_id}`} className="btn btn--sm">
                      Revisar
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="card">
        <div className="card__header">
          <h2>Últimas decisiones</h2>
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => void reload()}>
            Actualizar
          </button>
        </div>
        <div className="card__body" style={{ padding: 0 }}>
          {drafts.filter((draft) => draft.last_decision).length === 0 ? (
            <EmptyState title="Todavía no hay decisiones registradas" />
          ) : (
            <ul className="list">
              {drafts
                .filter((draft) => draft.last_decision)
                .slice(0, 6)
                .map((draft) => (
                  <li key={draft.draft_id} className="list__item">
                    <div className="grow">
                      <Link to={`/borradores/${draft.draft_id}`} className="list__title">
                        {draft.title}
                      </Link>
                      <div className="muted" style={{ fontSize: 12.5 }}>
                        {draft.last_decision?.comment
                          ? `“${draft.last_decision.comment}”`
                          : 'Sin comentario'}
                      </div>
                    </div>
                    <div className="row" style={{ gap: 'var(--space-2)' }}>
                      <Chip tone="neutral">{draft.last_decision?.reviewer_id}</Chip>
                      <StatusChip status={draft.status} />
                    </div>
                  </li>
                ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}

function StatCard({
  label,
  value,
  tone,
}: {
  label: string
  value: number
  tone: 'ok' | 'warn' | 'info' | 'neutral'
}) {
  return (
    <div className={`stat stat--${tone}`}>
      <span className="stat__value">{value}</span>
      <span className="stat__label">{label}</span>
    </div>
  )
}

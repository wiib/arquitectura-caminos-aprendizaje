import { Link } from 'react-router-dom'

import { api } from '../api/client'
import { StatusChip } from '../components/Chip'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import { ACTION_PAST_LABELS, GRADE_OPTIONS, SUBJECT_OPTIONS, labelOf } from '../domain/catalog'
import { useDraftList } from '../hooks/useDrafts'
import { formatDateTime, shortHash } from '../utils/format'

export function PublicationScreen() {
  const { drafts, loading, error } = useDraftList()
  const published = drafts.filter((draft) => draft.status === 'APPROVED')
  const pending = drafts.filter((draft) => draft.status !== 'APPROVED' && draft.status !== 'REJECTED')

  if (loading) return <LoadingBlock message="Cargando caminos publicados…" />
  if (error) return <ErrorNotice message={error.message} />

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <h1>Publicación</h1>
          <p>
            Los caminos aprobados se empaquetan firmados para distribuirlos al servidor escolar y a los dispositivos.
            Cada paquete incluye su huella para verificar que no fue alterado.
          </p>
        </div>
        <Link to="/borradores" className="btn btn--ghost">
          Ir a la bandeja
        </Link>
      </div>

      {pending.length > 0 ? (
        <div className="callout callout--info">
          <strong>{pending.length} camino(s) aún no publicado(s).</strong> Apruebe o continúe su revisión para
          publicarlos.
          <div className="row" style={{ marginTop: 'var(--space-2)' }}>
            {pending.slice(0, 4).map((draft) => (
              <Link key={draft.draft_id} to={`/borradores/${draft.draft_id}`} className="btn btn--sm">
                {draft.title}
              </Link>
            ))}
          </div>
        </div>
      ) : null}

      {published.length === 0 ? (
        <div className="card">
          <EmptyState
            title="Todavía no hay caminos publicados"
            message="Cuando apruebe un camino de aprendizaje aparecerá aquí, listo para distribuir."
            action={
              <Link to="/borradores" className="btn btn--primary">
                Ver mis borradores
              </Link>
            }
          />
        </div>
      ) : (
        <div className="publish-grid">
          {published.map((draft) => (
            <article key={draft.draft_id} className="card">
              <div className="card__header">
                <div className="grow">
                  <h2>{draft.title}</h2>
                  <p className="muted" style={{ fontSize: 12.5 }}>
                    {labelOf(SUBJECT_OPTIONS, draft.subject)} · {labelOf(GRADE_OPTIONS, draft.grade_level)} · v
                    {draft.version}
                  </p>
                </div>
                <StatusChip status={draft.status} />
              </div>
              <div className="card__body stack stack--sm">
                <div className="row row--between">
                  <span className="muted">Huella del paquete</span>
                  <span className="mono">{shortHash(draft.published_sha256, 20)}</span>
                </div>
                <div className="row row--between">
                  <span className="muted">Publicado</span>
                  <span>{formatDateTime(draft.updated_at)}</span>
                </div>
                <div className="row row--between">
                  <span className="muted">Aprobado por</span>
                  <span>{draft.last_decision ? `${draft.last_decision.reviewer_id} · ${ACTION_PAST_LABELS[draft.last_decision.action]}` : '—'}</span>
                </div>
                <div className="row row--between">
                  <span className="muted">Recursos</span>
                  <span>
                    {draft.node_count} nodos · {draft.artifact_count} recursos · {draft.reference_material_count}{' '}
                    material(es)
                  </span>
                </div>
                <div className="row" style={{ gap: 4 }}>
                  {draft.rag_source_references.map((reference) => (
                    <span key={reference} className="tag mono">
                      {reference.replace('MINEDUC-', '')}
                    </span>
                  ))}
                </div>
              </div>
              <div className="card__footer row row--between">
                <Link to={`/borradores/${draft.draft_id}`} className="btn btn--sm">
                  Ver detalle
                </Link>
                <a
                  className="btn btn--primary btn--sm"
                  href={api.bundleDownloadUrl(draft.bundle_id, draft.version)}
                  download
                >
                  Descargar paquete offline
                </a>
              </div>
            </article>
          ))}
        </div>
      )}

      <div className="card">
        <div className="card__header">
          <h2>Cómo se distribuye</h2>
        </div>
        <div className="card__body">
          <ol className="stack stack--sm" style={{ paddingLeft: 18 }}>
            <li>El paquete aprobado se sincroniza con el servidor escolar (sincronización descendente).</li>
            <li>El servidor escolar lo entrega a los dispositivos del aula para uso sin conexión.</li>
            <li>La huella SHA-256 permite comprobar que el contenido no fue alterado en el camino.</li>
          </ol>
          <p className="muted" style={{ marginTop: 'var(--space-3)' }}>
            Nota del prototipo: la entrega real a los cursos y dispositivos corresponde a los módulos
            <em> servidor escolar</em> y <em> aplicación móvil</em> del sistema.
          </p>
        </div>
      </div>
    </div>
  )
}

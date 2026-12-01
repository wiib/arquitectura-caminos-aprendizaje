import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import type { ReviewStatus } from '../api/types'
import { StatusChip } from '../components/Chip'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import {
  ACTION_PAST_LABELS,
  GRADE_OPTIONS,
  STATUS_META,
  STATUS_ORDER,
  SUBJECT_OPTIONS,
  labelOf,
} from '../domain/catalog'
import { useDraftList } from '../hooks/useDrafts'
import { formatAge } from '../utils/format'

export function InboxScreen() {
  const { drafts, loading, error } = useDraftList()
  const [status, setStatus] = useState<ReviewStatus | 'ALL'>('ALL')
  const [subject, setSubject] = useState('ALL')
  const [gradeLevel, setGradeLevel] = useState('ALL')
  const [query, setQuery] = useState('')

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return drafts.filter((draft) => {
      if (status !== 'ALL' && draft.status !== status) return false
      if (subject !== 'ALL' && draft.subject !== subject) return false
      if (gradeLevel !== 'ALL' && draft.grade_level !== gradeLevel) return false
      if (needle) {
        const haystack = `${draft.title} ${draft.rag_source_references.join(' ')}`.toLowerCase()
        if (!haystack.includes(needle)) return false
      }
      return true
    })
  }, [drafts, status, subject, gradeLevel, query])

  if (loading) return <LoadingBlock message="Cargando sus borradores…" />
  if (error) return <ErrorNotice message={error.message} />

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <h1>Bandeja de borradores</h1>
          <p>Todo el material generado espera aquí su revisión. Ningún camino llega a los estudiantes sin aprobación.</p>
        </div>
        <Link to="/generar" className="btn btn--primary">
          Crear camino de aprendizaje
        </Link>
      </div>

      <div className="card">
        <div className="card__body row row--top filters">
          <div className="field">
            <label htmlFor="filter-status">Estado</label>
            <select
              id="filter-status"
              className="select"
              value={status}
              onChange={(event) => setStatus(event.target.value as ReviewStatus | 'ALL')}
            >
              <option value="ALL">Todos los estados</option>
              {STATUS_ORDER.map((value) => (
                <option key={value} value={value}>
                  {STATUS_META[value].label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="filter-subject">Área</label>
            <select id="filter-subject" className="select" value={subject} onChange={(event) => setSubject(event.target.value)}>
              <option value="ALL">Todas las áreas</option>
              {SUBJECT_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="filter-grade">Grado</label>
            <select id="filter-grade" className="select" value={gradeLevel} onChange={(event) => setGradeLevel(event.target.value)}>
              <option value="ALL">Todos los grados</option>
              {GRADE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field grow">
            <label htmlFor="filter-query">Buscar</label>
            <input
              id="filter-query"
              className="input"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Título o destreza (M.4.1.20)"
            />
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card__body" style={{ padding: 0 }}>
          {filtered.length === 0 ? (
            <EmptyState
              title="No hay borradores con estos filtros"
              message={drafts.length === 0 ? 'Genere su primer camino de aprendizaje para verlo aquí.' : 'Ajuste los filtros de búsqueda.'}
            />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Título</th>
                    <th>Destreza</th>
                    <th>Área y grado</th>
                    <th>Versión</th>
                    <th>Estado</th>
                    <th>Última decisión</th>
                    <th>Actualizado</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((draft) => (
                    <tr key={draft.draft_id}>
                      <td>
                        <Link to={`/borradores/${draft.draft_id}`} className="list__title">
                          {draft.title}
                        </Link>
                        <div className="faint" style={{ fontSize: 12 }}>
                          {draft.node_count} nodos · {draft.artifact_count} recursos
                        </div>
                      </td>
                      <td>
                        <div className="row" style={{ gap: 4 }}>
                          {draft.rag_source_references.length === 0 ? (
                            <span className="faint">—</span>
                          ) : (
                            draft.rag_source_references.map((reference) => (
                              <span key={reference} className="tag mono">
                                {reference.replace('MINEDUC-', '')}
                              </span>
                            ))
                          )}
                        </div>
                      </td>
                      <td>
                        {labelOf(SUBJECT_OPTIONS, draft.subject)}
                        <div className="faint" style={{ fontSize: 12 }}>
                          {labelOf(GRADE_OPTIONS, draft.grade_level)}
                        </div>
                      </td>
                      <td>v{draft.version}</td>
                      <td>
                        <StatusChip status={draft.status} />
                      </td>
                      <td>
                        {draft.last_decision ? (
                          <>
                            <div>{ACTION_PAST_LABELS[draft.last_decision.action]}</div>
                            <div className="faint" style={{ fontSize: 12 }}>
                              {draft.last_decision.reviewer_id} · {formatAge(draft.last_decision.decided_at)}
                            </div>
                          </>
                        ) : (
                          <span className="faint">Sin decisiones</span>
                        )}
                      </td>
                      <td>{formatAge(draft.updated_at)}</td>
                      <td>
                        <Link to={`/borradores/${draft.draft_id}`} className="btn btn--sm">
                          Revisar
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

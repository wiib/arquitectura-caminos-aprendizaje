import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import type { PlanStatus } from '../api/types'
import { PlanStatusChip } from '../components/Chip'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import { GRADE_OPTIONS, PLAN_STATUS_META, PLAN_STATUS_ORDER, SUBJECT_OPTIONS } from '../domain/catalog'
import { usePlanList } from '../hooks/usePlans'
import { formatAge } from '../utils/format'

export function PlansScreen() {
  const { plans, loading, error } = usePlanList()
  const [status, setStatus] = useState<PlanStatus | 'ALL'>('ALL')
  const [query, setQuery] = useState('')

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return plans.filter((plan) => {
      if (status !== 'ALL' && plan.status !== status) return false
      if (needle && !plan.title.toLowerCase().includes(needle)) return false
      return true
    })
  }, [plans, status, query])

  if (loading) return <LoadingBlock message="Cargando las estructuras de sus caminos…" />
  if (error) return <ErrorNotice message={error.message} />

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <h1>Estructuras de caminos</h1>
          <p>
            Revise la secuencia de nodos y recursos antes de generar el contenido. Este paso ahorra
            tiempo de revisión: los cambios estructurales se hacen antes de redactar.
          </p>
        </div>
        <Link to="/generar" className="btn btn--primary">
          Crear estructura
        </Link>
      </div>

      <div className="card">
        <div className="card__body row row--top filters">
          <div className="field">
            <label htmlFor="plan-filter-status">Estado</label>
            <select
              id="plan-filter-status"
              className="select"
              value={status}
              onChange={(event) => setStatus(event.target.value as PlanStatus | 'ALL')}
            >
              <option value="ALL">Todos los estados</option>
              {PLAN_STATUS_ORDER.map((value) => (
                <option key={value} value={value}>
                  {PLAN_STATUS_META[value].label}
                </option>
              ))}
            </select>
          </div>
          <div className="field grow">
            <label htmlFor="plan-filter-query">Buscar</label>
            <input
              id="plan-filter-query"
              className="input"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Título del camino"
            />
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card__body" style={{ padding: 0 }}>
          {filtered.length === 0 ? (
            <EmptyState
              title="No hay estructuras con estos filtros"
              message={
                plans.length === 0
                  ? 'Cree su primera estructura para revisarla antes de generar contenido.'
                  : 'Ajuste los filtros de búsqueda.'
              }
              action={
                <Link to="/generar" className="btn btn--primary">
                  Crear estructura
                </Link>
              }
            />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Título</th>
                    <th>Área y grado</th>
                    <th>Nodos y recursos</th>
                    <th>Estado</th>
                    <th>Última decisión</th>
                    <th>Actualizado</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((plan) => (
                    <tr key={plan.plan_id}>
                      <td>
                        <Link to={`/planes/${plan.plan_id}`} className="list__title">
                          {plan.title}
                        </Link>
                        <div className="faint" style={{ fontSize: 12 }}>
                          Revisión {plan.revision}
                        </div>
                      </td>
                      <td>
                        {SUBJECT_OPTIONS.find((option) => option.value === plan.subject)?.label} ·{' '}
                        {GRADE_OPTIONS.find((option) => option.value === plan.grade_level)?.label}
                      </td>
                      <td>
                        {plan.node_count} nodos · {plan.artifact_count} recursos
                      </td>
                      <td>
                        <PlanStatusChip status={plan.status} />
                      </td>
                      <td>
                        {plan.last_decision ? (
                          <span className="muted">{plan.last_decision.action === 'APPROVE' ? 'Aprobada' : plan.last_decision.action === 'REJECT' ? 'Rechazada' : 'Ajustes pedidos'}</span>
                        ) : (
                          <span className="faint">—</span>
                        )}
                      </td>
                      <td className="muted">{formatAge(plan.updated_at)}</td>
                      <td>
                        <Link to={`/planes/${plan.plan_id}`} className="btn btn--sm">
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

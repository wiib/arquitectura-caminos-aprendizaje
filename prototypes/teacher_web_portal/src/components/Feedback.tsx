import type { ReactNode } from 'react'

export function EmptyState({
  title,
  message,
  action,
}: {
  title: string
  message?: string
  action?: ReactNode
}) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {message ? <p className="muted">{message}</p> : null}
      {action ? <div className="row center" style={{ marginTop: 'var(--space-4)' }}>{action}</div> : null}
    </div>
  )
}

export function LoadingBlock({ message = 'Cargando…' }: { message?: string }) {
  return (
    <div className="empty">
      <span className="spinner" aria-hidden />
      <p className="muted" style={{ marginTop: 'var(--space-3)' }}>{message}</p>
    </div>
  )
}

export function ErrorNotice({
  title = 'No se pudo completar la operación',
  message,
  reasons = [],
}: {
  title?: string
  message?: string
  reasons?: string[]
}) {
  return (
    <div className="callout callout--danger">
      <strong>{title}</strong>
      {message ? <p style={{ marginTop: 4 }}>{message}</p> : null}
      {reasons.length > 0 ? (
        <ul style={{ marginTop: 'var(--space-2)', paddingLeft: 18 }}>
          {reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      ) : null}
    </div>
  )
}

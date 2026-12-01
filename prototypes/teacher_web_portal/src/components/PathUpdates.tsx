import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { ApiError, api } from '../api/client'
import type { BundleDiff, PathUpdateNotice } from '../api/types'
import { useToast } from './Toast'

/** Resumen de los cambios en palabras para el docente (sin identificadores internos). */
export function describeChanges(changes: BundleDiff): string[] {
  if (changes.is_empty) return ['El contenido no cambió; el autor solo volvió a publicarlo.']
  const lines: string[] = []
  const count = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`
  if (changes.nodes_added.length) lines.push(`${count(changes.nodes_added.length, 'paso nuevo', 'pasos nuevos')}: ${changes.nodes_added.map((n) => n.title).join(', ')}`)
  if (changes.nodes_removed.length) lines.push(`${count(changes.nodes_removed.length, 'paso quitado', 'pasos quitados')}: ${changes.nodes_removed.map((n) => n.title).join(', ')}`)
  if (changes.nodes_modified.length) lines.push(`${count(changes.nodes_modified.length, 'paso modificado', 'pasos modificados')}: ${changes.nodes_modified.map((n) => n.title).join(', ')}`)
  const artifacts = changes.artifacts_added.length + changes.artifacts_removed.length + changes.artifacts_modified.length
  if (artifacts) lines.push(`${count(artifacts, 'recurso con cambios', 'recursos con cambios')}`)
  const edges = changes.edges_added.length + changes.edges_removed.length
  if (edges) lines.push('Cambió el orden o las conexiones entre los pasos')
  return lines
}

/**
 * Avisos de versión nueva de los caminos que el docente usa tal como están (ADR-019; PLAN-reutilizar-caminos.md, F6).
 * Aceptar pasa sus cursos a la versión nueva; mantener su versión crea una copia en borrador a su nombre y sus cursos
 * siguen recibiendo la versión que tenían.
 */
export function PathUpdates() {
  const toast = useToast()
  const navigate = useNavigate()
  const [notices, setNotices] = useState<PathUpdateNotice[]>([])
  const [busy, setBusy] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setNotices(await api.listPathUpdates())
    } catch {
      setNotices([]) // los avisos no deben impedir usar el panel
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function accept(notice: PathUpdateNotice) {
    setBusy(notice.bundle_id)
    try {
      await api.acceptPathUpdate(notice.bundle_id)
      toast.ok('Actualización aceptada', `Sus estudiantes recibirán la versión ${notice.new_version} al sincronizar.`)
      await load()
    } catch (caught) {
      toast.error('No se pudo aceptar la actualización', (caught as ApiError).message)
    } finally {
      setBusy(null)
    }
  }

  async function keep(notice: PathUpdateNotice) {
    const confirmed = window.confirm(
      `Se creará una copia de «${notice.title}» a su nombre, en borrador, con la versión que usa hoy. Sus cursos seguirán recibiendo esa versión hasta que asigne su copia aprobada. ¿Continuar?`,
    )
    if (!confirmed) return
    setBusy(notice.bundle_id)
    try {
      const copy = await api.rejectPathUpdate(notice.bundle_id)
      toast.ok('Copia creada', 'Revísela y apruébela; luego asígnela en Cursos.')
      navigate(`/borradores/${copy.draft_id}`)
    } catch (caught) {
      toast.error('No se pudo crear la copia', (caught as ApiError).message)
      setBusy(null)
    }
  }

  if (notices.length === 0) return null

  return (
    <section className="card" aria-label="Actualizaciones de caminos que usa">
      <div className="card__header">
        <h2>Actualizaciones de caminos que usa</h2>
      </div>
      <div className="card__body stack stack--sm">
        {notices.map((notice) => (
          <article key={notice.bundle_id} className="callout callout--info" aria-label={notice.title}>
            <strong>{notice.title}</strong>
            <p style={{ marginTop: 4 }}>
              Su autor publicó la versión {notice.new_version}. Sus cursos usan la versión {notice.current_version}:{' '}
              {notice.courses.map((c) => c.name).join(', ')}.
            </p>
            <ul style={{ paddingLeft: 18, marginTop: 4 }}>
              {describeChanges(notice.changes).map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
            <div className="row" style={{ gap: 'var(--space-2)', marginTop: 'var(--space-2)' }}>
              <button
                type="button"
                className="btn btn--primary btn--sm"
                disabled={busy !== null}
                onClick={() => void accept(notice)}
              >
                Aceptar actualización
              </button>
              <button
                type="button"
                className="btn btn--sm"
                disabled={busy !== null}
                onClick={() => void keep(notice)}
              >
                Mantener mi versión
              </button>
            </div>
          </article>
        ))}
      </div>
    </section>
  )
}

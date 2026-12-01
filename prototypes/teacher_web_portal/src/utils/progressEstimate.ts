/**
 * Avance estimado de la generación (PLAN-flujo-revision-docente.md, FR-D5 y FR-D6).
 *
 * El esqueleto se genera en una sola llamada: no hay avance real que leer, así que el porcentaje se estima con el
 * tiempo transcurrido frente a la duración de las últimas generaciones en este navegador. Los nodos sí traen
 * `started_at` y `finished_at`: un nodo en curso avanza según la duración media de los que ya terminaron. Ningún
 * porcentaje llega a 100 antes de que el servidor responda.
 */
import type { MaterializationJob } from '../api/types'

export const DEFAULT_SKELETON_MS = 45_000
export const DEFAULT_ONESHOT_MS = 90_000
export const DEFAULT_NODE_MS = 30_000
/** Tope del porcentaje estimado mientras el servidor no confirme el final. */
export const ESTIMATE_CAP = 95

const STORAGE_PREFIX = 'portal.duracion.'
const HISTORY = 5

export type DurationKey = 'esqueleto' | 'camino'

/** Duración típica en ms: media de las últimas generaciones de este navegador, o el valor por defecto. */
export function typicalDurationMs(key: DurationKey, fallback: number): number {
  try {
    const raw = window.localStorage.getItem(STORAGE_PREFIX + key)
    const values = raw ? (JSON.parse(raw) as unknown) : null
    if (Array.isArray(values)) {
      const valid = values.filter((v): v is number => typeof v === 'number' && v > 0)
      if (valid.length > 0) return valid.reduce((a, b) => a + b, 0) / valid.length
    }
  } catch {
    // Sin almacenamiento (ventana privada o bloqueado): se usa el valor por defecto.
  }
  return fallback
}

/** Guarda la duración de una generación terminada (las últimas cinco). */
export function recordDuration(key: DurationKey, ms: number): void {
  if (!(ms > 0)) return
  try {
    const raw = window.localStorage.getItem(STORAGE_PREFIX + key)
    const previous = raw ? (JSON.parse(raw) as unknown) : []
    const values = Array.isArray(previous) ? previous.filter((v) => typeof v === 'number') : []
    window.localStorage.setItem(STORAGE_PREFIX + key, JSON.stringify([...values, Math.round(ms)].slice(-HISTORY)))
  } catch {
    // Sin almacenamiento: la próxima estimación usa el valor por defecto.
  }
}

/**
 * Porcentaje estimado (0 a 95): lineal hasta 90 % en la duración típica y, si tarda más, se acerca a 95 % sin
 * llegar a 100.
 */
export function estimatePercent(elapsedMs: number, typicalMs: number): number {
  if (!(typicalMs > 0) || elapsedMs <= 0) return 0
  if (elapsedMs <= typicalMs) return (90 * elapsedMs) / typicalMs
  const extra = (elapsedMs - typicalMs) / typicalMs
  return Math.min(ESTIMATE_CAP, 90 + 5 * (1 - Math.exp(-extra)))
}

/** «quedan unos 20 s», «quedan unos 3 min» o, si ya pasó la duración típica, «está tardando más de lo habitual». */
export function remainingLabel(remainingMs: number): string {
  if (remainingMs <= 0) return 'está tardando más de lo habitual'
  const seconds = Math.ceil(remainingMs / 1000)
  if (seconds < 60) return `quedan unos ${Math.max(5, Math.ceil(seconds / 5) * 5)} s`
  return `quedan unos ${Math.ceil(seconds / 60)} min`
}

export interface JobEstimate {
  /** Avance total estimado, 0 a 100 (100 solo si todos los nodos terminaron). */
  percent: number
  /** Avance estimado de cada nodo en curso, 0 a 95. */
  nodePercent: Record<string, number>
  /** Tiempo restante estimado en ms; null si no hay nada en curso. */
  remainingMs: number | null
}

function parse(value?: string | null): number | null {
  if (!value) return null
  const t = Date.parse(value)
  return Number.isNaN(t) ? null : t
}

/** Avance estimado de la materialización a partir de los tiempos reales de cada nodo. */
export function estimateJob(job: MaterializationJob, nowMs: number): JobEstimate {
  const states = job.order.map((id) => job.nodes[id]).filter(Boolean)
  const total = states.length
  if (total === 0) return { percent: 0, nodePercent: {}, remainingMs: null }

  const durations = states
    .filter((s) => s.status === 'SUCCEEDED')
    .map((s) => {
      const start = parse(s.started_at)
      const end = parse(s.finished_at)
      return start !== null && end !== null && end > start ? end - start : null
    })
    .filter((d): d is number => d !== null)
  const average = durations.length > 0 ? durations.reduce((a, b) => a + b, 0) / durations.length : DEFAULT_NODE_MS

  const nodePercent: Record<string, number> = {}
  let done = 0
  let runningRemaining = 0
  let pending = 0
  for (const state of states) {
    if (state.status === 'SUCCEEDED') {
      done += 1
    } else if (state.status === 'RUNNING') {
      const start = parse(state.started_at)
      const elapsed = start !== null ? Math.max(0, nowMs - start) : 0
      const p = estimatePercent(elapsed, average)
      nodePercent[state.node_id] = p
      done += p / 100
      runningRemaining = Math.max(runningRemaining, average - elapsed)
    } else if (state.status === 'PENDING') {
      pending += 1
    }
  }
  const finished = states.every((s) => s.status === 'SUCCEEDED')
  const percent = finished ? 100 : Math.min(ESTIMATE_CAP, (100 * done) / total)
  const inProgress = job.status === 'QUEUED' || job.status === 'RUNNING'
  const parallel = Math.max(1, job.max_parallel_nodes || 1)
  const remainingMs = inProgress ? Math.max(0, runningRemaining) + Math.ceil(pending / parallel) * average : null
  return { percent, nodePercent, remainingMs }
}

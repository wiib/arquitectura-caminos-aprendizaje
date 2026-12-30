import { afterEach, describe, expect, it } from 'vitest'

import { makeMaterializationJob } from '../test/factories'
import {
  DEFAULT_NODE_MS,
  estimateJob,
  estimatePercent,
  recordDuration,
  remainingLabel,
  typicalDurationMs,
} from './progressEstimate'

describe('progressEstimate (FR-D5, FR-D6)', () => {
  afterEach(() => window.localStorage.clear())

  it('crece en línea hasta 90 % en la duración típica y no pasa de 95 % sin respuesta', () => {
    expect(estimatePercent(0, 45_000)).toBe(0)
    expect(estimatePercent(22_500, 45_000)).toBeCloseTo(45)
    expect(estimatePercent(45_000, 45_000)).toBeCloseTo(90)
    expect(estimatePercent(450_000, 45_000)).toBeLessThanOrEqual(95)
    expect(estimatePercent(450_000, 45_000)).toBeGreaterThan(94)
  })

  it('recuerda las últimas cinco duraciones de este navegador', () => {
    expect(typicalDurationMs('esqueleto', 45_000)).toBe(45_000)
    for (const ms of [10_000, 20_000, 30_000, 40_000, 50_000, 60_000]) recordDuration('esqueleto', ms)
    expect(typicalDurationMs('esqueleto', 45_000)).toBe(40_000) // media de 20 a 60 s
    expect(typicalDurationMs('camino', 90_000)).toBe(90_000)
  })

  it('describe el tiempo restante en palabras', () => {
    expect(remainingLabel(12_000)).toBe('quedan unos 15 s')
    expect(remainingLabel(150_000)).toBe('quedan unos 3 min')
    expect(remainingLabel(0)).toBe('está tardando más de lo habitual')
  })

  it('estima el avance de la materialización con los tiempos reales de los nodos', () => {
    const base = makeMaterializationJob()
    const t0 = Date.parse('2026-11-20T10:00:00Z')
    const iso = (ms: number) => new Date(t0 + ms).toISOString()
    const [first, second, third] = base.order
    const job = {
      ...base,
      status: 'RUNNING' as const,
      max_parallel_nodes: 1,
      nodes: {
        [first]: { ...base.nodes[first], status: 'SUCCEEDED' as const, started_at: iso(0), finished_at: iso(20_000) },
        [second]: { ...base.nodes[second], status: 'RUNNING' as const, started_at: iso(20_000) },
        [third]: { ...base.nodes[third], status: 'PENDING' as const },
      },
    }

    // 10 s en el segundo nodo con una media de 20 s: 45 % de ese nodo.
    const estimate = estimateJob(job, t0 + 30_000)
    expect(estimate.nodePercent[second]).toBeCloseTo(45)
    expect(estimate.percent).toBeCloseTo((100 * (1 + 0.45)) / 3)
    expect(estimate.remainingMs).toBe(10_000 + 20_000)
  })

  it('sin nodos terminados usa la duración por defecto y solo llega a 100 % al terminar todos', () => {
    const base = makeMaterializationJob()
    const t0 = Date.parse('2026-11-20T10:00:00Z')
    const [first] = base.order
    const running = {
      ...base,
      status: 'RUNNING' as const,
      nodes: { ...base.nodes, [first]: { ...base.nodes[first], status: 'RUNNING' as const, started_at: new Date(t0).toISOString() } },
    }
    expect(estimateJob(running, t0 + DEFAULT_NODE_MS / 2).nodePercent[first]).toBeCloseTo(45)

    const done = {
      ...base,
      status: 'COMPLETED' as const,
      nodes: Object.fromEntries(base.order.map((id) => [id, { ...base.nodes[id], status: 'SUCCEEDED' as const }])),
    }
    expect(estimateJob(done, t0).percent).toBe(100)
    expect(estimateJob(done, t0).remainingMs).toBeNull()
  })
})

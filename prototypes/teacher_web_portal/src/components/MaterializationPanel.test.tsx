import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { makeMaterializationJob } from '../test/factories'
import { MaterializationPanel } from './MaterializationPanel'

describe('MaterializationPanel: avance estimado (FR-D6)', () => {
  const t0 = Date.parse('2026-11-20T10:00:00Z')

  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(t0 + 30_000)
  })

  afterEach(() => vi.useRealTimers())

  it('muestra el porcentaje total, el del nodo en curso y el tiempo restante', () => {
    const base = makeMaterializationJob()
    const [first, second, third] = base.order
    const iso = (ms: number) => new Date(t0 + ms).toISOString()
    const job = {
      ...base,
      status: 'RUNNING' as const,
      max_parallel_nodes: 1,
      nodes: {
        [first]: { ...base.nodes[first], status: 'SUCCEEDED' as const, attempts: 1, started_at: iso(0), finished_at: iso(20_000) },
        [second]: { ...base.nodes[second], status: 'RUNNING' as const, attempts: 1, started_at: iso(20_000) },
        [third]: { ...base.nodes[third], status: 'PENDING' as const },
      },
    }

    render(
      <MemoryRouter>
        <MaterializationPanel
          planStatus="MATERIALIZING"
          job={job}
          error={null}
          busy={false}
          nodeTitles={{ [first]: 'Uno', [second]: 'Dos', [third]: 'Tres' }}
          onStart={vi.fn()}
          onRetry={vi.fn()}
        />
      </MemoryRouter>,
    )

    // (1 + 0,45) / 3 nodos = 48 %; quedan 10 s del nodo en curso + 20 s del pendiente.
    expect(screen.getByText(/1 de 3 nodos completados · aprox\. 48 % · quedan unos 30 s/)).toBeInTheDocument()
    expect(screen.getByRole('progressbar', { name: 'Avance de la generación' })).toHaveAttribute('aria-valuenow', '48')
    expect(screen.getByText(/Redactando… aprox\. 45 %/)).toBeInTheDocument()
  })
})

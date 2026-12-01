import { act, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ACTION_HELP, STATUS_HELP } from '../domain/help'
import { StatusChip } from './Chip'
import { DecisionBar } from './DecisionBar'
import { InfoTip, Tooltip, tooltipPosition } from './Tooltip'

const isOpen = () => screen.getByRole('tooltip', { hidden: true }).classList.contains('tooltip--open')

describe('Tooltip (ayudas contextuales)', () => {
  afterEach(() => vi.useRealTimers())

  it('describe el elemento aunque esté cerrado y se abre al pasar el ratón tras una espera', () => {
    vi.useFakeTimers()
    render(
      <Tooltip content="Publica el camino.">
        <button type="button">Aprobar</button>
      </Tooltip>,
    )
    const button = screen.getByRole('button', { name: 'Aprobar' })
    expect(button).toHaveAccessibleDescription('Publica el camino.')
    expect(isOpen()).toBe(false)

    fireEvent.mouseEnter(button.parentElement as HTMLElement)
    expect(isOpen()).toBe(false)
    act(() => vi.advanceTimersByTime(300))
    expect(isOpen()).toBe(true)

    fireEvent.mouseLeave(button.parentElement as HTMLElement)
    expect(isOpen()).toBe(false)
  })

  it('se abre de inmediato con el teclado y se cierra con Esc o al salir', async () => {
    const user = userEvent.setup()
    render(
      <>
        <Tooltip content="Ayuda del botón">
          <button type="button">Acción</button>
        </Tooltip>
        <button type="button">Otro</button>
      </>,
    )
    await user.tab()
    expect(screen.getByRole('button', { name: 'Acción' })).toHaveFocus()
    expect(isOpen()).toBe(true)
    await user.keyboard('{Escape}')
    expect(isOpen()).toBe(false)

    await user.tab()
    await user.tab({ shift: true })
    expect(isOpen()).toBe(true)
    await user.tab()
    expect(isOpen()).toBe(false)
  })

  it('funciona sobre un botón deshabilitado: la envoltura recibe el ratón', () => {
    vi.useFakeTimers()
    render(
      <Tooltip content="Se habilita al revisar los nodos.">
        <button type="button" disabled>
          Aprobar
        </button>
      </Tooltip>,
    )
    const wrapper = screen.getByRole('button', { name: 'Aprobar' }).parentElement as HTMLElement
    expect(wrapper).toHaveClass('tooltip-anchor')
    fireEvent.mouseEnter(wrapper)
    act(() => vi.advanceTimersByTime(300))
    expect(isOpen()).toBe(true)
  })

  it('sin contenido deja el elemento igual', () => {
    render(
      <Tooltip content="">
        <button type="button">Solo</button>
      </Tooltip>,
    )
    expect(screen.queryByRole('tooltip', { hidden: true })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Solo' }).parentElement).not.toHaveClass('tooltip-anchor')
  })

  it('el ícono «ⓘ» se abre al tocarlo y nombra lo que explica', async () => {
    const user = userEvent.setup()
    render(<InfoTip label="nivel de Bloom" content="Nivel de pensamiento que busca alcanzar." />)
    const icon = screen.getByRole('button', { name: 'Ayuda: nivel de Bloom' })
    expect(icon).toHaveAccessibleDescription('Nivel de pensamiento que busca alcanzar.')
    await user.click(icon)
    expect(isOpen()).toBe(true)
  })

  it('se queda dentro de la pantalla y se voltea si no cabe arriba', () => {
    const viewport = { width: 1000, height: 800 }
    const tip = { width: 200, height: 40 }
    const rect = (left: number, top: number, width = 100, height = 30) =>
      ({ left, top, width, height, right: left + width, bottom: top + height }) as DOMRect

    expect(tooltipPosition(rect(400, 300), tip, 'top', 'center', viewport)).toEqual({ left: 350, top: 252 })
    // Junto al borde izquierdo: no se sale de la pantalla.
    expect(tooltipPosition(rect(0, 300), tip, 'top', 'center', viewport).left).toBe(8)
    // Arriba no cabe: va debajo.
    expect(tooltipPosition(rect(400, 10), tip, 'top', 'center', viewport).top).toBe(48)
    // A la derecha no cabe: va a la izquierda.
    expect(tooltipPosition(rect(900, 300), tip, 'right', 'center', viewport).left).toBe(692)
  })

  it('las etiquetas de estado y los botones de decisión explican qué significan', () => {
    render(
      <>
        <StatusChip status="PENDING_REVIEW" />
        <DecisionBar status="PENDING_REVIEW" busy={false} blockers={[]} nodes={[]} selectedNodeId={null} onSubmit={vi.fn()} />
      </>,
    )
    expect(screen.getAllByText('Pendiente de revisión')[0]).toHaveAccessibleDescription(STATUS_HELP.PENDING_REVIEW)
    expect(screen.getByRole('button', { name: 'Aprobar y publicar' })).toHaveAccessibleDescription(ACTION_HELP.APPROVE)
    expect(screen.getByRole('button', { name: 'Regenerar con instrucciones' })).toHaveAccessibleDescription(
      ACTION_HELP.REQUEST_REGENERATION,
    )
  })
})

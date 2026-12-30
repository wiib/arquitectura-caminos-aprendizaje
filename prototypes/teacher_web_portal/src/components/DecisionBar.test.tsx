import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { DecisionBar } from './DecisionBar'

describe('DecisionBar', () => {
  it('exige un comentario antes de pedir una regeneración', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn().mockResolvedValue(true)

    render(<DecisionBar status="PENDING_REVIEW" busy={false} onSubmit={onSubmit} />)

    await user.click(screen.getByRole('button', { name: 'Regenerar con instrucciones' }))
    const dialog = await screen.findByRole('dialog')

    const confirm = within(dialog).getByRole('button', { name: 'Confirmar' })
    expect(confirm).toBeDisabled()

    await user.type(within(dialog).getByLabelText('Instrucciones para la nueva generación'), 'Use ejemplos del campo.')
    expect(confirm).toBeEnabled()

    await user.click(confirm)

    expect(onSubmit).toHaveBeenCalledWith('REQUEST_REGENERATION', 'Use ejemplos del campo.', undefined)
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('propone regenerar solo el nodo seleccionado y permite elegir todo el camino', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn().mockResolvedValue(true)
    const nodes = [
      { node_id: 'node_01_concept', title: 'Balanza e Igualdad' },
      { node_id: 'node_02_practice', title: 'Despeje de Ecuaciones Lineales' },
    ]

    render(
      <DecisionBar status="PENDING_REVIEW" busy={false} nodes={nodes} selectedNodeId="node_02_practice" onSubmit={onSubmit} />,
    )

    await user.click(screen.getByRole('button', { name: 'Regenerar con instrucciones' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByRole('radio', { name: /Solo el nodo seleccionado: Despeje de Ecuaciones Lineales/ })).toBeChecked()

    await user.type(within(dialog).getByLabelText('Instrucciones para la nueva generación'), 'Mejore el enunciado.')
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    expect(onSubmit).toHaveBeenCalledWith('REQUEST_REGENERATION', 'Mejore el enunciado.', {
      scope_mode: 'NODES',
      target_node_ids: ['node_02_practice'],
    })
  })

  it('envía el camino completo cuando el docente elige esa opción', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn().mockResolvedValue(true)
    const nodes = [{ node_id: 'node_01_concept', title: 'Balanza e Igualdad' }]

    render(<DecisionBar status="PENDING_REVIEW" busy={false} nodes={nodes} selectedNodeId="node_01_concept" onSubmit={onSubmit} />)
    await user.click(screen.getByRole('button', { name: 'Regenerar con instrucciones' }))
    const dialog = await screen.findByRole('dialog')

    await user.click(within(dialog).getByRole('radio', { name: /Todo el camino/ }))
    await user.type(within(dialog).getByLabelText('Instrucciones para la nueva generación'), 'Reordene el camino completo.')
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    expect(onSubmit).toHaveBeenCalledWith('REQUEST_REGENERATION', 'Reordene el camino completo.', undefined)
  })

  it('solo ofrece las acciones válidas según el estado', () => {
    render(<DecisionBar status="CHANGES_REQUESTED" busy={false} onSubmit={vi.fn().mockResolvedValue(true)} />)

    expect(screen.getByRole('button', { name: 'Aprobar y publicar' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Solicitar cambios' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Regenerar con instrucciones' })).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Rechazar' })).toBeEnabled()
  })

  it('deshabilita todo cuando el camino ya está aprobado', () => {
    render(<DecisionBar status="APPROVED" busy={false} onSubmit={vi.fn().mockResolvedValue(true)} />)

    for (const button of screen.getAllByRole('button')) {
      expect(button).toBeDisabled()
    }
  })

  it('mantiene el diálogo abierto y muestra los bloqueos cuando la aprobación falla', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn().mockResolvedValue(false)

    render(
      <DecisionBar
        status="PENDING_REVIEW"
        busy={false}
        blockers={['El nodo «Avance» tiene un video sin archivo final.']}
        onSubmit={onSubmit}
      />,
    )

    await user.click(screen.getByRole('button', { name: 'Aprobar y publicar' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Aprobar y publicar' }))

    expect(onSubmit).toHaveBeenCalledWith('APPROVE', undefined, undefined)
    expect(await screen.findByText('El nodo «Avance» tiene un video sin archivo final.')).toBeInTheDocument()
    expect(screen.getByRole('dialog')).toBeInTheDocument()
  })

  it('abre la regeneración con solo la parte pedida y la envía por bloque', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn().mockResolvedValue(true)
    const onClosed = vi.fn()
    const nodes = [{ node_id: 'node_standard', title: 'Ecuaciones de primer grado', edited: true }]

    render(
      <DecisionBar
        status="PENDING_REVIEW"
        busy={false}
        nodes={nodes}
        selectedNodeId="node_standard"
        blockRequest={{ blockId: 'art_worked_b03', label: 'Pasos de la solución', artifactLabel: 'Ejemplo resuelto' }}
        onBlockRequestClosed={onClosed}
        onSubmit={onSubmit}
      />,
    )

    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByRole('radio', { name: 'Solo esta parte: Pasos de la solución (Ejemplo resuelto)' })).toBeChecked()
    // Por partes, las ediciones del resto del recurso no corren riesgo: no hay aviso.
    expect(within(dialog).queryByRole('note')).not.toBeInTheDocument()

    await user.type(within(dialog).getByLabelText('Instrucciones para la nueva generación'), 'Explique por qué se resta 5.')
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    expect(onSubmit).toHaveBeenCalledWith('REQUEST_REGENERATION', 'Explique por qué se resta 5.', {
      scope_mode: 'NODES',
      target_block_ids: ['art_worked_b03'],
    })
    expect(onClosed).toHaveBeenCalled()
  })

  it('avisa que las ediciones del docente pueden reemplazarse al regenerar un nodo o el camino', async () => {
    const user = userEvent.setup()
    const nodes = [
      { node_id: 'node_standard', title: 'Ecuaciones de primer grado', edited: true },
      { node_id: 'node_remediation', title: 'Refuerzo', edited: false },
    ]

    render(
      <DecisionBar
        status="PENDING_REVIEW"
        busy={false}
        nodes={nodes}
        selectedNodeId="node_remediation"
        onSubmit={vi.fn().mockResolvedValue(true)}
      />,
    )
    await user.click(screen.getByRole('button', { name: 'Regenerar con instrucciones' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).queryByRole('note')).not.toBeInTheDocument()

    await user.click(within(dialog).getByRole('radio', { name: /Todo el camino/ }))
    expect(within(dialog).getByRole('note')).toHaveTextContent('El camino tiene recursos que usted editó')
  })
})

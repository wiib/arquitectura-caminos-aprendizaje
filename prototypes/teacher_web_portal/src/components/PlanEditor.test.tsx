import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { makePlanSkeleton } from '../test/factories'
import { renderRoutes } from '../test/render'
import type { PathSkeleton } from '../api/types'
import { PlanEditor } from './PlanEditor'

function renderEditor(onSave = vi.fn().mockResolvedValue(true)) {
  const plan = makePlanSkeleton()
  renderRoutes(
    <Route
      path="/"
      element={
        <PlanEditor
          plan={plan}
          requestedTypes={['FORMATIVE_ASSESSMENT']}
          onSave={onSave}
          onCancel={vi.fn()}
        />
      }
    />,
  )
  return { plan, onSave }
}

describe('PlanEditor (Fase 3: edición del esqueleto)', () => {
  it('agrega un nodo y conserva los identificadores existentes', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    expect(screen.getByText('3')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Agregar nodo' }))
    expect(screen.getByDisplayValue('Nuevo nodo')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Guardar estructura' }))

    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
    const updated = onSave.mock.calls[0][0] as PathSkeleton
    expect(updated.nodes).toHaveLength(4)
    expect(updated.nodes.slice(0, 3).map((node) => node.node_id)).toEqual(['node_01', 'node_02', 'node_03'])
    expect(updated.nodes[3].node_id).toBe('node_04')
    expect(updated.nodes[3].planned_artifacts[0].artifact_id).toBe('art_04_01')
  })

  it('bloquea el guardado cuando falta un título', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    const title = screen.getByLabelText('Título', { selector: '#node_01-title' })
    await user.clear(title)

    expect(await screen.findByRole('alert')).toHaveTextContent('demasiado corto')
    const save = screen.getByRole('button', { name: 'Guardar estructura' })
    expect(save).toBeDisabled()
    expect(onSave).not.toHaveBeenCalled()
  })

  it('reordena y elimina nodos sin cambiar sus identificadores', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    await user.click(screen.getByRole('button', { name: 'Bajar La igualdad como balanza' }))
    await user.click(screen.getAllByRole('button', { name: 'Quitar nodo' })[1])
    await user.click(screen.getByRole('button', { name: 'Guardar estructura' }))

    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
    const updated = onSave.mock.calls[0][0] as PathSkeleton
    expect(updated.nodes.map((node) => node.node_id)).toEqual(['node_02', 'node_03'])
    // La arista que apuntaba al nodo eliminado también se retiró.
    expect(updated.edges).toHaveLength(1)
  })

  it('permite agregar una conexión entre nodos existentes', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    await user.selectOptions(screen.getByLabelText('Nueva conexión desde'), 'node_01')
    await user.selectOptions(screen.getByLabelText('hacia'), 'node_03')
    await user.click(screen.getByRole('button', { name: 'Agregar conexión' }))
    await user.click(screen.getByRole('button', { name: 'Guardar estructura' }))

    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
    const updated = onSave.mock.calls[0][0] as PathSkeleton
    expect(updated.edges).toHaveLength(3)
    expect(updated.edges[2]).toMatchObject({ source_node_id: 'node_01', target_node_id: 'node_03' })
  })

  it('permite agregar un recurso planificado al nodo seleccionado', async () => {
    const user = userEvent.setup()
    renderEditor()

    await user.click(screen.getAllByRole('button', { name: 'Agregar recurso' })[0])

    expect(screen.getByDisplayValue('Comprobar el aprendizaje del nodo con retroalimentación inmediata.')).toBeInTheDocument()
    expect(screen.getByText('art_01_03')).toBeInTheDocument()
  })
})

  it('impide guardar una conexión que forma un ciclo', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    await user.selectOptions(screen.getByLabelText('Nueva conexión desde'), 'node_03')
    await user.selectOptions(screen.getByLabelText('hacia'), 'node_01')
    await user.click(screen.getByRole('button', { name: 'Agregar conexión' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('ciclo')
    expect(screen.getByRole('button', { name: 'Guardar estructura' })).toBeDisabled()
    expect(onSave).not.toHaveBeenCalled()
  })

import { Route } from 'react-router-dom'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { DraftMediaItem, EducationalArtifact } from '../api/types'
import { makeBundle, makeImageSlotArtifact, makeMediaItem, makeNode } from '../test/factories'
import { renderRoutes } from '../test/render'
import { MediaSlots, UnplacedMediaNotice, emptyImageSlots } from './MediaSlots'

vi.mock('../api/client', () => ({
  api: {
    generateImage: vi.fn(),
    uploadImage: vi.fn(),
    removeImage: vi.fn(),
    acceptImage: vi.fn(),
    placeImage: vi.fn(),
    discardImage: vi.fn(),
  },
  ApiError: class ApiError extends Error {
    status: number
    reasons: string[]
    constructor(status: number, message: string, reasons: string[] = []) {
      super(message)
      this.status = status
      this.reasons = reasons
    }
  },
}))

import { api, ApiError } from '../api/client'

function renderSlots(
  artifact: EducationalArtifact,
  items: DraftMediaItem[] = [],
  { editable = true, urls = {} as Record<string, string> } = {},
) {
  const onChanged = vi.fn().mockResolvedValue(undefined)
  renderRoutes(
    <Route
      path="/"
      element={
        <MediaSlots draftId="draft-1" artifact={artifact} items={items} urls={urls} editable={editable} onChanged={onChanged} />
      }
    />,
  )
  return onChanged
}

function slotButtons() {
  return within(screen.getByRole('article', { name: 'Imagen' }))
    .queryAllByRole('button')
    .map((button) => button.textContent)
}

describe('MediaSlots (RF-29: imágenes a pedido del docente)', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  it('no muestra nada en un recurso sin espacios de imagen', () => {
    renderSlots(makeImageSlotArtifact(null, { content_payload: { ...makeImageSlotArtifact().content_payload, blocks: [] } }))
    expect(screen.queryByRole('region', { name: 'Imágenes del recurso' })).not.toBeInTheDocument()
  })

  it('ofrece generar o subir en un espacio vacío y recarga después de generar', async () => {
    const user = userEvent.setup()
    vi.mocked(api.generateImage).mockResolvedValue(makeMediaItem())
    const onChanged = renderSlots(makeImageSlotArtifact())

    expect(screen.getByText('Una balanza de mercado en equilibrio.')).toBeInTheDocument()
    expect(screen.getByText(/Sin imagen\. El estudiante no verá este espacio/)).toBeInTheDocument()
    expect(slotButtons()).toEqual(['Generar imagen', 'Subir imagen'])

    await user.click(screen.getByRole('button', { name: 'Generar imagen' }))
    expect(api.generateImage).toHaveBeenCalledWith('draft-1', 'art_analogy_b02')
    await waitFor(() => expect(onChanged).toHaveBeenCalledTimes(1))
    expect(await screen.findByText('Imagen generada')).toBeInTheDocument()
  })

  it('pide aceptar, generar otra o quitar una imagen generada por revisar', async () => {
    const user = userEvent.setup()
    vi.mocked(api.acceptImage).mockResolvedValue(makeMediaItem({ status: 'ACCEPTED' }))
    const onChanged = renderSlots(makeImageSlotArtifact({ asset_id: 'img_0001' }), [makeMediaItem()], {
      urls: { img_0001: 'blob:imagen' },
    })

    expect(screen.getByText('Por revisar')).toBeInTheDocument()
    expect(screen.getByRole('img', { name: 'Balanza en equilibrio' })).toHaveAttribute('src', 'blob:imagen')
    expect(slotButtons()).toEqual(['Aceptar', 'Generar otra', 'Subir imagen', 'Quitar'])

    await user.click(screen.getByRole('button', { name: 'Aceptar' }))
    expect(api.acceptImage).toHaveBeenCalledWith('draft-1', 'img_0001')
    await waitFor(() => expect(onChanged).toHaveBeenCalled())
  })

  it('no ofrece generar sobre una imagen del docente', async () => {
    const user = userEvent.setup()
    vi.mocked(api.removeImage).mockResolvedValue(makeMediaItem({ status: 'REMOVED' }))
    renderSlots(makeImageSlotArtifact({ asset_id: 'img_0001' }), [
      makeMediaItem({ origin: 'TEACHER_MANUAL', status: 'ACCEPTED' }),
    ])

    expect(screen.getByText('Suya')).toBeInTheDocument()
    expect(slotButtons()).toEqual(['Subir otra imagen', 'Quitar'])
    await user.click(screen.getByRole('button', { name: 'Quitar' }))
    expect(api.removeImage).toHaveBeenCalledWith('draft-1', 'art_analogy_b02')
  })

  it('sube el archivo elegido al espacio', async () => {
    const user = userEvent.setup()
    vi.mocked(api.uploadImage).mockResolvedValue(makeMediaItem({ origin: 'TEACHER_MANUAL', status: 'ACCEPTED' }))
    renderSlots(makeImageSlotArtifact())

    const file = new File([new Uint8Array([137, 80, 78, 71])], 'balanza.png', { type: 'image/png' })
    await user.upload(screen.getByLabelText('Archivo para imagen'), file)

    expect(api.uploadImage).toHaveBeenCalledWith('draft-1', 'art_analogy_b02', file)
    expect(await screen.findByText('Imagen subida')).toBeInTheDocument()
  })

  it('explica cuando el servidor no tiene generación de imágenes', async () => {
    const user = userEvent.setup()
    vi.mocked(api.generateImage).mockRejectedValue(new ApiError(503, 'La generación de imágenes no está configurada.'))
    const onChanged = renderSlots(makeImageSlotArtifact())

    await user.click(screen.getByRole('button', { name: 'Generar imagen' }))
    expect(await screen.findByText('La generación de imágenes no está disponible')).toBeInTheDocument()
    expect(screen.getByText('Por ahora puede subir una imagen propia.')).toBeInTheDocument()
    expect(onChanged).not.toHaveBeenCalled()
  })

  it('no ofrece acciones si el borrador ya no es editable', () => {
    renderSlots(makeImageSlotArtifact({ asset_id: 'img_0001' }), [makeMediaItem({ status: 'ACCEPTED' })], { editable: false })
    expect(slotButtons()).toEqual([])
    expect(screen.getByText('Imagen generada y aceptada.')).toBeInTheDocument()
  })
})

describe('UnplacedMediaNotice (ADR-015 §7)', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  const bundle = makeBundle({
    nodes: [makeNode({ node_id: 'node_a', title: 'Igualdad', artifacts: [makeImageSlotArtifact()] })],
  })
  const orphan = makeMediaItem({ asset_id: 'img_9', status: 'ACCEPTED', origin: 'TEACHER_MANUAL', placed_block_id: null, unplaced: true })

  function renderNotice(items: DraftMediaItem[]) {
    const onChanged = vi.fn().mockResolvedValue(undefined)
    renderRoutes(
      <Route
        path="/"
        element={<UnplacedMediaNotice draftId="draft-1" bundle={bundle} items={items} urls={{}} editable onChanged={onChanged} />}
      />,
    )
    return onChanged
  }

  it('lista los espacios de imagen vacíos del camino', () => {
    expect(emptyImageSlots(bundle)).toEqual([
      { blockId: 'art_analogy_b02', label: 'Igualdad · Analogía · Una balanza de mercado en equilibrio.' },
    ])
  })

  it('no aparece cuando todas las imágenes tienen espacio', () => {
    renderNotice([makeMediaItem()])
    expect(screen.queryByRole('region', { name: 'Imágenes sin espacio' })).not.toBeInTheDocument()
  })

  it('coloca una imagen sin espacio en el espacio elegido o la descarta', async () => {
    const user = userEvent.setup()
    vi.mocked(api.placeImage).mockResolvedValue(orphan)
    vi.mocked(api.discardImage).mockResolvedValue(orphan)
    const onChanged = renderNotice([orphan])

    expect(screen.getByText('Una imagen quedó sin espacio')).toBeInTheDocument()
    const place = screen.getByRole('button', { name: 'Colocar' })
    expect(place).toBeDisabled()

    await user.selectOptions(screen.getByLabelText('Espacio para imagen subida por usted'), 'art_analogy_b02')
    await user.click(place)
    expect(api.placeImage).toHaveBeenCalledWith('draft-1', 'img_9', 'art_analogy_b02')

    await user.click(screen.getByRole('button', { name: 'Descartar' }))
    expect(api.discardImage).toHaveBeenCalledWith('draft-1', 'img_9')
    await waitFor(() => expect(onChanged).toHaveBeenCalledTimes(2))
  })
})

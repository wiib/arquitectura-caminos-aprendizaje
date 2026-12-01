import { Route } from 'react-router-dom'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import type { ArtifactBlock } from '../api/types'
import {
  makeArtifact,
  makeBlockArtifact,
  makeImageSlotArtifact,
  makeNode,
  makePayload,
  makeRichContent,
  makeVideoArtifact,
} from '../test/factories'
import { renderRoutes } from '../test/render'
import { PhonePreview } from './PhonePreview'
import type { PreviewImage } from './PhonePreview'

function renderPreview(artifact = makeArtifact()) {
  return renderRoutes(
    <Route path="/" element={<PhonePreview node={makeNode()} artifact={artifact} />} />,
  )
}

describe('PhonePreview (RF-28: contenido enriquecido en el móvil)', () => {
  it('muestra la visualización después del texto en un recurso que no es video', () => {
    const richContent = makeRichContent()
    renderPreview(makeArtifact({ content_payload: makePayload({ rich_content: richContent }) }))

    expect(screen.getByRole('img', { name: richContent.accessibility.alt_text })).toBeInTheDocument()
    expect(screen.getByText(richContent.accessibility.long_description)).toBeInTheDocument()
    expect(screen.getByRole('table', { name: 'Datos de la gráfica' })).toBeInTheDocument()
  })

  it('nunca muestra la visualización en una lección de video', () => {
    const richContent = makeRichContent()
    const video = makeVideoArtifact({
      content_payload: makePayload({ rich_content: richContent }),
    })
    renderPreview(video)

    expect(screen.queryByRole('img', { name: richContent.accessibility.alt_text })).not.toBeInTheDocument()
    expect(screen.queryByText(richContent.accessibility.long_description)).not.toBeInTheDocument()
  })
})

describe('PhonePreview (ADR-014: cuerpo por bloques)', () => {
  function renderBlocks(artifact = makeBlockArtifact(), onRegenerateBlock?: (block: ArtifactBlock) => void) {
    return renderRoutes(
      <Route
        path="/"
        element={<PhonePreview node={makeNode()} artifact={artifact} onRegenerateBlock={onRegenerateBlock} />}
      />,
    )
  }

  it('dibuja los bloques en orden en lugar del texto derivado', () => {
    renderBlocks()

    expect(screen.getByText('Resuelve 3x + 5 = 20.')).toBeInTheDocument()
    expect(screen.getByRole('img', { name: makeRichContent().accessibility.alt_text })).toBeInTheDocument()
    expect(screen.getByText('Restar 5')).toBeInTheDocument()
    expect(screen.getByText('3x = 15')).toBeInTheDocument()
    expect(screen.getByText('Resultado:')).toBeInTheDocument()
    expect(screen.getByText('Error frecuente')).toBeInTheDocument()
    expect(screen.queryByText(/Resultado: x = 5$/)).not.toBeInTheDocument()
  })

  it('muestra la pregunta del bloque y su retroalimentación', async () => {
    const user = userEvent.setup()
    const quiz = makeNode().artifacts[1]
    const rubric = quiz.content_payload.assessment_rubric!
    renderBlocks(
      makeArtifact({
        artifact_id: 'art_quiz',
        artifact_type: 'FORMATIVE_ASSESSMENT',
        content_payload: makePayload({
          assessment_rubric: rubric,
          blocks: [
            { kind: 'TEXT', block_id: 'art_quiz_b01', role: 'PROBLEM', text: 'Lee la ecuación con calma.' },
            { kind: 'QUESTION', block_id: 'art_quiz_b02', rubric },
          ],
        }),
      }),
    )

    expect(screen.getAllByText(rubric.question_prompt)).toHaveLength(1)
    await user.click(screen.getByRole('button', { name: 'x = 5' }))
    expect(screen.getByText('¡Muy bien!')).toBeInTheDocument()
  })

  it('muestra un espacio de imagen pendiente y un aviso para clases desconocidas', () => {
    const blocks = [
      { kind: 'TEXT', block_id: 'a_b01', role: 'CONTEXT', text: 'En el mercado se usa una balanza.' },
      {
        kind: 'MEDIA',
        block_id: 'a_b02',
        media_kind: 'IMAGE',
        request: { description: 'Una balanza en equilibrio.', purpose: 'Mostrar la igualdad.' },
        accessibility: { alt_text: 'Balanza en equilibrio', long_description: 'Dos platos a la misma altura.' },
      },
      { kind: 'SIMULATION', block_id: 'a_b03' },
      { kind: 'TEXT', block_id: 'a_b04', role: 'EXPLANATION', text: 'Lo mismo pasa en una ecuación.' },
    ] as unknown as ArtifactBlock[]
    renderBlocks(makeArtifact({ artifact_type: 'CONTEXTUAL_ANALOGY', content_payload: makePayload({ blocks }) }))

    expect(screen.getByRole('figure', { name: 'Balanza en equilibrio' })).toHaveTextContent('Imagen pendiente')
    expect(screen.getByText('Este contenido no se puede mostrar en esta versión del portal.')).toBeInTheDocument()
    expect(screen.getByText('Lo mismo pasa en una ecuación.')).toBeInTheDocument()
  })

  it('dibuja una recta numérica y avisa cuando la visualización es de una clase desconocida', () => {
    const accessibility = { alt_text: 'Recta numérica con dos puntos.', long_description: 'Los puntos A y B quedan a la izquierda y derecha del cero.' }
    const blocks = [
      { kind: 'TEXT', block_id: 'a_b01', role: 'PROBLEM', text: 'Ubica -2 y 3 en la recta.' },
      {
        kind: 'VISUAL',
        block_id: 'a_b02',
        spec: {
          kind: 'NUMBER_LINE', spec_version: 1, x_min: -5, x_max: 5, tick_step: 1, accessibility,
          points: [{ value: -2, label: 'A' }, { value: 3, label: 'B' }],
        },
      },
      { kind: 'VISUAL', block_id: 'a_b03', spec: { kind: 'GEOMETRY', accessibility } },
    ] as unknown as ArtifactBlock[]
    renderBlocks(makeArtifact({ artifact_type: 'PRACTICE_EXERCISE', content_payload: makePayload({ blocks }) }))

    expect(screen.getByRole('img', { name: accessibility.alt_text })).toBeInTheDocument()
    expect(screen.getByText('Punto A en -2 (lleno).')).toBeInTheDocument()
    expect(screen.getByText('Este contenido no se puede mostrar en esta versión del portal.')).toBeInTheDocument()
  })

  it('ofrece «Rehacer esta parte» solo cuando el revisor puede regenerar', async () => {
    const user = userEvent.setup()
    const onRegenerate = vi.fn()

    const { unmount } = renderBlocks()
    expect(screen.queryByRole('button', { name: 'Rehacer esta parte' })).not.toBeInTheDocument()
    unmount()

    renderBlocks(makeBlockArtifact(), onRegenerate)
    const actions = screen.getAllByRole('button', { name: 'Rehacer esta parte' })
    expect(actions).toHaveLength(4)
    await user.click(actions[2])
    expect(onRegenerate).toHaveBeenCalledWith(expect.objectContaining({ kind: 'STEPS', block_id: 'art_worked_b03' }))
  })

  it('no deja rehacer un espacio que ya tiene imagen', () => {
    const blocks: ArtifactBlock[] = [
      { kind: 'TEXT', block_id: 'a_b01', role: 'CONTEXT', text: 'En el mercado se usa una balanza.' },
      {
        kind: 'MEDIA',
        block_id: 'a_b02',
        media_kind: 'IMAGE',
        request: { description: 'Una balanza en equilibrio.', purpose: 'Mostrar la igualdad.' },
        accessibility: { alt_text: 'Balanza en equilibrio', long_description: 'Dos platos a la misma altura.' },
        asset: { asset_id: 'img_0001' },
      },
      { kind: 'TEXT', block_id: 'a_b03', role: 'EXPLANATION', text: 'Lo mismo pasa en una ecuación.' },
    ]
    renderBlocks(makeArtifact({ artifact_type: 'CONTEXTUAL_ANALOGY', content_payload: makePayload({ blocks }) }), vi.fn())

    const actions = screen.getAllByRole('button', { name: 'Rehacer esta parte' })
    expect(actions[1]).toBeDisabled()
    expect(actions[1]).toHaveAttribute('title', 'Quite primero la imagen para rehacer esta parte.')
    expect(actions[0]).toBeEnabled()
  })

  describe('imágenes de los espacios MEDIA (ADR-015)', () => {
    function renderImage(image: PreviewImage | undefined, onRegenerate?: () => void) {
      const images = image ? { img_0001: image } : undefined
      return renderRoutes(
        <Route
          path="/"
          element={
            <PhonePreview
              node={makeNode()}
              artifact={makeImageSlotArtifact({ asset_id: 'img_0001' })}
              images={images}
              onRegenerateBlock={onRegenerate}
            />
          }
        />,
      )
    }

    it('dibuja la imagen aceptada con su texto alternativo', () => {
      renderImage({ url: 'blob:balanza', pending: false, teacherFile: false })
      expect(screen.getByRole('img', { name: 'Balanza en equilibrio' })).toHaveAttribute('src', 'blob:balanza')
    })

    it('no muestra al estudiante una imagen por revisar', () => {
      renderImage({ url: 'blob:balanza', pending: true, teacherFile: false })
      expect(screen.queryByRole('img', { name: 'Balanza en equilibrio' })).not.toBeInTheDocument()
      expect(screen.getByRole('figure', { name: 'Balanza en equilibrio' })).toHaveTextContent('Imagen por revisar')
    })

    it('deja rehacer el espacio de una imagen generada, no el de una imagen del docente', () => {
      const { unmount } = renderImage({ url: 'blob:balanza', pending: false, teacherFile: false }, vi.fn())
      const generated = screen.getAllByRole('button', { name: 'Rehacer esta parte' })[1]
      expect(generated).toBeEnabled()
      expect(generated).toHaveAttribute('title', 'Rehacer esta parte retira la imagen generada; el espacio quedará vacío.')
      unmount()

      renderImage({ url: 'blob:balanza', pending: false, teacherFile: true }, vi.fn())
      expect(screen.getAllByRole('button', { name: 'Rehacer esta parte' })[1]).toBeDisabled()
    })
  })
})

describe('PhonePreview: video final del docente (ADR-021)', () => {
  const withVideo = () =>
    makeVideoArtifact({
      origin: 'TEACHER_MANUAL',
      content_payload: makePayload({ media_material_id: 'mat_1', video_brief: undefined }),
    })

  it('reproduce el video subido cuando tiene su archivo', () => {
    const { container } = renderRoutes(
      <Route path="/" element={<PhonePreview node={makeNode()} artifact={withVideo()} videoUrl="blob:video" />} />,
    )

    const player = container.querySelector('video')
    expect(player).not.toBeNull()
    expect(player).toHaveAttribute('src', 'blob:video')
    expect(player).toHaveAttribute('controls')
    expect(screen.queryByText('Video del docente listo para ver')).not.toBeInTheDocument()
  })

  it('conserva la tarjeta si el archivo no se pudo descargar', () => {
    const { container } = renderRoutes(<Route path="/" element={<PhonePreview node={makeNode()} artifact={withVideo()} />} />)

    expect(container.querySelector('video')).toBeNull()
    expect(screen.getByText('Video del docente listo para ver')).toBeInTheDocument()
  })

  it('no reproduce nada sin video subido aunque reciba una URL', () => {
    const { container } = renderRoutes(
      <Route path="/" element={<PhonePreview node={makeNode()} artifact={makeVideoArtifact()} videoUrl="blob:video" />} />,
    )

    expect(container.querySelector('video')).toBeNull()
  })
})

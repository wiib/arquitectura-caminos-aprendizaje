import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { makeVideoBrief } from '../test/factories'
import { VideoGuideBody } from './VideoGuide'

describe('VideoGuideBody (D-09: guía de producción de video)', () => {
  it('presenta el objetivo, el guion por escenas y los insumos de producción', () => {
    const brief = makeVideoBrief()
    render(<VideoGuideBody brief={brief} mediaAttached={false} />)

    expect(screen.getByText('Objetivo')).toBeInTheDocument()
    expect(screen.getByText(brief.learning_objective)).toBeInTheDocument()
    expect(screen.getByText(brief.recommended_tool)).toBeInTheDocument()
    expect(screen.getByText('Guion por escenas')).toBeInTheDocument()
    expect(screen.getByText(brief.script_summary)).toBeInTheDocument()
    expect(screen.getByText('En pantalla: 3x + 5 = 20')).toBeInTheDocument()
    expect(screen.getByText('Pasos de producción')).toBeInTheDocument()
    expect(screen.getByText('Recomendaciones técnicas')).toBeInTheDocument()
    expect(screen.getByText('Lista de verificación antes de publicar')).toBeInTheDocument()
    expect(screen.getByText('¿Se entiende el despeje?')).toBeInTheDocument()
    expect(screen.getByText(brief.upload_instructions)).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Copiar prompt' })).toHaveLength(brief.scenes.length)
  })

  it('advierte que la publicación queda bloqueada mientras no exista el video final', () => {
    render(<VideoGuideBody brief={makeVideoBrief()} mediaAttached={false} />)
    expect(screen.getByText(/queda bloqueada hasta que lo haga/i)).toBeInTheDocument()
  })

  it('confirma cuando el video final ya está adjunto', () => {
    render(<VideoGuideBody brief={makeVideoBrief()} mediaAttached />)
    expect(screen.getByText(/ya tiene un video final subido por usted/i)).toBeInTheDocument()
  })

  it('copia el prompt de una escena al portapapeles', async () => {
    const user = userEvent.setup()
    const brief = makeVideoBrief()
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
      writable: true,
    })

    render(<VideoGuideBody brief={brief} mediaAttached={false} />)
    await user.click(screen.getAllByRole('button', { name: 'Copiar prompt' })[0])

    expect(writeText).toHaveBeenCalledWith(brief.scenes[0].generation_prompt)
    expect(await screen.findByRole('button', { name: 'Copiado ✓' })).toBeInTheDocument()
  })
})

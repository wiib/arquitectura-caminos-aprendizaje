import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { makeRichContent } from '../test/factories'
import { CartesianPlot } from './CartesianPlot'

describe('CartesianPlot (RF-28: visualización declarativa)', () => {
  it('expone el texto alternativo en el lienzo y los datos en la tabla de respaldo', () => {
    const content = makeRichContent()
    render(<CartesianPlot content={content} />)

    expect(screen.getByRole('img', { name: content.accessibility.alt_text })).toBeInTheDocument()
    expect(screen.getByText(content.accessibility.long_description)).toBeInTheDocument()

    const table = screen.getByRole('table', { name: 'Datos de la gráfica' })
    // y = 2x + 1 evaluada en x = -10, 0 y 10.
    expect(within(table).getByText('-19')).toBeInTheDocument()
    expect(within(table).getByText('1')).toBeInTheDocument()
    expect(within(table).getByText('21')).toBeInTheDocument()
  })

  it('actualiza la ecuación visible y la tabla al mover los controles', () => {
    const content = makeRichContent()
    render(<CartesianPlot content={content} />)

    expect(screen.getByText('y = 2x + 1')).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('recta base: pendiente'), { target: { value: '3' } })

    expect(screen.getByText('y = 3x + 1')).toBeInTheDocument()
    const table = screen.getByRole('table', { name: 'Datos de la gráfica' })
    expect(within(table).getByText('-29')).toBeInTheDocument()
    expect(within(table).getByText('31')).toBeInTheDocument()
    expect(within(table).queryByText('21')).not.toBeInTheDocument()
  })

  it('omite los controles en la vista compacta sin perder la tabla accesible', () => {
    const content = makeRichContent()
    render(<CartesianPlot content={content} compact />)

    expect(screen.queryByLabelText('recta base: pendiente')).not.toBeInTheDocument()
    expect(screen.getByRole('table', { name: 'Datos de la gráfica' })).toBeInTheDocument()
  })

  it('limita el valor inicial del control al rango permitido', () => {
    const content = makeRichContent({
      series: [{ label: 'recta empinada', slope: 35, intercept: -2 }],
    })
    render(<CartesianPlot content={content} />)

    expect(screen.getByLabelText('recta empinada: pendiente')).toHaveValue('20')
    expect(screen.getByText('y = 20x - 2')).toBeInTheDocument()
  })
})

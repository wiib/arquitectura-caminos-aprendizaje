import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { BlockDiagramContent, NumberLineContent, SimulationContent } from '../api/types'
import { BlockDiagramFigure, NumberLineFigure, SimulationFigure, VisualSpecView } from './VisualFigures'

const accessibility = {
  alt_text: 'Figura de ejemplo para la prueba.',
  long_description: 'Descripción larga que sustituye a la figura cuando no puede dibujarse.',
}

const numberLine: NumberLineContent = {
  kind: 'NUMBER_LINE', spec_version: 1, x_min: -5, x_max: 5, tick_step: 1, accessibility,
  points: [{ value: -2, label: 'A' }, { value: 3, label: 'B', filled: false }],
  intervals: [{ start: 0, end: 4, start_open: true, label: 'x en (0, 4]' }],
  jumps: [{ start: -2, end: 1, label: '+3' }],
}

const newton: SimulationContent = {
  kind: 'SIMULATION', spec_version: 1, template: 'NEWTON_SECOND_LAW', accessibility,
  parameters: [{ name: 'mass_kg', value: 2 }, { name: 'force_n', value: 10, adjustable: false }],
}

const density: SimulationContent = {
  kind: 'SIMULATION', spec_version: 1, template: 'DENSITY_FLOAT_SINK', accessibility,
  parameters: [{ name: 'object_density_g_cm3', value: 0.8 }, { name: 'fluid_density_g_cm3', value: 1 }],
}

const diagram: BlockDiagramContent = {
  kind: 'BLOCK_DIAGRAM', spec_version: 1, layout: 'BRANCH', accessibility,
  nodes: [
    { key: 'a', label: 'Resolver la ecuación', shape: 'START' },
    { key: 'b', label: '¿Comprobaste el resultado?', shape: 'DECISION' },
    { key: 'c', label: 'Listo', shape: 'END' },
    { key: 'd', label: 'Revisar los pasos', shape: 'STEP' },
  ],
  edges: [
    { source: 'a', target: 'b' },
    { source: 'b', target: 'c', label: 'Sí' },
    { source: 'b', target: 'd', label: 'No' },
  ],
}

describe('NumberLineFigure', () => {
  it('expone el texto alternativo, la descripción y los datos en texto', () => {
    render(<NumberLineFigure content={numberLine} />)

    expect(screen.getByRole('img', { name: accessibility.alt_text })).toBeInTheDocument()
    expect(screen.getByText(accessibility.long_description)).toBeInTheDocument()
    expect(screen.getByText('Punto B en 3 (hueco).')).toBeInTheDocument()
    expect(screen.getByText('Intervalo de 0 (abierto) a 4 (cerrado).')).toBeInTheDocument()
    expect(screen.getByText('Salto +3 de -2 a 1.')).toBeInTheDocument()
  })

  it('dibuja un lado sin cota con una flecha y sin punto en el borde (B-D16)', () => {
    const unbounded: NumberLineContent = {
      ...numberLine, points: [], jumps: [],
      intervals: [{ start: 1, end: 5, start_open: true, unbounded_end: true, label: 'x > 1' }],
    }
    const { container } = render(<NumberLineFigure content={unbounded} />)

    expect(screen.getByTestId('interval-arrow-right')).toBeInTheDocument()
    expect(screen.queryByTestId('interval-arrow-left')).not.toBeInTheDocument()
    // Solo queda el punto abierto en 1: el borde x = 5 no se dibuja como extremo.
    expect(container.querySelectorAll('circle.rich-visual__end')).toHaveLength(1)
    expect(container.querySelector('circle.rich-visual__end--open')).toBeInTheDocument()
    expect(screen.getByText('Intervalo desde 1 (abierto), sin límite hacia la derecha.')).toBeInTheDocument()
  })

  it('describe en texto los lados sin cota a la izquierda y en ambos sentidos', () => {
    const unbounded: NumberLineContent = {
      ...numberLine, points: [], jumps: [],
      intervals: [
        { start: -5, end: 2, unbounded_start: true, label: 'x ≤ 2' },
        { start: -5, end: 5, unbounded_start: true, unbounded_end: true },
      ],
    }
    const { container } = render(<NumberLineFigure content={unbounded} />)

    expect(screen.getAllByTestId('interval-arrow-left')).toHaveLength(2)
    expect(screen.getAllByTestId('interval-arrow-right')).toHaveLength(1)
    expect(container.querySelectorAll('circle.rich-visual__end')).toHaveLength(1)
    expect(screen.getByText('Intervalo sin límite hacia la izquierda, hasta 2 (cerrado).')).toBeInTheDocument()
    expect(screen.getByText('Intervalo sin límite en ambos sentidos.')).toBeInTheDocument()
  })
})

describe('SimulationFigure', () => {
  it('muestra la aceleración y la recalcula al mover la masa; la fuerza fija no tiene control', () => {
    render(<SimulationFigure content={newton} />)

    expect(screen.getByText('a = F / m = 10 N / 2 kg = 5 m/s²')).toBeInTheDocument()
    expect(screen.queryByLabelText('Fuerza (N)')).not.toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Masa (kg)'), { target: { value: '0.5' } })

    expect(screen.getByText('a = F / m = 10 N / 0.5 kg = 20 m/s²')).toBeInTheDocument()
  })

  it('dice si el objeto flota o se hunde según las densidades', () => {
    render(<SimulationFigure content={density} />)

    expect(screen.getByText(/El objeto flota\./)).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Densidad del objeto (g/cm³)'), { target: { value: '2.7' } })

    expect(screen.getByText(/El objeto se hunde\./)).toBeInTheDocument()
  })

  it('limita un valor inicial fuera de rango al rango físico', () => {
    const outside: SimulationContent = {
      ...newton,
      parameters: [{ name: 'mass_kg', value: 500 }, { name: 'force_n', value: 10 }],
    }
    render(<SimulationFigure content={outside} />)

    expect(screen.getByLabelText('Masa (kg)')).toHaveValue('100')
  })
})

describe('BlockDiagramFigure', () => {
  it('dibuja los nodos y describe las flechas en texto', () => {
    render(<BlockDiagramFigure content={diagram} />)

    expect(screen.getByRole('img', { name: accessibility.alt_text })).toBeInTheDocument()
    expect(screen.getByText('Listo')).toBeInTheDocument()
    expect(screen.getByText('¿Comprobaste el resultado? (Sí) → Listo')).toBeInTheDocument()
  })
})

describe('VisualSpecView', () => {
  it('no dibuja una clase desconocida', () => {
    const { container } = render(<VisualSpecView spec={{ kind: 'GEOMETRY' } as never} />)

    expect(container).toBeEmptyDOMElement()
  })
})

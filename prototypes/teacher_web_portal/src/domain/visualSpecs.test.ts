import { describe, expect, it } from 'vitest'

import type { BlockDiagramContent } from '../api/types'
import {
  SIMULATION_PARAMETERS,
  densityFloatSink,
  diagramPlacements,
  newtonAcceleration,
  numberLineTicks,
} from './visualSpecs'

// Los mismos vectores se repiten en `VisualMathTest.kt` (app Android): ambos clientes deben coincidir.
describe('visualSpecs (ADR-014 §6)', () => {
  it('numberLineTicks: marcas sin ruido de coma flotante', () => {
    expect(numberLineTicks({ x_min: -5, x_max: 5, tick_step: 1 })).toEqual([-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5])
    expect(numberLineTicks({ x_min: 0, x_max: 1, tick_step: 0.25 })).toEqual([0, 0.25, 0.5, 0.75, 1])
    expect(numberLineTicks({ x_min: 0, x_max: 1, tick_step: 0.1 })).toHaveLength(11)
    expect(numberLineTicks({ x_min: 0, x_max: 1, tick_step: 0.1 }).at(-1)).toBe(1)
    expect(numberLineTicks({ x_min: 0, x_max: 10, tick_step: 3 })).toEqual([0, 3, 6, 9])
  })

  it('newtonAcceleration: a = F / m', () => {
    expect(newtonAcceleration(2, 10)).toBe(5)
    expect(newtonAcceleration(0.5, 10)).toBe(20)
    expect(newtonAcceleration(100, 0)).toBe(0)
  })

  it('densityFloatSink: flota, se hunde o queda en equilibrio', () => {
    expect(densityFloatSink(0.8, 1)).toEqual({ outcome: 'FLOATS', submergedFraction: 0.8 })
    expect(densityFloatSink(0.9, 1)).toEqual({ outcome: 'FLOATS', submergedFraction: 0.9 })
    expect(densityFloatSink(2.7, 1)).toEqual({ outcome: 'SINKS', submergedFraction: 1 })
    expect(densityFloatSink(1, 1)).toEqual({ outcome: 'NEUTRAL', submergedFraction: 1 })
  })

  it('los rangos de los parámetros son los del servidor', () => {
    expect(SIMULATION_PARAMETERS.mass_kg).toMatchObject({ min: 0.1, max: 100 })
    expect(SIMULATION_PARAMETERS.force_n).toMatchObject({ min: 0, max: 500 })
    expect(SIMULATION_PARAMETERS.object_density_g_cm3).toMatchObject({ min: 0.1, max: 20 })
    expect(SIMULATION_PARAMETERS.fluid_density_g_cm3).toMatchObject({ min: 0.5, max: 14 })
  })

  const accessibility = { alt_text: 'Diagrama de ejemplo.', long_description: 'Diagrama de ejemplo con pasos conectados.' }
  const node = (key: string) => ({ key, label: `Paso ${key}`, shape: 'STEP' as const })

  it('diagramPlacements: cadena en una columna, de arriba abajo', () => {
    const spec: BlockDiagramContent = {
      kind: 'BLOCK_DIAGRAM', spec_version: 1, layout: 'CHAIN', accessibility,
      nodes: [node('a'), node('b'), node('c')],
      edges: [{ source: 'a', target: 'b' }, { source: 'b', target: 'c' }],
    }
    expect(diagramPlacements(spec)).toEqual([
      { key: 'a', x: 0.5, y: 0 },
      { key: 'b', x: 0.5, y: 0.5 },
      { key: 'c', x: 0.5, y: 1 },
    ])
  })

  it('diagramPlacements: la bifurcación reparte cada capa a lo ancho', () => {
    const spec: BlockDiagramContent = {
      kind: 'BLOCK_DIAGRAM', spec_version: 1, layout: 'BRANCH', accessibility,
      nodes: [node('ini'), node('ok'), node('si'), node('no')],
      edges: [{ source: 'ini', target: 'ok' }, { source: 'ok', target: 'si' }, { source: 'ok', target: 'no' }],
    }
    const places = diagramPlacements(spec)
    expect(places.find((p) => p.key === 'ok')).toEqual({ key: 'ok', x: 0.5, y: 0.5 })
    expect(places.find((p) => p.key === 'si')?.x).toBeCloseTo(1 / 3)
    expect(places.find((p) => p.key === 'no')?.x).toBeCloseTo(2 / 3)
    expect(places.find((p) => p.key === 'no')?.y).toBe(1)
  })

  it('diagramPlacements: el ciclo forma un anillo que parte de arriba', () => {
    const spec: BlockDiagramContent = {
      kind: 'BLOCK_DIAGRAM', spec_version: 1, layout: 'CYCLE', accessibility,
      nodes: [node('a'), node('b'), node('c'), node('d')],
      edges: [
        { source: 'a', target: 'b' }, { source: 'b', target: 'c' },
        { source: 'c', target: 'd' }, { source: 'd', target: 'a' },
      ],
    }
    const [a, b, c, d] = diagramPlacements(spec)
    expect([a.x, a.y]).toEqual([0.5, expect.closeTo(0.12)])
    expect([b.x, b.y]).toEqual([expect.closeTo(0.88), expect.closeTo(0.5)])
    expect([c.x, c.y]).toEqual([expect.closeTo(0.5), expect.closeTo(0.88)])
    expect([d.x, d.y]).toEqual([expect.closeTo(0.12), expect.closeTo(0.5)])
  })
})

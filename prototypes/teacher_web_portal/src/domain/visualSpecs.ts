/**
 * Cálculo puro de las visualizaciones de ADR-014 §6: marcas de la recta numérica, ecuaciones de las
 * plantillas de simulación y disposición del diagrama de bloques. La app Android repite estas reglas
 * (`VisualMath.kt`) y ambas se prueban con los mismos vectores; el servidor valida los rangos.
 */

import type {
  BlockDiagramContent,
  NumberLineContent,
  SimulationContent,
  SimulationParameterName,
  SimulationTemplate,
} from '../api/types'

/** Rango físico y control de cada parámetro; es la misma tabla que `SIMULATION_PARAMETER_RANGES` del servidor. */
export const SIMULATION_PARAMETERS: Record<
  SimulationParameterName,
  { min: number; max: number; step: number; label: string; unit: string }
> = {
  mass_kg: { min: 0.1, max: 100, step: 0.1, label: 'Masa', unit: 'kg' },
  force_n: { min: 0, max: 500, step: 1, label: 'Fuerza', unit: 'N' },
  object_density_g_cm3: { min: 0.1, max: 20, step: 0.1, label: 'Densidad del objeto', unit: 'g/cm³' },
  fluid_density_g_cm3: { min: 0.5, max: 14, step: 0.1, label: 'Densidad del líquido', unit: 'g/cm³' },
}

export function numberLineTicks(spec: Pick<NumberLineContent, 'x_min' | 'x_max' | 'tick_step'>): number[] {
  const ticks: number[] = []
  const count = Math.floor((spec.x_max - spec.x_min) / spec.tick_step + 1e-9)
  for (let i = 0; i <= count; i += 1) {
    ticks.push(Math.round((spec.x_min + i * spec.tick_step) * 1e9) / 1e9)
  }
  return ticks
}

/** Segunda ley de Newton sin rozamiento: a = F / m, en m/s². */
export function newtonAcceleration(massKg: number, forceN: number): number {
  return forceN / massKg
}

export type FloatOutcome = 'FLOATS' | 'SINKS' | 'NEUTRAL'

export interface FloatSinkResult {
  outcome: FloatOutcome
  /** Fracción del volumen del objeto bajo la superficie: ρ_objeto / ρ_líquido si flota, 1 en otro caso. */
  submergedFraction: number
}

export function densityFloatSink(objectDensity: number, fluidDensity: number): FloatSinkResult {
  if (Math.abs(objectDensity - fluidDensity) < 1e-9) return { outcome: 'NEUTRAL', submergedFraction: 1 }
  if (objectDensity < fluidDensity) return { outcome: 'FLOATS', submergedFraction: objectDensity / fluidDensity }
  return { outcome: 'SINKS', submergedFraction: 1 }
}

export function simulationValue(spec: SimulationContent, name: SimulationParameterName): number {
  const parameter = spec.parameters.find((item) => item.name === name)
  const limits = SIMULATION_PARAMETERS[name]
  return Math.min(limits.max, Math.max(limits.min, parameter ? parameter.value : limits.min))
}

export function simulationParameterNames(template: SimulationTemplate): SimulationParameterName[] {
  return template === 'NEWTON_SECOND_LAW'
    ? ['mass_kg', 'force_n']
    : ['object_density_g_cm3', 'fluid_density_g_cm3']
}

export interface DiagramPlacement {
  key: string
  /** Posición normalizada en [0, 1]; la capa 0 queda arriba. */
  x: number
  y: number
}

/**
 * Coloca los nodos de arriba abajo. `CHAIN`: una capa por nodo; `BRANCH`: capa = camino más largo desde el
 * nodo inicial, repartiendo cada capa a lo ancho; `CYCLE`: anillo en el orden en que se recorre el ciclo.
 */
export function diagramPlacements(spec: Pick<BlockDiagramContent, 'layout' | 'nodes' | 'edges'>): DiagramPlacement[] {
  const keys = spec.nodes.map((node) => node.key)
  const outgoing = new Map<string, string[]>(keys.map((key) => [key, []]))
  const incoming = new Map<string, number>(keys.map((key) => [key, 0]))
  for (const edge of spec.edges) {
    outgoing.get(edge.source)?.push(edge.target)
    incoming.set(edge.target, (incoming.get(edge.target) ?? 0) + 1)
  }

  if (spec.layout === 'CYCLE') {
    const order = [keys[0]]
    for (let next = outgoing.get(keys[0])?.[0]; next && next !== keys[0]; next = outgoing.get(next)?.[0]) {
      order.push(next)
    }
    return order.map((key, index) => {
      const angle = -Math.PI / 2 + (2 * Math.PI * index) / order.length
      return { key, x: 0.5 + 0.38 * Math.cos(angle), y: 0.5 + 0.38 * Math.sin(angle) }
    })
  }

  const layer = new Map<string, number>()
  const root = keys.find((key) => incoming.get(key) === 0) ?? keys[0]
  layer.set(root, 0)
  const pending = [root]
  while (pending.length > 0) {
    const current = pending.shift() as string
    for (const target of outgoing.get(current) ?? []) {
      const depth = (layer.get(current) ?? 0) + 1
      if (depth > (layer.get(target) ?? -1)) {
        layer.set(target, depth)
        pending.push(target)
      }
    }
  }
  const depthCount = Math.max(...layer.values()) + 1
  const byLayer = new Map<number, string[]>()
  for (const key of keys) {
    const depth = layer.get(key) ?? 0
    byLayer.set(depth, [...(byLayer.get(depth) ?? []), key])
  }
  return keys.map((key) => {
    const depth = layer.get(key) ?? 0
    const siblings = byLayer.get(depth) ?? [key]
    return {
      key,
      x: (siblings.indexOf(key) + 1) / (siblings.length + 1),
      y: depthCount === 1 ? 0.5 : depth / (depthCount - 1),
    }
  })
}

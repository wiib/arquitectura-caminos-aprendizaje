/**
 * Visualizaciones declarativas de ADR-014 §6 (recta numérica, simulación y diagrama de bloques). Como la
 * gráfica cartesiana, se dibujan con un componente confiable: el modelo solo aporta datos y nunca código.
 * Cada figura lleva texto alternativo, descripción larga y una lista oculta con los mismos datos, de modo
 * que el contenido siga entendible si el dibujo no puede mostrarse.
 */

import { useId, useState } from 'react'

import type {
  BlockDiagramContent,
  DiagramShape,
  NumberLineContent,
  NumberLineInterval,
  SimulationContent,
  SimulationParameterName,
  VisualSpec,
} from '../api/types'
import {
  SIMULATION_PARAMETERS,
  densityFloatSink,
  diagramPlacements,
  newtonAcceleration,
  numberLineTicks,
  simulationParameterNames,
  simulationValue,
} from '../domain/visualSpecs'
import { CartesianPlot } from './CartesianPlot'

/** Un decimal como máximo y sin ceros sobrantes, como en la gráfica cartesiana. */
function format(value: number): string {
  const rounded = Math.round(value * 10) / 10
  return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1)
}

// ---------------------------------------------------------------------------
// Recta numérica
// ---------------------------------------------------------------------------

const LINE_WIDTH = 640
const LINE_HEIGHT = 150
const LINE_PAD = 32
const LINE_Y = 90
// Flecha de un lado sin cota (B-D16): punta a 4 px del borde del dibujo, 12 px de largo.
const ARROW_TIP = 4
const ARROW_LENGTH = 12

/** Texto alternativo de un intervalo; los lados sin cota se nombran en lugar del borde de la recta. */
export function intervalDescription(interval: NumberLineInterval): string {
  const endpoint = (value: number, open?: boolean) => `${format(value)} (${open ? 'abierto' : 'cerrado'})`
  if (interval.unbounded_start && interval.unbounded_end) return 'Intervalo sin límite en ambos sentidos.'
  if (interval.unbounded_end) {
    return `Intervalo desde ${endpoint(interval.start, interval.start_open)}, sin límite hacia la derecha.`
  }
  if (interval.unbounded_start) {
    return `Intervalo sin límite hacia la izquierda, hasta ${endpoint(interval.end, interval.end_open)}.`
  }
  return `Intervalo de ${endpoint(interval.start, interval.start_open)} a ${endpoint(interval.end, interval.end_open)}.`
}

export function NumberLineFigure({ content }: { content: NumberLineContent }) {
  const span = content.x_max - content.x_min
  const toX = (value: number) => LINE_PAD + ((value - content.x_min) / span) * (LINE_WIDTH - 2 * LINE_PAD)
  const ticks = numberLineTicks(content)
  const labelEvery = Math.max(1, Math.ceil(ticks.length / 16))
  const points = content.points ?? []
  const intervals = content.intervals ?? []
  const jumps = content.jumps ?? []

  return (
    <figure className="rich-visual">
      <svg
        className="rich-visual__svg"
        viewBox={`0 0 ${LINE_WIDTH} ${LINE_HEIGHT}`}
        role="img"
        aria-label={content.accessibility.alt_text}
      >
        <line className="rich-visual__axis" x1={LINE_PAD / 2} x2={LINE_WIDTH - LINE_PAD / 2} y1={LINE_Y} y2={LINE_Y} />
        {ticks.map((tick, index) => (
          <g key={tick}>
            <line className="rich-visual__axis" x1={toX(tick)} x2={toX(tick)} y1={LINE_Y - 5} y2={LINE_Y + 5} />
            {index % labelEvery === 0 ? (
              <text className="rich-visual__tick" x={toX(tick)} y={LINE_Y + 22} textAnchor="middle">
                {format(tick)}
              </text>
            ) : null}
          </g>
        ))}
        {intervals.map((interval, index) => {
          // Un lado sin cota (B-D16) sigue hasta el borde del dibujo y termina en flecha, sin punto.
          const x1 = interval.unbounded_start ? ARROW_TIP + ARROW_LENGTH : toX(interval.start)
          const x2 = interval.unbounded_end ? LINE_WIDTH - ARROW_TIP - ARROW_LENGTH : toX(interval.end)
          return (
            <g key={`interval-${index}`}>
              <line className="rich-visual__interval" x1={x1} x2={x2} y1={LINE_Y} y2={LINE_Y} />
              {interval.unbounded_start ? (
                <polygon
                  className="rich-visual__interval-arrow"
                  data-testid="interval-arrow-left"
                  points={`${ARROW_TIP},${LINE_Y} ${x1},${LINE_Y - 8} ${x1},${LINE_Y + 8}`}
                />
              ) : (
                <circle
                  className={interval.start_open ? 'rich-visual__end rich-visual__end--open' : 'rich-visual__end'}
                  cx={x1}
                  cy={LINE_Y}
                  r={6}
                />
              )}
              {interval.unbounded_end ? (
                <polygon
                  className="rich-visual__interval-arrow"
                  data-testid="interval-arrow-right"
                  points={`${LINE_WIDTH - ARROW_TIP},${LINE_Y} ${x2},${LINE_Y - 8} ${x2},${LINE_Y + 8}`}
                />
              ) : (
                <circle
                  className={interval.end_open ? 'rich-visual__end rich-visual__end--open' : 'rich-visual__end'}
                  cx={x2}
                  cy={LINE_Y}
                  r={6}
                />
              )}
              {interval.label ? (
                <text className="rich-visual__label" x={(x1 + x2) / 2} y={LINE_Y - 14} textAnchor="middle">
                  {interval.label}
                </text>
              ) : null}
            </g>
          )
        })}
        {jumps.map((jump, index) => {
          const from = toX(jump.start)
          const to = toX(jump.end)
          return (
            <g key={`jump-${index}`}>
              <path className="rich-visual__jump" d={`M ${from} ${LINE_Y - 8} Q ${(from + to) / 2} ${LINE_Y - 62} ${to} ${LINE_Y - 8}`} />
              <text className="rich-visual__label" x={(from + to) / 2} y={LINE_Y - 46} textAnchor="middle">
                {jump.label}
              </text>
            </g>
          )
        })}
        {points.map((point, index) => (
          <g key={`point-${index}`}>
            <circle
              className={point.filled === false ? 'rich-visual__point rich-visual__point--open' : 'rich-visual__point'}
              cx={toX(point.value)}
              cy={LINE_Y}
              r={7}
            />
            <text className="rich-visual__label" x={toX(point.value)} y={LINE_Y + 44} textAnchor="middle">
              {point.label}
            </text>
          </g>
        ))}
      </svg>
      <figcaption className="rich-plot__caption">{content.accessibility.long_description}</figcaption>
      <ul className="sr-only" aria-label="Datos de la recta numérica">
        <li>
          Recta de {format(content.x_min)} a {format(content.x_max)}, con marcas cada {format(content.tick_step)}.
        </li>
        {points.map((point, index) => (
          <li key={`p-${index}`}>
            Punto {point.label} en {format(point.value)} ({point.filled === false ? 'hueco' : 'lleno'}).
          </li>
        ))}
        {intervals.map((interval, index) => (
          <li key={`i-${index}`}>{intervalDescription(interval)}</li>
        ))}
        {jumps.map((jump, index) => (
          <li key={`j-${index}`}>
            Salto {jump.label} de {format(jump.start)} a {format(jump.end)}.
          </li>
        ))}
      </ul>
    </figure>
  )
}

// ---------------------------------------------------------------------------
// Simulación
// ---------------------------------------------------------------------------

const SIM_WIDTH = 640
const SIM_HEIGHT = 220

function NewtonScene({ mass, force }: { mass: number; force: number }) {
  const cartWidth = 60 + (Math.log10(mass / 0.1) / 3) * 120
  const arrow = (force / 500) * 260
  return (
    <>
      <line className="rich-visual__axis" x1={20} x2={SIM_WIDTH - 20} y1={170} y2={170} />
      <rect className="rich-visual__cart" x={60} y={170 - 60} width={cartWidth} height={60} rx={6} />
      <text className="rich-visual__label" x={60 + cartWidth / 2} y={170 - 26} textAnchor="middle">
        {format(mass)} kg
      </text>
      {arrow > 0 ? (
        <>
          <line className="rich-visual__force" x1={60 + cartWidth} x2={60 + cartWidth + arrow} y1={140} y2={140} />
          <polygon className="rich-visual__force-head" points={`${60 + cartWidth + arrow + 12},140 ${60 + cartWidth + arrow},132 ${60 + cartWidth + arrow},148`} />
          <text className="rich-visual__label" x={60 + cartWidth + arrow / 2} y={124} textAnchor="middle">
            {format(force)} N
          </text>
        </>
      ) : null}
    </>
  )
}

function DensityScene({ objectDensity, fluidDensity }: { objectDensity: number; fluidDensity: number }) {
  const { outcome, submergedFraction } = densityFloatSink(objectDensity, fluidDensity)
  const tankTop = 40
  const tankBottom = 200
  const surface = 90
  const size = 56
  // Flota: queda sumergida la fracción ρ_objeto/ρ_líquido de su altura. Se hunde: apoyado en el fondo.
  // Equilibrio: totalmente sumergido a media altura.
  const top =
    outcome === 'FLOATS'
      ? surface - size * (1 - submergedFraction)
      : outcome === 'SINKS'
        ? tankBottom - size
        : (surface + tankBottom - size) / 2
  return (
    <>
      <rect className="rich-visual__fluid" x={220} y={surface} width={200} height={tankBottom - surface} />
      <path className="rich-visual__tank" d={`M 220 ${tankTop} V ${tankBottom} H 420 V ${tankTop}`} />
      <rect className="rich-visual__cart" x={292} y={top} width={size} height={size} rx={4} />
    </>
  )
}

export function SimulationFigure({ content }: { content: SimulationContent }) {
  const baseId = useId()
  const names = simulationParameterNames(content.template)
  const [values, setValues] = useState<Record<string, number>>(() =>
    Object.fromEntries(names.map((name) => [name, simulationValue(content, name)])),
  )
  const adjustable = (name: SimulationParameterName) =>
    content.parameters.find((parameter) => parameter.name === name)?.adjustable !== false

  let result: string
  let scene
  if (content.template === 'NEWTON_SECOND_LAW') {
    const acceleration = newtonAcceleration(values.mass_kg, values.force_n)
    result = `a = F / m = ${format(values.force_n)} N / ${format(values.mass_kg)} kg = ${format(acceleration)} m/s²`
    scene = <NewtonScene mass={values.mass_kg} force={values.force_n} />
  } else {
    const { outcome } = densityFloatSink(values.object_density_g_cm3, values.fluid_density_g_cm3)
    const verdict =
      outcome === 'FLOATS' ? 'El objeto flota.' : outcome === 'SINKS' ? 'El objeto se hunde.' : 'El objeto queda en equilibrio dentro del líquido.'
    result = `${verdict} Objeto ${format(values.object_density_g_cm3)} g/cm³, líquido ${format(values.fluid_density_g_cm3)} g/cm³.`
    scene = <DensityScene objectDensity={values.object_density_g_cm3} fluidDensity={values.fluid_density_g_cm3} />
  }

  return (
    <figure className="rich-visual">
      <svg
        className="rich-visual__svg"
        viewBox={`0 0 ${SIM_WIDTH} ${SIM_HEIGHT}`}
        role="img"
        aria-label={content.accessibility.alt_text}
      >
        {scene}
      </svg>
      <figcaption className="rich-plot__caption">{content.accessibility.long_description}</figcaption>
      <p className="rich-visual__result" aria-live="polite">
        {result}
      </p>
      <div className="rich-plot__controls">
        {names
          .filter(adjustable)
          .map((name) => {
            const limits = SIMULATION_PARAMETERS[name]
            const id = `${baseId}-${name}`
            return (
              <div key={name} className="rich-plot__control">
                <label htmlFor={id}>
                  {limits.label} ({limits.unit})
                </label>
                <input
                  id={id}
                  type="range"
                  min={limits.min}
                  max={limits.max}
                  step={limits.step}
                  value={values[name]}
                  onChange={(event) => setValues((current) => ({ ...current, [name]: Number(event.target.value) }))}
                />
              </div>
            )
          })}
      </div>
    </figure>
  )
}

// ---------------------------------------------------------------------------
// Diagrama de bloques
// ---------------------------------------------------------------------------

const DIAGRAM_WIDTH = 640
const NODE_WIDTH = 150
const NODE_HEIGHT = 52

/** Parte la etiqueta en hasta tres renglones de `maxChars` caracteres como máximo. */
function wrapLabel(label: string, maxChars: number): string[] {
  const lines: string[] = []
  let current = ''
  for (const word of label.split(/\s+/)) {
    if (current && `${current} ${word}`.length > maxChars) {
      lines.push(current)
      current = word
    } else {
      current = current ? `${current} ${word}` : word
    }
  }
  if (current) lines.push(current)
  return lines.slice(0, 3)
}

function nodePath(shape: DiagramShape, cx: number, cy: number, width: number): { tag: 'rect' | 'polygon'; props: Record<string, number | string> } {
  const halfWidth = width / 2
  const halfHeight = NODE_HEIGHT / 2
  if (shape === 'DECISION') {
    return { tag: 'polygon', props: { points: `${cx},${cy - halfHeight - 6} ${cx + halfWidth + 10},${cy} ${cx},${cy + halfHeight + 6} ${cx - halfWidth - 10},${cy}` } }
  }
  const round = shape === 'STEP' ? 6 : NODE_HEIGHT / 2
  return { tag: 'rect', props: { x: cx - halfWidth, y: cy - halfHeight, width, height: NODE_HEIGHT, rx: round } }
}

/** Punto donde el segmento centro→centro sale del rectángulo del nodo de origen. */
function clipToBox(fromX: number, fromY: number, toX: number, toY: number, width: number): [number, number] {
  const dx = toX - fromX
  const dy = toY - fromY
  if (dx === 0 && dy === 0) return [fromX, fromY]
  const scale = Math.min(
    dx === 0 ? Infinity : (width / 2 + 4) / Math.abs(dx),
    dy === 0 ? Infinity : (NODE_HEIGHT / 2 + 8) / Math.abs(dy),
  )
  return [fromX + dx * scale, fromY + dy * scale]
}

export function BlockDiagramFigure({ content }: { content: BlockDiagramContent }) {
  const markerId = useId()
  const placements = new Map(diagramPlacements(content).map((place) => [place.key, place]))
  const height = content.layout === 'CYCLE' ? 520 : 90 * layerCount(content) + 30
  const at = (key: string): [number, number] => {
    const place = placements.get(key)
    const margin = NODE_HEIGHT
    return place
      ? [place.x * DIAGRAM_WIDTH, margin / 2 + 10 + place.y * (height - margin - 20)]
      : [DIAGRAM_WIDTH / 2, height / 2]
  }

  // El ancho del nodo se reduce hasta que no pise a los vecinos que están a su misma altura.
  const centers = content.nodes.map((node) => at(node.key))
  let nodeWidth = NODE_WIDTH
  centers.forEach(([ax, ay], i) => {
    centers.forEach(([bx, by], j) => {
      if (i < j && Math.abs(ay - by) < NODE_HEIGHT * 1.2) nodeWidth = Math.min(nodeWidth, Math.abs(ax - bx) * 0.9)
    })
  })
  nodeWidth = Math.max(nodeWidth, 64)
  const maxChars = Math.max(8, Math.floor(nodeWidth / 7.2))

  return (
    <figure className="rich-visual">
      <svg
        className="rich-visual__svg"
        viewBox={`0 0 ${DIAGRAM_WIDTH} ${height}`}
        role="img"
        aria-label={content.accessibility.alt_text}
      >
        <defs>
          <marker id={markerId} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path className="rich-visual__arrow" d="M 0 0 L 10 5 L 0 10 z" />
          </marker>
        </defs>
        {content.edges.map((edge, index) => {
          const [sx, sy] = at(edge.source)
          const [tx, ty] = at(edge.target)
          const [x1, y1] = clipToBox(sx, sy, tx, ty, nodeWidth)
          const [x2, y2] = clipToBox(tx, ty, sx, sy, nodeWidth)
          return (
            <g key={`edge-${index}`}>
              <line className="rich-visual__edge" x1={x1} y1={y1} x2={x2} y2={y2} markerEnd={`url(#${markerId})`} />
              {edge.label ? (
                <text className="rich-visual__label" x={(x1 + x2) / 2 + 6} y={(y1 + y2) / 2 - 4}>
                  {edge.label}
                </text>
              ) : null}
            </g>
          )
        })}
        {content.nodes.map((node) => {
          const [cx, cy] = at(node.key)
          const shape = nodePath(node.shape, cx, cy, nodeWidth)
          const lines = wrapLabel(node.label, maxChars)
          const Shape = shape.tag
          return (
            <g key={node.key}>
              <Shape className={`rich-visual__node rich-visual__node--${node.shape.toLowerCase()}`} {...shape.props} />
              {lines.map((line, index) => (
                <text key={index} className="rich-visual__node-text" x={cx} y={cy + (index - (lines.length - 1) / 2) * 14 + 4} textAnchor="middle">
                  {line}
                </text>
              ))}
            </g>
          )
        })}
      </svg>
      <figcaption className="rich-plot__caption">{content.accessibility.long_description}</figcaption>
      <ol className="sr-only" aria-label="Pasos del diagrama">
        {content.edges.map((edge, index) => (
          <li key={index}>
            {content.nodes.find((node) => node.key === edge.source)?.label}
            {edge.label ? ` (${edge.label})` : ''} →{' '}
            {content.nodes.find((node) => node.key === edge.target)?.label}
          </li>
        ))}
      </ol>
    </figure>
  )
}

function layerCount(content: BlockDiagramContent): number {
  const ys = new Set(diagramPlacements(content).map((place) => Math.round(place.y * 1000)))
  return ys.size
}

// ---------------------------------------------------------------------------

/** Despacha por `kind`; una clase que este portal no conoce devuelve `null` para que el llamador avise. */
export function VisualSpecView({ spec }: { spec: VisualSpec }) {
  switch (spec.kind) {
    case 'CARTESIAN_PLOT':
      return <CartesianPlot content={spec} />
    case 'NUMBER_LINE':
      return <NumberLineFigure content={spec} />
    case 'SIMULATION':
      return <SimulationFigure content={spec} />
    case 'BLOCK_DIAGRAM':
      return <BlockDiagramFigure content={spec} />
    default:
      return null
  }
}

export const KNOWN_VISUAL_KINDS = ['CARTESIAN_PLOT', 'NUMBER_LINE', 'SIMULATION', 'BLOCK_DIAGRAM'] as const

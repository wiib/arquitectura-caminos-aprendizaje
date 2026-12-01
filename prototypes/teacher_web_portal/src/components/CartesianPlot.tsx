/**
 * Visualización declarativa de funciones lineales (RF-28). El portal interpreta el contrato
 * `CARTESIAN_PLOT` con un componente confiable: nunca ejecuta HTML ni JavaScript generado por el modelo.
 * El texto alternativo, la descripción larga y la tabla oculta mantienen el contenido accesible y con
 * respaldo textual aunque el lienzo no pueda dibujarse (por ejemplo, en jsdom).
 */

import { useEffect, useId, useRef, useState } from 'react'

import type { CartesianPlotContent, LinearSeries } from '../api/types'

const CANVAS_WIDTH = 640
const CANVAS_HEIGHT = 360
const GRID_COLOR = '#e5e7eb'
const AXIS_COLOR = '#475569'
const SERIES_COLORS = ['#2563eb', '#dc2626', '#059669'] as const
const SLIDER_MIN = -20
const SLIDER_MAX = 20
const SLIDER_STEP = 0.1

export interface CartesianPlotProps {
  content: CartesianPlotContent
  compact?: boolean
}

interface SeriesValues {
  slope: number
  intercept: number
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

/** Ajusta los valores generados al rango de los controles; se usa para dibujar y para la tabla. */
function clampSeries(series: LinearSeries): SeriesValues {
  return {
    slope: clamp(series.slope, SLIDER_MIN, SLIDER_MAX),
    intercept: clamp(series.intercept, SLIDER_MIN, SLIDER_MAX),
  }
}

/** Formatea números con un decimal como máximo y sin ceros sobrantes. */
function formatNumber(value: number): string {
  const rounded = Math.round(value * 10) / 10
  return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1)
}

/** Redacta la ecuación visible, por ejemplo `y = 2x + 1`. */
function formatEquation({ slope, intercept }: SeriesValues): string {
  if (slope === 0) return `y = ${formatNumber(intercept)}`
  const body = `${formatNumber(slope)}x`
  if (intercept === 0) return `y = ${body}`
  return `y = ${body} ${intercept < 0 ? '-' : '+'} ${formatNumber(Math.abs(intercept))}`
}

function gridStep(range: number): number {
  const raw = Math.max(range, 1e-6) / 8
  const magnitude = 10 ** Math.floor(Math.log10(raw))
  const normalized = raw / magnitude
  const multiplier = normalized <= 1 ? 1 : normalized <= 2 ? 2 : normalized <= 5 ? 5 : 10
  return multiplier * magnitude
}

function drawPlot(
  context: CanvasRenderingContext2D,
  content: CartesianPlotContent,
  values: SeriesValues[],
): void {
  const toPixelX = (x: number) =>
    ((x - content.x_min) / (content.x_max - content.x_min)) * CANVAS_WIDTH
  const toPixelY = (y: number) =>
    CANVAS_HEIGHT - ((y - content.y_min) / (content.y_max - content.y_min)) * CANVAS_HEIGHT

  context.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)

  // Cuadrícula
  context.strokeStyle = GRID_COLOR
  context.lineWidth = 1
  const stepX = gridStep(content.x_max - content.x_min)
  for (let x = Math.ceil(content.x_min / stepX) * stepX; x <= content.x_max + 1e-9; x += stepX) {
    const pixelX = toPixelX(x)
    context.beginPath()
    context.moveTo(pixelX, 0)
    context.lineTo(pixelX, CANVAS_HEIGHT)
    context.stroke()
  }
  const stepY = gridStep(content.y_max - content.y_min)
  for (let y = Math.ceil(content.y_min / stepY) * stepY; y <= content.y_max + 1e-9; y += stepY) {
    const pixelY = toPixelY(y)
    context.beginPath()
    context.moveTo(0, pixelY)
    context.lineTo(CANVAS_WIDTH, pixelY)
    context.stroke()
  }

  // Ejes
  context.strokeStyle = AXIS_COLOR
  context.lineWidth = 1.5
  if (content.y_min <= 0 && content.y_max >= 0) {
    const axisY = toPixelY(0)
    context.beginPath()
    context.moveTo(0, axisY)
    context.lineTo(CANVAS_WIDTH, axisY)
    context.stroke()
  }
  if (content.x_min <= 0 && content.x_max >= 0) {
    const axisX = toPixelX(0)
    context.beginPath()
    context.moveTo(axisX, 0)
    context.lineTo(axisX, CANVAS_HEIGHT)
    context.stroke()
  }

  // Series lineales
  values.forEach((series, index) => {
    context.strokeStyle = SERIES_COLORS[index % SERIES_COLORS.length]
    context.lineWidth = 2
    context.beginPath()
    context.moveTo(
      toPixelX(content.x_min),
      toPixelY(series.slope * content.x_min + series.intercept),
    )
    context.lineTo(
      toPixelX(content.x_max),
      toPixelY(series.slope * content.x_max + series.intercept),
    )
    context.stroke()
  })
}

/** Gráfica cartesiana interactiva de series lineales, con tabla de respaldo para lectores de pantalla. */
export function CartesianPlot({ content, compact = false }: CartesianPlotProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const baseId = useId()
  const [values, setValues] = useState<SeriesValues[]>(() => content.series.map(clampSeries))

  useEffect(() => {
    setValues(content.series.map(clampSeries))
  }, [content])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const context = canvas.getContext('2d')
    if (!context) return
    drawPlot(context, content, values)
  }, [content, values])

  const xValues = [content.x_min, clamp(0, content.x_min, content.x_max), content.x_max].filter(
    (value, index, all) => all.findIndex((other) => Math.abs(other - value) < 1e-9) === index,
  )
  const showControls = content.interactive && !compact

  function updateValue(index: number, patch: Partial<SeriesValues>) {
    setValues((current) =>
      current.map((value, position) => (position === index ? { ...value, ...patch } : value)),
    )
  }

  return (
    <figure className="rich-plot">
      <canvas
        ref={canvasRef}
        className="rich-plot__canvas"
        role="img"
        aria-label={content.accessibility.alt_text}
        width={CANVAS_WIDTH}
        height={CANVAS_HEIGHT}
      />

      <figcaption className="rich-plot__caption">{content.accessibility.long_description}</figcaption>

      <ul className="rich-plot__equations" aria-label="Ecuaciones de las series">
        {content.series.map((series, index) => (
          <li key={`${series.label}-${index}`}>
            <span className="rich-plot__series-label">{series.label}:</span>{' '}
            <span className="rich-plot__equation">
              {formatEquation(values[index] ?? clampSeries(series))}
            </span>
          </li>
        ))}
      </ul>

      {showControls ? (
        <div className="rich-plot__controls">
          {content.series.map((series, index) => {
            const value = values[index] ?? clampSeries(series)
            const slopeId = `${baseId}-${index}-slope`
            const interceptId = `${baseId}-${index}-intercept`
            return (
              <fieldset key={`${series.label}-${index}`} className="rich-plot__control">
                <legend>{series.label}</legend>
                <label htmlFor={slopeId}>{series.label}: pendiente</label>
                <input
                  id={slopeId}
                  type="range"
                  min={SLIDER_MIN}
                  max={SLIDER_MAX}
                  step={SLIDER_STEP}
                  value={value.slope}
                  onChange={(event) => updateValue(index, { slope: Number(event.target.value) })}
                />
                <label htmlFor={interceptId}>{series.label}: intersección</label>
                <input
                  id={interceptId}
                  type="range"
                  min={SLIDER_MIN}
                  max={SLIDER_MAX}
                  step={SLIDER_STEP}
                  value={value.intercept}
                  onChange={(event) => updateValue(index, { intercept: Number(event.target.value) })}
                />
              </fieldset>
            )
          })}
        </div>
      ) : null}

      <table className="sr-only">
        <caption>Datos de la gráfica</caption>
        <thead>
          <tr>
            <th scope="col">Serie</th>
            <th scope="col">x</th>
            <th scope="col">y</th>
          </tr>
        </thead>
        <tbody>
          {content.series.flatMap((series, index) => {
            const value = values[index] ?? clampSeries(series)
            return xValues.map((x) => (
              <tr key={`${series.label}-${index}-${x}`}>
                <th scope="row">{series.label}</th>
                <td>{formatNumber(x)}</td>
                <td>{formatNumber(value.slope * x + value.intercept)}</td>
              </tr>
            ))
          })}
        </tbody>
      </table>
    </figure>
  )
}

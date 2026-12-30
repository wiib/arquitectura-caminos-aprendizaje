/**
 * Editor de las partes (bloques) de un recurso, ADR-014 (D-08). El docente cambia el texto, los pasos y
 * los coeficientes de una gráfica, mueve o quita partes y agrega textos. La pregunta se edita en la
 * pestaña «Evaluación»; el archivo de una imagen no se cambia aquí (ADR-015). El servidor asigna la
 * identidad de las partes nuevas y vuelve a validar el orden al guardar.
 */

import type { ArtifactBlock, ArtifactType, CartesianPlotContent, StepsBlock, TextBlock, TextBlockRole, VisualBlock } from '../api/types'
import { TEXT_ROLE_LABELS, blockLabel } from '../domain/catalog'
import { layoutError } from '../domain/blockLayout'
import { CartesianPlot } from './CartesianPlot'
import { KNOWN_VISUAL_KINDS, VisualSpecView } from './VisualFigures'

const MAX_STEPS = 12
const MAX_BLOCKS = 12

export interface BlockEditorProps {
  artifactType: ArtifactType
  blocks: ArtifactBlock[]
  onChange: (blocks: ArtifactBlock[]) => void
  disabled?: boolean
}

function provisionalId(): string {
  return `tmp_${Math.random().toString(36).slice(2, 10)}`
}

/** Problemas que impiden guardar las partes, en lenguaje docente. */
export function blockEditorErrors(artifactType: ArtifactType, blocks: ArtifactBlock[]): string[] {
  const errors: string[] = []
  blocks.forEach((block, index) => {
    const name = `Parte ${index + 1} (${blockLabel(block)})`
    if (block.kind === 'TEXT' && !block.text.trim()) errors.push(`${name}: el texto está vacío.`)
    if (block.kind === 'STEPS') {
      block.steps.forEach((step, position) => {
        if (!step.label.trim() || !step.text.trim()) {
          errors.push(`${name}: el paso ${position + 1} necesita un título y una explicación.`)
        }
      })
      if (artifactType === 'WORKED_EXAMPLE' && !(block.final_answer ?? '').trim()) {
        errors.push(`${name}: escriba el resultado final.`)
      }
    }
    if (block.kind === 'VISUAL' && block.spec?.kind === 'CARTESIAN_PLOT' && block.spec.series?.some((s) => !Number.isFinite(s.slope) || !Number.isFinite(s.intercept))) {
      errors.push(`${name}: la pendiente y la intersección deben ser números.`)
    }
  })
  const layout = layoutError(artifactType, blocks)
  if (layout) errors.push(layout)
  return errors
}

export function BlockEditor({ artifactType, blocks, onChange, disabled = false }: BlockEditorProps) {
  function replace(index: number, block: ArtifactBlock) {
    onChange(blocks.map((item, position) => (position === index ? block : item)))
  }

  function move(index: number, offset: number) {
    const target = index + offset
    if (target < 0 || target >= blocks.length) return
    const next = [...blocks]
    ;[next[index], next[target]] = [next[target], next[index]]
    onChange(next)
  }

  function addText() {
    const role: TextBlockRole = artifactType === 'WORKED_EXAMPLE' ? 'COMMON_MISTAKE' : 'EXPLANATION'
    const block: TextBlock = { kind: 'TEXT', block_id: provisionalId(), role, text: '' }
    // La pregunta va siempre al final: un texto nuevo se agrega antes de ella.
    const questionAt = blocks.findIndex((item) => item.kind === 'QUESTION')
    const at = questionAt >= 0 ? questionAt : blocks.length
    onChange([...blocks.slice(0, at), block, ...blocks.slice(at)])
  }

  return (
    <div className="stack">
      {blocks.map((block, index) => {
        const label = blockLabel(block)
        const keepsFile = block.kind === 'MEDIA' && Boolean(block.asset)
        return (
          <section key={block.block_id ?? index} className="block-editor" aria-label={`Parte ${index + 1}: ${label}`}>
            <div className="row row--between">
              <strong>
                {index + 1}. {label}
              </strong>
              <div className="row" style={{ gap: 4 }}>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  aria-label={`Subir la parte ${index + 1}`}
                  disabled={disabled || index === 0}
                  onClick={() => move(index, -1)}
                >
                  ↑
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  aria-label={`Bajar la parte ${index + 1}`}
                  disabled={disabled || index === blocks.length - 1}
                  onClick={() => move(index, 1)}
                >
                  ↓
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  aria-label={`Quitar la parte ${index + 1}`}
                  title={keepsFile ? 'Esta parte tiene una imagen; no se puede quitar desde aquí.' : undefined}
                  disabled={disabled || keepsFile || blocks.length <= 1}
                  onClick={() => onChange(blocks.filter((_, position) => position !== index))}
                >
                  Quitar
                </button>
              </div>
            </div>
            {renderBody(block, index)}
          </section>
        )
      })}
      <div className="row">
        <button type="button" className="btn btn--sm" disabled={disabled || blocks.length >= MAX_BLOCKS} onClick={addText}>
          Agregar texto
        </button>
      </div>
    </div>
  )

  function renderBody(block: ArtifactBlock, index: number) {
    switch (block.kind) {
      case 'TEXT':
        return (
          <div className="stack stack--sm">
            <label className="field">
              <span className="field__label">Función</span>
              <select
                className="select"
                value={block.role}
                disabled={disabled}
                aria-label={`Función de la parte ${index + 1}`}
                onChange={(event) => replace(index, { ...block, role: event.target.value as TextBlockRole })}
              >
                {Object.entries(TEXT_ROLE_LABELS).map(([value, text]) => (
                  <option key={value} value={value}>
                    {text}
                  </option>
                ))}
              </select>
            </label>
            <textarea
              className="textarea"
              rows={4}
              value={block.text}
              disabled={disabled}
              aria-label={`Texto de la parte ${index + 1}`}
              aria-invalid={!block.text.trim()}
              onChange={(event) => replace(index, { ...block, text: event.target.value })}
            />
          </div>
        )
      case 'STEPS':
        return renderSteps(block, index)
      case 'VISUAL':
        if (block.spec?.kind === 'CARTESIAN_PLOT') return renderPlot(block, block.spec, index)
        return block.spec && KNOWN_VISUAL_KINDS.includes(block.spec.kind) ? (
          <div className="stack stack--sm">
            <VisualSpecView spec={block.spec} />
            <p className="field__hint">
              Los valores de esta parte no se editan a mano. Si no sirve, use «Rehacer esta parte» en la revisión.
            </p>
          </div>
        ) : (
          unknownNote()
        )
      case 'MEDIA':
        return (
          <p className="field__hint">
            {block.media_kind === 'VIDEO' ? 'Espacio para el video del recurso.' : 'Espacio para una imagen'}
            {block.asset ? ' (con archivo).' : ' (pendiente).'} Describe: {block.request.description}{' '}
            {block.media_kind === 'VIDEO'
              ? 'El video se sube desde la revisión del camino.'
              : 'La imagen se genera, se sube o se quita desde la revisión del camino.'}
          </p>
        )
      case 'QUESTION':
        return <p className="field__hint">La pregunta y sus opciones se editan en la pestaña «Evaluación».</p>
      default:
        return unknownNote()
    }
  }

  function renderSteps(block: StepsBlock, index: number) {
    const update = (changes: Partial<StepsBlock>) => replace(index, { ...block, ...changes })
    return (
      <div className="stack stack--sm">
        {block.steps.map((step, position) => {
          const set = (changes: Partial<typeof step>) =>
            update({ steps: block.steps.map((item, at) => (at === position ? { ...item, ...changes } : item)) })
          return (
            <div key={position} className="step-editor stack stack--sm">
              <div className="row">
                <input
                  className="input grow"
                  value={step.label}
                  disabled={disabled}
                  placeholder="Qué se logra en este paso"
                  aria-label={`Paso ${position + 1}: título`}
                  onChange={(event) => set({ label: event.target.value })}
                />
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  disabled={disabled || block.steps.length <= 1}
                  onClick={() => update({ steps: block.steps.filter((_, at) => at !== position) })}
                >
                  Quitar paso
                </button>
              </div>
              <textarea
                className="textarea"
                rows={2}
                value={step.text}
                disabled={disabled}
                placeholder="Qué se hace y por qué"
                aria-label={`Paso ${position + 1}: explicación`}
                onChange={(event) => set({ text: event.target.value })}
              />
              <input
                className="input"
                value={step.expression ?? ''}
                disabled={disabled}
                placeholder="Resultado del paso (opcional), p. ej. 3x = 15"
                aria-label={`Paso ${position + 1}: resultado`}
                onChange={(event) => set({ expression: event.target.value || null })}
              />
            </div>
          )
        })}
        <div className="row">
          <button
            type="button"
            className="btn btn--sm"
            disabled={disabled || block.steps.length >= MAX_STEPS}
            onClick={() => update({ steps: [...block.steps, { label: '', text: '', expression: null }] })}
          >
            Agregar paso
          </button>
        </div>
        <label className="field">
          <span className="field__label">Resultado final</span>
          <input
            className="input"
            value={block.final_answer ?? ''}
            disabled={disabled}
            aria-label="Resultado final"
            onChange={(event) => update({ final_answer: event.target.value || null })}
          />
        </label>
      </div>
    )
  }

  function renderPlot(block: VisualBlock, spec: CartesianPlotContent, index: number) {
    return (
      <div className="stack stack--sm">
        {spec.series.map((series, position) => {
          const set = (changes: Partial<typeof series>) =>
            replace(index, {
              ...block,
              spec: { ...spec, series: spec.series.map((item, at) => (at === position ? { ...item, ...changes } : item)) },
            })
          return (
            <div key={position} className="row">
              <span className="grow">{series.label}</span>
              <label className="field">
                <span className="field__label">Pendiente</span>
                <input
                  className="input"
                  type="number"
                  step="any"
                  value={Number.isFinite(series.slope) ? series.slope : ''}
                  disabled={disabled}
                  aria-label={`Pendiente de «${series.label}»`}
                  onChange={(event) => set({ slope: event.target.value === '' ? Number.NaN : Number(event.target.value) })}
                />
              </label>
              <label className="field">
                <span className="field__label">Intersección</span>
                <input
                  className="input"
                  type="number"
                  step="any"
                  value={Number.isFinite(series.intercept) ? series.intercept : ''}
                  disabled={disabled}
                  aria-label={`Intersección de «${series.label}»`}
                  onChange={(event) =>
                    set({ intercept: event.target.value === '' ? Number.NaN : Number(event.target.value) })
                  }
                />
              </label>
            </div>
          )
        })}
        {spec.series.every((series) => Number.isFinite(series.slope) && Number.isFinite(series.intercept)) ? (
          <CartesianPlot content={spec} />
        ) : (
          <p className="field__hint">Escriba la pendiente y la intersección para ver la gráfica.</p>
        )}
        <p className="field__hint">
          Los controles de la gráfica son solo de vista previa; lo que se guarda son la pendiente y la intersección de
          arriba.
        </p>
      </div>
    )
  }
}

function unknownNote() {
  return <p className="field__hint">Esta parte no se puede editar en esta versión del portal; se conserva tal cual.</p>
}

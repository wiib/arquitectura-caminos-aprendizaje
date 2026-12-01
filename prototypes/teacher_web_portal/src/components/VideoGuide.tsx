import { useState } from 'react'

import type { VideoProductionBrief } from '../api/types'

/** Botón que copia texto al portapapeles y confirma visualmente (D-09: prompts copiables). */
export function CopyButton({ text, label = 'Copiar' }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  return (
    <button type="button" className="btn btn--sm" onClick={() => void copy()} title={text}>
      {copied ? 'Copiado ✓' : label}
    </button>
  )
}

function BulletList({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null
  return (
    <div>
      <h3>{title}</h3>
      <ul className="stack stack--sm" style={{ paddingLeft: 18, marginTop: 'var(--space-2)' }}>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  )
}

export interface VideoGuideBodyProps {
  brief: VideoProductionBrief
  mediaAttached: boolean
}

/** Guía de producción manual de video: escenas, prompts copiables, pasos y checklist (D-09, RF-24). */
export function VideoGuideBody({ brief, mediaAttached }: VideoGuideBodyProps) {
  return (
    <div className="stack stack--lg">
      <p className="muted">
        Guion y prompts para producir el video: el sistema no genera el video. Copie cada prompt en su herramienta de
        video, arme las escenas y suba el resultado como video final.
      </p>
      <div className="summary-grid">
        <div>
          <h4>Objetivo</h4>
          <p>{brief.learning_objective}</p>
        </div>
        <div>
          <h4>Público</h4>
          <p>{brief.target_audience}</p>
        </div>
        <div>
          <h4>Duración total</h4>
          <p>{brief.total_duration_seconds} segundos</p>
        </div>
        <div>
          <h4>Herramienta sugerida</h4>
          <p>{brief.recommended_tool}</p>
        </div>
      </div>

      <div className={`callout ${mediaAttached ? 'callout--info' : 'callout--warn'}`}>
        {mediaAttached
          ? 'Este recurso ya tiene un video final subido por usted. Puede reemplazarlo cuando quiera.'
          : 'Aún no ha subido el video final. La aprobación del camino queda bloqueada hasta que lo haga.'}
      </div>

      <div>
        <h3>Guion por escenas</h3>
        <p className="muted">{brief.script_summary}</p>
        <div className="table-wrap" style={{ marginTop: 'var(--space-3)' }}>
          <table className="table">
            <thead>
              <tr>
                <th>#</th>
                <th>Duración</th>
                <th>Narración</th>
                <th>Plano / visual</th>
                <th>Prompt de generación</th>
              </tr>
            </thead>
            <tbody>
              {brief.scenes.map((scene) => (
                <tr key={scene.scene_number}>
                  <td>{scene.scene_number}</td>
                  <td>{scene.duration_seconds}s</td>
                  <td>
                    {scene.narration}
                    {scene.on_screen_text ? (
                      <div className="faint" style={{ fontSize: 12, marginTop: 4 }}>
                        En pantalla: {scene.on_screen_text}
                      </div>
                    ) : null}
                  </td>
                  <td className="muted">{scene.visual_description}</td>
                  <td>
                    <div className="stack stack--sm">
                      <code className="mono guide-prompt">{scene.generation_prompt}</code>
                      <CopyButton text={scene.generation_prompt} label="Copiar prompt" />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <BulletList title="Pasos de producción" items={brief.production_steps} />
      <BulletList title="Recomendaciones técnicas" items={brief.technical_recommendations} />
      <BulletList title="Cómo subir el video final" items={[brief.upload_instructions]} />

      <div>
        <h3>Lista de verificación antes de publicar</h3>
        <ul className="checklist">
          {brief.review_checklist.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>
    </div>
  )
}

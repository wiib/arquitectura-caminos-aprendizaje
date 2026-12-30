import { useEffect, useState } from 'react'

import type { ArtifactBlock, AssessmentRubric, EducationalArtifact, LearningNode } from '../api/types'
import { CartesianPlot } from './CartesianPlot'
import { BloomPill, OriginBadge } from './Chip'
import { KNOWN_VISUAL_KINDS, VisualSpecView } from './VisualFigures'
import { NODE_TYPE_META, artifactTypeLabel, blockLabel } from '../domain/catalog'
import { feedbackPreview, interpolateTemplate } from '../utils/feedbackPreview'

export interface PhonePreviewProps {
  node: LearningNode
  artifact: EducationalArtifact
  /**
   * Si se indica, cada parte del recurso (bloque, ADR-014) muestra «Rehacer esta parte». Es una acción
   * del docente: el estudiante nunca la ve.
   */
  onRegenerateBlock?: (block: ArtifactBlock) => void
  /**
   * Imágenes de los espacios MEDIA por `asset_id` (ADR-015): URL local del archivo y si sigue por revisar.
   * Una imagen por revisar no se dibuja, porque el estudiante solo recibe las aceptadas.
   */
  images?: Record<string, PreviewImage>
  /** URL local del video final que subió el docente (ADR-021). Con ella, la lección de video se reproduce. */
  videoUrl?: string | null
}

export interface PreviewImage {
  url?: string
  pending: boolean
  /** Imagen subida por el docente: nunca se sobrescribe, así que su espacio no se puede rehacer (ADR-015 §7). */
  teacherFile: boolean
}

/** Vista previa del artefacto tal como lo verá el estudiante en la aplicación móvil (D-07). */
export function PhonePreview({ node, artifact, onRegenerateBlock, images, videoUrl }: PhonePreviewProps) {
  const [revealedHints, setRevealedHints] = useState(0)
  const [selectedOptionId, setSelectedOptionId] = useState<string | null>(null)

  useEffect(() => {
    setRevealedHints(0)
    setSelectedOptionId(null)
  }, [artifact.artifact_id])

  const payload = artifact.content_payload
  const blocks = payload.blocks ?? []
  const rubric = payload.assessment_rubric ?? null
  const hints = payload.hints.slice(0, revealedHints)

  function renderVideo() {
    if (payload.media_material_id && videoUrl) {
      return (
        <figure className="phone__image">
          <video className="phone__player" src={videoUrl} controls preload="metadata" aria-label="Video del docente" />
        </figure>
      )
    }
    return (
      <div className="phone__video">
        <span aria-hidden>▶</span>
        <div>
          {payload.media_material_id
            ? 'Video del docente listo para ver'
            : payload.video_brief?.title ?? 'Guía de video pendiente de producción'}
        </div>
        {!payload.media_material_id && payload.video_brief ? (
          <p className="muted" style={{ fontSize: 12 }}>
            {payload.video_brief.script_summary}
          </p>
        ) : null}
      </div>
    )
  }

  function renderQuestion(question: AssessmentRubric) {
    const selectedOption = question.options.find((option) => option.option_id === selectedOptionId) ?? null
    return (
      <div className="stack stack--sm">
        <strong style={{ fontSize: 13 }}>{question.question_prompt}</strong>
        <div className="stack stack--sm">
          {question.options.map((option) => {
            const state =
              selectedOptionId === null
                ? ''
                : option.option_id === selectedOptionId
                  ? option.is_correct
                    ? ' phone__option--correct'
                    : ' phone__option--wrong'
                  : option.is_correct && selectedOptionId !== null
                    ? ' phone__option--correct'
                    : ''
            return (
              <button
                key={option.option_id}
                type="button"
                className={`phone__option${state}`}
                onClick={() => setSelectedOptionId(option.option_id)}
              >
                {option.text}
              </button>
            )
          })}
        </div>

        {selectedOption ? (
          <div className={`phone__feedback${selectedOption.is_correct ? ' phone__feedback--ok' : ' phone__feedback--warn'}`}>
            <strong>{selectedOption.is_correct ? '¡Muy bien!' : 'Revisemos juntos'}</strong>
            <p>{feedbackPreview(artifact, node, selectedOption)}</p>
            {!selectedOption.is_correct && selectedOption.misconception_type ? (
              <span className="tag">error: {selectedOption.misconception_type}</span>
            ) : null}
          </div>
        ) : null}
      </div>
    )
  }

  function renderBlock(block: ArtifactBlock) {
    switch (block.kind) {
      case 'TEXT':
        return block.role === 'COMMON_MISTAKE' ? (
          <div className="phone__mistake">
            <strong>Error frecuente</strong>
            <p className="phone__text">{block.text}</p>
          </div>
        ) : (
          <p className={`phone__text${block.role === 'PROBLEM' ? ' phone__text--problem' : ''}`}>{block.text}</p>
        )
      case 'STEPS':
        return (
          <div className="stack stack--sm">
            <ol className="phone__steps">
              {block.steps.map((step, index) => (
                <li key={`${step.label}-${index}`}>
                  <strong>{step.label}</strong>
                  <p className="phone__text">{step.text}</p>
                  {step.expression ? <code className="phone__expression">{step.expression}</code> : null}
                </li>
              ))}
            </ol>
            {block.final_answer ? (
              <p className="phone__answer">
                <strong>Resultado:</strong> {block.final_answer}
              </p>
            ) : null}
          </div>
        )
      case 'VISUAL':
        return block.spec && KNOWN_VISUAL_KINDS.includes(block.spec.kind) ? <VisualSpecView spec={block.spec} /> : renderUnknown()
      case 'MEDIA': {
        if (block.media_kind === 'VIDEO') return renderVideo()
        const image = block.asset ? images?.[block.asset.asset_id] : undefined
        if (image?.url && !image.pending) {
          return (
            <figure className="phone__image">
              <img src={image.url} alt={block.accessibility.alt_text} />
            </figure>
          )
        }
        return (
          <figure className="phone__media" aria-label={block.accessibility.alt_text}>
            <span aria-hidden>🖼</span>
            <figcaption>
              {!block.asset
                ? 'Imagen pendiente: el docente la generará o la subirá.'
                : image?.pending
                  ? 'Imagen por revisar: el estudiante la verá cuando usted la acepte.'
                  : 'Imagen del recurso'}
              <span className="muted">{block.request.description}</span>
            </figcaption>
          </figure>
        )
      }
      case 'QUESTION':
        return renderQuestion(block.rubric)
      default:
        return renderUnknown()
    }
  }

  return (
    <div className="phone">
      <div className="phone__notch" aria-hidden />
      <div className="phone__screen">
        <header className="phone__header">
          <span className="phone__breadcrumb">{NODE_TYPE_META[node.node_type].label}</span>
          <h3>{node.title}</h3>
          <div className="row" style={{ gap: 6 }}>
            <BloomPill level={node.bloom_level} />
            <span className="tag">{artifactTypeLabel(artifact.artifact_type)}</span>
          </div>
        </header>

        <div className="phone__body">
          {blocks.length > 0 ? (
            blocks.map((block, index) => {
              // Rehacer un espacio con imagen generada lo deja vacío; con imagen del docente (o desconocida) no se permite.
              const lockedFile =
                block.kind === 'MEDIA' && block.asset ? (images?.[block.asset.asset_id]?.teacherFile ?? true) : false
              const generatedFile = block.kind === 'MEDIA' && Boolean(block.asset) && !lockedFile
              return (
                <div key={block.block_id ?? index} className={onRegenerateBlock ? 'phone__block phone__block--editable' : 'phone__block'}>
                  {renderBlock(block)}
                  {onRegenerateBlock && block.block_id ? (
                    <button
                      type="button"
                      className="btn btn--sm phone__block-action"
                      disabled={lockedFile}
                      title={
                        lockedFile
                          ? 'Quite primero la imagen para rehacer esta parte.'
                          : generatedFile
                            ? 'Rehacer esta parte retira la imagen generada; el espacio quedará vacío.'
                            : `Rehacer solo «${blockLabel(block)}»; el resto del recurso no cambia.`
                      }
                      onClick={() => onRegenerateBlock(block)}
                    >
                      Rehacer esta parte
                    </button>
                  ) : null}
                </div>
              )
            })
          ) : artifact.artifact_type === 'VIDEO_LESSON' ? (
            renderVideo()
          ) : (
            <>
              <p className="phone__text">{payload.text_content}</p>
              {payload.rich_content ? <CartesianPlot content={payload.rich_content} /> : null}
            </>
          )}

          {blocks.length === 0 && rubric ? renderQuestion(rubric) : null}

          {payload.hints.length > 0 && !rubric ? (
            <div className="stack stack--sm">
              <strong style={{ fontSize: 13 }}>Pistas</strong>
              {hints.map((hint) => (
                <p key={hint} className="phone__hint">
                  {hint}
                </p>
              ))}
              {revealedHints < payload.hints.length ? (
                <button
                  type="button"
                  className="btn btn--sm"
                  onClick={() => setRevealedHints((value) => value + 1)}
                >
                  Ver una pista
                </button>
              ) : null}
            </div>
          ) : null}

          {payload.static_templates.length > 0 ? (
            <details className="phone__templates">
              <summary>Mensajes de retroalimentación de respaldo</summary>
              <ul>
                {payload.static_templates.map((template) => (
                  <li key={template.template_id}>
                    <span className="tag">{template.feedback_category}</span>
                    <p>
                      {interpolateTemplate(template, {
                        student_error: 'tu error al despejar',
                        rule: 'la propiedad de la igualdad',
                        guiding_question: 'qué operación inversa aplicar',
                        concept: node.title,
                      })}
                    </p>
                  </li>
                ))}
              </ul>
            </details>
          ) : null}
        </div>

        <footer className="phone__footer">
          <OriginBadge origin={artifact.origin} />
          <span className="faint" style={{ fontSize: 11 }}>
            Umbral de dominio {node.mastery_threshold}
          </span>
        </footer>
      </div>
    </div>
  )
}

/** Parte que esta versión del portal no sabe mostrar (ADR-014, decisión 7): aviso y se continúa. */
function renderUnknown() {
  return <p className="phone__placeholder">Este contenido no se puede mostrar en esta versión del portal.</p>
}

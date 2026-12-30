import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { api, ApiError } from '../api/client'
import type {
  ArtifactBlock,
  ArtifactType,
  AssessmentOption,
  AssessmentRubric,
  CurriculumSkill,
  EducationalArtifact,
  FeedbackCategory,
  LearningPathBundle,
  ReviewableDraft,
  StaticFeedbackTemplate,
} from '../api/types'
import { BlockEditor, blockEditorErrors } from '../components/BlockEditor'
import { CartesianPlot } from '../components/CartesianPlot'
import { OriginBadge, StatusChip } from '../components/Chip'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import { useToast } from '../components/Toast'
import { FEEDBACK_CATEGORY_OPTIONS, TEMPLATE_VARIABLES, artifactTypeLabel } from '../domain/catalog'
import { useDraft } from '../hooks/useDrafts'
import { isEditable } from '../utils/draftActions'
import { interpolateTemplate } from '../utils/feedbackPreview'
import { extractVariables, validateTemplate } from '../utils/templateValidation'

type EditorTab = 'contenido' | 'evaluacion' | 'retroalimentacion'

interface EditorForm {
  textContent: string
  hints: string[]
  questionPrompt: string
  options: AssessmentOption[]
  templates: StaticFeedbackTemplate[]
  /** Partes del recurso (ADR-014); `null` si el recurso usa solo `text_content`. */
  blocks: ArtifactBlock[] | null
}

const MIN_TEXT_CONTENT = 10
const MIN_QUESTION = 5

function newId(prefix: string): string {
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`
}

function toForm(artifact: EducationalArtifact): EditorForm {
  const blocks = artifact.content_payload.blocks?.length ? structuredClone(artifact.content_payload.blocks) : null
  // Con partes, la pregunta vive en su parte; la rúbrica del recurso se deriva de ella.
  const question = blocks?.find((block) => block.kind === 'QUESTION')
  const rubric = question?.kind === 'QUESTION' ? question.rubric : artifact.content_payload.assessment_rubric
  return {
    textContent: artifact.content_payload.text_content,
    hints: [...artifact.content_payload.hints],
    questionPrompt: rubric?.question_prompt ?? '',
    options: rubric ? rubric.options.map((option) => ({ ...option })) : [],
    templates: artifact.content_payload.static_templates.map((template) => ({ ...template })),
    blocks,
  }
}

const DEFAULT_REMEDIATION_TEMPLATE =
  'Parece que cometiste este error: {student_error}. Recuerda que {rule}. Intenta responder de nuevo pensando en: {guiding_question}.'

/** Datos de ejemplo para la vista previa interpolada de las plantillas (D-08). */
const EXAMPLE_TEMPLATE_VALUES: Record<string, string> = {
  student_error: 'dividiste antes de restar en ambos lados',
  rule: 'la propiedad de la igualdad',
  guiding_question: 'qué operación inversa deja sola a la incógnita',
  concept: 'ecuaciones de primer grado',
}

export function ArtifactEditorScreen() {
  const { draftId, artifactId } = useParams<{ draftId: string; artifactId: string }>()
  const toast = useToast()
  const { draft, loading, error, setDraft } = useDraft(draftId)

  const [tab, setTab] = useState<EditorTab>('contenido')
  const [form, setForm] = useState<EditorForm | null>(null)
  const [saving, setSaving] = useState(false)
  const [skill, setSkill] = useState<CurriculumSkill | null>(null)

  const artifact = useMemo(
    () =>
      draft?.bundle.nodes.flatMap((node) => node.artifacts).find((item) => item.artifact_id === artifactId) ?? null,
    [draft, artifactId],
  )
  const node = useMemo(
    () => draft?.bundle.nodes.find((item) => item.artifacts.some((art) => art.artifact_id === artifactId)) ?? null,
    [draft, artifactId],
  )

  useEffect(() => {
    if (artifact) setForm(toForm(artifact))
  }, [artifact])

  useEffect(() => {
    const reference = draft?.bundle.curriculum_metadata.rag_source_references[0]
    if (!reference) return
    let cancelled = false
    api
      .getSkill(reference)
      .then((result) => {
        if (!cancelled) setSkill(result)
      })
      .catch(() => {
        if (!cancelled) setSkill(null)
      })
    return () => {
      cancelled = true
    }
  }, [draft])

  const editable = draft ? isEditable(draft.status) : false

  const validation = useMemo(() => validateForm(form, artifact?.artifact_type), [form, artifact])
  const hasQuestionBlock = form?.blocks?.some((block) => block.kind === 'QUESTION') ?? false

  async function handleSave() {
    if (!draft || !artifact || !node || !form || !validation.valid) return
    setSaving(true)
    try {
      const rubric: AssessmentRubric | null =
        form.options.length > 0 || form.questionPrompt.trim().length > 0
          ? {
              question_prompt: form.questionPrompt.trim(),
              options: form.options.map((option) => ({
                ...option,
                text: option.text.trim(),
                pedagogical_explanation: option.pedagogical_explanation.trim(),
                misconception_type: option.is_correct ? null : option.misconception_type?.trim() || null,
              })),
            }
          : null
      // Con partes, el servidor vuelve a derivar el texto y la rúbrica y asigna la identidad de las nuevas.
      const blocks = form.blocks?.map((block) =>
        block.kind === 'QUESTION' && rubric
          ? { ...block, rubric }
          : block.kind === 'TEXT'
            ? { ...block, text: block.text.trim() }
            : block,
      )
      const updatedArtifact: EducationalArtifact = {
        ...artifact,
        origin: 'TEACHER_EDITED',
        content_payload: {
          ...artifact.content_payload,
          text_content: blocks ? artifact.content_payload.text_content : form.textContent.trim(),
          hints: form.hints.map((hint) => hint.trim()).filter(Boolean),
          assessment_rubric: blocks && !hasQuestionBlock ? artifact.content_payload.assessment_rubric ?? null : rubric,
          ...(blocks ? { blocks } : {}),
          static_templates: form.templates.map((template) => ({
            ...template,
            raw_template_text: template.raw_template_text.trim(),
            variables: extractVariables(template.raw_template_text),
          })),
        },
      }

      const bundle: LearningPathBundle = {
        ...draft.bundle,
        nodes: draft.bundle.nodes.map((item) =>
          item.node_id === node.node_id
            ? {
                ...item,
                artifacts: item.artifacts.map((art) =>
                  art.artifact_id === artifact.artifact_id ? updatedArtifact : art,
                ),
              }
            : item,
        ),
      }

      const updated: ReviewableDraft = await api.updateBundle(draft.draft_id, bundle)
      setDraft(updated)
      toast.ok('Cambios guardados', 'El camino volvió a quedar pendiente de su revisión.')
    } catch (caught) {
      const apiError = caught as ApiError
      toast.error('No se pudieron guardar los cambios', apiError.message, apiError.reasons)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingBlock message="Cargando el recurso…" />
  if (error) {
    const apiError = error as ApiError
    if (apiError.status === 403) {
      return (
        <EmptyState
          title="Este borrador no está asignado a su cuenta"
          message="Pida al coordinador que le asigne la revisión o vuelva a su bandeja."
          action={
            <Link to="/borradores" className="btn btn--primary">
              Volver a la bandeja
            </Link>
          }
        />
      )
    }
    return <ErrorNotice message={error.message} />
  }
  if (!draft || !artifact || !node || !form) {
    return (
      <EmptyState
        title="Recurso no encontrado"
        message="El recurso solicitado no existe en este camino."
        action={
          draftId ? (
            <Link to={`/borradores/${draftId}`} className="btn">
              Volver al revisor
            </Link>
          ) : null
        }
      />
    )
  }

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <div className="row" style={{ gap: 'var(--space-2)' }}>
            <h1>Editar {artifactTypeLabel(artifact.artifact_type)}</h1>
            <OriginBadge origin={artifact.origin} />
            <StatusChip status={draft.status} />
          </div>
          <p>
            Nodo «{node.title}» · {draft.bundle.curriculum_metadata.title}
          </p>
        </div>
        <div className="row">
          <Link to={`/borradores/${draft.draft_id}`} className="btn btn--ghost">
            Volver al revisor
          </Link>
          <button
            type="button"
            className="btn btn--primary"
            onClick={() => void handleSave()}
            disabled={!editable || saving || !validation.valid}
          >
            {saving ? <span className="spinner" aria-hidden /> : null}
            Guardar cambios
          </button>
        </div>
      </div>

      {!editable ? (
        <div className="callout callout--warn">
          Este camino está <strong>{draft.status === 'APPROVED' ? 'aprobado' : 'cerrado'}</strong> y ya no admite
          ediciones. Genere una nueva versión desde el revisor si necesita cambios.
        </div>
      ) : null}

      {!validation.valid ? (
        <ErrorNotice title="Revise los siguientes puntos antes de guardar" reasons={validation.errors} />
      ) : null}

      <div className="tabs">
        <button type="button" className={`tab${tab === 'contenido' ? ' tab--active' : ''}`} onClick={() => setTab('contenido')}>
          Contenido
        </button>
        <button type="button" className={`tab${tab === 'evaluacion' ? ' tab--active' : ''}`} onClick={() => setTab('evaluacion')}>
          Evaluación
        </button>
        <button
          type="button"
          className={`tab${tab === 'retroalimentacion' ? ' tab--active' : ''}`}
          onClick={() => setTab('retroalimentacion')}
        >
          Retroalimentación
        </button>
      </div>

      {tab === 'contenido' ? (
        <div className="card">
          <div className="card__body stack">
            {artifact.content_payload.rich_content ? (
              <div className="stack stack--sm">
                <h3>Visualización interactiva</h3>
                <CartesianPlot content={artifact.content_payload.rich_content} />
                <p className="field__hint">
                  La visualización se revisa aquí; para cambiarla, edita el texto o solicita una regeneración.
                </p>
              </div>
            ) : null}
            {form.blocks ? (
              <div className="stack stack--sm">
                <h3>Partes del recurso</h3>
                <p className="field__hint">
                  El estudiante ve las partes en este orden. Puede cambiar su texto, moverlas, quitarlas o agregar textos.
                </p>
                <BlockEditor
                  artifactType={artifact.artifact_type}
                  blocks={form.blocks}
                  disabled={!editable}
                  onChange={(blocks) => setForm({ ...form, blocks })}
                />
              </div>
            ) : (
              <div className="field">
                <label htmlFor="text-content">Contenido del recurso</label>
                <textarea
                  id="text-content"
                  className="textarea"
                  rows={10}
                  value={form.textContent}
                  onChange={(event) => setForm({ ...form, textContent: event.target.value })}
                  aria-invalid={form.textContent.trim().length < MIN_TEXT_CONTENT}
                />
                <span className={form.textContent.trim().length < MIN_TEXT_CONTENT ? 'field__error' : 'field__hint'}>
                  Mínimo {MIN_TEXT_CONTENT} caracteres. Escriba con sus palabras, en un lenguaje claro para sus
                  estudiantes.
                </span>
              </div>
            )}

            <div className="field">
              <span className="field__label">Pistas graduadas (opcional)</span>
              <p className="field__hint">
                Se muestran una a una cuando el estudiante pide ayuda. Deje una idea por pista.
              </p>
              <div className="stack stack--sm">
                {form.hints.map((hint, index) => (
                  <div key={index} className="row">
                    <input
                      className="input grow"
                      value={hint}
                      onChange={(event) => {
                        const hints = [...form.hints]
                        hints[index] = event.target.value
                        setForm({ ...form, hints })
                      }}
                      placeholder={`Pista ${index + 1}`}
                      aria-label={`Pista ${index + 1}`}
                    />
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      onClick={() => setForm({ ...form, hints: form.hints.filter((_, position) => position !== index) })}
                    >
                      Quitar
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  className="btn btn--sm"
                  onClick={() => setForm({ ...form, hints: [...form.hints, ''] })}
                  disabled={form.hints.length >= 6}
                >
                  Agregar pista
                </button>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {tab === 'evaluacion' && form.blocks && !hasQuestionBlock ? (
        <div className="card">
          <div className="card__body">
            <p className="field__hint">Este recurso no lleva pregunta.</p>
          </div>
        </div>
      ) : null}

      {tab === 'evaluacion' && (!form.blocks || hasQuestionBlock) ? (
        <div className="card">
          <div className="card__body stack">
            <div className="field">
              <label htmlFor="question-prompt">Pregunta o desafío</label>
              <textarea
                id="question-prompt"
                className="textarea"
                rows={3}
                value={form.questionPrompt}
                onChange={(event) => setForm({ ...form, questionPrompt: event.target.value })}
                placeholder="Ej.: ¿Cuál es el valor de x en la ecuación 3x + 5 = 20?"
              />
              <span className="field__hint">
                Si deja la pregunta y las opciones vacías, este recurso funcionará como práctica abierta sin evaluación.
              </span>
            </div>

            <div className="stack stack--sm">
              {form.options.map((option, index) => (
                <div key={option.option_id} className="option-editor">
                  <div className="row">
                    <label className="radio">
                      <input
                        type="radio"
                        name="correct-option"
                        checked={option.is_correct}
                        onChange={() =>
                          setForm({
                            ...form,
                            options: form.options.map((item) => ({ ...item, is_correct: item.option_id === option.option_id })),
                          })
                        }
                      />
                      <span>Correcta</span>
                    </label>
                    <input
                      className="input grow"
                      value={option.text}
                      onChange={(event) => updateOption(form, setForm, index, { text: event.target.value })}
                      placeholder={`Opción ${index + 1}`}
                      aria-label={`Opción ${index + 1}`}
                    />
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      onClick={() =>
                        setForm({ ...form, options: form.options.filter((item) => item.option_id !== option.option_id) })
                      }
                      disabled={form.options.length <= 2}
                    >
                      Quitar
                    </button>
                  </div>
                  <input
                    className="input"
                    value={option.pedagogical_explanation}
                    onChange={(event) => updateOption(form, setForm, index, { pedagogical_explanation: event.target.value })}
                    placeholder="¿Por qué es correcta o en qué se equivoca el estudiante?"
                    aria-label={`Retroalimentación de la opción ${index + 1}`}
                  />
                  {!option.is_correct ? (
                    <input
                      className="input"
                      value={option.misconception_type ?? ''}
                      onChange={(event) => updateOption(form, setForm, index, { misconception_type: event.target.value })}
                      placeholder="Error conceptual asociado (opcional)"
                      aria-label={`Error conceptual de la opción ${index + 1}`}
                      list="misconception-suggestions"
                    />
                  ) : null}
                </div>
              ))}
              <datalist id="misconception-suggestions">
                {(skill?.documented_misconceptions ?? []).map((misconception) => (
                  <option key={misconception.type} value={misconception.type}>
                    {misconception.description}
                  </option>
                ))}
              </datalist>
              <button
                type="button"
                className="btn btn--sm"
                onClick={() =>
                  setForm({
                    ...form,
                    options: [
                      ...form.options,
                      {
                        option_id: newId('opt'),
                        text: '',
                        is_correct: false,
                        pedagogical_explanation: '',
                        misconception_type: null,
                      },
                    ],
                  })
                }
                disabled={form.options.length >= 5}
              >
                Agregar opción
              </button>
            </div>

            {form.options.length > 0 && !form.options.some((option) => option.is_correct) ? (
              <div className="callout callout--warn">Marque una opción como correcta.</div>
            ) : null}
          </div>
        </div>
      ) : null}

      {tab === 'retroalimentacion' ? (
        <div className="card">
          <div className="card__body stack">
            <p className="callout">
              Estos mensajes se usan cuando el estudiante no tiene conexión. Escriba entre 15 y 60 palabras y use los
              marcadores para personalizar el mensaje.
            </p>

            {skill && skill.documented_misconceptions.length > 0 ? (
              <div className="field">
                <span className="field__label">Errores frecuentes documentados para esta destreza</span>
                <div className="row">
                  {skill.documented_misconceptions.map((misconception) => (
                    <button
                      key={misconception.type}
                      type="button"
                      className="btn btn--sm"
                      title={misconception.description}
                      onClick={() => setForm({ ...form, templates: [...form.templates, buildTemplateFromMisconception(misconception.type)] })}
                    >
                      + Usar «{misconception.type}»
                    </button>
                  ))}
                </div>
              </div>
            ) : null}

            <div className="stack">
              {form.templates.map((template, index) => {
                const result = validateTemplate(template.raw_template_text)
                return (
                  <div key={template.template_id} className="template-editor">
                    <div className="row row--between">
                      <label className="field grow">
                        <span className="field__label">Categoría</span>
                        <select
                          className="select"
                          value={template.feedback_category}
                          onChange={(event) =>
                            setForm({
                              ...form,
                              templates: form.templates.map((item, position) =>
                                position === index
                                  ? { ...item, feedback_category: event.target.value as FeedbackCategory }
                                  : item,
                              ),
                            })
                          }
                        >
                          {FEEDBACK_CATEGORY_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </label>
                      <button
                        type="button"
                        className="btn btn--ghost btn--sm"
                        onClick={() =>
                          setForm({ ...form, templates: form.templates.filter((_, position) => position !== index) })
                        }
                      >
                        Quitar
                      </button>
                    </div>
                    <textarea
                      className="textarea"
                      rows={3}
                      value={template.raw_template_text}
                      onChange={(event) =>
                        setForm({
                          ...form,
                          templates: form.templates.map((item, position) =>
                            position === index ? { ...item, raw_template_text: event.target.value } : item,
                          ),
                        })
                      }
                      aria-invalid={!result.valid}
                      aria-label={`Plantilla ${index + 1}`}
                    />
                    <div className="row" style={{ gap: 4 }}>
                      {TEMPLATE_VARIABLES.map((variable) => (
                        <button
                          key={variable.name}
                          type="button"
                          className="chip chip--info"
                          title={`Insertar ${variable.description}`}
                          onClick={() =>
                            setForm({
                              ...form,
                              templates: form.templates.map((item, position) =>
                                position === index
                                  ? { ...item, raw_template_text: `${item.raw_template_text}{${variable.name}}` }
                                  : item,
                              ),
                            })
                          }
                        >
                          {`{${variable.name}}`}
                        </button>
                      ))}
                    </div>
                    <div className="callout">
                      <span className="faint" style={{ fontSize: 12 }}>
                        Vista previa con datos de ejemplo:
                      </span>
                      <p>{interpolateTemplate(template, EXAMPLE_TEMPLATE_VALUES)}</p>
                    </div>
                    <div className="row row--between">
                      <span className={result.valid ? 'field__hint' : 'field__error'}>
                        {result.wordCount} palabras
                        {result.valid ? '' : ` · ${result.errors[0]}`}
                      </span>
                      <span className="faint" style={{ fontSize: 12 }}>
                        {result.variables.length > 0 ? result.variables.map((name) => `{${name}}`).join(' ') : 'sin marcadores'}
                      </span>
                    </div>
                    {result.warnings.length > 0 ? <span className="field__hint">{result.warnings[0]}</span> : null}
                  </div>
                )
              })}

              <div className="row">
                <button
                  type="button"
                  className="btn btn--sm"
                  onClick={() =>
                    setForm({
                      ...form,
                      templates: [...form.templates, buildEmptyTemplate('GENERAL_ENCOURAGEMENT')],
                    })
                  }
                >
                  Agregar mensaje
                </button>
              </div>
            </div>

            <details className="callout">
              <summary>Marcadores disponibles</summary>
              <ul style={{ paddingLeft: 18, marginTop: 'var(--space-2)' }}>
                {TEMPLATE_VARIABLES.map((variable) => (
                  <li key={variable.name}>
                    <code className="mono">{`{${variable.name}}`}</code> — {variable.description}
                  </li>
                ))}
              </ul>
            </details>
          </div>
        </div>
      ) : null}
    </div>
  )
}

function updateOption(
  form: EditorForm,
  setForm: (form: EditorForm) => void,
  index: number,
  changes: Partial<AssessmentOption>,
): void {
  setForm({
    ...form,
    options: form.options.map((option, position) => (position === index ? { ...option, ...changes } : option)),
  })
}

function buildEmptyTemplate(category: FeedbackCategory): StaticFeedbackTemplate {
  return {
    template_id: newId('tpl'),
    feedback_category: category,
    raw_template_text: '',
    variables: [],
  }
}

function buildTemplateFromMisconception(misconceptionType: string): StaticFeedbackTemplate {
  return {
    template_id: newId('tpl'),
    feedback_category: 'MISCONCEPTION_REMEDIATION',
    raw_template_text: `${DEFAULT_REMEDIATION_TEMPLATE} (Error frecuente: ${misconceptionType}.)`,
    variables: [],
  }
}

function validateForm(
  form: EditorForm | null,
  artifactType: ArtifactType | undefined,
): { valid: boolean; errors: string[] } {
  const errors: string[] = []
  if (!form) return { valid: false, errors: [] }

  if (form.blocks && artifactType) {
    errors.push(...blockEditorErrors(artifactType, form.blocks))
  } else if (form.textContent.trim().length < MIN_TEXT_CONTENT) {
    errors.push(`El contenido debe tener al menos ${MIN_TEXT_CONTENT} caracteres.`)
  }

  const hasRubric = form.questionPrompt.trim().length > 0 || form.options.length > 0
  if (form.blocks?.some((block) => block.kind === 'QUESTION') && !hasRubric) {
    errors.push('Escriba la pregunta y sus opciones en la pestaña «Evaluación».')
  }
  if (hasRubric) {
    if (form.questionPrompt.trim().length < MIN_QUESTION) {
      errors.push(`La pregunta debe tener al menos ${MIN_QUESTION} caracteres.`)
    }
    if (form.options.length < 2) {
      errors.push('La evaluación necesita al menos 2 opciones.')
    }
    if (!form.options.some((option) => option.is_correct)) {
      errors.push('Marque una opción como correcta.')
    }
    form.options.forEach((option, index) => {
      if (!option.text.trim()) errors.push(`La opción ${index + 1} está vacía.`)
      if (!option.pedagogical_explanation.trim()) {
        errors.push(`Falta la retroalimentación de la opción ${index + 1}.`)
      }
    })
  }

  form.templates.forEach((template, index) => {
    const result = validateTemplate(template.raw_template_text)
    if (!result.valid) errors.push(`Mensaje ${index + 1}: ${result.errors[0]}`)
  })

  return { valid: errors.length === 0, errors }
}

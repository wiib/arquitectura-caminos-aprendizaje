import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { api, ApiError } from '../api/client'
import type {
  ArtifactType,
  BloomLevel,
  CurriculumSkill,
  ReferenceMaterial,
  SubjectArea,
  TargetGradeLevel,
} from '../api/types'
import { ExistingPaths } from '../components/ExistingPaths'
import { ErrorNotice } from '../components/Feedback'
import { GENERATION_STAGES, GenerationProgress, SKELETON_STAGES } from '../components/GenerationProgress'
import { StepWizard } from '../components/StepWizard'
import { UploadDropzone } from '../components/UploadDropzone'
import { useToast } from '../components/Toast'
import { HELP } from '../domain/help'
import { InfoTip } from '../components/Tooltip'
import { FEATURES } from '../config/features'
import { ARTIFACT_TYPE_OPTIONS, BLOOM_OPTIONS, GRADE_OPTIONS, SUBJECT_OPTIONS } from '../domain/catalog'
import { ACCEPTED_REFERENCE_TYPES, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB } from '../domain/limits'
import { useSkills } from '../hooks/useSkills'
import { formatBytes } from '../utils/format'
import {
  DEFAULT_ONESHOT_MS,
  DEFAULT_SKELETON_MS,
  estimatePercent,
  recordDuration,
  remainingLabel,
  typicalDurationMs,
} from '../utils/progressEstimate'

const STEPS = [
  '¿Qué va a enseñar?',
  '¿Qué deben lograr?',
  '¿Tiene material propio?',
  'Revisar y generar',
]

const STORAGE_KEY = 'teacher_portal.wizard'

interface WizardState {
  subject: SubjectArea
  gradeLevel: TargetGradeLevel
  skill: CurriculumSkill | null
  objective: string
  bloom: BloomLevel
  references: ReferenceMaterial[]
  artifactTypes: ArtifactType[]
  reviewerInput: string
}

const INITIAL_STATE: WizardState = {
  subject: 'MATHEMATICS',
  gradeLevel: 'EGB_SUPERIOR_9NO',
  skill: null,
  objective: '',
  bloom: 'APPLY',
  references: [],
  artifactTypes: ['THEORETICAL_EXPLANATION', 'CONTEXTUAL_ANALOGY', 'WORKED_EXAMPLE', 'FORMATIVE_ASSESSMENT'],
  reviewerInput: '',
}

function loadState(): WizardState {
  try {
    const raw = globalThis.sessionStorage?.getItem(STORAGE_KEY)
    if (!raw) return INITIAL_STATE
    return { ...INITIAL_STATE, ...(JSON.parse(raw) as Partial<WizardState>) }
  } catch {
    return INITIAL_STATE
  }
}

function saveState(state: WizardState): void {
  try {
    globalThis.sessionStorage?.setItem(STORAGE_KEY, JSON.stringify(state))
  } catch {
    /* ignore */
  }
}

function clearState(): void {
  try {
    globalThis.sessionStorage?.removeItem(STORAGE_KEY)
  } catch {
    /* ignore */
  }
}

function parseReviewers(input: string): string[] {
  return input
    .split(/[,\n;]/)
    .map((value) => value.trim())
    .filter(Boolean)
}

export function WizardScreen() {
  const navigate = useNavigate()
  const toast = useToast()
  const skeletonMode = FEATURES.skeletonFirst
  const stages = skeletonMode ? SKELETON_STAGES : GENERATION_STAGES

  const [form, setForm] = useState<WizardState>(loadState)
  const [step, setStep] = useState(0)
  const [query, setQuery] = useState('')
  const [uploading, setUploading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [startedAt, setStartedAt] = useState<number | null>(null)
  const [now, setNow] = useState(() => Date.now())
  const [generationError, setGenerationError] = useState<{ message: string; reasons: string[] } | null>(null)

  const { skills, loading: skillsLoading, error: skillsError } = useSkills({
    subject: form.subject,
    gradeLevel: form.gradeLevel,
    query,
  })

  useEffect(() => {
    saveState(form)
  }, [form])

  const patch = (changes: Partial<WizardState>) => setForm((prev) => ({ ...prev, ...changes }))

  const objectiveValid = form.objective.trim().length >= 10
  const canContinue = step === 0 ? true : step === 1 ? objectiveValid : true
  const canGenerate = objectiveValid && !generating

  async function handleFiles(files: File[]) {
    setUploading(true)
    try {
      for (const file of files) {
        if (file.size > MAX_UPLOAD_BYTES) {
          toast.error('El archivo es demasiado grande', `${file.name} supera el máximo de ${MAX_UPLOAD_MB} MB.`)
          continue
        }
        try {
          const material = await api.uploadMaterial({ file, role: 'REFERENCE' })
          setForm((prev) => ({ ...prev, references: [...prev.references, material] }))
          toast.ok('Material agregado', `${file.name} orientará la generación.`)
        } catch (caught) {
          toast.error('No se pudo subir el material', (caught as ApiError).message)
        }
      }
    } finally {
      setUploading(false)
    }
  }

  async function handleGenerate() {
    if (!canGenerate) return
    setGenerationError(null)
    setGenerating(true)
    const started = Date.now()
    setStartedAt(started)
    setNow(started)
    // El avance se estima con el reloj; el servidor no informa un avance parcial del esqueleto (FR-D5).
    const timer = window.setInterval(() => setNow(Date.now()), 500)
    try {
      const payload = {
        subject: form.subject,
        grade_level: form.gradeLevel,
        learning_objective: form.objective.trim(),
        bloom_target: form.bloom,
        reference_material_ids: form.references.map((material) => material.material_id),
        reviewer_ids: parseReviewers(form.reviewerInput),
        requested_artifact_types: form.artifactTypes,
        // La destreza queda registrada para encontrar después los caminos de una destreza (ADR-019).
        curriculum_standard_code: form.skill?.curriculum_standard_code ?? null,
      }
      if (skeletonMode) {
        const response = await api.createPlan({ ...payload, model_preference: null })
        recordDuration('esqueleto', Date.now() - started)
        clearState()
        toast.ok('Estructura generada', 'Revise la secuencia antes de generar el contenido.')
        navigate(`/planes/${response.plan_id}`)
      } else {
        const response = await api.generateLearningPath(payload)
        recordDuration('camino', Date.now() - started)
        clearState()
        toast.ok('Camino generado', 'Ábralo para revisarlo antes de publicarlo.')
        navigate(`/borradores/${response.draft_id}`)
      }
    } catch (caught) {
      const error = caught as ApiError
      setGenerationError({ message: error.message, reasons: error.reasons })
      setGenerating(false)
    } finally {
      window.clearInterval(timer)
    }
  }

  // Avance estimado (FR-D5): etapas y porcentaje salen del tiempo transcurrido frente a la duración típica.
  const typicalMs = skeletonMode
    ? typicalDurationMs('esqueleto', DEFAULT_SKELETON_MS)
    : typicalDurationMs('camino', DEFAULT_ONESHOT_MS)
  const elapsed = startedAt === null ? 0 : now - startedAt
  const percent = estimatePercent(elapsed, typicalMs)
  const stageIndex = percent < 25 ? 0 : percent < 75 ? 1 : 2

  if (generating) {
    return (
      <div className="stack stack--lg">
        <div className="page-header">
          <div>
            <h1>{skeletonMode ? 'Diseñando la estructura del camino' : 'Creando su camino de aprendizaje'}</h1>
            <p>
              {skeletonMode
                ? 'El sistema está proponiendo los nodos, recursos y conexiones. Aún no se redacta contenido.'
                : 'El sistema está redactando y verificando el material. Nada se publica sin su aprobación.'}
            </p>
          </div>
        </div>
        <GenerationProgress
          stageIndex={stageIndex}
          stages={stages}
          percent={percent}
          remaining={remainingLabel(typicalMs - elapsed)}
        />
      </div>
    )
  }

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <h1>{skeletonMode ? 'Crear estructura del camino' : 'Crear camino de aprendizaje'}</h1>
          <p>
            Cuatro pasos sencillos. Al final,{' '}
            {skeletonMode
              ? 'la estructura quedará pendiente de su revisión antes de generar contenido.'
              : 'el camino quedará pendiente de su revisión.'}
          </p>
        </div>
      </div>

      <StepWizard steps={STEPS} current={step} />

      {generationError ? (
        <ErrorNotice
          title="No se pudo completar la generación"
          message={generationError.message}
          reasons={generationError.reasons}
        />
      ) : null}

      <div className="card">
        <div className="card__body stack stack--lg">
          {step === 0 ? (
            <section className="stack">
              <h2>¿Qué va a enseñar?</h2>
              <div className="form-grid">
                <div className="field">
                  <label htmlFor="subject">Área</label>
                  <select
                    id="subject"
                    className="select"
                    value={form.subject}
                    onChange={(event) => patch({ subject: event.target.value as SubjectArea, skill: null })}
                  >
                    {SUBJECT_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="grade">Grado</label>
                  <select
                    id="grade"
                    className="select"
                    value={form.gradeLevel}
                    onChange={(event) => patch({ gradeLevel: event.target.value as TargetGradeLevel, skill: null })}
                  >
                    {GRADE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="field">
                <div className="field__label-row">
                  <label htmlFor="skill-query">Buscar la destreza del currículo oficial</label>
                  <InfoTip label="destreza" content={HELP.skill} />
                </div>
                <input
                  id="skill-query"
                  className="input"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder="Ej.: ecuaciones de primer grado, M.4.1.20"
                />
                <span className="field__hint">
                  Buscamos en las destrezas del MINEDUC para que el contenido quede anclado al currículo.
                </span>
              </div>

              {skillsError ? <ErrorNotice message={skillsError.message} /> : null}

              {skillsLoading ? <p className="muted">Buscando destrezas…</p> : null}

              {!skillsLoading && skills.length === 0 && !skillsError ? (
                <p className="callout">No hay destrezas indexadas para este filtro. Cambie el área o el grado.</p>
              ) : null}

              <div className="skill-list">
                {skills.map((skill) => {
                  const selected = form.skill?.fragment_id === skill.fragment_id
                  return (
                    <button
                      key={skill.fragment_id}
                      type="button"
                      className={`skill-card${selected ? ' skill-card--selected' : ''}`}
                      onClick={() => patch({ skill, objective: form.objective.trim() || skill.content_text })}
                      aria-pressed={selected}
                    >
                      <span className="skill-card__code mono">{skill.curriculum_standard_code}</span>
                      <span className="skill-card__topic">{skill.topic}</span>
                      <span className="skill-card__snippet">
                        {skill.content_text.length > 180 ? `${skill.content_text.slice(0, 180)}…` : skill.content_text}
                      </span>
                    </button>
                  )
                })}
              </div>

              {form.skill ? (
                <div className="callout callout--info">
                  <strong>Destreza seleccionada — {form.skill.curriculum_standard_code}</strong>
                  <p style={{ marginTop: 4 }}>{form.skill.content_text}</p>
                  {form.skill.documented_misconceptions.length > 0 ? (
                    <>
                      <p style={{ marginTop: 'var(--space-3)' }}>
                        <strong>Errores frecuentes documentados:</strong>
                      </p>
                      <ul style={{ paddingLeft: 18 }}>
                        {form.skill.documented_misconceptions.map((misconception) => (
                          <li key={misconception.type}>{misconception.description}</li>
                        ))}
                      </ul>
                    </>
                  ) : null}
                </div>
              ) : (
                <p className="callout callout--warn">
                  Puede continuar sin elegir una destreza, pero se recomienda seleccionarla para anclar el
                  contenido al currículo oficial.
                </p>
              )}

              {/* ADR-019: antes de generar, los caminos de otros docentes para la misma destreza. */}
              {form.skill ? <ExistingPaths skill={form.skill} gradeLevel={form.gradeLevel} /> : null}
            </section>
          ) : null}

          {step === 1 ? (
            <section className="stack">
              <h2>¿Qué deben lograr?</h2>
              <div className="field">
                <div className="field__label-row">
                  <label htmlFor="objective">Objetivo de aprendizaje</label>
                  <InfoTip label="objetivo de aprendizaje" content={HELP.objective} />
                </div>
                <textarea
                  id="objective"
                  className="textarea"
                  value={form.objective}
                  onChange={(event) => patch({ objective: event.target.value })}
                  aria-invalid={!objectiveValid}
                  rows={5}
                  placeholder="Ej.: Resolver problemas cotidianos mediante ecuaciones de primer grado con una incógnita en Q."
                />
                <span className={objectiveValid ? 'field__hint' : 'field__error'}>
                  {objectiveValid
                    ? 'Describa en una o dos frases qué debe lograr su grupo.'
                    : 'Escriba al menos 10 caracteres.'}
                </span>
              </div>

              <div className="field">
                <span className="field__label">
                  Nivel cognitivo meta (Taxonomía de Bloom)
                  <InfoTip label="nivel de Bloom" content={HELP.bloom} />
                </span>
                <div className="option-grid">
                  {BLOOM_OPTIONS.map((option) => (
                    <label
                      key={option.value}
                      className={`option-card${form.bloom === option.value ? ' option-card--selected' : ''}`}
                    >
                      <input
                        type="radio"
                        name="bloom"
                        value={option.value}
                        checked={form.bloom === option.value}
                        onChange={() => patch({ bloom: option.value })}
                      />
                      <span>
                        <strong>{option.label}</strong>
                        <span className="muted" style={{ display: 'block', fontSize: 12.5 }}>
                          {option.hint}
                        </span>
                      </span>
                    </label>
                  ))}
                </div>
              </div>
            </section>
          ) : null}

          {step === 2 ? (
            <section className="stack">
              <h2>
                ¿Tiene material propio? (opcional)
                <InfoTip label="material propio" content={HELP.ownMaterial} />
              </h2>
              <UploadDropzone
                onFiles={handleFiles}
                busy={uploading}
                accept={ACCEPTED_REFERENCE_TYPES}
                hint={`PDF, TXT o MD · máximo ${MAX_UPLOAD_MB} MB por archivo`}
              />
              <p className="callout">
                Su material orienta la generación; el currículo oficial prevalece si hay contradicción.
              </p>

              {form.references.length > 0 ? (
                <ul className="ref-list">
                  {form.references.map((material) => (
                    <li key={material.material_id} className="ref-list__item">
                      <div className="grow">
                        <strong>{material.filename}</strong>
                        <div className="muted" style={{ fontSize: 12.5 }}>
                          {formatBytes(material.size_bytes)} · {material.extracted_text ? 'texto extraído' : 'sin texto extraíble'}
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn btn--ghost btn--sm"
                        onClick={() =>
                          patch({ references: form.references.filter((item) => item.material_id !== material.material_id) })
                        }
                      >
                        Quitar de esta generación
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="muted">Todavía no ha agregado material. Puede continuar sin material propio.</p>
              )}
            </section>
          ) : null}

          {step === 3 ? (
            <section className="stack">
              <h2>{skeletonMode ? 'Revisar y crear la estructura' : 'Revisar y generar'}</h2>

              <div className="summary-grid">
                <div>
                  <h4>Área y grado</h4>
                  <p>
                    {SUBJECT_OPTIONS.find((option) => option.value === form.subject)?.label} ·{' '}
                    {GRADE_OPTIONS.find((option) => option.value === form.gradeLevel)?.label}
                  </p>
                </div>
                <div>
                  <h4>Destreza</h4>
                  <p>{form.skill ? `${form.skill.curriculum_standard_code} — ${form.skill.topic}` : 'Sin destreza seleccionada'}</p>
                </div>
                <div>
                  <h4>Objetivo</h4>
                  <p>{form.objective.trim() || '—'}</p>
                </div>
                <div>
                  <h4>Nivel de Bloom</h4>
                  <p>{BLOOM_OPTIONS.find((option) => option.value === form.bloom)?.label}</p>
                </div>
                <div>
                  <h4>Material propio</h4>
                  <p>
                    {form.references.length === 0
                      ? 'Ninguno'
                      : `${form.references.length} archivo(s): ${form.references.map((item) => item.filename).join(', ')}`}
                  </p>
                </div>
              </div>

              <div className="field">
                <span className="field__label">
                  Tipos de recurso que desea incluir
                  <InfoTip label="tipos de recurso" content={HELP.artifactTypes} />
                </span>
                <div className="option-grid">
                  {ARTIFACT_TYPE_OPTIONS.map((option) => (
                    <label
                      key={option.value}
                      className={`option-card${form.artifactTypes.includes(option.value) ? ' option-card--selected' : ''}`}
                    >
                      <input
                        type="checkbox"
                        checked={form.artifactTypes.includes(option.value)}
                        onChange={(event) =>
                          patch({
                            artifactTypes: event.target.checked
                              ? [...form.artifactTypes, option.value]
                              : form.artifactTypes.filter((value) => value !== option.value),
                          })
                        }
                      />
                      <span>
                        <strong>{option.label}</strong>
                        <span className="muted" style={{ display: 'block', fontSize: 12.5 }}>
                          {option.hint}
                        </span>
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="field">
                <div className="field__label-row">
                  <label htmlFor="reviewers">Revisores adicionales (opcional)</label>
                  <InfoTip label="revisores adicionales" content={HELP.reviewers} />
                </div>
                <input
                  id="reviewers"
                  className="input"
                  value={form.reviewerInput}
                  onChange={(event) => patch({ reviewerInput: event.target.value })}
                  placeholder="coordinador.matematica, evaluador.pedagogico"
                />
                <span className="field__hint">
                  Separe los usuarios con comas. Ellos también podrán revisar{' '}
                  {skeletonMode ? 'la estructura.' : 'el borrador.'}
                </span>
              </div>

              <p className="callout callout--info">
                {skeletonMode
                  ? 'La generación de la estructura puede tardar hasta un minuto. Al terminar, quedará pendiente de su revisión; el contenido se redactará después de que la apruebe.'
                  : 'La generación puede tardar hasta un minuto. Al terminar, el camino quedará como borrador pendiente de su revisión: nada llega a los estudiantes sin su aprobación.'}
              </p>
            </section>
          ) : null}
        </div>

        <div className="card__footer wizard__footer">
          <button
            type="button"
            className="btn"
            onClick={() => setStep((value) => Math.max(0, value - 1))}
            disabled={step === 0}
          >
            Atrás
          </button>
          <span className="grow" />
          <span className="muted" style={{ fontSize: 12.5 }}>
            Paso {step + 1} de {STEPS.length}
          </span>
          {step < STEPS.length - 1 ? (
            <button
              type="button"
              className="btn btn--primary"
              onClick={() => setStep((value) => Math.min(STEPS.length - 1, value + 1))}
              disabled={!canContinue}
            >
              Continuar
            </button>
          ) : (
            <button type="button" className="btn btn--primary" onClick={() => void handleGenerate()} disabled={!canGenerate}>
              {skeletonMode ? 'Crear estructura del camino' : 'Generar camino de aprendizaje'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

import { useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { ApiError, api } from '../api/client'
import type {
  Course,
  CurriculumSkill,
  SharedPathPreview,
  SharedPathStatus,
  SharedPathSummary,
  TargetGradeLevel,
} from '../api/types'
import { ARTIFACT_TYPE_OPTIONS, BLOOM_OPTIONS, GRADE_OPTIONS, labelOf } from '../domain/catalog'
import { Chip } from './Chip'
import { ErrorNotice } from './Feedback'
import { Modal } from './Modal'
import { useToast } from './Toast'

type StatusFilter = 'ALL' | SharedPathStatus
type GradeFilter = 'ALL' | TargetGradeLevel

const EXCERPT = 220

function excerpt(text: string): string {
  const clean = text.replace(/\s+/g, ' ').trim()
  return clean.length > EXCERPT ? `${clean.slice(0, EXCERPT)}…` : clean
}

/**
 * Caminos de otros docentes para la destreza elegida (ADR-019; PLAN-reutilizar-caminos.md, F6). Antes de generar, el
 * docente puede usar uno tal como está (sigue siendo el mismo camino, ya aprobado) o crear su propia versión (otro
 * camino, en borrador). No se identifica al autor.
 */
export function ExistingPaths({ skill, gradeLevel }: { skill: CurriculumSkill; gradeLevel: TargetGradeLevel }) {
  const toast = useToast()
  const navigate = useNavigate()
  const [paths, setPaths] = useState<SharedPathSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<StatusFilter>('ALL')
  const [grade, setGrade] = useState<GradeFilter>(gradeLevel)
  const [preview, setPreview] = useState<SharedPathPreview | null>(null)
  const [reusing, setReusing] = useState<SharedPathSummary | null>(null)
  const [busy, setBusy] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setPaths(
        await api.listSharedPaths({
          skill_code: skill.curriculum_standard_code,
          status: status === 'ALL' ? undefined : status,
          grade_level: grade === 'ALL' ? undefined : grade,
        }),
      )
    } catch (caught) {
      setError((caught as ApiError).message)
    } finally {
      setLoading(false)
    }
  }, [skill.curriculum_standard_code, status, grade])

  useEffect(() => {
    void load()
  }, [load])

  useEffect(() => setGrade(gradeLevel), [gradeLevel])

  const forSkill = useMemo(() => paths.filter((p) => p.match !== 'RELATED'), [paths])
  const related = useMemo(() => paths.filter((p) => p.match === 'RELATED'), [paths])

  async function openPreview(path: SharedPathSummary) {
    setBusy(`ver-${path.bundle_id}`)
    try {
      setPreview(await api.getSharedPath(path.bundle_id))
    } catch (caught) {
      toast.error('No se pudo abrir el camino', (caught as ApiError).message)
    } finally {
      setBusy(null)
    }
  }

  async function fork(path: SharedPathSummary) {
    setBusy(`copia-${path.bundle_id}`)
    try {
      const draft = await api.forkSharedPath(path.bundle_id)
      toast.ok('Su versión está lista', 'Es un borrador suyo: revíselo, haga sus cambios y apruébelo.')
      navigate(`/borradores/${draft.draft_id}`)
    } catch (caught) {
      toast.error('No se pudo crear su versión', (caught as ApiError).message)
      setBusy(null)
    }
  }

  const header = loading
    ? 'Buscando caminos de otros docentes…'
    : forSkill.length > 0
      ? `Ya existe${forSkill.length === 1 ? '' : 'n'} ${forSkill.length} camino${forSkill.length === 1 ? '' : 's'} para esta destreza`
      : 'Todavía no hay caminos de otros docentes para esta destreza'

  return (
    <section className="card" aria-label="Caminos existentes para esta destreza">
      <div className="card__header">
        <div className="grow">
          <h3>{header}</h3>
          <p className="muted" style={{ fontSize: 13 }}>
            Puede usar uno tal como está, crear su propia versión o continuar para generar uno nuevo.
          </p>
        </div>
      </div>
      <div className="card__body stack stack--sm">
        <div className="row" style={{ gap: 'var(--space-3)', flexWrap: 'wrap' }}>
          <div className="field">
            <label htmlFor="shared-status">Estado</label>
            <select
              id="shared-status"
              className="input"
              value={status}
              onChange={(event) => setStatus(event.target.value as StatusFilter)}
            >
              <option value="ALL">Todos</option>
              <option value="APPROVED">Aprobados</option>
              <option value="IN_REVIEW">En revisión</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="shared-grade">Grado</label>
            <select
              id="shared-grade"
              className="input"
              value={grade}
              onChange={(event) => setGrade(event.target.value as GradeFilter)}
            >
              <option value="ALL">Todos los grados</option>
              {GRADE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error ? <ErrorNotice message={error} /> : null}

        {[...forSkill, ...related].map((path) => (
          <article key={path.bundle_id} className="card" aria-label={path.title} style={{ boxShadow: 'none' }}>
            <div className="card__body stack stack--sm">
              <div className="row row--between" style={{ alignItems: 'flex-start', gap: 'var(--space-2)' }}>
                <strong>{path.title}</strong>
                <div className="row" style={{ gap: 6 }}>
                  {path.status === 'APPROVED' ? <Chip tone="ok">Aprobado</Chip> : <Chip tone="warn">En revisión</Chip>}
                  {path.match === 'RELATED' ? (
                    <Chip tone="neutral" title="Creado antes de registrar la destreza; trata un tema relacionado.">
                      Relacionado
                    </Chip>
                  ) : null}
                </div>
              </div>
              <p className="muted" style={{ fontSize: 13 }}>{excerpt(path.learning_objective)}</p>
              <p className="muted" style={{ fontSize: 12.5 }}>
                {labelOf(GRADE_OPTIONS, path.grade_level)} · {labelOf(BLOOM_OPTIONS, path.bloom_target)} ·{' '}
                {path.node_count} pasos · {path.artifact_count} recursos
              </p>
              <div className="row" style={{ gap: 'var(--space-2)', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className="btn btn--sm btn--ghost"
                  disabled={busy !== null}
                  onClick={() => void openPreview(path)}
                >
                  Ver camino
                </button>
                <button
                  type="button"
                  className="btn btn--sm"
                  disabled={busy !== null || !path.has_approved_version}
                  title={path.has_approved_version ? undefined : 'Solo un camino aprobado se puede usar tal como está.'}
                  onClick={() => setReusing(path)}
                >
                  Usar tal como está
                </button>
                <button
                  type="button"
                  className="btn btn--sm"
                  disabled={busy !== null}
                  onClick={() => void fork(path)}
                >
                  Crear mi versión
                </button>
              </div>
            </div>
          </article>
        ))}
      </div>

      <Modal open={preview !== null} title={preview?.title ?? 'Camino'} onClose={() => setPreview(null)} size="lg">
        {preview ? <PathOutline path={preview} /> : null}
      </Modal>

      {reusing ? <ReuseDialog path={reusing} onClose={() => setReusing(null)} /> : null}
    </section>
  )
}

/** Vista de solo lectura: pasos y recursos del camino, con un fragmento del texto de cada recurso. */
function PathOutline({ path }: { path: SharedPathPreview }) {
  return (
    <div className="stack stack--sm">
      <p className="muted">{path.learning_objective}</p>
      <p className="muted" style={{ fontSize: 12.5 }}>
        {path.status === 'APPROVED' ? `Versión aprobada ${path.version}` : 'En revisión por su autor'} ·{' '}
        {labelOf(GRADE_OPTIONS, path.grade_level)}
      </p>
      <ol className="stack stack--sm" style={{ paddingLeft: 18 }}>
        {path.bundle.nodes.map((node) => (
          <li key={node.node_id}>
            <strong>{node.title}</strong>
            <ul style={{ paddingLeft: 16 }}>
              {node.artifacts.map((artifact) => (
                <li key={artifact.artifact_id} style={{ fontSize: 13 }}>
                  <span className="muted">{labelOf(ARTIFACT_TYPE_OPTIONS, artifact.artifact_type)}:</span>{' '}
                  {excerpt(artifact.content_payload.text_content ?? '')}
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </div>
  )
}

/** «Usar tal como está»: el docente elige a qué cursos asignar el camino ajeno, fijado en su versión aprobada. */
function ReuseDialog({ path, onClose }: { path: SharedPathSummary; onClose: () => void }) {
  const toast = useToast()
  const [courses, setCourses] = useState<Course[] | null>(null)
  const [chosen, setChosen] = useState<string[]>([])
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    api
      .listCourses()
      .then(setCourses)
      .catch((caught: ApiError) => {
        toast.error('No se pudieron cargar sus cursos', caught.message)
        setCourses([])
      })
  }, [toast])

  async function save() {
    setSaving(true)
    try {
      for (const courseId of chosen) await api.assignBundle(courseId, path.bundle_id)
      toast.ok(
        'Camino asignado',
        'Sus estudiantes lo recibirán al sincronizar. Si el autor publica una versión nueva, le avisaremos para que decida.',
      )
      onClose()
    } catch (caught) {
      toast.error('No se pudo asignar el camino', (caught as ApiError).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      open
      title="Usar tal como está"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn btn--ghost" onClick={onClose}>
            Cancelar
          </button>
          <button
            type="button"
            className="btn btn--primary"
            disabled={saving || chosen.length === 0}
            onClick={() => void save()}
          >
            Asignar a mis cursos
          </button>
        </>
      }
    >
      <div className="stack stack--sm">
        <p>
          «{path.title}» se asignará sin cambios. Seguirá siendo el mismo camino de su autor, en la versión aprobada de
          hoy.
        </p>
        {courses === null ? <p className="muted">Cargando sus cursos…</p> : null}
        {courses !== null && courses.length === 0 ? (
          <p className="muted">Todavía no tiene cursos. Cree uno en la sección Cursos.</p>
        ) : null}
        {courses?.map((course) => (
          <label key={course.course_id} className="checkbox">
            <input
              type="checkbox"
              checked={chosen.includes(course.course_id) || course.bundle_ids.includes(path.bundle_id)}
              disabled={course.bundle_ids.includes(path.bundle_id)}
              onChange={(event) =>
                setChosen((current) =>
                  event.target.checked ? [...current, course.course_id] : current.filter((id) => id !== course.course_id),
                )
              }
            />
            <span>
              {course.name}
              {course.bundle_ids.includes(path.bundle_id) ? <span className="muted"> · ya asignado</span> : null}
            </span>
          </label>
        ))}
      </div>
    </Modal>
  )
}

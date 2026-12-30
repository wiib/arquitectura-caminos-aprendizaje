import { type FormEvent, useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { ApiError, api } from '../api/client'
import type { Course, DraftSummary, SharedPathSummary } from '../api/types'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import { useToast } from '../components/Toast'
import { GRADE_OPTIONS, SUBJECT_OPTIONS, labelOf } from '../domain/catalog'
import { useDraftList } from '../hooks/useDrafts'

/** Última versión aprobada de cada camino: lo único que se puede asignar a un curso. */
function publishedPaths(drafts: DraftSummary[]): DraftSummary[] {
  const latest = new Map<string, DraftSummary>()
  for (const draft of drafts) {
    if (draft.status !== 'APPROVED') continue
    const current = latest.get(draft.bundle_id)
    if (!current || draft.version > current.version) latest.set(draft.bundle_id, draft)
  }
  return [...latest.values()].sort((a, b) => a.title.localeCompare(b.title, 'es'))
}

/**
 * D-03 Cursos (docs/10_user_interfaces/02_teacher_web_portal_ui.md): cada curso tiene un código de clase que el docente
 * entrega a sus estudiantes; en la app lo escriben al ingresar y, al sincronizar, reciben los caminos asignados aquí.
 */
export function CoursesScreen() {
  const toast = useToast()
  const { drafts, loading: loadingDrafts, error: draftsError } = useDraftList()
  const [courses, setCourses] = useState<Course[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<Error | null>(null)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState<string | null>(null)
  const [shared, setShared] = useState<Record<string, SharedPathSummary>>({})

  const paths = useMemo(() => publishedPaths(drafts), [drafts])

  // Títulos de los caminos de otros docentes que se usan tal como están (ADR-019); si falla, se muestran sin título.
  useEffect(() => {
    api
      .listSharedPaths()
      .then((items) => setShared(Object.fromEntries(items.map((item) => [item.bundle_id, item]))))
      .catch(() => setShared({}))
  }, [])

  const reload = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setCourses(await api.listCourses())
    } catch (caught) {
      setError(caught as Error)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void reload()
  }, [reload])

  const replace = (updated: Course) =>
    setCourses((current) => current.map((course) => (course.course_id === updated.course_id ? updated : course)))

  async function run(key: string, title: string, action: () => Promise<Course | void>) {
    setBusy(key)
    try {
      const result = await action()
      if (result) replace(result)
    } catch (caught) {
      const apiError = caught as ApiError
      toast.error(title, apiError.message, apiError.reasons)
    } finally {
      setBusy(null)
    }
  }

  async function create(event: FormEvent) {
    event.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) return
    setBusy('crear')
    try {
      const course = await api.createCourse(trimmed)
      setCourses((current) => [...current, course])
      setName('')
      toast.ok('Curso creado', `Entregue el código ${course.class_code} a sus estudiantes.`)
    } catch (caught) {
      toast.error('No se pudo crear el curso', (caught as ApiError).message)
    } finally {
      setBusy(null)
    }
  }

  function regenerate(course: Course) {
    const confirmed = window.confirm(
      `¿Generar un código nuevo para «${course.name}»? El código ${course.class_code} dejará de funcionar y los estudiantes deberán escribir el nuevo.`,
    )
    if (!confirmed) return
    void run(`codigo-${course.course_id}`, 'No se pudo cambiar el código', () => api.regenerateClassCode(course.course_id))
  }

  function toggle(course: Course, bundleId: string, assigned: boolean) {
    void run(`${course.course_id}-${bundleId}`, 'No se pudo cambiar la asignación', () =>
      assigned ? api.unassignBundle(course.course_id, bundleId) : api.assignBundle(course.course_id, bundleId),
    )
  }

  if (loading || loadingDrafts) return <LoadingBlock message="Cargando cursos…" />
  if (error) return <ErrorNotice message={error.message} />

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <h1>Cursos</h1>
          <p>
            Cada curso tiene un código de clase. Sus estudiantes lo escriben en la aplicación y, al sincronizar, reciben
            solo los caminos que usted asigne aquí. El código no identifica a ningún estudiante.
          </p>
        </div>
      </div>

      <form className="card" onSubmit={create} aria-label="Crear un curso">
        <div className="card__body row" style={{ alignItems: 'flex-end', gap: 'var(--space-3)' }}>
          <div className="field grow">
            <label htmlFor="course-name">Nombre del curso</label>
            <input
              id="course-name"
              className="input"
              value={name}
              maxLength={80}
              placeholder="Por ejemplo: 9no A – Matemática"
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <button type="submit" className="btn btn--primary" disabled={!name.trim() || busy === 'crear'}>
            Crear curso
          </button>
        </div>
      </form>

      {draftsError ? <ErrorNotice message={draftsError.message} /> : null}

      {courses.length === 0 ? (
        <div className="card">
          <EmptyState
            title="Todavía no tiene cursos"
            message="Cree un curso para obtener su código de clase y asignarle caminos publicados."
          />
        </div>
      ) : (
        courses.map((course) => (
          <article key={course.course_id} className="card" aria-label={course.name}>
            <div className="card__header">
              <div className="grow">
                <h2>{course.name}</h2>
                <p className="muted" style={{ fontSize: 12.5 }}>
                  {course.bundle_ids.length} camino(s) asignado(s)
                </p>
              </div>
              <div className="stack stack--sm" style={{ alignItems: 'flex-end' }}>
                <span className="muted" style={{ fontSize: 12.5 }}>
                  Código de clase
                </span>
                <strong className="mono" style={{ fontSize: 22, letterSpacing: 3 }} aria-label={`Código de clase ${course.class_code}`}>
                  {course.class_code}
                </strong>
              </div>
            </div>
            <div className="card__body stack stack--sm">
              {paths.length === 0 ? (
                <p className="muted">
                  No hay caminos publicados para asignar. <Link to="/borradores">Revise sus borradores</Link>.
                </p>
              ) : (
                <fieldset className="stack stack--sm" style={{ border: 0, padding: 0, margin: 0 }}>
                  <legend className="field__label">Caminos que reciben sus estudiantes</legend>
                  {paths.map((path) => {
                    const assigned = course.bundle_ids.includes(path.bundle_id)
                    return (
                      <label key={path.bundle_id} className="checkbox">
                        <input
                          type="checkbox"
                          checked={assigned}
                          disabled={busy === `${course.course_id}-${path.bundle_id}`}
                          onChange={() => toggle(course, path.bundle_id, assigned)}
                        />
                        <span>
                          {path.title}
                          <span className="muted">
                            {' '}
                            · {labelOf(SUBJECT_OPTIONS, path.subject)} · {labelOf(GRADE_OPTIONS, path.grade_level)} · v
                            {path.version}
                          </span>
                        </span>
                      </label>
                    )
                  })}
                </fieldset>
              )}
              {Object.keys(course.reused_versions ?? {}).length > 0 ? (
                <fieldset className="stack stack--sm" style={{ border: 0, padding: 0, margin: 0 }}>
                  <legend className="field__label">Caminos de otros docentes, tal como están</legend>
                  {Object.entries(course.reused_versions ?? {}).map(([bundleId, version]) => (
                    <label key={bundleId} className="checkbox">
                      <input
                        type="checkbox"
                        checked
                        disabled={busy === `${course.course_id}-${bundleId}`}
                        onChange={() => toggle(course, bundleId, true)}
                      />
                      <span>
                        {shared[bundleId]?.title ?? 'Camino de otro docente'}
                        <span className="muted"> · versión {version}</span>
                      </span>
                    </label>
                  ))}
                </fieldset>
              ) : null}
            </div>
            <div className="card__footer row row--between">
              <span className="muted" style={{ fontSize: 13 }}>
                Los estudiantes que ya instalaron un camino lo conservan aunque usted lo quite.
              </span>
              <button
                type="button"
                className="btn btn--sm"
                disabled={busy === `codigo-${course.course_id}`}
                onClick={() => regenerate(course)}
              >
                Generar otro código
              </button>
            </div>
          </article>
        ))
      )}
    </div>
  )
}

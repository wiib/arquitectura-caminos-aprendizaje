/**
 * Cliente único de la API del Servicio de Generación Curricular.
 * Todas las llamadas del portal pasan por aquí: cabecera `X-User-Id`, serialización JSON,
 * cargas multipart y traducción de los códigos de error del backend a `ApiError`.
 */

import { getUserId } from '../state/session'
import type {
  Course,
  CreatePlanRequest,
  CurriculumSkill,
  DraftMediaItem,
  DraftSummary,
  DraftVersion,
  DraftVersionDiff,
  DraftVersionInfo,
  GenerateLearningPathRequest,
  GenerationResponse,
  LearningPathBundle,
  MaterializationJob,
  MaterialRole,
  MediaAsset,
  PathSkeleton,
  PathUpdateNotice,
  PlanDraft,
  PlanResponse,
  PlanReviewRequest,
  PlanStatus,
  PlanSummary,
  ReferenceMaterial,
  ReviewableDraft,
  ReviewDecisionRequest,
  ReviewStatus,
  SharedPathPreview,
  SharedPathQuery,
  SharedPathSummary,
  SubjectArea,
  TargetGradeLevel,
} from './types'

export class ApiError extends Error {
  readonly status: number
  readonly reasons: string[]

  constructor(status: number, message: string, reasons: string[] = []) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.reasons = reasons
  }

  get isConflict(): boolean {
    return this.status === 409
  }

  get isForbidden(): boolean {
    return this.status === 403
  }

  get isUnauthorized(): boolean {
    return this.status === 401
  }
}

export interface ApiClientOptions {
  baseUrl?: string
  getUserId?: () => string
}

export interface SkillQuery {
  subject?: SubjectArea
  grade_level?: TargetGradeLevel
  q?: string
  limit?: number
}

export interface MaterialQuery {
  draft_id?: string
  role?: MaterialRole
}

function buildQuery(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    search.set(key, String(value))
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

/** El detalle de un 503 describe los niveles de inferencia: se queda en el registro del servicio (RF-05). */
const SERVICE_UNAVAILABLE_MESSAGE =
  'El servicio de generación no está disponible en este momento. Inténtelo de nuevo en unos minutos.'

function describeDetail(status: number, detail: unknown): { message: string; reasons: string[] } {
  if (status === 503) return { message: SERVICE_UNAVAILABLE_MESSAGE, reasons: [] }
  if (typeof detail === 'string' && detail.trim()) return { message: detail.trim(), reasons: [] }
  if (detail && typeof detail === 'object') {
    const record = detail as Record<string, unknown>
    const message = typeof record.message === 'string' ? record.message : `La solicitud falló (HTTP ${status}).`
    const rawReasons = Array.isArray(record.reasons)
      ? record.reasons
      : Array.isArray(record.errors)
        ? record.errors
        : []
    const reasons = rawReasons.filter((reason): reason is string => typeof reason === 'string')
    return { message, reasons }
  }
  return { message: `La solicitud falló (HTTP ${status}).`, reasons: [] }
}

export class ApiClient {
  private readonly baseUrl: string
  private readonly resolveUserId: () => string

  constructor(options: ApiClientOptions = {}) {
    this.baseUrl = (options.baseUrl ?? '/api/v1').replace(/\/$/, '')
    this.resolveUserId = options.getUserId ?? (() => '')
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers)
    const userId = this.resolveUserId()
    if (userId) headers.set('X-User-Id', userId)
    if (init.body !== undefined && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }

    let response: Response
    try {
      response = await fetch(`${this.baseUrl}${path}`, { ...init, headers })
    } catch {
      throw new ApiError(0, 'No se pudo conectar con el servicio. Verifique que esté en ejecución.')
    }

    if (!response.ok) {
      let body: unknown = null
      try {
        body = await response.json()
      } catch {
        /* respuesta sin cuerpo JSON */
      }
      const detail =
        body && typeof body === 'object' && 'detail' in (body as Record<string, unknown>)
          ? (body as Record<string, unknown>).detail
          : body
      const { message, reasons } = describeDetail(response.status, detail)
      throw new ApiError(response.status, message, reasons)
    }

    if (response.status === 204) return undefined as T
    const text = await response.text()
    return (text ? JSON.parse(text) : undefined) as T
  }

  private json<T>(method: string, path: string, payload?: unknown): Promise<T> {
    return this.request<T>(path, {
      method,
      body: payload === undefined ? undefined : JSON.stringify(payload),
    })
  }

  // ------------------------------------------------------------------ catálogo curricular
  listSkills(query: SkillQuery = {}): Promise<CurriculumSkill[]> {
    return this.request<CurriculumSkill[]>(`/curriculum/skills${buildQuery({ ...query })}`)
  }

  getSkill(code: string): Promise<CurriculumSkill> {
    return this.request<CurriculumSkill>(`/curriculum/skills/${encodeURIComponent(code)}`)
  }

  // ------------------------------------------------------------------ generación
  generateLearningPath(payload: GenerateLearningPathRequest): Promise<GenerationResponse> {
    return this.json<GenerationResponse>('POST', '/curriculum/generate-learning-path', payload)
  }

  // ------------------------------------------------------------------ planes estructurales
  createPlan(payload: CreatePlanRequest): Promise<PlanResponse> {
    return this.json<PlanResponse>('POST', '/plans', payload)
  }

  listPlans(status?: PlanStatus): Promise<PlanSummary[]> {
    return this.request<PlanSummary[]>(`/plans${buildQuery({ status })}`)
  }

  getPlan(planId: string): Promise<PlanDraft> {
    return this.request<PlanDraft>(`/plans/${encodeURIComponent(planId)}`)
  }

  updatePlan(planId: string, plan: PathSkeleton): Promise<PlanDraft> {
    return this.json<PlanDraft>('PUT', `/plans/${encodeURIComponent(planId)}`, plan)
  }

  reviewPlan(planId: string, decision: PlanReviewRequest): Promise<PlanDraft> {
    return this.json<PlanDraft>('POST', `/plans/${encodeURIComponent(planId)}/review`, decision)
  }

  startMaterialization(planId: string): Promise<MaterializationJob> {
    return this.json<MaterializationJob>(
      'POST',
      `/plans/${encodeURIComponent(planId)}/generate-artifacts`,
      {},
    )
  }

  getMaterialization(planId: string): Promise<MaterializationJob> {
    return this.request<MaterializationJob>(`/plans/${encodeURIComponent(planId)}/materialization`)
  }

  retryMaterialization(planId: string): Promise<MaterializationJob> {
    return this.json<MaterializationJob>(
      'POST',
      `/plans/${encodeURIComponent(planId)}/materialization/retry`,
      {},
    )
  }

  // ------------------------------------------------------------------ borradores
  listDrafts(status?: ReviewStatus): Promise<DraftSummary[]> {
    return this.request<DraftSummary[]>(`/drafts${buildQuery({ status })}`)
  }

  getDraft(draftId: string): Promise<ReviewableDraft> {
    return this.request<ReviewableDraft>(`/drafts/${encodeURIComponent(draftId)}`)
  }

  listDraftVersions(draftId: string): Promise<DraftVersionInfo[]> {
    return this.request<DraftVersionInfo[]>(`/drafts/${encodeURIComponent(draftId)}/versions`)
  }

  getDraftVersion(draftId: string, revision: number): Promise<DraftVersion> {
    return this.request<DraftVersion>(
      `/drafts/${encodeURIComponent(draftId)}/versions/${encodeURIComponent(String(revision))}`,
    )
  }

  /** Sin argumentos compara la versión vigente con la anterior (vista «Cambios de esta versión»). */
  getDraftDiff(draftId: string, range: { from?: number; to?: number } = {}): Promise<DraftVersionDiff> {
    return this.request<DraftVersionDiff>(
      `/drafts/${encodeURIComponent(draftId)}/diff${buildQuery({ from: range.from, to: range.to })}`,
    )
  }

  reviewDraft(draftId: string, decision: ReviewDecisionRequest): Promise<ReviewableDraft> {
    return this.json<ReviewableDraft>('POST', `/drafts/${encodeURIComponent(draftId)}/review`, decision)
  }

  updateBundle(draftId: string, bundle: LearningPathBundle): Promise<ReviewableDraft> {
    return this.json<ReviewableDraft>('PUT', `/drafts/${encodeURIComponent(draftId)}/bundle`, bundle)
  }

  regenerateDraft(draftId: string): Promise<ReviewableDraft> {
    return this.json<ReviewableDraft>('POST', `/drafts/${encodeURIComponent(draftId)}/regenerate`, {})
  }

  // ------------------------------------------------------------------ materiales
  async uploadMaterial(request: {
    file: File
    role: MaterialRole
    description?: string
    draft_id?: string
    target_node_id?: string
    target_artifact_id?: string
  }): Promise<ReferenceMaterial> {
    const form = new FormData()
    form.append('file', request.file)
    form.append('role', request.role)
    if (request.description) form.append('description', request.description)
    if (request.draft_id) form.append('draft_id', request.draft_id)
    if (request.target_node_id) form.append('target_node_id', request.target_node_id)
    if (request.target_artifact_id) form.append('target_artifact_id', request.target_artifact_id)
    return this.request<ReferenceMaterial>('/materials', { method: 'POST', body: form })
  }

  listMaterials(query: MaterialQuery = {}): Promise<ReferenceMaterial[]> {
    return this.request<ReferenceMaterial[]>(`/materials${buildQuery({ ...query })}`)
  }

  attachMaterial(draftId: string, materialId: string): Promise<ReviewableDraft> {
    return this.json<ReviewableDraft>(
      'POST',
      `/drafts/${encodeURIComponent(draftId)}/materials/${encodeURIComponent(materialId)}/attach`,
      {},
    )
  }

  // ------------------------------------------------------------------ imágenes de los espacios MEDIA (ADR-015)
  listDraftMedia(draftId: string): Promise<DraftMediaItem[]> {
    return this.request<DraftMediaItem[]>(`/drafts/${encodeURIComponent(draftId)}/media`)
  }

  /** El archivo requiere `X-User-Id`, así que se descarga como blob en lugar de enlazarse en un `<img>`. */
  async fetchMediaFile(draftId: string, assetId: string): Promise<Blob> {
    let response: Response
    try {
      response = await fetch(
        `${this.baseUrl}/drafts/${encodeURIComponent(draftId)}/media/${encodeURIComponent(assetId)}/file`,
        { headers: this.authHeaders() },
      )
    } catch {
      throw new ApiError(0, 'No se pudo conectar con el servicio. Verifique que esté en ejecución.')
    }
    if (!response.ok) throw new ApiError(response.status, 'No se pudo descargar la imagen.')
    return response.blob()
  }

  /** Archivo de un material del borrador, como el video final del docente (ADR-021). Requiere `X-User-Id`. */
  async fetchMaterialFile(draftId: string, materialId: string): Promise<Blob> {
    let response: Response
    try {
      response = await fetch(
        `${this.baseUrl}/drafts/${encodeURIComponent(draftId)}/materials/${encodeURIComponent(materialId)}/file`,
        { headers: this.authHeaders() },
      )
    } catch {
      throw new ApiError(0, 'No se pudo conectar con el servicio. Verifique que esté en ejecución.')
    }
    if (!response.ok) throw new ApiError(response.status, 'No se pudo descargar el video.')
    return response.blob()
  }

  generateImage(draftId: string, blockId: string): Promise<MediaAsset> {
    return this.json<MediaAsset>('POST', `${this.slotPath(draftId, blockId)}/generate`, {})
  }

  uploadImage(draftId: string, blockId: string, file: File): Promise<MediaAsset> {
    const form = new FormData()
    form.append('file', file)
    return this.request<MediaAsset>(`${this.slotPath(draftId, blockId)}/upload`, { method: 'POST', body: form })
  }

  removeImage(draftId: string, blockId: string): Promise<MediaAsset> {
    return this.request<MediaAsset>(this.slotPath(draftId, blockId), { method: 'DELETE' })
  }

  acceptImage(draftId: string, assetId: string): Promise<MediaAsset> {
    return this.json<MediaAsset>('POST', `${this.assetPath(draftId, assetId)}/accept`, {})
  }

  placeImage(draftId: string, assetId: string, blockId: string): Promise<MediaAsset> {
    return this.json<MediaAsset>('POST', `${this.assetPath(draftId, assetId)}/place`, { block_id: blockId })
  }

  discardImage(draftId: string, assetId: string): Promise<MediaAsset> {
    return this.json<MediaAsset>('POST', `${this.assetPath(draftId, assetId)}/discard`, {})
  }

  private slotPath(draftId: string, blockId: string): string {
    return `/drafts/${encodeURIComponent(draftId)}/blocks/${encodeURIComponent(blockId)}/image`
  }

  private assetPath(draftId: string, assetId: string): string {
    return `/drafts/${encodeURIComponent(draftId)}/media/${encodeURIComponent(assetId)}`
  }

  // ------------------------------------------------------------------ video y bundles
  createVideoLesson(
    draftId: string,
    nodeId: string,
    /** Con `artifact_id`, rehace la guía de esa lección de video en lugar de añadir otra (ADR-021). */
    payload: { instructions: string; max_duration_seconds: number; artifact_id?: string },
  ): Promise<ReviewableDraft> {
    return this.json<ReviewableDraft>(
      'POST',
      `/drafts/${encodeURIComponent(draftId)}/nodes/${encodeURIComponent(nodeId)}/video-lessons`,
      payload,
    )
  }

  async fetchVideoBriefMarkdown(draftId: string, artifactId: string): Promise<string> {
    const response = await fetch(
      `${this.baseUrl}/drafts/${encodeURIComponent(draftId)}/artifacts/${encodeURIComponent(artifactId)}/video-brief.md`,
      { headers: this.authHeaders() },
    )
    if (!response.ok) {
      throw new ApiError(response.status, 'No se pudo descargar la guía de video.')
    }
    return response.text()
  }

  bundleDownloadUrl(bundleId: string, version: number): string {
    return `${this.baseUrl}/curriculum/bundles/${encodeURIComponent(bundleId)}/download?version=${version}`
  }

  // ------------------------------------------------------------------ cursos y código de clase (D-03)
  listCourses(): Promise<Course[]> {
    return this.request<Course[]>('/courses')
  }

  createCourse(name: string): Promise<Course> {
    return this.json<Course>('POST', '/courses', { name })
  }

  regenerateClassCode(courseId: string): Promise<Course> {
    return this.json<Course>('POST', `/courses/${encodeURIComponent(courseId)}/class-code`)
  }

  assignBundle(courseId: string, bundleId: string): Promise<Course> {
    return this.json<Course>('PUT', `/courses/${encodeURIComponent(courseId)}/bundles/${encodeURIComponent(bundleId)}`)
  }

  unassignBundle(courseId: string, bundleId: string): Promise<Course> {
    return this.json<Course>('DELETE', `/courses/${encodeURIComponent(courseId)}/bundles/${encodeURIComponent(bundleId)}`)
  }

  // ------------------------------------------------------------------ reutilización de caminos (ADR-019)
  /** Caminos de otros docentes, aprobados o en revisión, sin datos del autor. */
  listSharedPaths(query: SharedPathQuery = {}): Promise<SharedPathSummary[]> {
    return this.request<SharedPathSummary[]>(`/shared-paths${buildQuery({ ...query })}`)
  }

  getSharedPath(bundleId: string): Promise<SharedPathPreview> {
    return this.request<SharedPathPreview>(`/shared-paths/${encodeURIComponent(bundleId)}`)
  }

  /** «Crear mi versión»: otro camino, en borrador, a nombre del docente. */
  forkSharedPath(bundleId: string): Promise<DraftSummary> {
    return this.json<DraftSummary>('POST', `/shared-paths/${encodeURIComponent(bundleId)}/fork`)
  }

  /** Versión nueva de un camino aprobado: un borrador sucesor del mismo camino. */
  createNewVersion(draftId: string): Promise<DraftSummary> {
    return this.json<DraftSummary>('POST', `/drafts/${encodeURIComponent(draftId)}/new-version`)
  }

  listPathUpdates(): Promise<PathUpdateNotice[]> {
    return this.request<PathUpdateNotice[]>('/notifications')
  }

  acceptPathUpdate(bundleId: string): Promise<Course[]> {
    return this.json<Course[]>('POST', `/notifications/${encodeURIComponent(bundleId)}/accept`)
  }

  /** Mantener la versión actual: crea una copia en borrador; los cursos siguen en la versión que tenían. */
  rejectPathUpdate(bundleId: string): Promise<DraftSummary> {
    return this.json<DraftSummary>('POST', `/notifications/${encodeURIComponent(bundleId)}/reject`)
  }

  private authHeaders(): Headers {
    const headers = new Headers()
    const userId = this.resolveUserId()
    if (userId) headers.set('X-User-Id', userId)
    return headers
  }
}

/** Instancia compartida por toda la aplicación (lee la sesión activa). */
export const api = new ApiClient({ getUserId })

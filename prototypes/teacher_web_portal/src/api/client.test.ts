import { afterEach, describe, expect, it, vi } from 'vitest'

import { makePlanSkeleton } from '../test/factories'
import { ApiClient, ApiError } from './client'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function lastCall(fetchMock: ReturnType<typeof vi.fn>): [string, RequestInit] {
  const call = fetchMock.mock.calls.at(-1)
  return [call?.[0] as string, (call?.[1] ?? {}) as RequestInit]
}

/** Espera que la promesa falle y devuelve el ApiError resultante. */
function rejection(promise: Promise<unknown>): Promise<ApiError> {
  return promise.then(
    () => {
      throw new Error('Se esperaba un error de la API.')
    },
    (caught: unknown) => caught as ApiError,
  )
}

describe('ApiClient', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('envía la identidad del docente en la cabecera X-User-Id', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse([]))
    vi.stubGlobal('fetch', fetchMock)

    const client = new ApiClient({ baseUrl: '/api/v1', getUserId: () => 'docente.demo' })
    await client.listDrafts()

    const [url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/drafts')
    expect(new Headers(init.headers).get('X-User-Id')).toBe('docente.demo')
  })

  it('serializa los filtros del catálogo curricular en la URL', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse([]))
    vi.stubGlobal('fetch', fetchMock)

    const client = new ApiClient({ getUserId: () => 'doc' })
    await client.listSkills({ subject: 'MATHEMATICS', grade_level: 'EGB_SUPERIOR_9NO', q: 'ecuaciones' })

    const [url] = lastCall(fetchMock)
    expect(url).toContain('/api/v1/curriculum/skills?')
    expect(url).toContain('subject=MATHEMATICS')
    expect(url).toContain('grade_level=EGB_SUPERIOR_9NO')
    expect(url).toContain('q=ecuaciones')
  })

  it('envía el cuerpo JSON con su tipo de contenido', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ draft_id: 'draft-1' }, 201))
    vi.stubGlobal('fetch', fetchMock)

    const client = new ApiClient({ getUserId: () => 'doc' })
    await client.generateLearningPath({
      subject: 'MATHEMATICS',
      grade_level: 'EGB_SUPERIOR_9NO',
      learning_objective: 'Resolver ecuaciones de primer grado con una incógnita.',
      bloom_target: 'APPLY',
      reference_material_ids: [],
      reviewer_ids: [],
      requested_artifact_types: ['THEORETICAL_EXPLANATION'],
    })

    const [url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/curriculum/generate-learning-path')
    expect(init.method).toBe('POST')
    expect(new Headers(init.headers).get('Content-Type')).toBe('application/json')
    expect(JSON.parse(init.body as string).requested_artifact_types).toEqual(['THEORETICAL_EXPLANATION'])
  })

  it('sube archivos como multipart sin fijar el tipo de contenido', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ material_id: 'material-1' }))
    vi.stubGlobal('fetch', fetchMock)

    const client = new ApiClient({ getUserId: () => 'doc' })
    const file = new File(['contenido'], 'guia.pdf', { type: 'application/pdf' })
    await client.uploadMaterial({ file, role: 'REFERENCE' })

    const [url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/materials')
    expect(init.body).toBeInstanceOf(FormData)
    expect(new Headers(init.headers).get('Content-Type')).toBeNull()
  })

  it('traduce un bloqueo de aprobación (409 con motivos) a ApiError', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ detail: { message: 'Aprobación bloqueada.', reasons: ['Falta el video final.'] } }, 409),
    )
    vi.stubGlobal('fetch', fetchMock)

    const client = new ApiClient({ getUserId: () => 'doc' })
    const error = await rejection(client.reviewDraft('draft-1', { action: 'APPROVE' }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(409)
    expect(error.isConflict).toBe(true)
    expect(error.message).toBe('Aprobación bloqueada.')
    expect(error.reasons).toEqual(['Falta el video final.'])
  })

  it('expone los códigos esperados: 401, 403, 404 y 422', async () => {
    const cases: { status: number; detail: string }[] = [
      { status: 401, detail: 'Falta la identidad del usuario.' },
      { status: 403, detail: 'No tiene acceso a este borrador.' },
      { status: 404, detail: 'No encontrado: borrador.' },
      { status: 422, detail: 'El material editado no cumple el esquema.' },
    ]

    for (const { status, detail } of cases) {
      const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ detail }, status))
      vi.stubGlobal('fetch', fetchMock)
      const client = new ApiClient({ getUserId: () => 'doc' })
      const error = await rejection(client.getDraft('draft-1'))
      expect(error.status).toBe(status)
      expect(error.message).toBe(detail)
      vi.unstubAllGlobals()
    }
  })

  it('no muestra al docente el detalle técnico de un 503', async () => {
    const detail = 'Ningún nivel de la jerarquía pudo resolver la tarea: CLOUD=FAILED(BadRequestError)'
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ detail }, 503)))
    const client = new ApiClient({ getUserId: () => 'doc' })

    const error = await rejection(client.getDraft('draft-1'))

    expect(error.status).toBe(503)
    expect(error.message).toMatch(/no está disponible/)
    expect(error.message).not.toMatch(/CLOUD|BadRequest|jerarquía/)
    vi.unstubAllGlobals()
  })

  it('informa cuando el servicio no responde', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    const client = new ApiClient({ getUserId: () => 'doc' })
    const error = await rejection(client.listDrafts())

    expect(error.status).toBe(0)
    expect(error.message).toContain('No se pudo conectar')
  })

  it('construye la URL de descarga del paquete firmado', () => {
    const client = new ApiClient({ baseUrl: '/api/v1/', getUserId: () => 'doc' })
    expect(client.bundleDownloadUrl('bundle-1', 3)).toBe('/api/v1/curriculum/bundles/bundle-1/download?version=3')
  })
})

describe('ApiClient — planes estructurales (Fase 3)', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('usa los endpoints de creación, edición, revisión y materialización de planes', async () => {
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(jsonResponse({ plan_id: 'plan-1' })))
    vi.stubGlobal('fetch', fetchMock)
    const client = new ApiClient({ getUserId: () => 'doc' })

    await client.createPlan({
      subject: 'MATHEMATICS',
      grade_level: 'EGB_SUPERIOR_9NO',
      learning_objective: 'Resolver ecuaciones de primer grado con una incógnita.',
      bloom_target: 'APPLY',
      reference_material_ids: [],
      reviewer_ids: [],
      requested_artifact_types: ['THEORETICAL_EXPLANATION'],
    })
    let [url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/plans')
    expect(init.method).toBe('POST')

    await client.updatePlan('plan-1', makePlanSkeleton())
    ;[url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/plans/plan-1')
    expect(init.method).toBe('PUT')
    expect(JSON.parse(init.body as string).nodes).toHaveLength(3)

    await client.reviewPlan('plan-1', { action: 'APPROVE' })
    ;[url] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/plans/plan-1/review')

    await client.startMaterialization('plan-1')
    ;[url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/plans/plan-1/generate-artifacts')
    expect(init.method).toBe('POST')

    await client.getMaterialization('plan-1')
    ;[url] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/plans/plan-1/materialization')
  })

  it('expone los errores de validación del plan como motivos accionables', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse(
        { detail: { message: 'El plan no cumple las reglas estructurales.', errors: ['Nodo sin recursos.'] } },
        422,
      ),
    )
    vi.stubGlobal('fetch', fetchMock)
    const client = new ApiClient({ getUserId: () => 'doc' })

    const error = await rejection(client.updatePlan('plan-1', makePlanSkeleton()))

    expect(error.status).toBe(422)
    expect(error.reasons).toEqual(['Nodo sin recursos.'])
  })

  it('llama a las rutas de imágenes de un espacio y sube el archivo como multipart', async () => {
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(jsonResponse({})))
    vi.stubGlobal('fetch', fetchMock)
    const client = new ApiClient({ getUserId: () => 'doc' })

    await client.generateImage('draft 1', 'b/02')
    expect(lastCall(fetchMock)[0]).toBe('/api/v1/drafts/draft%201/blocks/b%2F02/image/generate')
    expect(lastCall(fetchMock)[1].method).toBe('POST')

    const file = new File(['png'], 'balanza.png', { type: 'image/png' })
    await client.uploadImage('d1', 'b02', file)
    const [uploadUrl, uploadInit] = lastCall(fetchMock)
    expect(uploadUrl).toBe('/api/v1/drafts/d1/blocks/b02/image/upload')
    expect(uploadInit.body).toBeInstanceOf(FormData)
    expect((uploadInit.body as FormData).get('file')).toBeInstanceOf(File)
    expect(new Headers(uploadInit.headers).has('Content-Type')).toBe(false)

    await client.removeImage('d1', 'b02')
    expect(lastCall(fetchMock)).toEqual(['/api/v1/drafts/d1/blocks/b02/image', expect.objectContaining({ method: 'DELETE' })])

    await client.acceptImage('d1', 'img1')
    expect(lastCall(fetchMock)[0]).toBe('/api/v1/drafts/d1/media/img1/accept')

    await client.placeImage('d1', 'img1', 'b05')
    expect(lastCall(fetchMock)[0]).toBe('/api/v1/drafts/d1/media/img1/place')
    expect(JSON.parse(lastCall(fetchMock)[1].body as string)).toEqual({ block_id: 'b05' })

    await client.discardImage('d1', 'img1')
    expect(lastCall(fetchMock)[0]).toBe('/api/v1/drafts/d1/media/img1/discard')
  })

  it('descarga el archivo de una imagen con la identidad del docente', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('png', { headers: { 'Content-Type': 'image/png' } }))
    vi.stubGlobal('fetch', fetchMock)
    const client = new ApiClient({ getUserId: () => 'doc' })

    const blob = await client.fetchMediaFile('d1', 'img1')
    const [url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/drafts/d1/media/img1/file')
    expect(new Headers(init.headers).get('X-User-Id')).toBe('doc')
    expect(blob.size).toBe(3)

    fetchMock.mockResolvedValue(new Response(null, { status: 404 }))
    expect((await rejection(client.fetchMediaFile('d1', 'img2'))).status).toBe(404)
  })

  it('usa las rutas de cursos con el método de cada acción (D-03)', async () => {
    const course = { course_id: 'c1', name: '9no A', class_code: 'K7MP2Q', bundle_ids: [] }
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(jsonResponse(course)))
    vi.stubGlobal('fetch', fetchMock)
    const client = new ApiClient({ getUserId: () => 'doc' })

    await client.createCourse('9no A')
    let [url, init] = lastCall(fetchMock)
    expect([url, init.method, init.body]).toEqual(['/api/v1/courses', 'POST', JSON.stringify({ name: '9no A' })])

    await client.regenerateClassCode('c1')
    ;[url, init] = lastCall(fetchMock)
    expect([url, init.method]).toEqual(['/api/v1/courses/c1/class-code', 'POST'])

    await client.assignBundle('c1', 'b/1')
    ;[url, init] = lastCall(fetchMock)
    expect([url, init.method]).toEqual(['/api/v1/courses/c1/bundles/b%2F1', 'PUT'])

    await client.unassignBundle('c1', 'b1')
    ;[url, init] = lastCall(fetchMock)
    expect([url, init.method]).toEqual(['/api/v1/courses/c1/bundles/b1', 'DELETE'])
  })

  it('descarga el video final de un material del borrador con la identidad del docente (ADR-021)', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('mp4', { headers: { 'Content-Type': 'video/mp4' } }))
    vi.stubGlobal('fetch', fetchMock)
    const client = new ApiClient({ getUserId: () => 'doc' })

    const blob = await client.fetchMaterialFile('d1', 'mat1')
    const [url, init] = lastCall(fetchMock)
    expect(url).toBe('/api/v1/drafts/d1/materials/mat1/file')
    expect(new Headers(init.headers).get('X-User-Id')).toBe('doc')
    expect(blob.size).toBe(3)

    fetchMock.mockResolvedValue(new Response(null, { status: 404 }))
    expect((await rejection(client.fetchMaterialFile('d1', 'mat2'))).status).toBe(404)
  })
})

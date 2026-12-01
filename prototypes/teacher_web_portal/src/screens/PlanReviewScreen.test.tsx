import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { makeMaterializationJob, makePlanDraft, makePlanSkeleton } from '../test/factories'
import { renderRoutes } from '../test/render'
import { PlanReviewScreen } from './PlanReviewScreen'

vi.mock('../api/client', () => ({
  api: {
    createPlan: vi.fn(),
    listPlans: vi.fn(),
    getPlan: vi.fn(),
    updatePlan: vi.fn(),
    reviewPlan: vi.fn(),
    startMaterialization: vi.fn(),
    getMaterialization: vi.fn(),
    retryMaterialization: vi.fn(),
  },
  ApiClient: class {},
  ApiError: class ApiError extends Error {
    status: number
    reasons: string[]
    constructor(status: number, message: string, reasons: string[] = []) {
      super(message)
      this.status = status
      this.reasons = reasons
    }
  },
}))

// El grafo usa React Flow; para las pruebas de decisión se sustituye por un marcador.
vi.mock('../components/PathGraph', () => ({ PathGraph: () => null }))

import { api, ApiError } from '../api/client'

function renderPlan() {
  return renderRoutes(<Route path="/planes/:planId" element={<PlanReviewScreen />} />, '/planes/plan-1')
}

describe('PlanReviewScreen (Fase 3)', () => {
  beforeEach(() => {
    vi.mocked(api.getPlan).mockResolvedValue(makePlanDraft())
    vi.mocked(api.getMaterialization).mockRejectedValue(new ApiError(404, 'Sin trabajo'))
    vi.mocked(api.listPlans).mockResolvedValue([])
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('indica que los nodos se eligen y permite recorrerlos con Anterior y Siguiente (FR-D1)', async () => {
    const user = userEvent.setup()
    renderPlan()

    expect(await screen.findByText(/Haga clic en un nodo para ver su detalle/)).toBeInTheDocument()
    const detail = screen.getByRole('complementary', { name: 'Detalle del nodo' })
    expect(within(detail).getByText('Nodo 1 de 3')).toBeInTheDocument()
    expect(within(detail).getByRole('button', { name: 'Nodo anterior' })).toBeDisabled()

    await user.click(within(detail).getByRole('button', { name: 'Nodo siguiente' }))
    expect(within(detail).getByText('Nodo 2 de 3')).toBeInTheDocument()
    expect(within(detail).getByRole('heading', { name: 'Despeje con operaciones inversas' })).toBeInTheDocument()

    await user.click(within(detail).getByRole('button', { name: 'Nodo siguiente' }))
    expect(within(detail).getByText('Nodo 3 de 3')).toBeInTheDocument()
    expect(within(detail).getByRole('button', { name: 'Nodo siguiente' })).toBeDisabled()
  })

  it('al aprobar, la generación de contenido queda debajo de la estructura y la página baja a ella (FR-D4)', async () => {
    const user = userEvent.setup()
    const scrolled: Element[] = []
    const original = Element.prototype.scrollIntoView
    Element.prototype.scrollIntoView = function (this: Element) {
      scrolled.push(this)
    }
    try {
      vi.mocked(api.reviewPlan).mockResolvedValue(makePlanDraft({ status: 'PLAN_APPROVED' }))
      renderPlan()
      await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })
      await user.click(screen.getByRole('button', { name: 'Aprobar estructura' }))
      await user.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Confirmar' }))

      const generate = await screen.findByRole('button', { name: 'Generar contenido' })
      const detail = screen.getByRole('complementary', { name: 'Detalle del nodo' })
      // El panel de generación va después del grafo y del detalle en el documento.
      expect(detail.compareDocumentPosition(generate) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
      await waitFor(() => expect(scrolled.some((element) => element.contains(generate))).toBe(true))
    } finally {
      Element.prototype.scrollIntoView = original
    }
  })

  it('muestra la estructura, el nodo seleccionado y los recursos planificados', async () => {
    renderPlan()

    expect(
      await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i }),
    ).toBeInTheDocument()
    expect(screen.getAllByText('Estructura pendiente de revisión').length).toBeGreaterThan(0)
    expect(screen.getByRole('heading', { name: 'La igualdad como balanza' })).toBeInTheDocument()
    expect(screen.getAllByText('Analogía').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Evaluación').length).toBeGreaterThan(0)
    expect(screen.getByRole('button', { name: 'Aprobar estructura' })).toBeInTheDocument()
  })

  it('avisa al docente qué nodos de nivel Aplicar no tienen refuerzo', async () => {
    renderPlan()

    const notice = await screen.findByRole('status', { name: 'Nodos sin refuerzo' })
    const plan = makePlanSkeleton()
    const unreinforced = plan.nodes.find((node) => node.node_id === 'node_02')?.title as string
    expect(within(notice).getByText('Un nodo no tiene refuerzo')).toBeInTheDocument()
    expect(within(notice).getByText(unreinforced)).toBeInTheDocument()
    expect(within(notice).getByText(/Editar estructura/)).toBeInTheDocument()
  })

  it('no muestra el aviso cuando cada nodo de nivel Aplicar tiene su refuerzo', async () => {
    const plan = makePlanSkeleton()
    const source = plan.nodes.find((node) => node.node_id === 'node_02')!
    vi.mocked(api.getPlan).mockResolvedValue(
      makePlanDraft({
        plan: {
          ...plan,
          nodes: [
            ...plan.nodes,
            {
              ...source,
              node_id: 'node_04',
              title: 'Refuerzo del despeje',
              node_type: 'REMEDIATION',
              bloom_level: 'UNDERSTAND',
              planned_artifacts: source.planned_artifacts.map((artifact) => ({
                ...artifact,
                artifact_id: `${artifact.artifact_id}_ref`,
              })),
            },
          ],
          edges: [
            ...plan.edges,
            {
              source_node_id: 'node_02',
              target_node_id: 'node_04',
              edge_type: 'REMEDIATION_BRANCH',
              trigger_condition: { operator: 'LT', mastery_value: 0.5 },
            },
          ],
        },
      }),
    )

    renderPlan()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })
    expect(screen.queryByRole('status', { name: 'Nodos sin refuerzo' })).not.toBeInTheDocument()
  })

  it('aprueba la estructura y habilita la generación de contenido', async () => {
    const user = userEvent.setup()
    vi.mocked(api.reviewPlan).mockResolvedValue(makePlanDraft({ status: 'PLAN_APPROVED' }))

    renderPlan()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })
    await user.click(screen.getByRole('button', { name: 'Aprobar estructura' }))

    const dialog = await screen.findByRole('dialog')
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    await waitFor(() =>
      expect(api.reviewPlan).toHaveBeenCalledWith('plan-1', { action: 'APPROVE', comment: undefined }),
    )
    expect(await screen.findByRole('button', { name: 'Generar contenido' })).toBeInTheDocument()
    expect(screen.getAllByText('Estructura aprobada').length).toBeGreaterThan(0)
  })

  it('solicita ajustes con un comentario obligatorio', async () => {
    const user = userEvent.setup()
    vi.mocked(api.reviewPlan).mockResolvedValue(makePlanDraft({ status: 'CHANGES_REQUESTED' }))

    renderPlan()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })
    await user.click(screen.getByRole('button', { name: 'Pedir ajustes' }))

    const dialog = await screen.findByRole('dialog')
    await user.type(within(dialog).getByLabelText('¿Qué desea ajustar?'), 'Agregue un nodo de cierre.')
    await user.click(within(dialog).getByRole('button', { name: 'Confirmar' }))

    await waitFor(() =>
      expect(api.reviewPlan).toHaveBeenCalledWith('plan-1', {
        action: 'REQUEST_CHANGES',
        comment: 'Agregue un nodo de cierre.',
      }),
    )
    expect(await screen.findByRole('button', { name: 'Editar estructura' })).toBeInTheDocument()
  })

  it('edita la estructura y conserva los identificadores al guardar', async () => {
    const user = userEvent.setup()
    const updated = makePlanDraft({
      plan: makePlanSkeleton({
        curriculum_metadata: {
          ...makePlanSkeleton().curriculum_metadata,
          title: 'Ecuaciones lineales en contexto',
        },
      }),
    })
    vi.mocked(api.updatePlan).mockResolvedValue(updated)

    renderPlan()
    await screen.findByRole('heading', { level: 1, name: /Ecuaciones de Primer Grado/i })
    await user.click(screen.getByRole('button', { name: 'Editar estructura' }))

    const title = screen.getByLabelText('Título del camino')
    await user.clear(title)
    await user.type(title, 'Ecuaciones lineales en contexto')
    await user.click(screen.getByRole('button', { name: 'Guardar estructura' }))

    await waitFor(() => expect(api.updatePlan).toHaveBeenCalledTimes(1))
    const saved = vi.mocked(api.updatePlan).mock.calls[0][1]
    expect(saved.curriculum_metadata.title).toBe('Ecuaciones lineales en contexto')
    expect(saved.nodes.map((node) => node.node_id)).toEqual(['node_01', 'node_02', 'node_03'])
  })

  it('inicia la generación y muestra el avance por nodo', async () => {
    const user = userEvent.setup()
    vi.mocked(api.getPlan)
      .mockResolvedValueOnce(makePlanDraft({ status: 'PLAN_APPROVED' }))
      .mockResolvedValue(makePlanDraft({ status: 'MATERIALIZING', materialization_job_id: 'job-1' }))
    vi.mocked(api.startMaterialization).mockResolvedValue(makeMaterializationJob({ status: 'RUNNING' }))
    vi.mocked(api.getMaterialization).mockResolvedValue(makeMaterializationJob({ status: 'RUNNING' }))

    renderPlan()
    await screen.findByRole('button', { name: 'Generar contenido' })
    await user.click(screen.getByRole('button', { name: 'Generar contenido' }))

    await waitFor(() => expect(api.startMaterialization).toHaveBeenCalledWith('plan-1'))
    expect(await screen.findByText('Generando el contenido del camino')).toBeInTheDocument()
    expect(screen.getAllByText('En espera').length).toBeGreaterThan(0)
  })

  it('enlaza al borrador cuando el contenido está listo', async () => {
    vi.mocked(api.getPlan).mockResolvedValue(
      makePlanDraft({
        status: 'MATERIALIZED',
        materialization_job_id: 'job-1',
        materialized_draft_id: 'draft-9',
      }),
    )
    vi.mocked(api.getMaterialization).mockResolvedValue(
      makeMaterializationJob({ status: 'COMPLETED', draft_id: 'draft-9' }),
    )

    renderPlan()

    const links = await screen.findAllByRole('link', { name: 'Revisar el contenido' })
    expect(links).toHaveLength(1)
    expect(links[0]).toHaveAttribute('href', '/borradores/draft-9')
  })

  it('enlaza al borrador aunque el avance por nodo no esté disponible', async () => {
    vi.mocked(api.getPlan).mockResolvedValue(
      makePlanDraft({ status: 'MATERIALIZED', materialized_draft_id: 'draft-9' }),
    )

    renderPlan()

    expect(await screen.findByRole('link', { name: 'Revisar el contenido' })).toHaveAttribute(
      'href',
      '/borradores/draft-9',
    )
  })

  it('no anima el progreso cuando la generación se detuvo', async () => {
    vi.mocked(api.getPlan).mockResolvedValue(
      makePlanDraft({ status: 'MATERIALIZATION_FAILED', materialization_job_id: 'job-1' }),
    )
    vi.mocked(api.getMaterialization).mockResolvedValue(
      makeMaterializationJob({ status: 'PARTIAL', error: 'nodo fallido' }),
    )

    renderPlan()

    const panel = await screen.findByRole('region', { name: 'Generación de contenido' })
    expect(await within(panel).findByText('La generación se detuvo')).toBeInTheDocument()
    expect(panel.querySelector('.spinner')).toBeNull()
    expect(within(panel).getByRole('button', { name: 'Reintentar los nodos pendientes' })).toBeInTheDocument()
  })
})

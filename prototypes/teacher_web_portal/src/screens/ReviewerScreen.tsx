import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { api, ApiError } from '../api/client'
import type { EducationalArtifact, LearningNode, ReviewAction, ReviewableDraft } from '../api/types'
import { BloomPill, OriginBadge, StatusChip } from '../components/Chip'
import { DecisionBar } from '../components/DecisionBar'
import type { BlockRequest, DecisionScope } from '../components/DecisionBar'
import { DiffPanel } from '../components/DiffPanel'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import { HistoryPanel } from '../components/HistoryPanel'
import { MaterialAttachModal } from '../components/MaterialAttachModal'
import { MediaSlots, UnplacedMediaNotice } from '../components/MediaSlots'
import { Modal } from '../components/Modal'
import { NodeStepper } from '../components/NodeStepper'
import { PathGraph } from '../components/PathGraph'
import { PathProgress, draftPathStep } from '../components/PathProgress'
import { PhonePreview } from '../components/PhonePreview'
import type { PreviewImage } from '../components/PhonePreview'
import { useToast } from '../components/Toast'
import { VideoGuideBody } from '../components/VideoGuide'
import { FEATURES } from '../config/features'
import { getUserId } from '../state/session'
import { GRADE_OPTIONS, NODE_TYPE_META, SUBJECT_OPTIONS, artifactTypeLabel, blockLabel, labelOf } from '../domain/catalog'
import { useDraft } from '../hooks/useDrafts'
import { useDraftMedia } from '../hooks/useDraftMedia'
import { useMaterialFile } from '../hooks/useMaterialFile'
import { canPerform, isEditable } from '../utils/draftActions'
import { readingOrder } from '../utils/graph'
import { HELP } from '../domain/help'
import { Tooltip } from '../components/Tooltip'
import { scrollIntoViewIfNarrow, scrollToSection } from '../utils/scroll'

type Tab = 'revision' | 'historial'

export function ReviewerScreen() {
  const { draftId } = useParams<{ draftId: string }>()
  const navigate = useNavigate()
  const toast = useToast()
  const { draft, loading, error, setDraft } = useDraft(draftId)
  const media = useDraftMedia(draftId, draft?.revision)

  const [tab, setTab] = useState<Tab>('revision')
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null)
  const [selectedArtifactId, setSelectedArtifactId] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [blockers, setBlockers] = useState<string[]>([])
  const [videoNodeId, setVideoNodeId] = useState<string | null>(null)
  async function createNewVersion() {
    if (!draft) return
    setBusy(true)
    try {
      const next = await api.createNewVersion(draft.draft_id)
      toast.ok(
        `Versión ${next.version} en borrador`,
        'Sus estudiantes siguen recibiendo la versión aprobada hasta que apruebe esta.',
      )
      navigate(`/borradores/${next.draft_id}`)
    } catch (caught) {
      toast.error('No se pudo crear la versión nueva', (caught as ApiError).message)
    } finally {
      setBusy(false)
    }
  }
  // «Rehacer guía» (ADR-021): lección de video cuya guía se reemplaza.
  const [redoGuideArtifactId, setRedoGuideArtifactId] = useState<string | null>(null)
  const [attachArtifactId, setAttachArtifactId] = useState<string | null>(null)
  const [guideArtifactId, setGuideArtifactId] = useState<string | null>(null)
  const [blockRequest, setBlockRequest] = useState<BlockRequest | null>(null)

  useEffect(() => {
    if (!draft) return
    if (!selectedNodeId || !draft.bundle.nodes.some((node) => node.node_id === selectedNodeId)) {
      setSelectedNodeId(draft.bundle.nodes[0]?.node_id ?? null)
    }
  }, [draft, selectedNodeId])

  const selectedNode: LearningNode | null = useMemo(() => {
    if (!draft) return null
    return draft.bundle.nodes.find((node) => node.node_id === selectedNodeId) ?? draft.bundle.nodes[0] ?? null
  }, [draft, selectedNodeId])

  useEffect(() => {
    if (!selectedNode) return
    if (!selectedArtifactId || !selectedNode.artifacts.some((artifact) => artifact.artifact_id === selectedArtifactId)) {
      setSelectedArtifactId(selectedNode.artifacts[0]?.artifact_id ?? null)
    }
  }, [selectedNode, selectedArtifactId])

  const blockLabels = useMemo(
    () =>
      new Map(
        (draft?.bundle.nodes ?? []).flatMap((node) =>
          node.artifacts.flatMap((artifact) =>
            (artifact.content_payload.blocks ?? [])
              .filter((block) => block.block_id)
              .map((block) => [block.block_id as string, blockLabel(block)] as const),
          ),
        ),
      ),
    [draft],
  )

  const previewImages = useMemo(
    () =>
      Object.fromEntries(
        media.items.map((item) => [
          item.asset_id,
          {
            url: media.urls[item.asset_id],
            pending: item.status === 'PENDING_REVIEW',
            teacherFile: item.origin === 'TEACHER_MANUAL',
          } satisfies PreviewImage,
        ]),
      ),
    [media.items, media.urls],
  )

  /** Cada acción sobre una imagen guarda una versión nueva del borrador; las imágenes se recargan con ella. */
  async function refreshAfterMedia() {
    if (!draftId) return
    setDraft(await api.getDraft(draftId))
  }

  const selectedArtifact: EducationalArtifact | null = useMemo(() => {
    if (!selectedNode) return null
    return (
      selectedNode.artifacts.find((artifact) => artifact.artifact_id === selectedArtifactId) ??
      selectedNode.artifacts[0] ??
      null
    )
  }, [selectedNode, selectedArtifactId])

  /** Tras aprobar, la página baja a «Siguientes pasos» en vez de obligar a subir a la cabecera (FR-D4). */
  const [scrollToNextSteps, setScrollToNextSteps] = useState(false)
  const nodePanelRef = useRef<HTMLElement | null>(null)
  const nextStepsRef = useRef<HTMLElement | null>(null)
  const nodeOrder = useMemo(
    () => (draft ? readingOrder(draft.bundle.nodes, draft.bundle.edges) : []),
    [draft],
  )

  useEffect(() => {
    if (scrollToNextSteps && draft?.status === 'APPROVED') {
      scrollToSection(nextStepsRef.current)
      setScrollToNextSteps(false)
    }
  }, [scrollToNextSteps, draft?.status])

  /** Elegir un nodo desde el grafo o con Anterior/Siguiente; en pantallas angostas, el nodo queda debajo. */
  function selectNode(nodeId: string) {
    setSelectedNodeId(nodeId)
    setSelectedArtifactId(null)
    scrollIntoViewIfNarrow(nodePanelRef.current)
  }

  // Video final del docente en la vista del estudiante (ADR-021): solo se descarga el de la lección a la vista.
  const videoUrl = useMaterialFile(
    draft?.draft_id,
    selectedArtifact?.artifact_type === 'VIDEO_LESSON' ? selectedArtifact.content_payload.media_material_id : null,
  )
  async function handleDecision(action: ReviewAction, comment?: string, scope?: DecisionScope): Promise<boolean> {
    if (!draft) return false
    setBusy(true)
    setBlockers([])
    let updated: ReviewableDraft | null = null
    try {
      updated = await api.reviewDraft(draft.draft_id, { action, comment, ...scope })
      setDraft(updated)

      if (action === 'REQUEST_REGENERATION') {
        const byBlock = Boolean(scope?.target_block_ids?.length)
        toast.info(
          byBlock ? 'Rehaciendo la parte elegida' : 'Regenerando el camino',
          byBlock
            ? 'Solo cambiará esa parte; el resto del recurso se conserva.'
            : 'Aplicaremos sus instrucciones y conservaremos su material propio.',
        )
        updated = await api.regenerateDraft(draft.draft_id)
        setDraft(updated)
        if (!byBlock) {
          // Al rehacer una parte se conserva el recurso a la vista para comparar el resultado.
          setSelectedNodeId(updated.bundle.nodes[0]?.node_id ?? null)
          setSelectedArtifactId(null)
        }
        if (updated.generation_metrics.unchanged === true) {
          toast.info(
            'La nueva versión quedó igual',
            'No hubo cambios en el contenido. Pruebe con instrucciones más concretas.',
          )
        } else {
          toast.ok('Nueva versión lista', `Versión ${updated.bundle.version} pendiente de su revisión.`)
        }
      } else if (action === 'APPROVE') {
        setScrollToNextSteps(true)
        toast.ok('Camino aprobado y publicado', 'Más abajo encontrará los siguientes pasos.')
      } else if (action === 'REQUEST_CHANGES') {
        toast.info('Cambios solicitados', 'Puede editar los recursos o adjuntar su propio material.')
      } else if (action === 'REJECT') {
        toast.warn('Camino rechazado', 'El material no se publicará a los estudiantes.')
      }
      return true
    } catch (caught) {
      if (updated) setDraft(updated)
      const apiError = caught as ApiError
      if (apiError.status === 409) {
        setBlockers(apiError.reasons)
        toast.error('La acción no se pudo completar', apiError.message, apiError.reasons)
      } else if (apiError.status === 403) {
        toast.error('Sin permisos', 'Este borrador no está asignado a su cuenta.')
      } else if (apiError.status === 401) {
        toast.error('Sesión no válida', 'Vuelva a entrar al portal.')
      } else {
        toast.error('La acción no se pudo completar', apiError.message, apiError.reasons)
      }
      return false
    } finally {
      setBusy(false)
    }
  }

  async function downloadVideoBrief(artifactId: string) {
    if (!draft) return
    try {
      const markdown = await api.fetchVideoBriefMarkdown(draft.draft_id, artifactId)
      const blob = new Blob([markdown], { type: 'text/markdown' })
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = `guia-video-${artifactId.slice(0, 8)}.md`
      anchor.click()
      URL.revokeObjectURL(url)
    } catch (caught) {
      toast.error('No se pudo descargar la guía', (caught as ApiError).message)
    }
  }

  if (loading) return <LoadingBlock message="Cargando el borrador…" />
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
    if (apiError.status === 404) {
      return <EmptyState title="Ese borrador ya no existe" message="Puede que haya sido eliminado o que el enlace no sea válido." />
    }
    return <ErrorNotice message={error.message} />
  }
  if (!draft) return <EmptyState title="Borrador no encontrado" />

  const editable = isEditable(draft.status)
  const attachArtifact = draft.bundle.nodes
    .flatMap((node) => node.artifacts)
    .find((artifact) => artifact.artifact_id === attachArtifactId)
  const guideArtifact = draft.bundle.nodes
    .flatMap((node) => node.artifacts)
    .find((artifact) => artifact.artifact_id === guideArtifactId)

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <div className="row" style={{ gap: 'var(--space-2)' }}>
            <h1>{draft.bundle.curriculum_metadata.title}</h1>
            <StatusChip status={draft.status} />
            <span className="tag">v{draft.bundle.version}</span>
          </div>
          <p>
            {labelOf(SUBJECT_OPTIONS, draft.bundle.curriculum_metadata.subject)} ·{' '}
            {labelOf(GRADE_OPTIONS, draft.bundle.curriculum_metadata.target_level)} ·{' '}
            {draft.bundle.nodes.length} nodos · {draft.bundle.edges.length} transiciones
          </p>
        </div>
        <div className="row">
          <Link to="/borradores" className="btn btn--ghost">
            Volver a la bandeja
          </Link>
          {draft.status === 'APPROVED' ? (
            <Tooltip content={HELP.downloadPackage} placement="bottom" align="end">
              <a
                className="btn"
                href={api.bundleDownloadUrl(draft.bundle.bundle_id, draft.bundle.version)}
                download
              >
                Descargar paquete offline
              </a>
            </Tooltip>
          ) : null}
          {draft.status === 'APPROVED' && draft.owner_id === getUserId() ? (
            // ADR-019 (RU-D11): la versión aprobada no se edita; la nueva nace como borrador del mismo camino.
            <Tooltip content={HELP.newVersion} placement="bottom" align="end">
              <button type="button" className="btn" disabled={busy} onClick={() => void createNewVersion()}>
                Crear nueva versión
              </button>
            </Tooltip>
          ) : null}
        </div>
      </div>

      {FEATURES.skeletonFirst ? <PathProgress step={draftPathStep(draft.status)} /> : null}

      <div className="tabs">
        <button type="button" className={`tab${tab === 'revision' ? ' tab--active' : ''}`} onClick={() => setTab('revision')}>
          Revisión del camino
        </button>
        <button type="button" className={`tab${tab === 'historial' ? ' tab--active' : ''}`} onClick={() => setTab('historial')}>
          Historial
        </button>
      </div>

      {tab === 'historial' ? (
        <HistoryPanel draft={draft} />
      ) : (
        <>
          <UnplacedMediaNotice
            draftId={draft.draft_id}
            bundle={draft.bundle}
            items={media.items}
            urls={media.urls}
            editable={editable}
            onChanged={refreshAfterMedia}
          />

          <div className="reviewer-grid">
            <section className="panel">
              <div className="panel__header">
                <strong>Grafo del camino</strong>
                {/* El grafo solo dibuja la estructura; el contenido se revisa en la vista del estudiante. */}
                <span className="graph-hint">
                  Muestra el esqueleto del camino: sus nodos y cómo se conectan. Para ver el contenido de un nodo,
                  selecciónelo y revíselo en «Vista del estudiante».
                </span>
              </div>
              <div className="panel__body" style={{ padding: 0 }}>
                <PathGraph
                  bundle={draft.bundle}
                  selectedNodeId={selectedNode?.node_id ?? null}
                  onSelectNode={selectNode}
                />
              </div>
            </section>

            <section className="panel" ref={nodePanelRef} aria-label="Nodo seleccionado">
              <div className="panel__header">
                <div className="grow">
                  <NodeStepper order={nodeOrder} selectedId={selectedNode?.node_id ?? null} onSelect={selectNode} />
                  <strong style={{ display: 'block', marginTop: 6 }}>{selectedNode?.title ?? 'Nodo'}</strong>
                  <div className="row" style={{ gap: 6, marginTop: 4 }}>
                    {selectedNode ? (
                      <>
                        <span className="tag">{NODE_TYPE_META[selectedNode.node_type].label}</span>
                        <BloomPill level={selectedNode.bloom_level} />
                        <span className="tag" title="Dominio mínimo para avanzar">
                          Dominio {Math.round(selectedNode.mastery_threshold * 100)}%
                        </span>
                      </>
                    ) : null}
                  </div>
                </div>
              </div>
              <div className="panel__body stack">
                {!selectedNode ? (
                  <EmptyState title="Este camino no tiene nodos" />
                ) : selectedNode.artifacts.length === 0 ? (
                  <EmptyState title="Este nodo no tiene recursos" />
                ) : (
                  selectedNode.artifacts.map((artifact) => (
                    <article
                      key={artifact.artifact_id}
                      className={`artifact-card${artifact.artifact_id === selectedArtifact?.artifact_id ? ' artifact-card--active' : ''}`}
                      onClick={() => setSelectedArtifactId(artifact.artifact_id)}
                    >
                      <div className="row" style={{ gap: 'var(--space-2)' }}>
                        <strong>{artifactTypeLabel(artifact.artifact_type)}</strong>
                        <OriginBadge origin={artifact.origin} />
                      </div>

                      <p className="artifact-card__text">
                        {artifact.artifact_type === 'VIDEO_LESSON'
                          ? artifact.content_payload.video_brief?.script_summary ??
                            'Guion pendiente: genérelo con sus indicaciones y luego produzca el video.'
                          : artifact.content_payload.text_content}
                      </p>

                      <div className="row" style={{ gap: 'var(--space-2)' }}>
                        {editable ? (
                          <Tooltip content={HELP.editArtifact} align="start">
                            <button
                              type="button"
                              className="btn btn--sm"
                              onClick={(event) => {
                                event.stopPropagation()
                                navigate(`/borradores/${draft.draft_id}/artefactos/${artifact.artifact_id}/editar`)
                              }}
                            >
                              Editar
                            </button>
                          </Tooltip>
                        ) : null}

                        {artifact.artifact_type === 'VIDEO_LESSON' ? (
                          <>
                            {artifact.content_payload.video_brief ? (
                              <>
                                <Tooltip content={HELP.viewScript}>
                                  <button
                                    type="button"
                                    className="btn btn--sm"
                                    onClick={(event) => {
                                      event.stopPropagation()
                                      setGuideArtifactId(artifact.artifact_id)
                                    }}
                                  >
                                    Ver guion y prompts
                                  </button>
                                </Tooltip>
                                <Tooltip content={HELP.downloadScript}>
                                  <button
                                    type="button"
                                    className="btn btn--sm"
                                    onClick={(event) => {
                                      event.stopPropagation()
                                      void downloadVideoBrief(artifact.artifact_id)
                                    }}
                                  >
                                    Descargar guion (.md)
                                  </button>
                                </Tooltip>
                                {editable && !artifact.content_payload.media_material_id ? (
                                  <button
                                    type="button"
                                    className="btn btn--sm"
                                    onClick={(event) => {
                                      event.stopPropagation()
                                      setRedoGuideArtifactId(artifact.artifact_id)
                                      setVideoNodeId(selectedNode?.node_id ?? null)
                                    }}
                                  >
                                    Rehacer guía
                                  </button>
                                ) : null}
                              </>
                            ) : editable && selectedNode ? (
                              <Tooltip content={HELP.generateScript}>
                                <button
                                  type="button"
                                  className="btn btn--sm btn--primary"
                                  onClick={(event) => {
                                    event.stopPropagation()
                                    setVideoNodeId(selectedNode.node_id)
                                  }}
                                >
                                  Generar guion
                                </button>
                              </Tooltip>
                            ) : null}
                            <Tooltip content={HELP.uploadVideo}>
                              <button
                                type="button"
                                className={`btn btn--sm${artifact.content_payload.media_material_id || !artifact.content_payload.video_brief ? '' : ' btn--primary'}`}
                                onClick={(event) => {
                                  event.stopPropagation()
                                  setAttachArtifactId(artifact.artifact_id)
                                }}
                              >
                                {artifact.content_payload.media_material_id ? 'Reemplazar video final' : 'Subir video final'}
                              </button>
                            </Tooltip>
                          </>
                        ) : (
                          <Tooltip content={HELP.replaceWithMaterial}>
                            <button
                              type="button"
                              className="btn btn--sm"
                              onClick={(event) => {
                                event.stopPropagation()
                                setAttachArtifactId(artifact.artifact_id)
                              }}
                            >
                              Reemplazar con mi material
                            </button>
                          </Tooltip>
                        )}

                        {artifact.content_payload.media_material_id ? (
                          <span className="tag">material propio aplicado</span>
                        ) : null}
                      </div>
                    </article>
                  ))
                )}
                {editable && selectedNode ? (
                  <div>
                    <Tooltip content={HELP.generateScript} align="start">
                      <button
                        type="button"
                        className="btn btn--sm"
                        onClick={() => {
                          setRedoGuideArtifactId(null)
                          setVideoNodeId(selectedNode.node_id)
                        }}
                      >
                        Generar guion de video
                      </button>
                    </Tooltip>
                  </div>
                ) : null}
                {selectedArtifact ? (
                  <MediaSlots
                    draftId={draft.draft_id}
                    artifact={selectedArtifact}
                    items={media.items}
                    urls={media.urls}
                    editable={editable}
                    onChanged={refreshAfterMedia}
                  />
                ) : null}
              </div>
            </section>

            <section className="panel">
              <div className="panel__header">
                <strong>Vista del estudiante</strong>
              </div>
              <div className="panel__body preview-panel">
                {selectedNode && selectedArtifact ? (
                  <PhonePreview
                    node={selectedNode}
                    artifact={selectedArtifact}
                    images={previewImages}
                    videoUrl={videoUrl}
                    onRegenerateBlock={
                      !busy &&
                      canPerform(draft.status, 'REQUEST_REGENERATION') &&
                      selectedArtifact.origin !== 'TEACHER_MANUAL'
                        ? (block) => {
                            if (!block.block_id) return
                            setBlockRequest({
                              blockId: block.block_id,
                              label: blockLabel(block),
                              artifactLabel: artifactTypeLabel(selectedArtifact.artifact_type),
                            })
                          }
                        : undefined
                    }
                  />
                ) : (
                  <EmptyState title="Seleccione un recurso" message="Elija un recurso del nodo para verlo como lo verá el estudiante." />
                )}
              </div>
            </section>
          </div>

          <DiffPanel
            draftId={draft.draft_id}
            revision={draft.revision}
            nodes={draft.bundle.nodes.map((node) => ({ node_id: node.node_id, title: node.title }))}
            blockLabels={blockLabels}
          />

          {draft.status === 'APPROVED' ? (
            <section className="card next-steps" ref={nextStepsRef} aria-label="Siguientes pasos">
              <div className="card__header">
                <h2>Camino publicado: siguientes pasos</h2>
              </div>
              <div className="card__body stack">
                <p className="muted">
                  Los estudiantes lo recibirán cuando lo asigne a un curso y sincronicen la app.
                </p>
                <div className="row">
                  <Tooltip content={HELP.assignCourse} align="start">
                    <Link to="/cursos" className="btn btn--primary">
                      Asignar a un curso
                    </Link>
                  </Tooltip>
                  <Tooltip content={HELP.downloadPackage}>
                    <a className="btn" href={api.bundleDownloadUrl(draft.bundle.bundle_id, draft.bundle.version)} download>
                      Descargar paquete offline
                    </a>
                  </Tooltip>
                  {draft.owner_id === getUserId() ? (
                    <Tooltip content={HELP.newVersion}>
                      <button type="button" className="btn" disabled={busy} onClick={() => void createNewVersion()}>
                        Crear nueva versión
                      </button>
                    </Tooltip>
                  ) : null}
                </div>
              </div>
            </section>
          ) : null}

          <DecisionBar
            status={draft.status}
            busy={busy}
            blockers={blockers}
            nodes={draft.bundle.nodes.map((node) => ({
              node_id: node.node_id,
              title: node.title,
              edited: node.artifacts.some((artifact) => artifact.origin === 'TEACHER_EDITED'),
            }))}
            selectedNodeId={selectedNodeId}
            blockRequest={blockRequest}
            onBlockRequestClosed={() => setBlockRequest(null)}
            onSubmit={handleDecision}
          />
        </>
      )}

      {videoNodeId ? (
        <VideoGuideModal
          draftId={draft.draft_id}
          nodeId={videoNodeId}
          artifactId={redoGuideArtifactId}
          onClose={() => {
            setVideoNodeId(null)
            setRedoGuideArtifactId(null)
          }}
          onGenerated={(updated) => {
            setDraft(updated)
            toast.ok(
              redoGuideArtifactId ? 'Guía de video rehecha' : 'Guion de video creado',
              'Revise el guion y los prompts, produzca el video con su herramienta y súbalo como video final.',
            )
          }}
        />
      ) : null}

      {attachArtifactId && attachArtifact ? (
        <MaterialAttachModal
          open
          draftId={draft.draft_id}
          targetArtifactId={attachArtifact.artifact_id}
          artifactLabel={artifactTypeLabel(attachArtifact.artifact_type)}
          onClose={() => setAttachArtifactId(null)}
          onAttached={(updated) => setDraft(updated)}
        />
      ) : null}

      {guideArtifact?.content_payload.video_brief ? (
        <Modal
          open
          size="lg"
          title={guideArtifact.content_payload.video_brief.title}
          onClose={() => setGuideArtifactId(null)}
          footer={
            <>
              <button type="button" className="btn" onClick={() => setGuideArtifactId(null)}>
                Cerrar
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => void downloadVideoBrief(guideArtifact.artifact_id)}
              >
                Descargar guía (.md)
              </button>
              <button
                type="button"
                className="btn btn--primary"
                onClick={() => {
                  const artifactId = guideArtifact.artifact_id
                  setGuideArtifactId(null)
                  setAttachArtifactId(artifactId)
                }}
              >
                Subir video final
              </button>
            </>
          }
        >
          <VideoGuideBody
            brief={guideArtifact.content_payload.video_brief}
            mediaAttached={Boolean(guideArtifact.content_payload.media_material_id)}
          />
        </Modal>
      ) : null}
    </div>
  )
}

function VideoGuideModal({
  draftId,
  nodeId,
  artifactId,
  onClose,
  onGenerated,
}: {
  draftId: string
  nodeId: string
  /** Lección de video cuya guía se rehace; sin ella se añade un recurso de video nuevo. */
  artifactId: string | null
  onClose: () => void
  onGenerated: (draft: ReviewableDraft) => void
}) {
  const toast = useToast()
  const [instructions, setInstructions] = useState('')
  const [duration, setDuration] = useState(240)
  const [busy, setBusy] = useState(false)

  async function handleGenerate() {
    setBusy(true)
    try {
      const updated = await api.createVideoLesson(draftId, nodeId, {
        instructions: instructions.trim(),
        max_duration_seconds: duration,
        ...(artifactId ? { artifact_id: artifactId } : {}),
      })
      onGenerated(updated)
      onClose()
    } catch (caught) {
      toast.error(artifactId ? 'No se pudo rehacer la guía de video' : 'No se pudo crear la guía de video', (caught as ApiError).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal
      open
      title={artifactId ? 'Rehacer guía de video' : 'Generar guion y prompts del video'}
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn" onClick={onClose} disabled={busy}>
            Cancelar
          </button>
          <button type="button" className="btn btn--primary" onClick={() => void handleGenerate()} disabled={busy}>
            {busy ? <span className="spinner" aria-hidden /> : null}
            {busy ? 'Generando el guion…' : artifactId ? 'Rehacer guía' : 'Generar guion'}
          </button>
        </>
      }
    >
      <div className="stack">
        <div className="callout callout--info">
          <strong>No se genera el video.</strong> Se genera el guion por escenas, la narración y los prompts para que
          usted produzca el video con una herramienta como Google Flow y luego lo suba como video final.
          {artifactId ? ' La guía nueva reemplaza a la actual de este video.' : null}
        </div>
        <div className="field">
          <label htmlFor="video-instructions">Indicaciones adicionales para el guion (opcional)</label>
          <textarea
            id="video-instructions"
            className="textarea"
            value={instructions}
            onChange={(event) => setInstructions(event.target.value)}
            rows={4}
            maxLength={1500}
            placeholder="Ej.: use ejemplos con precios de la tienda del barrio, un personaje que sea estudiante de 9.º y lenguaje sencillo; evite fórmulas en pantalla."
          />
          <span className="field__hint">
            Se usan al generar el guion: público, ejemplos, tono, personajes o lo que no debe aparecer. Puede tardar hasta
            un minuto.
          </span>
        </div>
        <div className="field">
          <label htmlFor="video-duration">Duración máxima (segundos)</label>
          <input
            id="video-duration"
            className="input"
            type="number"
            min={30}
            max={600}
            step={30}
            value={duration}
            onChange={(event) => setDuration(Number(event.target.value))}
          />
          <span className="field__hint">Recomendado: entre 30 y 360 segundos; un video corto por nodo mantiene mejor la atención.</span>
        </div>
      </div>
    </Modal>
  )
}

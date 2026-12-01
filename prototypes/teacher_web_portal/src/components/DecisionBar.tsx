import { useEffect, useState } from 'react'

import type { ReviewAction, ReviewScopeMode, ReviewStatus } from '../api/types'
import { ACTION_LABELS, STATUS_META } from '../domain/catalog'
import { canPerform, commentRequired } from '../utils/draftActions'
import { ACTION_HELP, STATUS_HELP } from '../domain/help'
import { Tooltip } from './Tooltip'
import { ConfirmDialog, Modal } from './Modal'

export interface DecisionScope {
  scope_mode: ReviewScopeMode
  target_node_ids?: string[]
  target_block_ids?: string[]
}

/** Parte de un recurso que el docente pidió rehacer desde la vista del estudiante (B-D12). */
export interface BlockRequest {
  blockId: string
  /** Nombre docente de la parte (p. ej. «Pasos de la solución»). */
  label: string
  /** Nombre del recurso que la contiene. */
  artifactLabel: string
}

type ScopeChoice = ReviewScopeMode | 'BLOCK'

export interface DecisionBarProps {
  status: ReviewStatus
  busy: boolean
  blockers?: string[]
  /** Nodos del camino, para elegir el ámbito de la regeneración; `edited` si tienen recursos editados por el docente. */
  nodes?: { node_id: string; title: string; edited?: boolean }[]
  /** Nodo seleccionado en el grafo: ámbito propuesto por defecto. */
  selectedNodeId?: string | null
  /** Si llega, se abre la regeneración con solo esa parte como ámbito. */
  blockRequest?: BlockRequest | null
  /** Se llama al cerrar la ventana abierta por `blockRequest`. */
  onBlockRequestClosed?: () => void
  /** Devuelve `true` si la acción se aplicó; en caso contrario la ventana permanece abierta. */
  onSubmit: (action: ReviewAction, comment?: string, scope?: DecisionScope) => Promise<boolean>
}

const COMMENT_HINTS: Partial<Record<ReviewAction, string>> = {
  REQUEST_CHANGES: 'Indique qué debe ajustarse. Luego podrá editar los recursos o adjuntar su propio material.',
  REQUEST_REGENERATION:
    'Escriba las instrucciones para la nueva generación (p. ej. “use ejemplos del campo”). Su material propio subido se conserva; las ediciones de texto se reemplazan por la nueva versión.',
  REJECT: 'Explique por qué este material no se usará. El rechazo es definitivo.',
}

const COMMENT_LABELS: Partial<Record<ReviewAction, string>> = {
  REQUEST_CHANGES: '¿Qué desea cambiar?',
  REQUEST_REGENERATION: 'Instrucciones para la nueva generación',
  REJECT: 'Motivo del rechazo',
}

export function DecisionBar({
  status,
  busy,
  blockers = [],
  nodes = [],
  selectedNodeId,
  blockRequest = null,
  onBlockRequestClosed,
  onSubmit,
}: DecisionBarProps) {
  const [pendingAction, setPendingAction] = useState<ReviewAction | null>(null)
  const [comment, setComment] = useState('')
  const [scopeChoice, setScopeChoice] = useState<ScopeChoice>('NODES')

  useEffect(() => {
    if (!blockRequest) return
    setComment('')
    setScopeChoice('BLOCK')
    setPendingAction('REQUEST_REGENERATION')
  }, [blockRequest])

  const needsComment = pendingAction ? commentRequired(pendingAction) : false
  const isApprove = pendingAction === 'APPROVE'
  const canConfirm = pendingAction !== null && (!needsComment || comment.trim().length > 0)
  const isRegeneration = pendingAction === 'REQUEST_REGENERATION'
  const selectedNode = nodes.find((node) => node.node_id === selectedNodeId) ?? null
  // Las ediciones del docente en recursos completos dentro del ámbito pueden reemplazarse (B-D13).
  const editsAtRisk =
    isRegeneration &&
    ((scopeChoice === 'NODES' && Boolean(selectedNode?.edited)) ||
      (scopeChoice === 'FULL_PATH' && nodes.some((node) => node.edited)))

  function openAction(action: ReviewAction) {
    setComment('')
    setScopeChoice(selectedNodeId ? 'NODES' : 'FULL_PATH')
    setPendingAction(action)
  }

  function close() {
    setPendingAction(null)
    setComment('')
    if (blockRequest) onBlockRequestClosed?.()
  }

  async function confirm() {
    if (!pendingAction || !canConfirm) return
    let scope: DecisionScope | undefined
    if (isRegeneration && scopeChoice === 'BLOCK' && blockRequest) {
      scope = { scope_mode: 'NODES', target_block_ids: [blockRequest.blockId] }
    } else if (isRegeneration && scopeChoice === 'NODES' && selectedNodeId) {
      scope = { scope_mode: 'NODES', target_node_ids: [selectedNodeId] }
    }
    const applied = await onSubmit(pendingAction, needsComment ? comment.trim() : undefined, scope)
    if (applied) close()
  }

  return (
    <div className="decision-bar">
      <div className="decision-bar__state">
        <span className="faint" style={{ fontSize: 12.5 }}>
          Estado actual
        </span>
        <Tooltip content={STATUS_HELP[status]} align="start">
          <strong>{STATUS_META[status].label}</strong>
        </Tooltip>
      </div>
      <div className="decision-bar__actions">
        <Tooltip content={ACTION_HELP.REJECT}>
          <button
            type="button"
            className="btn btn--danger"
            disabled={busy || !canPerform(status, 'REJECT')}
            onClick={() => openAction('REJECT')}
          >
            {ACTION_LABELS.REJECT}
          </button>
        </Tooltip>
        <Tooltip content={ACTION_HELP.REQUEST_REGENERATION}>
          <button
            type="button"
            className="btn"
            disabled={busy || !canPerform(status, 'REQUEST_REGENERATION')}
            onClick={() => openAction('REQUEST_REGENERATION')}
          >
            {ACTION_LABELS.REQUEST_REGENERATION}
          </button>
        </Tooltip>
        <Tooltip content={ACTION_HELP.REQUEST_CHANGES}>
          <button
            type="button"
            className="btn"
            disabled={busy || !canPerform(status, 'REQUEST_CHANGES')}
            onClick={() => openAction('REQUEST_CHANGES')}
          >
            {ACTION_LABELS.REQUEST_CHANGES}
          </button>
        </Tooltip>
        <Tooltip content={ACTION_HELP.APPROVE} align="end">
          <button
            type="button"
            className="btn btn--primary"
            disabled={busy || !canPerform(status, 'APPROVE')}
            onClick={() => openAction('APPROVE')}
          >
            {ACTION_LABELS.APPROVE}
          </button>
        </Tooltip>
      </div>

      {isApprove ? (
        <ConfirmDialog
          open
          title="Aprobar y publicar"
          message="Al aprobar, el camino se empaqueta y queda disponible para distribuirlo a los cursos."
          confirmLabel="Aprobar y publicar"
          busy={busy}
          onConfirm={confirm}
          onCancel={close}
        >
          <ul className="checklist">
            <li>Revise los nodos y recursos del camino.</li>
            <li>Todo video debe tener su archivo final subido.</li>
            <li>El material multimedia no debe superar 400 MB por camino.</li>
          </ul>
          {blockers.length > 0 ? (
            <div className="callout callout--danger" style={{ marginTop: 'var(--space-3)' }}>
              <strong>La aprobación está bloqueada:</strong>
              <ul style={{ paddingLeft: 18, marginTop: 4 }}>
                {blockers.map((blocker) => (
                  <li key={blocker}>{blocker}</li>
                ))}
              </ul>
            </div>
          ) : null}
        </ConfirmDialog>
      ) : (
        <Modal
          open={pendingAction !== null}
          title={pendingAction ? ACTION_LABELS[pendingAction] : ''}
          onClose={close}
          size="sm"
          footer={
            <>
              <button type="button" className="btn" onClick={close} disabled={busy}>
                Cancelar
              </button>
              <button
                type="button"
                className={pendingAction === 'REJECT' ? 'btn btn--danger' : 'btn btn--primary'}
                onClick={confirm}
                disabled={busy || !canConfirm}
              >
                {busy ? <span className="spinner" aria-hidden /> : null}
                Confirmar
              </button>
            </>
          }
        >
          <div className="field">
            <label htmlFor="decision-comment">
              {pendingAction ? COMMENT_LABELS[pendingAction] ?? 'Comentario' : 'Comentario'}
            </label>
            <textarea
              id="decision-comment"
              className="textarea"
              value={comment}
              onChange={(event) => setComment(event.target.value)}
              autoFocus
              rows={4}
              aria-invalid={needsComment && comment.trim().length === 0}
            />
            <span className="field__hint">
              {isRegeneration && scopeChoice === 'BLOCK'
                ? 'Escriba qué debe cambiar en esta parte (p. ej. “explique por qué se resta 5”). El resto del recurso no cambia.'
                : pendingAction
                  ? COMMENT_HINTS[pendingAction]
                  : ''}
            </span>
          </div>
          {isRegeneration ? (
            <fieldset className="field" style={{ marginTop: 'var(--space-3)' }}>
              <legend style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 'var(--space-2)' }}>
                ¿Qué desea regenerar?
              </legend>
              {blockRequest ? (
                <label className="radio" style={{ marginBottom: 'var(--space-2)' }}>
                  <input
                    type="radio"
                    name="regen-scope"
                    checked={scopeChoice === 'BLOCK'}
                    onChange={() => setScopeChoice('BLOCK')}
                  />
                  <span>
                    Solo esta parte: {blockRequest.label} ({blockRequest.artifactLabel})
                  </span>
                </label>
              ) : null}
              <label className="radio">
                <input
                  type="radio"
                  name="regen-scope"
                  checked={scopeChoice === 'NODES'}
                  disabled={!selectedNode}
                  onChange={() => setScopeChoice('NODES')}
                />
                <span>
                  Solo el nodo seleccionado
                  {selectedNode ? `: ${selectedNode.title}` : ' (seleccione un nodo en el grafo)'}
                </span>
              </label>
              <label className="radio" style={{ marginTop: 'var(--space-2)' }}>
                <input
                  type="radio"
                  name="regen-scope"
                  checked={scopeChoice === 'FULL_PATH'}
                  onChange={() => setScopeChoice('FULL_PATH')}
                />
                <span>Todo el camino (puede cambiar el número de nodos y sus pasos)</span>
              </label>
              <span className="field__hint">
                {scopeChoice === 'BLOCK'
                  ? 'Solo cambia esta parte; el resto del recurso y del camino se conserva exactamente como está.'
                  : 'Al regenerar solo un nodo, el resto del camino se conserva exactamente como está.'}
              </span>
              {editsAtRisk ? (
                <div className="callout callout--warn" role="note" style={{ marginTop: 'var(--space-2)' }}>
                  {scopeChoice === 'NODES' ? 'Este nodo tiene' : 'El camino tiene'} recursos que usted editó. Al
                  regenerar, esas ediciones pueden reemplazarse. Para conservarlas, use «Rehacer esta parte» en la
                  vista del estudiante.
                </div>
              ) : null}
            </fieldset>
          ) : null}
        </Modal>
      )}
    </div>
  )
}

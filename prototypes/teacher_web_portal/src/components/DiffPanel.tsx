/**
 * «Cambios de esta versión» (D-07): explica en lenguaje docente qué cambió respecto de la versión
 * anterior. Los datos provienen del servidor (`GET /drafts/{id}/diff`), que compara la versión vigente con
 * la instantánea anterior; el portal solo los redacta sin jerga técnica (RF-05).
 */

import { useEffect, useState } from 'react'

import { api } from '../api/client'
import type { BundleDiff, ChangedArtifact, ChangedEdge } from '../api/types'
import { ARTIFACT_TYPE_OPTIONS } from '../domain/catalog'

const ARTIFACT_LABELS = new Map<string, string>(
  ARTIFACT_TYPE_OPTIONS.map((option) => [option.value, option.label]),
)

const NODE_FIELD_LABELS: Record<string, string> = {
  title: 'el título',
  node_type: 'el tipo de paso',
  bloom_level: 'el nivel de exigencia',
  concept_key: 'la clave conceptual',
  mastery_threshold: 'la nota mínima para avanzar',
  artifacts: 'sus recursos',
}

const ARTIFACT_FIELD_LABELS: Record<string, string> = {
  artifact_type: 'el tipo de recurso',
  origin: 'el origen del contenido',
  text_content: 'el texto',
  hints: 'las pistas',
  assessment_rubric: 'la evaluación',
  static_templates: 'las plantillas de retroalimentación',
  video_brief: 'la guía de video',
  media_material_id: 'el archivo subido',
  rich_content: 'la visualización interactiva',
  blocks: 'las partes del recurso',
}

// Campos que el servidor deriva de las partes: si hay detalle por parte, no se repiten.
const DERIVED_FROM_BLOCKS = new Set(['text_content', 'assessment_rubric', 'blocks'])

function joinFields(fields: string[], labels: Record<string, string>): string {
  const names = fields.map((field) => labels[field] ?? field)
  if (names.length === 1) return names[0]
  return `${names.slice(0, -1).join(', ')} y ${names[names.length - 1]}`
}

function artifactLabel(artifact: ChangedArtifact): string {
  return ARTIFACT_LABELS.get(artifact.artifact_type) ?? 'Recurso'
}

function quoted(ids: string[], blockLabels: Map<string, string>): string {
  const names = ids.map((id) => `«${blockLabels.get(id) ?? 'una parte'}»`)
  if (names.length === 1) return names[0]
  return `${names.slice(0, -1).join(', ')} y ${names[names.length - 1]}`
}

/** Frases sobre las partes de un recurso; `blockLabels` nombra las partes de la versión vigente. */
function describeBlockChanges(changes: NonNullable<ChangedArtifact['blocks']>, blockLabels: Map<string, string>): string[] {
  const parts: string[] = []
  if (changes.modified.length) parts.push(`cambió ${quoted(changes.modified, blockLabels)}`)
  if (changes.added.length) parts.push(`se añadió ${quoted(changes.added, blockLabels)}`)
  if (changes.removed.length) {
    parts.push(changes.removed.length === 1 ? 'se quitó una parte' : `se quitaron ${changes.removed.length} partes`)
  }
  if (changes.reordered) parts.push('cambió el orden de las partes')
  return parts
}

/** Redacta el diff como frases para el docente (exportada para las pruebas). */
export function describeChanges(
  changes: BundleDiff,
  nodeTitles: Map<string, string>,
  blockLabels: Map<string, string> = new Map(),
): string[] {
  const titleOf = (nodeId: string) => nodeTitles.get(nodeId) ?? nodeId
  const edgeLine = (edge: ChangedEdge, verb: string) =>
    `${verb} una conexión de «${titleOf(edge.source_node_id)}» hacia «${titleOf(edge.target_node_id)}».`

  const lines: string[] = []
  for (const node of changes.nodes_added) lines.push(`Se añadió el paso «${node.title}».`)
  for (const node of changes.nodes_removed) lines.push(`Se quitó el paso «${node.title}».`)
  for (const node of changes.nodes_modified) {
    lines.push(`En el paso «${node.title}» cambió ${joinFields(node.fields ?? [], NODE_FIELD_LABELS)}.`)
  }
  for (const artifact of changes.artifacts_added) {
    lines.push(`Se añadió «${artifactLabel(artifact)}» en el paso «${titleOf(artifact.node_id)}».`)
  }
  for (const artifact of changes.artifacts_removed) {
    lines.push(`Se quitó «${artifactLabel(artifact)}» del paso «${titleOf(artifact.node_id)}».`)
  }
  for (const artifact of changes.artifacts_modified) {
    const where = `En «${artifactLabel(artifact)}» del paso «${titleOf(artifact.node_id)}»`
    const parts = artifact.blocks ? describeBlockChanges(artifact.blocks, blockLabels) : []
    if (parts.length === 0) {
      lines.push(`${where} cambió ${joinFields(artifact.fields ?? [], ARTIFACT_FIELD_LABELS)}.`)
      continue
    }
    const others = (artifact.fields ?? []).filter((field) => !DERIVED_FROM_BLOCKS.has(field))
    const tail = others.length ? ` También cambió ${joinFields(others, ARTIFACT_FIELD_LABELS)}.` : ''
    lines.push(`${where}: ${parts.join('; ')}.${tail}`)
  }
  for (const edge of changes.edges_added) lines.push(edgeLine(edge, 'Se añadió'))
  for (const edge of changes.edges_removed) lines.push(edgeLine(edge, 'Se quitó'))
  return lines
}

export interface DiffPanelProps {
  draftId: string
  /** Revisión vigente: al cambiar, el panel vuelve a pedir la comparación al servidor. */
  revision: number
  nodes: { node_id: string; title: string }[]
  /** Nombre docente de cada parte de la versión vigente, por `block_id`. */
  blockLabels?: Map<string, string>
}

export function DiffPanel({ draftId, revision, nodes, blockLabels }: DiffPanelProps) {
  const [changes, setChanges] = useState<BundleDiff | null>(null)
  const [fromVersion, setFromVersion] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setError(null)
    api
      .getDraftDiff(draftId)
      .then((result) => {
        if (!active) return
        setChanges(result.changes)
        setFromVersion(result.is_initial ? null : (result.from?.bundle_version ?? null))
      })
      .catch(() => {
        if (active) setError('No se pudieron cargar los cambios de esta versión.')
      })
    return () => {
      active = false
    }
  }, [draftId, revision])

  const nodeTitles = new Map(nodes.map((node) => [node.node_id, node.title]))
  const lines = changes ? describeChanges(changes, nodeTitles, blockLabels) : []

  return (
    <section className="card" aria-labelledby={`diff-${draftId}`}>
      <div className="card__header">
        <h2 id={`diff-${draftId}`}>Cambios de esta versión</h2>
        {fromVersion !== null ? (
          <span className="faint" style={{ fontSize: 12.5 }}>
            Respecto de la versión {fromVersion}
          </span>
        ) : null}
      </div>
      <div className="card__body">
        {error ? (
          <p className="muted">{error}</p>
        ) : changes === null ? (
          <p className="muted">Comparando con la versión anterior…</p>
        ) : lines.length === 0 ? (
          <p className="muted">
            El camino sigue igual que en la versión anterior. Si acaba de pedir un cambio, aún no se ha
            aplicado.
          </p>
        ) : (
          <ul className="diff-list">
            {lines.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}

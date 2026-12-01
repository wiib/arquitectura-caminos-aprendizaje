import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { api, ApiError } from '../api/client'
import type { DraftSummary, MaterialRole, ReferenceMaterial, ReviewableDraft } from '../api/types'
import { EmptyState, ErrorNotice, LoadingBlock } from '../components/Feedback'
import { UploadDropzone } from '../components/UploadDropzone'
import { useToast } from '../components/Toast'
import { MATERIAL_ROLE_META, artifactTypeLabel } from '../domain/catalog'
import { ACCEPTED_FINAL_TYPES, ACCEPTED_REFERENCE_TYPES, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB } from '../domain/limits'
import { useDraftList } from '../hooks/useDrafts'
import { formatBytes, formatDateTime, shortHash } from '../utils/format'

export function MaterialsScreen() {
  const toast = useToast()
  const { drafts } = useDraftList()
  const [role, setRole] = useState<MaterialRole>('REFERENCE')
  const [materials, setMaterials] = useState<ReferenceMaterial[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<Error | null>(null)
  const [uploading, setUploading] = useState(false)

  const [description, setDescription] = useState('')
  const [targetDraftId, setTargetDraftId] = useState('')
  const [targetArtifactId, setTargetArtifactId] = useState('')
  const [targetDraft, setTargetDraft] = useState<ReviewableDraft | null>(null)

  const reload = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setMaterials(await api.listMaterials({ role }))
    } catch (caught) {
      setError(caught as Error)
    } finally {
      setLoading(false)
    }
  }, [role])

  useEffect(() => {
    void reload()
  }, [reload])

  useEffect(() => {
    if (role !== 'FINAL' || !targetDraftId) {
      setTargetDraft(null)
      setTargetArtifactId('')
      return
    }
    let cancelled = false
    api
      .getDraft(targetDraftId)
      .then((draft) => {
        if (cancelled) return
        setTargetDraft(draft)
        setTargetArtifactId(draft.bundle.nodes[0]?.artifacts[0]?.artifact_id ?? '')
      })
      .catch(() => {
        if (!cancelled) setTargetDraft(null)
      })
    return () => {
      cancelled = true
    }
  }, [role, targetDraftId])

  async function handleFiles(files: File[]) {
    if (role === 'FINAL' && (!targetDraftId || !targetArtifactId)) {
      toast.warn('Falta elegir el destino', 'Indique el camino y el recurso que reemplazará su material.')
      return
    }
    setUploading(true)
    try {
      for (const file of files) {
        if (file.size > MAX_UPLOAD_BYTES) {
          toast.error('El archivo es demasiado grande', `${file.name} supera el máximo de ${MAX_UPLOAD_MB} MB.`)
          continue
        }
        try {
          const material = await api.uploadMaterial({
            file,
            role,
            description: description.trim() || undefined,
            draft_id: role === 'FINAL' ? targetDraftId : undefined,
            target_node_id: role === 'FINAL' ? resolveNodeId(targetDraft, targetArtifactId) : undefined,
            target_artifact_id: role === 'FINAL' ? targetArtifactId : undefined,
          })
          setMaterials((prev) => [material, ...prev])
          toast.ok('Material guardado', file.name)
        } catch (caught) {
          toast.error('No se pudo subir el material', (caught as ApiError).message)
        }
      }
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="stack stack--lg">
      <div className="page-header">
        <div>
          <h1>Mis materiales</h1>
          <p>
            Suba material de referencia para orientar la generación o material definitivo para reemplazar el
            contenido de un recurso.
          </p>
        </div>
        <Link to="/borradores" className="btn btn--ghost">
          Ir a la bandeja
        </Link>
      </div>

      <div className="card">
        <div className="card__header">
          <h2>Subir material</h2>
        </div>
        <div className="card__body stack">
          <div className="tabs">
            {(Object.keys(MATERIAL_ROLE_META) as MaterialRole[]).map((value) => (
              <button
                key={value}
                type="button"
                className={`tab${role === value ? ' tab--active' : ''}`}
                onClick={() => setRole(value)}
              >
                {MATERIAL_ROLE_META[value].label}
              </button>
            ))}
          </div>
          <p className="callout">{MATERIAL_ROLE_META[role].hint}</p>

          {role === 'FINAL' ? (
            <div className="form-grid">
              <div className="field">
                <label htmlFor="material-draft">Camino de destino</label>
                <select
                  id="material-draft"
                  className="select"
                  value={targetDraftId}
                  onChange={(event) => setTargetDraftId(event.target.value)}
                >
                  <option value="">Seleccione un camino…</option>
                  {drafts.map((draft: DraftSummary) => (
                    <option key={draft.draft_id} value={draft.draft_id}>
                      {draft.title} (v{draft.version})
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor="material-artifact">Recurso a reemplazar</label>
                <select
                  id="material-artifact"
                  className="select"
                  value={targetArtifactId}
                  onChange={(event) => setTargetArtifactId(event.target.value)}
                  disabled={!targetDraft}
                >
                  {(targetDraft?.bundle.nodes ?? []).flatMap((node) =>
                    node.artifacts.map((artifact) => (
                      <option key={artifact.artifact_id} value={artifact.artifact_id}>
                        {node.title} · {artifactTypeLabel(artifact.artifact_type)}
                      </option>
                    )),
                  )}
                </select>
              </div>
            </div>
          ) : null}

          <div className="field">
            <label htmlFor="material-description">Descripción (opcional)</label>
            <input
              id="material-description"
              className="input"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Ej.: Texto del ministerio, capítulo 3."
            />
          </div>

          <UploadDropzone
            onFiles={handleFiles}
            busy={uploading}
            accept={role === 'FINAL' ? ACCEPTED_FINAL_TYPES : ACCEPTED_REFERENCE_TYPES}
            hint={`Máximo ${MAX_UPLOAD_MB} MB por archivo`}
          />
        </div>
      </div>

      <div className="card">
        <div className="card__header">
          <h2>{MATERIAL_ROLE_META[role].label} ({materials.length})</h2>
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => void reload()}>
            Actualizar
          </button>
        </div>
        <div className="card__body" style={{ padding: 0 }}>
          {loading ? (
            <LoadingBlock />
          ) : error ? (
            <div style={{ padding: 'var(--space-4)' }}>
              <ErrorNotice message={error.message} />
            </div>
          ) : materials.length === 0 ? (
            <EmptyState title="Todavía no tiene material aquí" message="Use el formulario de arriba para subir su primer archivo." />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Archivo</th>
                    <th>Tipo</th>
                    <th>Tamaño</th>
                    <th>Descripción</th>
                    <th>Vinculado a</th>
                    <th>Huella</th>
                    <th>Subido</th>
                  </tr>
                </thead>
                <tbody>
                  {materials.map((material) => {
                    const draft = drafts.find((item) => item.draft_id === material.draft_id)
                    return (
                      <tr key={material.material_id}>
                        <td>
                          <strong>{material.filename}</strong>
                          {material.extracted_text ? (
                            <div className="faint" style={{ fontSize: 12 }}>
                              texto extraído: {material.extracted_text.slice(0, 60)}…
                            </div>
                          ) : null}
                        </td>
                        <td>
                          <span className="tag">{material.kind}</span>
                        </td>
                        <td>{formatBytes(material.size_bytes)}</td>
                        <td className="muted">{material.description ?? '—'}</td>
                        <td>
                          {draft ? (
                            <Link to={`/borradores/${draft.draft_id}`}>{draft.title}</Link>
                          ) : material.draft_id ? (
                            <span className="faint mono">{material.draft_id.slice(0, 8)}</span>
                          ) : (
                            <span className="faint">No adjuntado</span>
                          )}
                        </td>
                        <td className="mono faint">{shortHash(material.sha256, 10)}</td>
                        <td>{formatDateTime(material.uploaded_at)}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function resolveNodeId(draft: ReviewableDraft | null, artifactId: string): string | undefined {
  return draft?.bundle.nodes.find((node) => node.artifacts.some((artifact) => artifact.artifact_id === artifactId))?.node_id
}

import { useEffect, useState } from 'react'

import { api, ApiError } from '../api/client'
import type { ReferenceMaterial, ReviewableDraft } from '../api/types'
import { Modal } from './Modal'
import { UploadDropzone } from './UploadDropzone'
import { useToast } from './Toast'
import { ACCEPTED_FINAL_TYPES, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB } from '../domain/limits'
import { formatBytes } from '../utils/format'

export interface MaterialAttachModalProps {
  open: boolean
  draftId: string
  targetNodeId?: string
  targetArtifactId: string
  artifactLabel: string
  onClose: () => void
  onAttached: (draft: ReviewableDraft) => void
}

/** Adjunta material definitivo (FINAL) del docente en sustitución del contenido generado (RF-23). */
export function MaterialAttachModal({
  open,
  draftId,
  targetNodeId,
  targetArtifactId,
  artifactLabel,
  onClose,
  onAttached,
}: MaterialAttachModalProps) {
  const toast = useToast()
  const [materials, setMaterials] = useState<ReferenceMaterial[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [attaching, setAttaching] = useState(false)

  useEffect(() => {
    if (!open) return
    setLoading(true)
    setSelectedId(null)
    api
      .listMaterials({ draft_id: draftId, role: 'FINAL' })
      .then((items) => setMaterials(items))
      .catch((caught) => toast.error('No se pudo cargar su material', (caught as ApiError).message))
      .finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, draftId])

  async function handleFiles(files: File[]) {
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
            role: 'FINAL',
            draft_id: draftId,
            target_node_id: targetNodeId,
            target_artifact_id: targetArtifactId,
          })
          setMaterials((prev) => [...prev, material])
          setSelectedId(material.material_id)
          toast.ok('Material subido', file.name)
        } catch (caught) {
          toast.error('No se pudo subir el material', (caught as ApiError).message)
        }
      }
    } finally {
      setUploading(false)
    }
  }

  async function handleAttach() {
    if (!selectedId) return
    setAttaching(true)
    try {
      const updated = await api.attachMaterial(draftId, selectedId)
      toast.ok('Material aplicado', 'El recurso ahora usa su contenido propio.')
      onAttached(updated)
      onClose()
    } catch (caught) {
      toast.error('No se pudo aplicar el material', (caught as ApiError).message)
    } finally {
      setAttaching(false)
    }
  }

  return (
    <Modal
      open={open}
      title="Reemplazar con mi material"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn" onClick={onClose} disabled={attaching}>
            Cancelar
          </button>
          <button type="button" className="btn btn--primary" onClick={() => void handleAttach()} disabled={!selectedId || attaching}>
            {attaching ? <span className="spinner" aria-hidden /> : null}
            Usar este material
          </button>
        </>
      }
    >
      <div className="stack">
        <p className="muted">
          El recurso <strong>{artifactLabel}</strong> dejará de usar el contenido generado y mostrará su material.
          Las regeneraciones posteriores no sobrescribirán este contenido.
        </p>

        <UploadDropzone
          onFiles={handleFiles}
          busy={uploading}
          accept={ACCEPTED_FINAL_TYPES}
          label="Subir un archivo nuevo (texto, PDF, imagen o video)"
          hint={`Máximo ${MAX_UPLOAD_MB} MB`}
        />

        <div>
          <h4>O elija un material ya subido</h4>
          {loading ? (
            <p className="muted">Cargando material…</p>
          ) : materials.length === 0 ? (
            <p className="muted">Todavía no tiene material definitivo para este camino.</p>
          ) : (
            <ul className="ref-list">
              {materials.map((material) => (
                <li key={material.material_id} className="ref-list__item">
                  <label className="radio grow">
                    <input
                      type="radio"
                      name="material"
                      checked={selectedId === material.material_id}
                      onChange={() => setSelectedId(material.material_id)}
                    />
                    <span>
                      <strong>{material.filename}</strong>
                      <span className="muted" style={{ display: 'block', fontSize: 12.5 }}>
                        {material.kind} · {formatBytes(material.size_bytes)}
                        {material.target_artifact_id && material.target_artifact_id !== targetArtifactId
                          ? ' · destinado a otro recurso'
                          : ''}
                      </span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </Modal>
  )
}

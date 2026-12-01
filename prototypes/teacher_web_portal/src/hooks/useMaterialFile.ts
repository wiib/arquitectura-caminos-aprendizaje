import { useEffect, useState } from 'react'

import { api } from '../api/client'

/**
 * URL local del archivo de un material del borrador, p. ej. el video final del docente (ADR-021). Sin material, o si
 * la descarga falla, devuelve `null` y la vista conserva la tarjeta del video.
 */
export function useMaterialFile(draftId: string | undefined, materialId: string | null | undefined): string | null {
  const [url, setUrl] = useState<string | null>(null)

  useEffect(() => {
    setUrl(null)
    if (!draftId || !materialId) return
    let active = true
    let created: string | null = null
    api
      .fetchMaterialFile(draftId, materialId)
      .then((blob) => {
        if (!active || typeof URL.createObjectURL !== 'function') return
        created = URL.createObjectURL(blob)
        setUrl(created)
      })
      .catch(() => {
        /* sin reproductor: se muestra la tarjeta del video */
      })
    return () => {
      active = false
      if (created && typeof URL.revokeObjectURL === 'function') URL.revokeObjectURL(created)
    }
  }, [draftId, materialId])

  return url
}

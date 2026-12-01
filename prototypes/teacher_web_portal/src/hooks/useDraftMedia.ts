import { useCallback, useEffect, useRef, useState } from 'react'

import { api } from '../api/client'
import type { DraftMediaItem } from '../api/types'

export interface DraftMediaState {
  items: DraftMediaItem[]
  /** `asset_id` → URL local del archivo, solo para imágenes vivas (pendientes o aceptadas). */
  urls: Record<string, string>
  error: Error | null
  reload: () => Promise<void>
}

const LIVE = new Set(['PENDING_REVIEW', 'ACCEPTED'])

function objectUrl(blob: Blob): string | null {
  return typeof URL.createObjectURL === 'function' ? URL.createObjectURL(blob) : null
}

function revoke(url: string) {
  if (typeof URL.revokeObjectURL === 'function') URL.revokeObjectURL(url)
}

/**
 * Imágenes de los espacios MEDIA de un borrador (ADR-015). Vuelve a cargar cuando cambia `revision`, porque
 * cada acción sobre una imagen guarda una versión nueva del borrador. Un archivo no cambia nunca para el
 * mismo `asset_id`, así que su URL local se reutiliza entre recargas.
 */
export function useDraftMedia(draftId: string | undefined, revision: number | undefined): DraftMediaState {
  const [items, setItems] = useState<DraftMediaItem[]>([])
  const [urls, setUrls] = useState<Record<string, string>>({})
  const [error, setError] = useState<Error | null>(null)
  const cache = useRef<Record<string, string>>({})

  const reload = useCallback(async () => {
    if (!draftId) return
    try {
      const listed = await api.listDraftMedia(draftId)
      const live = listed.filter((item) => LIVE.has(item.status))
      const next: Record<string, string> = {}
      await Promise.all(
        live.map(async (item) => {
          const cached = cache.current[item.asset_id]
          if (cached) {
            next[item.asset_id] = cached
            return
          }
          try {
            const url = objectUrl(await api.fetchMediaFile(draftId, item.asset_id))
            if (url) next[item.asset_id] = url
          } catch {
            /* sin vista previa: la tarjeta muestra el texto alternativo */
          }
        }),
      )
      for (const [assetId, url] of Object.entries(cache.current)) {
        if (!(assetId in next)) revoke(url)
      }
      cache.current = next
      setItems(listed)
      setUrls(next)
      setError(null)
    } catch (caught) {
      setError(caught as Error)
    }
  }, [draftId])

  useEffect(() => {
    void reload()
  }, [reload, revision])

  useEffect(
    () => () => {
      Object.values(cache.current).forEach(revoke)
      cache.current = {}
    },
    [],
  )

  return { items, urls, error, reload }
}

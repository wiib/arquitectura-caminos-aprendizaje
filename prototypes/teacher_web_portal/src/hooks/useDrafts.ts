import { useCallback, useEffect, useState } from 'react'

import { api } from '../api/client'
import type { DraftSummary, ReviewableDraft, ReviewStatus } from '../api/types'

export interface DraftListState {
  drafts: DraftSummary[]
  loading: boolean
  error: Error | null
  reload: () => Promise<void>
}

export function useDraftList(status?: ReviewStatus): DraftListState {
  const [drafts, setDrafts] = useState<DraftSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<Error | null>(null)

  const reload = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setDrafts(await api.listDrafts(status))
    } catch (caught) {
      setError(caught as Error)
    } finally {
      setLoading(false)
    }
  }, [status])

  useEffect(() => {
    void reload()
  }, [reload])

  return { drafts, loading, error, reload }
}

export interface DraftState {
  draft: ReviewableDraft | null
  loading: boolean
  error: Error | null
  setDraft: (draft: ReviewableDraft) => void
  reload: () => Promise<void>
}

export function useDraft(draftId: string | undefined): DraftState {
  const [draft, setDraft] = useState<ReviewableDraft | null>(null)
  const [loading, setLoading] = useState(Boolean(draftId))
  const [error, setError] = useState<Error | null>(null)

  const reload = useCallback(async () => {
    if (!draftId) return
    setLoading(true)
    setError(null)
    try {
      setDraft(await api.getDraft(draftId))
    } catch (caught) {
      setError(caught as Error)
    } finally {
      setLoading(false)
    }
  }, [draftId])

  useEffect(() => {
    void reload()
  }, [reload])

  return { draft, loading, error, setDraft, reload }
}

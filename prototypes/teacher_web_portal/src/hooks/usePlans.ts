import { useCallback, useEffect, useState } from 'react'

import { api } from '../api/client'
import type { PlanDraft, PlanStatus, PlanSummary } from '../api/types'

export interface PlanListState {
  plans: PlanSummary[]
  loading: boolean
  error: Error | null
  reload: () => Promise<void>
}

/** Lista de planes visibles para el docente, con filtro opcional por estado. */
export function usePlanList(status?: PlanStatus): PlanListState {
  const [plans, setPlans] = useState<PlanSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<Error | null>(null)

  const reload = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setPlans(await api.listPlans(status))
    } catch (caught) {
      setError(caught as Error)
    } finally {
      setLoading(false)
    }
  }, [status])

  useEffect(() => {
    void reload()
  }, [reload])

  return { plans, loading, error, reload }
}

export interface PlanState {
  plan: PlanDraft | null
  loading: boolean
  error: Error | null
  setPlan: (plan: PlanDraft) => void
  reload: () => Promise<void>
}

/** Plan estructural con su historial; se recarga tras editar o decidir. */
export function usePlan(planId: string | undefined): PlanState {
  const [plan, setPlan] = useState<PlanDraft | null>(null)
  const [loading, setLoading] = useState(Boolean(planId))
  const [error, setError] = useState<Error | null>(null)

  const reload = useCallback(async () => {
    if (!planId) return
    setLoading(true)
    setError(null)
    try {
      setPlan(await api.getPlan(planId))
    } catch (caught) {
      setError(caught as Error)
    } finally {
      setLoading(false)
    }
  }, [planId])

  useEffect(() => {
    void reload()
  }, [reload])

  return { plan, loading, error, setPlan, reload }
}

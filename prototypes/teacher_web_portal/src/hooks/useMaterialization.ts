import { useCallback, useEffect, useState } from 'react'

import { api, ApiError } from '../api/client'
import type { MaterializationJob } from '../api/types'

const ACTIVE: MaterializationJob['status'][] = ['QUEUED', 'RUNNING']

export interface MaterializationState {
  job: MaterializationJob | null
  error: Error | null
  polling: boolean
  refresh: () => Promise<MaterializationJob | null>
  start: () => Promise<MaterializationJob>
  retry: () => Promise<MaterializationJob>
}

/**
 * Sigue el trabajo de materialización en segundo plano.
 *
 * El portal no bloquea la interfaz: consulta el progreso cada 1,5 s mientras el trabajo está
 * activo y deja de hacerlo al completarse o fallar. Un `404` significa que el plan aún no tiene
 * trabajo, no un error de la pantalla.
 */
export function useMaterialization(planId: string | undefined, enabled: boolean): MaterializationState {
  const [job, setJob] = useState<MaterializationJob | null>(null)
  const [error, setError] = useState<Error | null>(null)
  const [polling, setPolling] = useState(false)

  const refresh = useCallback(async () => {
    if (!planId) return null
    try {
      const current = await api.getMaterialization(planId)
      setJob(current)
      setError(null)
      setPolling(ACTIVE.includes(current.status))
      return current
    } catch (caught) {
      const apiError = caught as ApiError
      if (apiError.status === 404) {
        setJob(null)
        setError(null)
        setPolling(false)
        return null
      }
      setError(apiError)
      setPolling(false)
      return null
    }
  }, [planId])

  useEffect(() => {
    if (enabled) void refresh()
  }, [enabled, refresh])

  useEffect(() => {
    if (!polling) return
    const timer = window.setInterval(() => void refresh(), 1500)
    return () => window.clearInterval(timer)
  }, [polling, refresh])

  const start = useCallback(async () => {
    if (!planId) throw new Error('El plan no está disponible.')
    const started = await api.startMaterialization(planId)
    setJob(started)
    setError(null)
    setPolling(ACTIVE.includes(started.status))
    return started
  }, [planId])

  const retry = useCallback(async () => {
    if (!planId) throw new Error('El plan no está disponible.')
    const restarted = await api.retryMaterialization(planId)
    setJob(restarted)
    setError(null)
    setPolling(ACTIVE.includes(restarted.status))
    return restarted
  }, [planId])

  return { job, error, polling, refresh, start, retry }
}

/**
 * Sesión simulada del docente. En producción, el API Gateway autentica y emite el token; aquí el
 * portal guarda un identificador seudonimizado y lo envía en la cabecera `X-User-Id` (RNF-14).
 */

import { useSyncExternalStore } from 'react'

export type SessionRole = 'DOCENTE' | 'EVALUADOR'

export interface Session {
  userId: string
  displayName: string
  role: SessionRole
}

export const ROLE_LABELS: Record<SessionRole, string> = {
  DOCENTE: 'Docente',
  EVALUADOR: 'Evaluador pedagógico',
}

const STORAGE_KEY = 'teacher_portal.session'

let current: Session | null = loadFromStorage()
const listeners = new Set<() => void>()

function loadFromStorage(): Session | null {
  try {
    const raw = globalThis.localStorage?.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as Partial<Session> | null
    if (!parsed || typeof parsed.userId !== 'string' || !parsed.userId.trim()) return null
    return {
      userId: parsed.userId.trim(),
      displayName: (parsed.displayName ?? parsed.userId).toString(),
      role: parsed.role === 'EVALUADOR' ? 'EVALUADOR' : 'DOCENTE',
    }
  } catch {
    return null
  }
}

function emit(): void {
  listeners.forEach((listener) => listener())
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export function getSession(): Session | null {
  return current
}

export function getUserId(): string {
  return current?.userId ?? ''
}

export function signIn(userId: string, role: SessionRole, displayName?: string): Session {
  const trimmed = userId.trim()
  const session: Session = {
    userId: trimmed,
    displayName: (displayName ?? '').trim() || trimmed,
    role,
  }
  current = session
  try {
    globalThis.localStorage?.setItem(STORAGE_KEY, JSON.stringify(session))
  } catch {
    /* almacenamiento no disponible: la sesión vive solo en memoria */
  }
  emit()
  return session
}

export function signOut(): void {
  current = null
  try {
    globalThis.localStorage?.removeItem(STORAGE_KEY)
  } catch {
    /* ignore */
  }
  emit()
}

/** Hook reactivo de sesión (se mantiene sincronizado con el almacenamiento local). */
export function useSession(): Session | null {
  return useSyncExternalStore(subscribe, getSession, getSession)
}

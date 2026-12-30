import { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'

export type ToastTone = 'ok' | 'warn' | 'danger' | 'info'

interface ToastItem {
  id: number
  tone: ToastTone
  title: string
  message?: string
  reasons?: string[]
}

interface ToastApi {
  push: (toast: Omit<ToastItem, 'id'>) => void
  ok: (title: string, message?: string) => void
  warn: (title: string, message?: string) => void
  error: (title: string, message?: string, reasons?: string[]) => void
  info: (title: string, message?: string) => void
}

const ToastContext = createContext<ToastApi | null>(null)

const DISMISS_MS = 6500

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const counter = useRef(0)

  const dismiss = useCallback((id: number) => {
    setToasts((items) => items.filter((item) => item.id !== id))
  }, [])

  const push = useCallback(
    (toast: Omit<ToastItem, 'id'>) => {
      counter.current += 1
      const id = counter.current
      setToasts((items) => [...items, { ...toast, id }])
      window.setTimeout(() => dismiss(id), DISMISS_MS)
    },
    [dismiss],
  )

  const api = useMemo<ToastApi>(
    () => ({
      push,
      ok: (title, message) => push({ tone: 'ok', title, message }),
      warn: (title, message) => push({ tone: 'warn', title, message }),
      error: (title, message, reasons) => push({ tone: 'danger', title, message, reasons }),
      info: (title, message) => push({ tone: 'info', title, message }),
    }),
    [push],
  )

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className="toast-region" role="status" aria-live="polite">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast toast--${toast.tone}`}>
            <div className="toast__body">
              <strong>{toast.title}</strong>
              {toast.message ? <p>{toast.message}</p> : null}
              {toast.reasons && toast.reasons.length > 0 ? (
                <ul>
                  {toast.reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              ) : null}
            </div>
            <button
              type="button"
              className="toast__close"
              onClick={() => dismiss(toast.id)}
              aria-label="Cerrar aviso"
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast(): ToastApi {
  const context = useContext(ToastContext)
  if (!context) throw new Error('useToast debe usarse dentro de <ToastProvider>.')
  return context
}

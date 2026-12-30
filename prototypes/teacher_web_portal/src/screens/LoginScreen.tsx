import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'

import { BrandMark } from '../components/BrandMark'
import { ROLE_LABELS, signIn, useSession, type SessionRole } from '../state/session'

export function LoginScreen() {
  const navigate = useNavigate()
  const session = useSession()
  const [userId, setUserId] = useState(session?.userId ?? 'docente.demo')
  const [displayName, setDisplayName] = useState(session?.displayName ?? 'Docente de Matemática')
  const [role, setRole] = useState<SessionRole>(session?.role ?? 'DOCENTE')

  const canSubmit = userId.trim().length >= 3

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!canSubmit) return
    signIn(userId, role, displayName)
    navigate('/', { replace: true })
  }

  return (
    <div className="login">
      <div className="card login__card">
        <div className="login__brand">
          <BrandMark size={24} />
          <div>
            <div className="login__title">Portal Web Docente</div>
            <div className="muted">Caminos de aprendizaje STEM · EGB Superior</div>
          </div>
        </div>

        <form className="stack" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="userId">Correo institucional o usuario</label>
            <input
              id="userId"
              className="input"
              value={userId}
              onChange={(event) => setUserId(event.target.value)}
              placeholder="docente.demo"
              autoComplete="username"
              required
              minLength={3}
            />
            <span className="field__hint">Sin registro abierto: las cuentas las administra la institución.</span>
          </div>

          <div className="field">
            <label htmlFor="displayName">Nombre para mostrar</label>
            <input
              id="displayName"
              className="input"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              placeholder="Docente de Matemática"
            />
          </div>

          <div className="field">
            <label htmlFor="role">Perfil</label>
            <select
              id="role"
              className="select"
              value={role}
              onChange={(event) => setRole(event.target.value as SessionRole)}
            >
              {(Object.keys(ROLE_LABELS) as SessionRole[]).map((value) => (
                <option key={value} value={value}>
                  {ROLE_LABELS[value]}
                </option>
              ))}
            </select>
            <span className="field__hint">
              El evaluador pedagógico puede revisar los borradores asignados y dejar su rúbrica.
            </span>
          </div>

          <button type="submit" className="btn btn--primary btn--block" disabled={!canSubmit}>
            Entrar al portal
          </button>
        </form>

        <div className="callout callout--info" style={{ marginTop: 'var(--space-5)' }}>
          <strong>Acceso simulado del prototipo.</strong> No se pide contraseña. El servicio recibe un
          identificador seudonimizado, sin datos personales del estudiante.
        </div>
      </div>
    </div>
  )
}

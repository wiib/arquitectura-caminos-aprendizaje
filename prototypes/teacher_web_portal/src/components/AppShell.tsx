import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { NAV_HELP } from '../domain/help'
import { Tooltip } from './Tooltip'

import { ROLE_LABELS, signOut, useSession } from '../state/session'
import { BrandMark } from './BrandMark'

type IconName = 'panel' | 'plus' | 'plan' | 'list' | 'file' | 'download' | 'users'

const ICON_PATHS: Record<IconName, string> = {
  panel: 'M3 3h7v7H3V3Zm11 0h7v4h-7V3ZM3 14h7v7H3v-7Zm11-3h7v10h-7V11Z',
  plus: 'M12 5v14M5 12h14',
  plan: 'M6 4v16M6 11c0-3 3-4 6-4h6M6 13c0 3 3 4 6 4h6',
  list: 'M4 6h16M4 12h16M4 18h10',
  file: 'M6 2h8l6 6v14H6V2Zm8 0v6h6',
  download: 'M12 3v12m0 0 5-5m-5 5-5-5M4 21h16',
  users: 'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-6 10v-1a6 6 0 0 1 12 0v1M17 11a3 3 0 1 0 0-6M21 21v-1a4 4 0 0 0-3-3.9',
}

function Icon({ name }: { name: IconName }) {
  const filled = name === 'panel'
  return (
    <svg
      className="nav-link__icon"
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill={filled ? 'currentColor' : 'none'}
      stroke={filled ? 'none' : 'currentColor'}
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={ICON_PATHS[name]} />
    </svg>
  )
}

const NAV_ITEMS: { to: string; label: string; icon: IconName; end?: boolean }[] = [
  { to: '/', label: 'Panel', icon: 'panel', end: true },
  { to: '/generar', label: 'Crear camino', icon: 'plus' },
  { to: '/planes', label: 'Estructuras', icon: 'plan' },
  { to: '/borradores', label: 'Borradores', icon: 'list' },
  { to: '/materiales', label: 'Materiales', icon: 'file' },
  { to: '/publicacion', label: 'Publicación', icon: 'download' },
  { to: '/cursos', label: 'Cursos', icon: 'users' },
]

export function AppShell() {
  const session = useSession()
  const navigate = useNavigate()

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar__brand">
          <BrandMark />
          <div className="sidebar__brand-text">
            <strong>Portal Docente</strong>
            <span>Caminos de aprendizaje STEM</span>
          </div>
        </div>

        <nav className="sidebar__nav" aria-label="Navegación principal">
          {NAV_ITEMS.map((item) => (
            <Tooltip key={item.to} content={NAV_HELP[item.to]} placement="right" block>
              <NavLink
                to={item.to}
                end={item.end}
                className={({ isActive }) => `nav-link${isActive ? ' nav-link--active' : ''}`}
              >
                <Icon name={item.icon} />
                {item.label}
              </NavLink>
            </Tooltip>
          ))}
        </nav>

        <div className="sidebar__footer">
          <div className="sidebar__note">Currículo oficial MINEDUC · EGB Superior</div>
          <div className="sidebar__user truncate">{session?.displayName ?? 'Sin sesión'}</div>
          <div className="sidebar__role">{session ? ROLE_LABELS[session.role] : ''}</div>
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            onClick={() => {
              signOut()
              navigate('/entrar', { replace: true })
            }}
          >
            Cerrar sesión
          </button>
        </div>
      </aside>

      <div className="app-main">
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

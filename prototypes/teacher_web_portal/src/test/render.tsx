import type { ReactElement } from 'react'
import { render } from '@testing-library/react'
import { MemoryRouter, Routes } from 'react-router-dom'

import { ToastProvider } from '../components/Toast'

/**
 * Renderiza rutas de la aplicación con el enrutador en memoria y los proveedores globales.
 * `routes` son los hijos de <Routes> (una o más <Route>).
 */
export function renderRoutes(routes: ReactElement | ReactElement[], route = '/') {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <ToastProvider>
        <Routes>{routes}</Routes>
      </ToastProvider>
    </MemoryRouter>,
  )
}

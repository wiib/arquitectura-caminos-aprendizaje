import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route } from 'react-router-dom'
import { afterEach, describe, expect, it } from 'vitest'

import { LoginScreen } from './LoginScreen'
import { renderRoutes } from '../test/render'
import { getSession, signOut } from '../state/session'

describe('LoginScreen', () => {
  afterEach(() => {
    signOut()
  })

  it('inicia la sesión del docente con el identificador escrito', async () => {
    const user = userEvent.setup()
    renderRoutes(
      <>
        <Route path="/entrar" element={<LoginScreen />} />
        <Route path="/" element={<p>inicio</p>} />
      </>,
      '/entrar',
    )

    const input = screen.getByLabelText('Correo institucional o usuario')
    await user.clear(input)
    await user.type(input, 'profesor.mate')
    await user.click(screen.getByRole('button', { name: 'Entrar al portal' }))

    expect(getSession()?.userId).toBe('profesor.mate')
    expect(getSession()?.role).toBe('DOCENTE')
  })

  it('permite entrar como evaluador pedagógico', async () => {
    const user = userEvent.setup()
    renderRoutes(
      <>
        <Route path="/entrar" element={<LoginScreen />} />
        <Route path="/" element={<p>inicio</p>} />
      </>,
      '/entrar',
    )

    await user.selectOptions(screen.getByLabelText('Perfil'), 'EVALUADOR')
    await user.click(screen.getByRole('button', { name: 'Entrar al portal' }))

    expect(getSession()?.role).toBe('EVALUADOR')
  })

  it('no permite entrar con un identificador demasiado corto', async () => {
    const user = userEvent.setup()
    renderRoutes(
      <>
        <Route path="/entrar" element={<LoginScreen />} />
        <Route path="/" element={<p>inicio</p>} />
      </>,
      '/entrar',
    )

    const input = screen.getByLabelText('Correo institucional o usuario')
    await user.clear(input)
    await user.type(input, 'ab')

    expect(screen.getByRole('button', { name: 'Entrar al portal' })).toBeDisabled()
    expect(getSession()).toBeNull()
  })

  it('explica que la autenticación es simulada y seudonimizada', () => {
    renderRoutes(
      <>
        <Route path="/entrar" element={<LoginScreen />} />
        <Route path="/" element={<p>inicio</p>} />
      </>,
      '/entrar',
    )
    expect(screen.getByText(/seudonimizado/i)).toBeInTheDocument()
  })
})

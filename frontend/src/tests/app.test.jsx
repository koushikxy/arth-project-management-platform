import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import { RequireAuth } from '../components/RouteGuards'
import { AuthContext } from '../context/auth'
import Login from '../pages/Login'
import { initials, shortDate, statusOf } from '../utils/format'

function renderWith(ui, { auth, path = '/' } = {}) {
  const client = new QueryClient()
  return render(
    <QueryClientProvider client={client}>
      <AuthContext.Provider value={{ status: 'anonymous', user: null, login: vi.fn(), ...auth }}>
        <MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>
      </AuthContext.Provider>
    </QueryClientProvider>,
  )
}

describe('Login form', () => {
  it('shows field errors instead of calling the API when empty', async () => {
    const login = vi.fn()
    renderWith(<Login />, { auth: { login } })
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByText('Enter your email')).toBeInTheDocument()
    expect(screen.getByText('Enter your password')).toBeInTheDocument()
    expect(login).not.toHaveBeenCalled()
  })

  it('shows and hides the password with the eye button', async () => {
    renderWith(<Login />)
    const input = screen.getByLabelText('Password')
    expect(input).toHaveAttribute('type', 'password')
    await userEvent.click(screen.getByRole('button', { name: 'Show password' }))
    expect(input).toHaveAttribute('type', 'text')
    await userEvent.click(screen.getByRole('button', { name: 'Hide password' }))
    expect(input).toHaveAttribute('type', 'password')
  })

  it('rejects a malformed email', async () => {
    renderWith(<Login />)
    await userEvent.type(screen.getByLabelText('Email'), 'not-an-email')
    await userEvent.type(screen.getByLabelText('Password'), 'something')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByText('Enter a valid email address')).toBeInTheDocument()
  })

  it('shows the server message when credentials are wrong', async () => {
    const error = {
      response: { status: 401, data: { error: { message: 'Incorrect email or password' } } },
    }
    const login = vi.fn().mockRejectedValue(error)
    renderWith(<Login />, { auth: { login } })
    await userEvent.type(screen.getByLabelText('Email'), 'asha@example.com')
    await userEvent.type(screen.getByLabelText('Password'), 'wrong-password')
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect email or password')
  })
})

describe('Protected routes', () => {
  const routes = (
    <Routes>
      <Route path="/login" element={<p>Login page</p>} />
      <Route element={<RequireAuth />}>
        <Route path="/" element={<p>Secret dashboard</p>} />
      </Route>
    </Routes>
  )

  it('sends signed-out visitors to login', () => {
    renderWith(routes)
    expect(screen.getByText('Login page')).toBeInTheDocument()
    expect(screen.queryByText('Secret dashboard')).not.toBeInTheDocument()
  })

  it('shows the page to signed-in users', () => {
    renderWith(routes, { auth: { status: 'authenticated', user: { name: 'Asha' } } })
    expect(screen.getByText('Secret dashboard')).toBeInTheDocument()
  })

  it('offers a retry when the server cannot be reached', async () => {
    const restore = vi.fn()
    renderWith(routes, { auth: { status: 'offline', restore } })
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(restore).toHaveBeenCalled()
    expect(screen.queryByText('Login page')).not.toBeInTheDocument()
  })

  it('waits while the session is being restored', () => {
    renderWith(routes, { auth: { status: 'loading' } })
    expect(screen.getByText('Loading your workspace')).toBeInTheDocument()
  })
})

describe('format helpers', () => {
  it('builds initials from first and last name', () => {
    expect(initials('Asha Rao')).toBe('AR')
    expect(initials('Ravi')).toBe('R')
    expect(initials('Meera Devi Nair')).toBe('MN')
  })

  it('reads a plain date without shifting the day', () => {
    expect(shortDate('2026-12-04')).toMatch(/4/)
  })

  it('falls back to Todo for unknown status values', () => {
    expect(statusOf('nope').label).toBe('Todo')
  })
})

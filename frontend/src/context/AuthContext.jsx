import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { onSessionExpired, refreshSession, setAccessToken } from '../api/client'
import { authApi } from '../api/endpoints'
import { AuthContext } from './auth'

const SESSION_HINT = 'taskboard:signed-in'

export function AuthProvider({ children }) {
  const queryClient = useQueryClient()
  const [user, setUser] = useState(null)
  const [status, setStatus] = useState(() =>
    localStorage.getItem(SESSION_HINT) ? 'loading' : 'anonymous',
  )

  const clear = useCallback(() => {
    setAccessToken(null)
    localStorage.removeItem(SESSION_HINT)
    setUser(null)
    setStatus('anonymous')
    queryClient.clear()
  }, [queryClient])

  const restore = useCallback(() => {
    refreshSession()
      .then((session) => {
        setUser(session.user)
        setStatus('authenticated')
      })
      .catch((error) => (error.response?.status === 401 ? clear() : setStatus('offline')))
  }, [clear])

  useEffect(() => {
    onSessionExpired(clear)
    if (localStorage.getItem(SESSION_HINT)) restore()
  }, [clear, restore])

  const retry = useCallback(() => {
    setStatus('loading')
    restore()
  }, [restore])

  const login = useCallback(async (credentials) => {
    const { data } = await authApi.login(credentials)
    setAccessToken(data.access_token)
    localStorage.setItem(SESSION_HINT, '1')
    setUser(data.user)
    setStatus('authenticated')
  }, [])

  const logout = useCallback(async () => {
    try {
      await authApi.logout()
    } finally {
      clear()
    }
  }, [clear])

  const value = useMemo(
    () => ({ user, status, login, logout, restore: retry }),
    [user, status, login, logout, retry],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

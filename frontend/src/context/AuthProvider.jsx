import { useCallback, useEffect, useMemo, useState } from 'react'
import { apiFetch } from '../api/client'
import { AuthContext } from './authContext'

// The token is kept in sessionStorage, so a page reload keeps you logged in,
// but closing the browser tab logs you out.
const TOKEN_KEY = 'quickdesk.token'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY))
  const [user, setUser] = useState(null)
  // True while we ask the API who the saved token belongs to.
  const [checking, setChecking] = useState(() => Boolean(sessionStorage.getItem(TOKEN_KEY)))

  useEffect(() => {
    const saved = sessionStorage.getItem(TOKEN_KEY)
    if (!saved) return undefined
    const controller = new AbortController()
    apiFetch('/auth/me', { token: saved, signal: controller.signal })
      .then(setUser)
      .catch((error) => {
        if (error.name === 'AbortError') return
        sessionStorage.removeItem(TOKEN_KEY) // expired or changed token
        setToken(null)
      })
      .finally(() => {
        if (!controller.signal.aborted) setChecking(false)
      })
    return () => controller.abort()
  }, [])

  const login = useCallback(async (email, password) => {
    const data = await apiFetch('/auth/login', { method: 'POST', body: { email, password } })
    sessionStorage.setItem(TOKEN_KEY, data.token)
    setToken(data.token)
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY)
    setToken(null)
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, token, checking, login, logout }),
    [user, token, checking, login, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

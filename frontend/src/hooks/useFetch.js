import { useCallback, useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import { useAuth } from './useAuth'

// Custom hook for GET requests (requirements R4 and R8).
// Returns { data, loading, error, reload }.
// Pass null as the path to skip the request (for example, when the user's
// role is not allowed to call that endpoint).
export function useFetch(path) {
  const { token, logout } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(path !== null)
  const [error, setError] = useState(null)
  const [reloadCount, setReloadCount] = useState(0)

  useEffect(() => {
    if (path === null) return undefined
    const controller = new AbortController()
    setLoading(true)
    setError(null)

    apiFetch(path, { token, signal: controller.signal })
      .then(setData)
      .catch((problem) => {
        if (problem.name === 'AbortError') return // an outdated request we cancelled
        if (problem.status === 401) logout() // token expired: back to the login page
        setError(problem)
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })

    // Cleanup: runs when the path changes or the page closes. Cancelling the
    // old request means an old reply can never overwrite a newer one.
    return () => controller.abort()
  }, [path, token, logout, reloadCount])

  const reload = useCallback(() => setReloadCount((count) => count + 1), [])

  return { data, loading, error, reload }
}

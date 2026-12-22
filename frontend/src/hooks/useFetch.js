import { useCallback, useEffect, useState } from 'react'
import { apiFetch } from '../api/client'
import { useAuth } from './useAuth'

// Custom hook for GET requests (requirements R4 and R8).
// Returns { data, loading, error, reload }.
// Pass null as the path to skip the request (for example, when the user's
// role is not allowed to call that endpoint).
export function useFetch(path) {
  const { token, logout } = useAuth()
  const [reloadCount, setReloadCount] = useState(0)
  // The last finished request: which one it was, and what came back.
  const [result, setResult] = useState({ key: null, path: null, data: null, error: null })

  // Each request has its own key, so we can tell if the result is up to date.
  const requestKey = path === null ? null : `${path}#${reloadCount}`

  useEffect(() => {
    if (requestKey === null) return undefined
    const controller = new AbortController()

    apiFetch(path, { token, signal: controller.signal })
      .then((data) => setResult({ key: requestKey, path, data, error: null }))
      .catch((problem) => {
        if (problem.name === 'AbortError') return // an outdated request we cancelled
        if (problem.status === 401) logout() // token expired: back to the login page
        setResult({ key: requestKey, path, data: null, error: problem })
      })

    // Cleanup: runs when the path changes or the page closes. Cancelling the
    // old request means an old reply can never overwrite a newer one.
    return () => controller.abort()
  }, [requestKey, path, token, logout])

  const reload = useCallback(() => setReloadCount((count) => count + 1), [])

  return {
    // Keep showing the old data during a reload of the same path.
    data: result.path === path ? result.data : null,
    loading: requestKey !== null && result.key !== requestKey,
    error: result.key === requestKey ? result.error : null,
    reload,
  }
}

// Talks to the QuickDesk API.
// Every API error has the shape {"error": {"code": "...", "message": "..."}},
// so all of them become one ApiError that pages can show.

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

export async function apiFetch(path, { method = 'GET', body, token, signal } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${API_URL}/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error // the request was cancelled on purpose
    throw new ApiError(0, 'NETWORK_ERROR', 'Cannot reach the server. Is the API running?')
  }

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const info = data?.error ?? {}
    throw new ApiError(
      response.status,
      info.code ?? 'HTTP_ERROR',
      info.message ?? `Request failed with status ${response.status}`,
    )
  }
  return data
}

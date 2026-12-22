// Ticket list filters managed with useReducer (requirement R5).
// The four filters change together and always through a named action,
// which is easier to follow than four separate useState calls.

export const initialFilters = {
  status: '',
  priority: '',
  search: '',
  sort: 'newest',
}

export function filtersReducer(filters, action) {
  switch (action.type) {
    case 'SET_STATUS':
      return { ...filters, status: action.value }
    case 'SET_PRIORITY':
      return { ...filters, priority: action.value }
    case 'SET_SEARCH':
      return { ...filters, search: action.value }
    case 'SET_SORT':
      return { ...filters, sort: action.value }
    case 'RESET':
      return initialFilters
    default:
      throw new Error(`Unknown filter action: ${action.type}`)
  }
}

// Turn the filters into the API path, for example
// /tickets?status=Open&sort=priority. Empty filters are left out.
export function ticketListPath(filters) {
  const params = new URLSearchParams()
  if (filters.status) params.set('status', filters.status)
  if (filters.priority) params.set('priority', filters.priority)
  if (filters.search.trim()) params.set('q', filters.search.trim())
  params.set('sort', filters.sort)
  return `/tickets?${params.toString()}`
}

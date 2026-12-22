// Small helpers for showing values from the API.

// "2026-12-02T08:45:00" -> "2 Dec 2026, 08:45"
export function formatDateTime(isoText) {
  if (!isoText) return ''
  return new Date(isoText).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

// "InProgress" -> "In Progress"
export function statusLabel(status) {
  return status === 'InProgress' ? 'In Progress' : status
}

export const PRIORITIES = ['Critical', 'High', 'Medium', 'Low']
export const STATUSES = ['Open', 'InProgress', 'Resolved', 'Closed']

import axios from 'axios'

export function errorMessage(error: unknown) {
  if (!axios.isAxiosError(error)) return 'Unexpected response. Please try again.'
  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return 'The request timed out. Check the latest status before trying again.'
  }
  if (!error.response) return 'Cannot reach the API. Check your connection and try again.'
  const { status, data } = error.response
  if (status === 401) return 'Please sign in again.'
  if (status === 403) return 'Super Admin access is required.'
  if (status === 422) return 'Check the submitted values and try again.'
  if ([400, 404, 503].includes(status) && typeof data?.detail === 'string') return data.detail
  return 'The server could not complete the request. Check the latest status and try again.'
}

export function timestamp(value: string) {
  // MySQL company dates are UTC but the list endpoint omits the offset.
  return Date.parse(/(Z|[+-]\d\d:\d\d)$/i.test(value) ? value : value + 'Z')
}

export function dateLabel(value: string, time = false) {
  const date = timestamp(value)
  if (!Number.isFinite(date)) return 'Unavailable'
  return new Date(date).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    ...(time ? { hour: 'numeric', minute: '2-digit' } : {}),
  })
}

export function initials(name: string) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
    .toUpperCase()
}

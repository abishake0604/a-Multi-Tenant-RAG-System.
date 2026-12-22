import axios from 'axios'

const config = {
  baseURL: import.meta.env.VITE_API_BASE_URL?.trim() || 'http://127.0.0.1:8000',
  timeout: 30_000,
}

// Login always uses a separate client with no Authorization header.
export default axios.create(config)

export function createAdminClient(token: string, onDenied: (status: 401 | 403) => void) {
  const client = axios.create({
    ...config,
    headers: { Authorization: `Bearer ${token}` },
  })

  client.interceptors.response.use(undefined, (error: unknown) => {
    const status = axios.isAxiosError(error) && error.response?.status
    if (status === 401 || status === 403) onDenied(status)
    return Promise.reject(error)
  })
  return client
}

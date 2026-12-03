import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  withCredentials: true,
  headers: { 'X-Requested-With': 'XMLHttpRequest' },
  timeout: 15000,
})

let accessToken = null
let refreshing = null
let onExpired = () => {}

export function setAccessToken(token) {
  accessToken = token
}

export function getAccessToken() {
  return accessToken
}

export function onSessionExpired(handler) {
  onExpired = handler
}

export async function refreshSession() {
  refreshing ??= api.post('/auth/refresh').finally(() => {
    refreshing = null
  })
  const { data } = await refreshing
  setAccessToken(data.data.access_token)
  return data.data
}

api.interceptors.request.use((config) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const isAuthCall = original?.url?.startsWith('/auth/')
    if (error.response?.status !== 401 || isAuthCall || original._retried) {
      throw error
    }
    original._retried = true
    try {
      await refreshSession()
    } catch (refreshError) {
      if (refreshError.response?.status === 401) {
        setAccessToken(null)
        onExpired()
      }
      throw error
    }
    return api(original)
  },
)

export function errorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (!error?.response) return 'Can’t reach the server. Check your connection and try again.'
  return error.response.data?.error?.message || fallback
}

export function errorDetails(error) {
  return error?.response?.data?.error?.details || []
}

import axios, { AxiosError } from 'axios'

export interface ApiError {
  code: string
  message: string
  status?: number
}

export const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 10_000,
  headers: { Accept: 'application/json' },
})

/** Normalise une erreur Axios vers { code, message, status } (format backend {"error":{"code","message"}}). */
export function toApiError(err: unknown): ApiError {
  if (axios.isAxiosError(err)) {
    const e = err as AxiosError<{ error?: { code?: string; message?: string } }>
    const payload = e.response?.data?.error
    if (payload?.code || payload?.message) {
      return {
        code: payload.code ?? 'unknown_error',
        message: payload.message ?? 'Erreur inconnue',
        status: e.response?.status,
      }
    }
    if (e.code === 'ECONNABORTED') return { code: 'timeout', message: 'Délai de réponse dépassé' }
    if (!e.response) return { code: 'network_error', message: 'Serveur injoignable' }
    return { code: 'http_error', message: `Erreur HTTP ${e.response.status}`, status: e.response.status }
  }
  return { code: 'unknown_error', message: err instanceof Error ? err.message : 'Erreur inconnue' }
}

http.interceptors.response.use(
  (response) => response,
  (error: unknown) => Promise.reject(toApiError(error)),
)

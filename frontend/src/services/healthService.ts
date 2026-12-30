import { apiRequest } from './apiClient'

export interface BackendHealthResponse {
  status: 'ok' | 'degraded'
  database: 'connected' | 'unavailable'
  detail: string | null
  timestamp: string
}

export function fetchBackendHealth(): Promise<BackendHealthResponse> {
  return apiRequest<BackendHealthResponse>('/health', {
    method: 'GET',
    timeoutMs: 5000,
  })
}

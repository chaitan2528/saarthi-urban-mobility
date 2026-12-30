import { apiRequest } from './apiClient'

export interface AuthUser {
  id: string
  email: string
  account_status: string
  email_verified: boolean
  created_at: string
}

interface AuthResponse {
  message: string
  user?: AuthUser | null
}

export function fetchCurrentUser(): Promise<AuthUser> {
  return apiRequest<AuthUser>('/api/v1/auth/me', { timeoutMs: 8000 })
}

export function login(email: string, password: string): Promise<AuthResponse> {
  return apiRequest<AuthResponse>('/api/v1/auth/login', { method: 'POST', body: { email, password } })
}

export function logout(): Promise<AuthResponse> {
  return apiRequest<AuthResponse>('/api/v1/auth/logout', { method: 'POST' })
}

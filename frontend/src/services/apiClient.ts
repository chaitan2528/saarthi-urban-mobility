export class ApiClientError extends Error {
  readonly status: number | null
  readonly detail: string
  readonly payload: unknown

  constructor(
    message: string,
    status: number | null = null,
    detail?: string,
    payload: unknown = null,
  ) {
    super(message)
    this.name = 'ApiClientError'
    this.status = status
    this.detail = detail ?? message
    this.payload = payload
  }
}

const RAW_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? ''
export const API_BASE_URL = RAW_BASE_URL.trim().replace(/\/+$/, '')

function readCookie(name: string): string | null {
  if (typeof document === 'undefined') return null
  const prefix = `${encodeURIComponent(name)}=`
  const value = document.cookie.split('; ').find((item) => item.startsWith(prefix))
  return value ? decodeURIComponent(value.slice(prefix.length)) : null
}

export interface ApiRequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
  timeoutMs?: number
}

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { body, timeoutMs = 10000, headers, signal: externalSignal, ...rest } = options
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const url = `${API_BASE_URL}${normalizedPath}`

  const controller = new AbortController()
  const onExternalAbort = () => controller.abort()
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort()
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true })
    }
  }
  const timerId = window.setTimeout(() => controller.abort(), timeoutMs)

  const requestHeaders = new Headers(headers)
  const method = (rest.method ?? 'GET').toUpperCase()
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrfToken = readCookie('saarthi_csrf')
    if (csrfToken && !requestHeaders.has('X-CSRF-Token')) requestHeaders.set('X-CSRF-Token', csrfToken)
  }
  let requestBody: BodyInit | undefined

  if (body instanceof FormData) {
    requestBody = body
  } else if (body !== undefined) {
    if (!requestHeaders.has('Content-Type')) {
      requestHeaders.set('Content-Type', 'application/json')
    }
    requestBody = JSON.stringify(body)
  }

  try {
    const response = await fetch(url, {
      ...rest,
      credentials: 'include',
      headers: requestHeaders,
      body: requestBody,
      signal: controller.signal,
    })

    const contentType = response.headers.get('content-type') ?? ''
    const isJson = contentType.includes('application/json')
    const payload = isJson ? await response.json().catch(() => null) : null

    if (!response.ok) {
      let detail = `Request failed with status ${response.status}`
      if (payload && typeof payload === 'object') {
        if ('detail' in payload && (payload as { detail: unknown }).detail) {
          detail = String((payload as { detail: unknown }).detail)
        } else if ('message' in payload && (payload as { message: unknown }).message) {
          detail = String((payload as { message: unknown }).message)
        }
      }
      if (response.status === 401 && !normalizedPath.startsWith('/api/v1/auth/')) {
        window.dispatchEvent(new Event('saarthi:auth-expired'))
      }
      throw new ApiClientError(detail, response.status, detail, payload)
    }

    return payload as T
  } catch (error) {
    if (error instanceof ApiClientError) {
      throw error
    }
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiClientError('Request timed out while contacting the backend.', null)
    }
    throw new ApiClientError('Unable to reach the SAARTHI backend service.', null)
  } finally {
    window.clearTimeout(timerId)
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort)
    }
  }
}

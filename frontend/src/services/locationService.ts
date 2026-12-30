import { apiRequest } from './apiClient'

export interface LocationSuggestion {
  place_id: string
  display_name: string
  short_name: string
  latitude: number
  longitude: number
  category: string | null
  place_type: string | null
  source: string
  data_status: 'estimated'
}

export interface LocationSearchResponse {
  query: string
  total_results: number
  cached: boolean
  source: string
  results: LocationSuggestion[]
}

export function searchLocations(
  query: string,
  options: { limit?: number; signal?: AbortSignal } = {},
): Promise<LocationSearchResponse> {
  const sp = new URLSearchParams({
    q: query.trim(),
    limit: String(options.limit ?? 6),
  })
  return apiRequest<LocationSearchResponse>(
    `/api/v1/locations/search?${sp.toString()}`,
    {
      method: 'GET',
      timeoutMs: 10000,
      signal: options.signal,
    },
  )
}
